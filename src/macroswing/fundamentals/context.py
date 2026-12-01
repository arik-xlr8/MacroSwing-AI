"""Disclosure-aware, sector-aware quarterly accounting calculations."""

import io
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from bs4 import BeautifulSoup
from pypdf import PdfReader

from macroswing.data_sources.context import source_bytes
from macroswing.macro.context import date_end
from macroswing.technical.events import forward_outcomes

FLOWS = ["revenue", "ebitda", "net_profit", "operating_cash_flow"]
STOCKS = ["assets", "equity", "debt", "cash", "current_assets", "current_liabilities", "inventory"]
FIELDS = FLOWS + STOCKS + ["market_cap", "enterprise_value"]
LABELS = {
    "assets": r"TOTAL ASSETS",
    "equity": r"TOTAL EQUITY",
    "current_assets": r"TOTAL CURRENT ASSETS",
    "current_liabilities": r"TOTAL CURRENT LIABILITIES",
    "cash": r"Cash and Cash Equivalents",
    "inventory": r"Inventories",
    "revenue": r"Revenue",
    "net_profit": r"NET (?:\(LOSS\)\s*/\s*)?PROFIT(?:\s*/\s*\(LOSS\))? FOR THE (?:PERIOD|YEAR)",
    "operating_cash_flow": r"Net Cash (?:Generated )?From Operating Activities",
}
DEBT_LABELS = [
    r"Long-Term Borrowings",
    r"Long-Term Lease Liabilities",
    r"Short-Term Borrowings",
    r"Short-Term Portion of Long-Term Borrowings",
    r"Short-Term Portion of Lease Liabilities",
]


def release_calendar(root, sources):
    text = BeautifulSoup(source_bytes(root, sources["thy_calendar.html"]), "html.parser").get_text(
        " ", strip=True
    )
    return {
        f"20{year}Q{quarter}": date_end(pd.to_datetime(day, format="%d.%m.%Y"))
        for day, quarter, year in re.findall(
            r"(\d{2}\.\d{2}\.\d{4})\s+([1-4])Q['’](\d{2})\s+Financial Results", text
        )
    }


def parse_issuer_reports(root: Path) -> tuple[pd.DataFrame, list[dict]]:
    sources = json.loads((root / "sources.json").read_text())
    calendar = release_calendar(root, sources)
    records, extraction = [], []
    for name, source in sorted(sources.items()):
        match = re.fullmatch(r"thy_(\d{4})q([1-4])\.pdf", name)
        if not match or source["status"] != "ACQUIRED":
            continue
        year, quarter = map(int, match.groups())
        period = f"{year}Q{quarter}"
        pages = [
            p.extract_text(extraction_mode="layout")
            for p in PdfReader(io.BytesIO(source_bytes(root, source))).pages[:14]
        ]
        evidence = {}

        def extract(label, columns=2):
            for page, text in enumerate(pages, 1):
                for line in text.splitlines():
                    found = re.match(r"^\s*" + label + r"\s{2,}(.+)$", line)
                    if not found:
                        continue
                    parts = re.split(r"\s{2,}", found.group(1).strip())
                    numbers = [v for v in parts if re.fullmatch(r"\(?[\d,]+\)?|-", v)]
                    if len(numbers) < columns:
                        continue
                    value = numbers[-columns]
                    number = (
                        0.0
                        if value == "-"
                        else float(value.replace(",", "").replace("(", "-").replace(")", ""))
                    )
                    return number, {
                        "pdf_page": page,
                        "row": line.strip(),
                        "column": "current_YTD_or_period_end",
                    }
            return None, None

        values = {}
        for field, label in LABELS.items():
            columns = 4 if field in ("revenue", "net_profit") and quarter in (2, 3) else 2
            values[field], evidence[field] = extract(label, columns)
        debts = [extract(label) for label in DEBT_LABELS]
        values["debt"] = sum(v for v, _ in debts) if all(v is not None for v, _ in debts) else None
        evidence["debt"] = [e for _, e in debts]
        status = (
            "PARSED"
            if all(values[k] is not None for k in [*LABELS, "debt"])
            else "PARTIAL_EXTRACTION"
        )
        extraction.append(
            {
                "source": name,
                "period": period,
                "status": status,
                "missing_fields": [k for k in FIELDS if values.get(k) is None],
                "evidence": evidence,
            }
        )
        if values["revenue"] is None or values["assets"] is None:
            continue  # scanned tables require a separate reviewed extraction, not guessed numbers
        end = pd.Period(period, freq="Q-DEC").end_time.date()
        records.append(
            {
                "ticker": "THYAO",
                "sector": "Transportation / Airlines",
                "period": period,
                "period_start": f"{year}-01-01",
                "period_end": str(end),
                "flow_basis": "YTD",
                "currency": "USD",
                "scale": 1000000,
                "accounting_basis": "IFRS_USD_reported",
                "comparability": "nominal_USD_original_current_columns;subsidiary_IAS29_effects_not_normalized",
                "published_at": calendar.get(period),
                "available_at": calendar.get(period),
                "publication_basis": "issuer_calendar_date_end_bound_not_actual_time",
                "publication_snapshot": sources["thy_calendar.html"]["sha256"],
                "source_url": source["url"],
                "source_snapshot": source["sha256"],
                "retrieved_at": source["retrieved_at"],
                "vintage": "ARCHIVE_REVISION_UNVERIFIED",
                "strict_eligible": False,
                "extraction_status": status,
                **{k: values.get(k) for k in FIELDS},
            }
        )
    return pd.DataFrame(records), extraction


def validate_statements(frame: pd.DataFrame) -> pd.DataFrame:
    required = {
        "ticker",
        "period",
        "period_start",
        "period_end",
        "flow_basis",
        "currency",
        "scale",
        "accounting_basis",
        "published_at",
        "available_at",
        "source_url",
        "source_snapshot",
        "retrieved_at",
        "vintage",
        "sector",
    }
    if not required <= set(frame):
        raise ValueError(f"missing columns: {sorted(required - set(frame))}")
    data = frame.copy()
    if data.duplicated(["ticker", "period", "available_at"]).any():
        raise ValueError("duplicate statement vintage")
    for row in data.to_dict("records"):
        period = pd.Period(row["period"], freq="Q-DEC")
        if row["flow_basis"] not in ("YTD", "QUARTER"):
            raise ValueError("unknown flow basis")
        expected_start = (
            period.start_time.date()
            if row["flow_basis"] == "QUARTER"
            else pd.Timestamp(period.year, 1, 1).date()
        )
        if str(period.end_time.date()) != str(row["period_end"]) or str(expected_start) != str(
            row["period_start"]
        ):
            raise ValueError("inconsistent accounting period")
        if (
            row["scale"] <= 0
            or not str(row["source_url"]).startswith("https://")
            or len(row["source_snapshot"]) != 64
        ):
            raise ValueError("invalid unit or provenance")
        retrieved = pd.Timestamp(row["retrieved_at"])
        if retrieved.tzinfo is None:
            raise ValueError("aware retrieval required")
        if pd.notna(row["available_at"]):
            published, available = (
                pd.Timestamp(row["published_at"]),
                pd.Timestamp(row["available_at"]),
            )
            if published is pd.NaT or published.tzinfo is None or available.tzinfo is None:
                raise ValueError("known availability requires aware publication")
            if (
                available < published
                or available > retrieved
                or published.date() < period.end_time.date()
            ):
                raise ValueError("invalid disclosure chronology")
    for field in FIELDS:
        data[field] = pd.to_numeric(data[field], errors="raise") if field in data else np.nan
        if np.isinf(data[field]).any():
            raise ValueError("nonfinite financial value")
    # Caller-supplied eligibility cannot elevate an unverified vintage.
    data["strict_eligible"] = (
        data.vintage.eq("VERIFIED_RELEASE")
        & data.available_at.notna()
        & data.get("vintage_reference", pd.Series(index=data.index, dtype=object)).notna()
    )
    return data


def import_statements(path: Path):
    if path.suffix not in (".csv", ".parquet"):
        raise ValueError("CSV or Parquet required")
    return validate_statements(
        pd.read_csv(path) if path.suffix == ".csv" else pd.read_parquet(path)
    )


def compatible(a, b):
    return all(a[k] == b[k] for k in ("ticker", "currency", "scale", "accounting_basis"))


def visible_statements(frame, ticker, decision_at, exploratory=False):
    cutoff = pd.Timestamp(decision_at)
    if cutoff.tzinfo is None:
        raise ValueError("aware decision required")
    data = validate_statements(frame)
    times = pd.to_datetime(data.available_at, utc=True)
    data = data[data.ticker.eq(ticker) & times.le(cutoff)]
    if not exploratory:
        data = data[data.strict_eligible]
    return data.sort_values("available_at").drop_duplicates("period", keep="last")


def quarterly_values(visible: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for row in visible.sort_values("period").to_dict("records"):
        period = pd.Period(row["period"], freq="Q-DEC")
        previous = visible[visible.period.eq(str(period - 1))]
        quarter = dict(row)
        for field in FLOWS:
            value = row[field]
            if row["flow_basis"] == "YTD" and period.quarter > 1:
                if (
                    previous.empty
                    or previous.iloc[0].flow_basis != "YTD"
                    or not compatible(row, previous.iloc[0])
                ):
                    value = np.nan
                else:
                    value -= previous.iloc[0][field]
            quarter[field] = value
        quarter["quarterly_derivation"] = (
            "reported"
            if row["flow_basis"] == "QUARTER" or period.quarter == 1
            else "current_YTD_minus_previous_YTD_asof"
        )
        rows.append(quarter)
    return pd.DataFrame(rows)


def ratio(numerator, denominator):
    if pd.isna(numerator) or pd.isna(denominator):
        return {"value": None, "status": "UNAVAILABLE"}
    if denominator <= 0:
        return {"value": None, "status": "NONPOSITIVE_DENOMINATOR"}
    return {"value": float(numerator / denominator), "status": "AVAILABLE"}


def get_fundamental_metrics(ticker, period, *, statements, decision_at, exploratory=False):
    visible = visible_statements(statements, ticker, decision_at, exploratory)
    quarters = quarterly_values(visible)
    if quarters.empty or period not in set(quarters.period):
        return {"status": "UNAVAILABLE", "ticker": ticker, "period": period, "metrics": {}}
    row = quarters[quarters.period.eq(period)].iloc[0]
    p = pd.Period(period, freq="Q-DEC")
    window = quarters[quarters.period.isin([str(p - i) for i in range(4)])]
    comparable = len(window) == 4 and all(compatible(row, r) for r in window.to_dict("records"))
    ttm = {f: window[f].sum(min_count=4) if comparable else np.nan for f in FLOWS}
    start = quarters[quarters.period.eq(str(p - 4))]
    avg = {
        f: (row[f] + start.iloc[0][f]) / 2
        if len(start) and compatible(row, start.iloc[0])
        else np.nan
        for f in ("assets", "equity")
    }
    metrics = {
        "net_profit_margin": ratio(row.net_profit, row.revenue),
        "ebitda_margin": ratio(row.ebitda, row.revenue),
        "roe": ratio(ttm["net_profit"], avg["equity"]),
        "roa": ratio(ttm["net_profit"], avg["assets"]),
        "debt_equity": ratio(row.debt, row.equity),
        "net_debt_ebitda": ratio(row.debt - row.cash, ttm["ebitda"]),
        "current_ratio": ratio(row.current_assets, row.current_liabilities),
        "quick_ratio": ratio(row.current_assets - row.inventory, row.current_liabilities),
        "pe": ratio(row.market_cap, ttm["net_profit"]),
        "pb": ratio(row.market_cap, row.equity),
        "ev_ebitda": ratio(row.enterprise_value, ttm["ebitda"]),
        "cash_conversion": ratio(row.operating_cash_flow, row.net_profit),
    }
    if row.sector == "Banking":
        for field in (
            "ebitda_margin",
            "net_debt_ebitda",
            "debt_equity",
            "current_ratio",
            "quick_ratio",
            "ev_ebitda",
            "cash_conversion",
        ):
            metrics[field] = {"value": None, "status": "NOT_APPLICABLE_BANK"}
    return {
        "status": "EXPLORATORY" if exploratory else "AVAILABLE",
        "ticker": ticker,
        "period": period,
        "decision_at": str(decision_at),
        "source_snapshot": row.source_snapshot,
        "quarterly": {f: None if pd.isna(row[f]) else float(row[f]) for f in FIELDS},
        "metrics": metrics,
        "strict_eligible": bool(row.strict_eligible),
    }


def calculate_fundamental_change(ticker, periods, *, statements, decision_at, exploratory=False):
    if len(periods) != 2:
        raise ValueError("two periods required, older first")
    older, newer = map(lambda x: pd.Period(x, freq="Q-DEC"), periods)
    if newer <= older:
        raise ValueError("chronological periods required")
    q = quarterly_values(visible_statements(statements, ticker, decision_at, exploratory))
    if q.empty or not set(periods) <= set(q.period):
        return {"status": "UNAVAILABLE", "changes": {}}
    a, b = (q[q.period.eq(p)].iloc[0] for p in periods)
    if not compatible(a, b):
        return {"status": "INCOMPATIBLE_BASIS", "changes": {}}
    changes = {}
    for field in FLOWS + STOCKS:
        delta = b[field] - a[field]
        changes[field] = {
            "absolute": None if pd.isna(delta) else float(delta),
            **ratio(delta, a[field]),
        }
    metrics = [
        get_fundamental_metrics(
            ticker, p, statements=statements, decision_at=decision_at, exploratory=exploratory
        )["metrics"]
        for p in periods
    ]
    metric_changes = {
        k: None
        if any(m[k]["value"] is None for m in metrics)
        else metrics[1][k]["value"] - metrics[0][k]["value"]
        for k in metrics[0]
    }
    return {
        "status": "EXPLORATORY" if exploratory else "AVAILABLE",
        "changes": changes,
        "metric_changes": metric_changes,
        "periods": list(periods),
    }


def disclosure_reactions(statements, features, benchmark, *, ticker="THYAO", peer=None):
    """Base is first session close AFTER the conservative release bound; no trade simulation."""
    frame = features.copy()
    index = frame.index
    outcomes = {h: forward_outcomes(frame.close, benchmark, h) for h in (1, 5, 20, 60, 120)}
    peer_outcomes = (
        {h: forward_outcomes(frame.close, peer, h) for h in outcomes} if peer is not None else {}
    )
    records = []
    for row in statements[statements.ticker.eq(ticker)].to_dict("records"):
        if pd.isna(row["available_at"]):
            continue
        release = pd.Timestamp(row["available_at"])
        position = index.searchsorted(
            release.tz_convert("Europe/Istanbul").tz_localize(None).normalize(), side="right"
        )
        if position == 0 or position >= len(index):
            continue
        base, technical = index[position], frame.iloc[position - 1]
        period = row["period"]
        changes = {
            label: calculate_fundamental_change(
                ticker,
                [str(pd.Period(period) - lag), period],
                statements=statements,
                decision_at=row["available_at"],
                exploratory=True,
            )
            for label, lag in [("qoq", 1), ("yoy", 4)]
        }
        for horizon, table in outcomes.items():
            outcome = table.loc[base].to_dict()
            records.append(
                {
                    "ticker": ticker,
                    "period": period,
                    "available_at": row["available_at"],
                    "first_eligible_session": str(base.date()),
                    "return_base": "first_post_release_session_close",
                    "technical_asof": str(index[position - 1].date()),
                    "rsi": technical.get("rsi"),
                    "kama_slope": technical.get("kama_slope"),
                    "relative_20": technical.get("relative_20"),
                    "market_regime": technical.get("market_regime"),
                    "horizon": horizon,
                    **outcome,
                    "single_peer_relative_return": peer_outcomes[horizon].loc[
                        base, "relative_return"
                    ]
                    if peer is not None
                    else None,
                    "sector_status": "INSUFFICIENT_PEERS_single_PGSUS_not_sector_basket",
                    "revenue_qoq": changes["qoq"]
                    .get("changes", {})
                    .get("revenue", {})
                    .get("value"),
                    "profit_qoq": changes["qoq"]
                    .get("changes", {})
                    .get("net_profit", {})
                    .get("value"),
                    "revenue_yoy": changes["yoy"]
                    .get("changes", {})
                    .get("revenue", {})
                    .get("value"),
                    "profit_yoy": changes["yoy"]
                    .get("changes", {})
                    .get("net_profit", {})
                    .get("value"),
                    "cashflow_qoq_absolute": changes["qoq"]
                    .get("changes", {})
                    .get("operating_cash_flow", {})
                    .get("absolute"),
                    "debt_equity_qoq": changes["qoq"].get("metric_changes", {}).get("debt_equity"),
                    "source_snapshot": row["source_snapshot"],
                    "historically_actionable": False,
                    "research_mode": "EXPLORATORY_RETROSPECTIVE",
                    "finding": "INCONCLUSIVE_SMALL_SAMPLE",
                }
            )
    return pd.DataFrame(records)
