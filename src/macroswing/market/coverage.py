"""Coverage always retains the complete required universe and explicit missingness."""

from collections import Counter
from pathlib import Path

import pandas as pd

from macroswing.core.config import load_config
from macroswing.market.history import canonical, digest, verify_snapshot
from macroswing.market.partitions import load_partitions


def build_coverage(snapshots: list[Path], config_dir: Path, attempts: list[dict]) -> dict:
    config = load_config(config_dir)
    partitions = load_partitions(config_dir / "research_partitions.yaml")
    manifests, frames = {}, {}
    for path in snapshots:
        manifest = verify_snapshot(path)
        if manifest["provenance"]["source_kind"] == "synthetic_test":
            raise ValueError("synthetic fixtures cannot enter coverage reports")
        ticker = manifest["provenance"]["ticker"]
        if ticker in manifests:
            raise ValueError("select exactly one version per instrument")
        manifests[ticker] = (manifest, path.as_posix())
        frames[ticker] = pd.read_parquet(path / "history.parquet")
    instruments = []
    stocks = {s.ticker: s for s in config.universe.stocks}
    targets = list(stocks) + sorted(
        (set(manifests) | {"XU100"} | {a["ticker"] for a in attempts}) - set(stocks)
    )
    benchmark_dates = set(frames["XU100"].trading_date) if "XU100" in frames else set()
    for ticker in targets:
        row = {
            "ticker": ticker,
            "kind": "stock" if ticker in stocks else "comparison",
            "sector": stocks[ticker].sector.label if ticker in stocks else None,
            "membership_status": "UNKNOWN",
            "historical_membership_status": "UNKNOWN",
        }
        if ticker not in manifests:
            row.update(status="UNAVAILABLE", observations=0, first_date=None, last_date=None)
        else:
            meta, path = manifests[ticker]
            quality = meta["quality"]
            dates = set(frames[ticker].trading_date)
            first, last = quality["first_date"], quality["last_date"]
            expected = {d for d in benchmark_dates if first and first <= d <= last}
            row.update({k: v for k, v in quality.items() if k != "quarantined_rows"})
            row.update(
                snapshot=path,
                version=meta["version"],
                provenance=meta["provenance"],
                quarantined_count=len(quality["quarantined_rows"]),
                missing_benchmark_sessions=sorted(expected - dates),
                sessions_not_in_benchmark=sorted(dates - benchmark_dates),
                benchmark_alignment="CHECKED" if benchmark_dates else "UNAVAILABLE",
            )
            if first:
                closed = set(meta["closed_dates"])
                expected_calendar = {
                    d.date().isoformat()
                    for d in pd.date_range(first, last)
                    if d.weekday() < 5 and d.date().isoformat() not in closed
                }
                row["missing_calendar_sessions"] = sorted(expected_calendar - dates)
            row["partition_observations"] = {
                name: int(
                    frames[ticker]
                    .trading_date.between(
                        str(getattr(partitions, name)[0]), str(getattr(partitions, name)[1])
                    )
                    .sum()
                )
                for name in ("discovery", "validation", "test")
            }
        instruments.append(row)
    acquired = {r["ticker"] for r in instruments if r["observations"] > 0}
    sectors = []
    for label in sorted({s.sector.label for s in stocks.values()}):
        members = [s.ticker for s in stocks.values() if s.sector.label == label]
        internal = sorted(set(members) & acquired)
        external = sorted(acquired & {"GARAN", "ISCTR", "YKBNK"}) if label == "Banking" else []
        indices = ["XBANK"] if label == "Banking" and "XBANK" in acquired else []
        sectors.append(
            {
                "sector": label,
                "required_members": members,
                "acquired_members": internal,
                "external_peers": external,
                "available_sector_indices": indices,
                "minimum_other_peers": max(0, len(internal) + len(external) - 1),
                "comparison_status": "AVAILABLE"
                if indices or external
                else ("SPARSE_ONE_OTHER_PEER" if len(internal) == 2 else "INSUFFICIENT_PEERS"),
                "historical_peer_membership": "UNVERIFIED",
            }
        )
    stock_rows = [r for r in instruments if r["kind"] == "stock"]
    valid = [r for r in instruments if r["observations"] > 0]
    blockers = [
        "Current and historical BIST membership not fully verified; frozen 2026 cohort has survivorship bias.",
        "Historical vintage/publication timestamps and corporate actions lack independent verification.",
    ]
    if any(s["comparison_status"] != "AVAILABLE" for s in sectors):
        blockers.append(
            "Most simplified sectors lack a sufficiently broad verified comparison basket."
        )
    if any(r["status"] == "INVESTIGATE" for r in valid):
        blockers.append(
            "Extreme price changes require review; affected histories blocked by default loader."
        )
    return {
        "phase_status": "PARTIAL",
        "synthetic_observations": 0,
        "required_stocks": 30,
        "acquired_stocks": sum(r["observations"] > 0 for r in stock_rows),
        "missing_stocks": [r["ticker"] for r in stock_rows if not r["observations"]],
        "genuine_stock_observations": sum(r["observations"] for r in stock_rows),
        "genuine_total_observations": sum(r["observations"] for r in valid),
        "benchmark_available": "XU100" in acquired,
        "first_date": min((r["first_date"] for r in valid), default=None),
        "last_date": max((r["last_date"] for r in valid), default=None),
        "quality_counts": dict(Counter(r["status"] for r in instruments)),
        "instruments": instruments,
        "sector_coverage": sectors,
        "provider_attempts": attempts,
        "remaining_blockers": blockers,
        "universe_sha256": digest((config_dir / "universe.yaml").read_bytes()),
        "claim": "Genuine source observations passing structural checks; not verified backtest results",
    }


def write_coverage(report: dict, output: Path) -> None:
    """Write a reviewable report; caller chooses a new report prefix."""
    output.parent.mkdir(parents=True, exist_ok=True)
    text = [
        "# Phase 02 market-data coverage",
        "",
        f"Status: **{report['phase_status']}**.",
        "",
        f"Stocks: {report['acquired_stocks']}/30. Genuine normalized stock observations: "
        f"{report['genuine_stock_observations']:,}. All instruments: "
        f"{report['genuine_total_observations']:,}. Synthetic observations: 0.",
        "",
        f"Dates: {report['first_date']} through {report['last_date']}. "
        f"XU100 available: {report['benchmark_available']}.",
        "",
        "Rows below are structurally validated source bars, not investment findings. "
        "INVESTIGATE histories require explicit review before loading. "
        "The JSON report includes exact versions, sources, missing fields and session gaps.",
        "",
        "| Instrument | Accepted rows | First | Last | Quality | Quarantined |",
        "|---|---:|---|---|---|---:|",
    ]
    for row in report["instruments"]:
        text.append(
            f"| {row['ticker']} | {row['observations']} | {row['first_date'] or '-'} | "
            f"{row['last_date'] or '-'} | {row['status']} | {row.get('quarantined_count', 0)} |"
        )
    text += [
        "",
        "## Sector coverage",
        "",
        "| Sector | Stock histories | External peers / index | Status |",
        "|---|---|---|---|",
    ]
    for sector in report["sector_coverage"]:
        text.append(
            f"| {sector['sector']} | {', '.join(sector['acquired_members'])} | "
            f"{', '.join(sector['external_peers'] + sector['available_sector_indices']) or '-'} | "
            f"{sector['comparison_status']} |"
        )
    text += ["", "## Remaining blockers", ""] + ["- " + b for b in report["remaining_blockers"]]
    for suffix, content in (
        (".json", canonical(report)),
        (".md", ("\n".join(text) + "\n").encode()),
    ):
        path = output.with_suffix(suffix)
        if path.exists():
            if path.read_bytes() != content:
                raise FileExistsError(f"choose a new report name; preserving {path}")
        else:
            path.write_bytes(content)
