"""Offline contextual research, immutable outputs and integrity verification."""

import argparse
import importlib.metadata
import json
import platform
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from macroswing.data_sources.context import source_bytes
from macroswing.evidence.context import evidence_bundle
from macroswing.fundamentals.context import (
    calculate_fundamental_change,
    disclosure_reactions,
    get_fundamental_metrics,
    parse_issuer_reports,
    validate_statements,
)
from macroswing.macro.context import RegimeConfig, normalize_cached, regime_history
from macroswing.market.history import canonical, digest, get_stock_history
from macroswing.news.context import extract_cached_news
from macroswing.patterns.research import safe_path, verify_run
from macroswing.technical.events import forward_outcomes

REGIMES = [
    "domestic_policy",
    "global_policy",
    "inflation_trend",
    "inflation_level",
    "USDTRY_regime",
    "EURTRY_regime",
]


def jsonable(value):
    if isinstance(value, pd.DataFrame):
        return json.loads(value.to_json(orient="records", date_format="iso"))
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    if isinstance(value, (np.integer, np.floating)):
        value = value.item()
    if isinstance(value, (pd.Timestamp,)):
        return value.isoformat()
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def save_json(path, value):
    path.write_bytes(canonical(jsonable(value)))


def describe(frame, groups, minimum=20):
    frame = frame.copy()
    frame["forward_return"] = frame.forward_return.where(frame.relative_return.notna())
    result = (
        frame.groupby(groups, dropna=False)
        .agg(
            observations=("relative_return", "size"),
            valid_n=("relative_return", "count"),
            mean_return=("forward_return", "mean"),
            mean_relative=("relative_return", "mean"),
            median_relative=("relative_return", "median"),
            positive_relative_fraction=("relative_return", lambda s: (s.dropna() > 0).mean()),
        )
        .reset_index()
    )
    result["finding"] = np.where(
        result.valid_n < minimum, "INCONCLUSIVE_SMALL_SAMPLE", "DESCRIPTIVE_ONLY"
    )
    result["independent_oos"] = False
    result["overlapping_events"] = True
    return result


def attach_fundamentals(events, statements):
    """Causal publication join; other tickers remain explicitly unavailable."""
    results = []
    for ticker, subset in events.groupby("ticker", sort=True):
        left = subset[["event_id", "ticker", "event_date", "family"]].copy()
        left["decision_at"] = pd.to_datetime(subset.decision_not_before, utc=True).astype(
            "datetime64[ns, UTC]"
        )
        right = statements[statements.ticker.eq(ticker) & statements.available_at.notna()].copy()
        change_fields = ["revenue_qoq", "profit_qoq", "cashflow_qoq_absolute", "debt_equity_qoq"]
        if right.empty:
            left["fundamental_period"] = None
            left["fundamental_available_at"] = pd.NaT
            left["fundamental_source_snapshot"] = None
            for field in change_fields:
                left[field] = np.nan
        else:
            derived = []
            for row in right.to_dict("records"):
                change = calculate_fundamental_change(
                    ticker,
                    [str(pd.Period(row["period"]) - 1), row["period"]],
                    statements=statements,
                    decision_at=row["available_at"],
                    exploratory=True,
                )
                values = change.get("changes", {})
                derived.append(
                    [
                        values.get("revenue", {}).get("value"),
                        values.get("net_profit", {}).get("value"),
                        values.get("operating_cash_flow", {}).get("absolute"),
                        change.get("metric_changes", {}).get("debt_equity"),
                    ]
                )
            right[change_fields] = derived
            right["fundamental_available_at"] = pd.to_datetime(right.available_at, utc=True).astype(
                "datetime64[ns, UTC]"
            )
            right = right.rename(
                columns={
                    "period": "fundamental_period",
                    "source_snapshot": "fundamental_source_snapshot",
                }
            )
            left = pd.merge_asof(
                left.sort_values("decision_at"),
                right.sort_values("fundamental_available_at")[
                    [
                        "fundamental_available_at",
                        "fundamental_period",
                        "fundamental_source_snapshot",
                        *change_fields,
                    ]
                ],
                left_on="decision_at",
                right_on="fundamental_available_at",
                direction="backward",
                tolerance=pd.Timedelta(days=180),
            )
        left["fundamental_status"] = np.where(
            left.fundamental_period.notna(), "EXPLORATORY_AVAILABLE", "UNAVAILABLE_OR_STALE"
        )
        results.append(left)
    return pd.concat(results, ignore_index=True).sort_values("event_id").reset_index(drop=True)


def verify_context(folder: Path, root: Path | None = None):
    manifest = json.loads((folder / "run_manifest.json").read_text())
    if digest(canonical(manifest["identity"])) != manifest["run_id"]:
        raise ValueError("context run identity mismatch")
    for name, expected in manifest["files"].items():
        if digest(safe_path(folder, name).read_bytes()) != expected:
            raise ValueError(f"context artifact mismatch: {name}")
    if root is not None:
        for name, expected in manifest["identity"]["input_hashes"].items():
            if digest(safe_path(root, name).read_bytes()) != expected:
                raise ValueError(f"context input mismatch: {name}")
    return len(manifest["files"])


def run(root: Path, output: Path | None = None):
    raw, mr03 = root / "data/raw/context_20261130", root / "reports/mr03"
    verify_run(mr03)
    design = json.loads((mr03 / "frozen_design.json").read_text())
    for name, expected in design["code_sha256"].items():
        if digest(safe_path(root, name).read_bytes()) != expected:
            raise ValueError(f"MR03 source changed: {name}")
    sources = json.loads((raw / "sources.json").read_text())
    inputs = [
        raw / "sources.json",
        mr03 / "run_manifest.json",
        root / "configs/context_research.json",
        root / "configs/approved_speech_sources.json",
        root / "configs/universe.yaml",
    ]
    for source in sources.values():
        if source["status"] == "ACQUIRED":
            source_bytes(raw, source)
            inputs.append(raw / source["file"])
    inputs += [p for p in (root / "src/macroswing").rglob("context.py")]
    inputs += [Path(__file__).resolve(), root / "experiments/acquire_context.py"]
    config = json.loads((root / "configs/context_research.json").read_text())
    identity = {
        "schema": "context04-v1",
        "mr03_run_id": json.loads((mr03 / "run_manifest.json").read_text())["run_id"],
        "input_hashes": {
            p.relative_to(root).as_posix(): digest(p.read_bytes()) for p in sorted(set(inputs))
        },
        "config": config,
        "runtime": {
            "python": platform.python_version(),
            **{
                name: importlib.metadata.version(name)
                for name in [
                    "pandas",
                    "numpy",
                    "pyarrow",
                    "pypdf",
                    "beautifulsoup4",
                    "pydantic",
                    "tzdata",
                ]
            },
        },
    }
    run_id = digest(canonical(identity))
    target = output or root / "reports/context04/runs" / run_id
    if target.exists():
        verify_context(target, root)
        return target
    target.mkdir(parents=True)
    print("Normalize cached macro and issuer sources", flush=True)
    macro = normalize_cached(raw)
    statements, extraction = parse_issuer_reports(raw)
    statements = validate_statements(statements)
    features = pd.read_parquet(mr03 / "features/THYAO.parquet")
    sessions = features.index
    regimes = regime_history(
        macro, sessions, exploratory=True, config=RegimeConfig(**config["macro"])
    )
    macro.to_parquet(target / "macro_observations.parquet", index=False)
    regimes.to_parquet(target / "macro_regimes.parquet", index=False)
    statements.to_parquet(target / "fundamentals.parquet", index=False)
    save_json(target / "extraction_audit.json", extraction)
    coverage = macro.groupby("series_id").agg(
        observations=("value", "size"),
        first_observation=("observation_period", "min"),
        last_observation=("observation_period", "max"),
        source_url=("source_url", "first"),
        source_snapshot=("source_snapshot", "first"),
    )
    coverage["strict_historical_status"] = "BLOCKED_PUBLICATION_AND_VINTAGE"
    coverage.to_csv(target / "macro_coverage.csv", lineterminator="\n")
    changes, metrics = [], []
    for row in statements.to_dict("records"):
        if pd.isna(row["available_at"]):
            continue
        kwargs = dict(statements=statements, decision_at=row["available_at"], exploratory=True)
        metrics.append(get_fundamental_metrics(row["ticker"], row["period"], **kwargs))
        for label, lag in [("qoq", 1), ("yoy", 4)]:
            changes.append(
                {
                    "ticker": row["ticker"],
                    "period": row["period"],
                    "comparison": label,
                    "decision_at": row["available_at"],
                    **calculate_fundamental_change(
                        row["ticker"],
                        [str(pd.Period(row["period"]) - lag), row["period"]],
                        **kwargs,
                    ),
                }
            )
    save_json(target / "fundamental_metrics.json", metrics)
    save_json(target / "fundamental_changes.json", changes)
    universe = yaml.safe_load((root / "configs/universe.yaml").read_text(encoding="utf-8"))[
        "stocks"
    ]
    save_json(
        target / "fundamental_coverage.json",
        [
            {
                "ticker": s["ticker"],
                "periods": statements.loc[statements.ticker.eq(s["ticker"]), "period"].tolist(),
                "status": "PARTIAL_OFFICIAL_ISSUER_NOT_FINTABLES"
                if s["ticker"] == "THYAO"
                else "UNAVAILABLE",
            }
            for s in universe
        ],
    )

    def prices(ticker):
        snapshot = root / "data/processed/market" / ticker / design["inputs"][ticker]["snapshot_id"]
        data = get_stock_history(ticker, "2015-01-02", "2026-11-23", snapshot=snapshot)["data"]
        data.index = pd.to_datetime(data.trading_date)
        return data.adjusted_close.reindex(sessions)

    xu100, xbank = prices("XU100"), prices("XBANK")
    reactions = disclosure_reactions(
        statements, features, xu100, peer=pd.read_parquet(mr03 / "features/PGSUS.parquet").close
    )
    reactions.to_parquet(target / "disclosure_reactions.parquet", index=False)
    reactions.to_csv(target / "disclosure_reactions.csv", index=False, lineterminator="\n")
    describe(reactions, ["horizon"]).to_csv(
        target / "disclosure_summary.csv", index=False, lineterminator="\n"
    )
    hypotheses = {
        "revenue_and_profit_improve": (reactions.revenue_qoq > 0) & (reactions.profit_qoq > 0),
        "cashflow_improves": reactions.cashflow_qoq_absolute > 0,
        "leverage_declines": reactions.debt_equity_qoq < 0,
        "improvement_weak_technicals": (reactions.revenue_qoq > 0)
        & (reactions.profit_qoq > 0)
        & (reactions.relative_20 < 0),
        "improvement_stabilization": (reactions.revenue_qoq > 0)
        & (reactions.profit_qoq > 0)
        & (reactions.kama_slope > 0),
        "deterioration_strong_momentum": (reactions.revenue_qoq < 0)
        & (reactions.profit_qoq < 0)
        & (reactions.rsi > 60),
    }
    hrows = []
    for hypothesis, mask in hypotheses.items():
        result = describe(reactions[mask], ["horizon"])
        if result.empty:
            result = pd.DataFrame(
                {
                    "horizon": config["fundamental_horizons"],
                    "observations": 0,
                    "valid_n": 0,
                    "finding": "INCONCLUSIVE_SMALL_SAMPLE",
                }
            )
        result["hypothesis"] = hypothesis
        hrows.append(result)
    pd.concat(hrows, ignore_index=True).to_csv(
        target / "fundamental_hypotheses.csv", index=False, lineterminator="\n"
    )
    print("Join existing MR03 events to macro and disclosure context", flush=True)
    events = pd.read_parquet(mr03 / "events.parquet")
    event_context = attach_fundamentals(events, statements)
    event_context["date"] = pd.to_datetime(event_context.event_date)
    event_context = event_context.merge(regimes, on="date", how="left", validate="many_to_one")
    event_context.to_parquet(target / "event_context.parquet", index=False)
    outcomes = pd.read_parquet(mr03 / "event_outcomes.parquet")
    # Retain only mature, valid windows within the originally declared partitions.
    valid = outcomes[outcomes.partition_eligible & outcomes.outcome_status.eq("AVAILABLE")]
    joined = valid.merge(
        event_context[["event_id", "family", *REGIMES]], on="event_id", validate="many_to_one"
    )
    conditioned = []
    for regime in REGIMES:
        result = describe(joined, ["ticker", "family", "horizon", regime])
        result = result.rename(columns={regime: "regime_value"})
        result["regime_dimension"] = regime
        conditioned.append(result)
    pd.concat(conditioned, ignore_index=True).to_csv(
        target / "macro_conditioned_patterns.csv", index=False, lineterminator="\n"
    )
    index_rows = []
    for name, close in [("XU100", xu100), ("XBANK", xbank)]:
        for h in config["horizons"]:
            table = (
                forward_outcomes(close, xu100, h)
                .reset_index(names="date")
                .merge(regimes, on="date")
            )
            for regime in REGIMES:
                result = describe(table, [regime]).rename(columns={regime: "regime_value"})
                result["regime_dimension"], result["ticker"], result["horizon"] = regime, name, h
                index_rows.append(result)
    pd.concat(index_rows, ignore_index=True).to_csv(
        target / "macro_conditioned_indices.csv", index=False, lineterminator="\n"
    )
    news = extract_cached_news(raw)
    save_json(target / "news_events.json", news)
    speech = {
        "status": "BLOCKED",
        "instructor_approved_sources": 0,
        "transcriptions_executed": 0,
        "imported_transcripts": 0,
        "reason": "No instructor-approved media list or authorized local media supplied",
        "workflow": "macroswing.speech.context",
        "recognition_tested": False,
    }
    save_json(target / "speech_coverage.json", speech)
    blockers = [
        "All market and macro historical vintages unverified: no strict backtest eligibility",
        "Macro publication dates missing: explicit exploratory lag assumptions only",
        "TCMB one-week repo is not the effective funding stance, especially 2017-2018",
        "Fintables public page has no accessible historical statement tables; authorized export missing",
        "29 mandatory companies lack statements; five THY reports need reviewed image-table extraction",
        "2026Q2 issuer financial-results publication date absent from retrieved calendar",
        "EBITDA and historical valuation inputs unavailable; no proxy silently substituted",
        "Nominal USD IFRS comparisons retain reporting/reclassification/IAS29 subsidiary uncertainty",
        "One airline peer is insufficient for a sector basket; PGSUS comparison separately labeled",
        "Sparse official news; no instructor-approved speech source; actual STT not run",
        "Overlapping exploratory events, survivorship, costs and no independent unseen test",
        "macOS arm64 and optional Whisper recognition not executed",
    ]
    save_json(target / "blockers.json", blockers)
    summary = {
        "run_id": run_id,
        "macro_observations": len(macro),
        "macro_series": macro.series_id.nunique(),
        "macro_sessions": len(regimes),
        "fundamental_companies": statements.ticker.nunique(),
        "financial_reports_downloaded": len(extraction),
        "financial_reports_parsed": len(statements),
        "disclosure_events": reactions.period.nunique(),
        "disclosure_outcomes": len(reactions),
        "valid_disclosure_outcomes": int(reactions.outcome_status.eq("AVAILABLE").sum()),
        "contextualized_mr03_events": len(event_context),
        "conditioned_outcome_rows": len(joined),
        "news_events": len(news),
        "speech_segments": 0,
        "synthetic_research_rows": 0,
        "strict_historically_actionable_rows": 0,
        "regime_config": asdict(RegimeConfig(**config["macro"])),
        "statuses": {
            "03_macro": "PARTIAL",
            "08_fundamentals": "PARTIAL",
            "09_news": "PARTIAL",
            "09_speech": "BLOCKED",
        },
    }
    save_json(target / "summary.json", summary)
    save_json(target / "source_catalog.json", sources)
    latest = macro[macro.series_id.eq("TR_CPI_YOY")].iloc[-1]
    observed = [
        {
            "id": "annual_cpi_latest_snapshot",
            "kind": "fact",
            "value": latest.value,
            "available_at": latest.available_at,
            "verified": True,
            "strict_eligible": False,
            "source_snapshot": latest.source_snapshot,
            "tool_output_hash": digest((target / "macro_observations.parquet").read_bytes()),
            "warning": "Published time and historical vintage unavailable",
        }
    ]
    save_json(
        target / "evidence_safe_failure.json",
        evidence_bundle(
            observed,
            ["annual_cpi_latest_snapshot"],
            "2026-11-23T23:59:59+03:00",
            ["historical_market_vintage_unverified"],
        ),
    )
    (target / "research_report.md").write_text(
        report_text(summary, coverage, reactions, regimes, blockers), encoding="utf-8"
    )
    files = {
        p.relative_to(target).as_posix(): digest(p.read_bytes())
        for p in sorted(target.rglob("*"))
        if p.is_file()
    }
    save_json(
        target / "run_manifest.json", {"run_id": run_id, "identity": identity, "files": files}
    )
    verify_context(target, root)
    return target


def report_text(summary, coverage, reactions, regimes, blockers):
    lines = [
        "# Contextual research acceptance evidence",
        "",
        "Exploratory retrospective research; no executable strategy or independent holdout claim.",
        "",
        "## Actual coverage",
        "",
        f"Run `{summary['run_id']}`.",
        "",
        f"{summary['macro_observations']} macro observations across seven series; {len(regimes)} market sessions.",
        "",
        "| Series | Observations | First | Last |",
        "|---|---:|---|---|",
    ]
    for name, row in coverage.iterrows():
        lines.append(
            f"| {name} | {row.observations} | {row.first_observation} | {row.last_observation} |"
        )
    lines += [
        "",
        "FX: ECB EUR reference history; USDTRY is TRY-per-EUR divided by USD-per-EUR. CPI: TUIK via TCMB. Domestic policy: TCMB one-week repo. Fed range: Board data distributed by FRED.",
        "",
        f"THYAO only: {summary['financial_reports_parsed']} extracted current-column reports out of {summary['financial_reports_downloaded']} acquired PDFs, 2023Q3–2025Q4. Ten dated disclosures, five horizons each. Other 29 companies remain unavailable.",
        "",
        "## Disclosure outcomes",
        "",
        "First post-release session close is the return base; prior completed session supplies technical context. Release date uses issuer-calendar end-of-day bound. Returns exclude the first session's immediate reaction. Relative return is stock minus XU100, not a risk-model abnormal return. PGSUS is one peer, not a valid sector basket.",
        "",
        "| Horizon | Valid n | Mean return | Mean XU100-relative |",
        "|---|---:|---:|---:|",
    ]
    for row in describe(reactions, ["horizon"]).itertuples():
        lines.append(
            f"| {row.horizon} | {row.valid_n} | {row.mean_return:.6f} | {row.mean_relative:.6f} |"
        )
    lines += [
        "",
        "All disclosure hypothesis subsets are inconclusive: fewer than 20 valid observations. Negative-base profit percentage growth is undefined; absolute changes remain available. Quarterly flows subtract prior YTD within the same year and basis. Missing predecessor quarters stay missing. ROE/ROA use TTM earnings and beginning/end average balance where available. EBITDA and valuation ratios remain unavailable without their source inputs.",
        "",
        "## Macro and pattern research",
        "",
        f"Joined {summary['contextualized_mr03_events']} existing events; summarized {summary['conditioned_outcome_rows']} valid, partition-contained outcome rows by ticker/family/horizon and six regime dimensions. Counts are overlapping events, not independent samples. All new groups are descriptive or small-sample inconclusive, never supported strategies.",
        "",
        "Regimes: domestic/Fed 90-calendar-day rate change, 20-session FX change beyond ±2%, rising/falling annual inflation change beyond ±0.1 percentage points, and high annual inflation at 20%. Unknown inputs produce UNKNOWN. Thresholds were fixed before this run; MR03 test outcomes had already been inspected. Global and domestic contexts are separate. Economic expansion/contraction cycle inference is not implemented.",
        "",
        "CPI exploratory join uses the following month-end, not observation month-end. Effective policy dates and daily Fed levels are not announcement timestamps. FX reference-day and policy availability bounds are explicitly assumed. Current snapshots are never relabeled as historical vintages. Strict historical macro and full event decisions remain blocked.",
        "",
        "## Context and limits",
        "",
        "Three genuine Federal Reserve press-release metadata records preserve exact stated release clocks. No numerical rate claim or sentiment was generated. Speech approval list is empty; zero transcription runs and zero imported transcripts. Human review is pending.",
        "",
    ]
    lines += [f"- {b}" for b in blockers]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--output", type=Path)
    parser.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.verify:
        print(f"Verified {verify_context(args.verify, args.root.resolve())} contextual artifacts")
    else:
        print(run(args.root.resolve(), args.output))


if __name__ == "__main__":
    main()
