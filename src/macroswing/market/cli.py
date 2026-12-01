"""Offline import, normalization and coverage commands for Phase 02."""

import argparse
import json
from datetime import date, timedelta
from pathlib import Path

from macroswing.core.config import load_config
from macroswing.market.calendar import closed_dates
from macroswing.market.coverage import build_coverage, write_coverage
from macroswing.market.history import Provenance, digest, ingest, verify_snapshot
from macroswing.market.partitions import load_partitions


def normalize_yahoo(manifest_path: Path, calendar: Path, store: Path, config: Path, output: Path):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    holidays = closed_dates(calendar)
    start = date.fromisoformat(manifest["start"])
    end = date.fromisoformat(manifest["end_exclusive"]) - timedelta(days=1)
    partitions = load_partitions(config / "research_partitions.yaml")
    snapshots, attempts = [], []
    for original in manifest["attempts"]:
        attempt = original.copy()
        if attempt["status"] == "acquired":
            try:
                observed = attempt["provider_metadata"]
                if attempt["symbol"] != attempt["ticker"] + ".IS":
                    raise ValueError("unexpected Yahoo ticker mapping")
                if observed["symbol"] != attempt["symbol"] or observed["exchangeName"] != "IST":
                    raise ValueError("provider identity/exchange mismatch")
                if observed["exchangeTimezoneName"] != "Europe/Istanbul":
                    raise ValueError("provider timezone mismatch")
                expected_type = "INDEX" if attempt["kind"] == "index" else "EQUITY"
                if observed["instrumentType"] != expected_type:
                    raise ValueError("provider instrument type mismatch")
                meta = Provenance(
                    ticker=attempt["ticker"],
                    provider_symbol=attempt["symbol"],
                    kind=attempt["kind"],
                    provider=manifest["provider"],
                    source_reference=attempt["source_reference"],
                    retrieved_at=attempt["retrieved_at"],
                    currency=observed["currency"],
                    adjustment_method="Yahoo split-adjusted OHLC; dividend-adjusted Adj Close; "
                    "auto_adjust=False; repair=False; retrieval-date vintage",
                    license_reference=manifest["terms_reference"],
                    source_kind=manifest["source_kind"],
                    mapping_reference="Exact Yahoo symbol/exchange/type response; "
                    "historical successor continuity not independently verified",
                )
                source = manifest_path.parent / attempt["file"]
                if source.resolve().parent != manifest_path.parent.resolve():
                    raise ValueError("source path must stay inside acquisition run")
                snapshot = ingest(source, meta, store, holidays, start, end)
                snapshots.append(store / meta.ticker / snapshot["version"])
                attempt["normalization_status"] = snapshot["quality"]["status"]
            except (ValueError, KeyError) as exc:
                attempt.update(normalization_status="HARD_BLOCK", normalization_error=str(exc))
        attempts.append(attempt)
    report = build_coverage(snapshots, config, attempts)
    report.update(
        acquisition_manifest_sha256=digest(manifest_path.read_bytes()),
        holiday_source_sha256=digest(calendar.read_bytes()),
        holiday_source="https://www.borsaistanbul.com/en/official-holidays",
        additional_closure_source="https://www.kap.org.tr/en/Bildirim/1111497",
        partitions=partitions.model_dump(mode="json"),
    )
    write_coverage(report, output)
    print(
        json.dumps(
            {
                k: report[k]
                for k in (
                    "phase_status",
                    "acquired_stocks",
                    "genuine_stock_observations",
                    "genuine_total_observations",
                    "benchmark_available",
                    "first_date",
                    "last_date",
                    "quality_counts",
                )
            },
            indent=2,
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    yahoo = sub.add_parser("normalize-yahoo")
    yahoo.add_argument("--manifest", type=Path, required=True)
    yahoo.add_argument("--report", type=Path, required=True)
    imported = sub.add_parser("import")
    imported.add_argument("--file", type=Path, required=True)
    imported.add_argument("--metadata", type=Path, required=True)
    imported.add_argument("--start", type=date.fromisoformat, required=True)
    imported.add_argument("--end", type=date.fromisoformat, required=True)
    verify = sub.add_parser("verify")
    verify.add_argument("--report", type=Path, required=True)
    for cmd in (yahoo, imported):
        cmd.add_argument("--calendar", type=Path, required=True)
        cmd.add_argument("--store", type=Path, default=Path("data/processed/market"))
        cmd.add_argument("--config", type=Path, default=Path("configs"))
    args = parser.parse_args()
    if args.command == "normalize-yahoo":
        normalize_yahoo(args.manifest, args.calendar, args.store, args.config, args.report)
    elif args.command == "verify":
        report = json.loads(args.report.read_text(encoding="utf-8"))
        count = 0
        for row in report["instruments"]:
            if "snapshot" in row:
                snapshot = verify_snapshot(Path(row["snapshot"]))
                if snapshot["version"] != row["version"]:
                    raise ValueError("coverage version mismatch")
                if snapshot["quality"]["observations"] != row["observations"]:
                    raise ValueError("coverage count mismatch")
                count += 1
        print(f"Verified {count} immutable snapshots")
    else:
        config = load_config(args.config)
        meta = Provenance.model_validate_json(args.metadata.read_text(encoding="utf-8"))
        known = {s.ticker for s in config.universe.stocks}
        if meta.kind == "stock" and meta.ticker not in known:
            raise ValueError("imported stock is outside mandatory universe; mark as external_peer")
        result = ingest(
            args.file, meta, args.store, closed_dates(args.calendar), args.start, args.end
        )
        print(
            json.dumps(
                {"ticker": meta.ticker, "version": result["version"], "quality": result["quality"]}
            )
        )


if __name__ == "__main__":
    main()
