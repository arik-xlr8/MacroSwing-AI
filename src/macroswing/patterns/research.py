"""Offline, pinned-snapshot research CLI. No broker, LLM, network or UI dependency."""

import argparse
import json
import platform
from collections import Counter
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from macroswing.market.history import canonical, digest, get_stock_history
from macroswing.market.partitions import load_partitions
from macroswing.patterns.rules import ResearchConfig, candidate_rules
from macroswing.patterns.statistics import (
    corrected_stage,
    freeze_selection,
    partition_mask,
    summarize,
)
from macroswing.sector.relative import (
    peer_features,
    peer_forward_outcomes,
    rank_sector_relative_strength,
    sector_rules,
)
from macroswing.technical.engine import (
    TechnicalConfig,
    calculate_indicators,
    completed_week_returns,
    market_regime,
    trailing_return,
)
from macroswing.technical.events import (
    calendar_outcome_mask,
    detect_reversal_events,
    forward_outcomes,
)


def safe_path(root: Path, relative: str) -> Path:
    candidate = Path(relative)
    if candidate.is_absolute() or "\\" in relative or ":" in relative:
        raise ValueError("portable repository-relative POSIX path required")
    path = (root / candidate).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("path escapes repository")
    return path


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


def query_patterns(
    registry: Path | list[dict],
    *,
    ticker: str | None = None,
    sector: str | None = None,
    horizon: int | None = None,
    family: str | None = None,
    research_period: str | None = None,
    status: str | None = None,
) -> list[dict]:
    rows = (
        json.loads(registry.read_text(encoding="utf-8")) if isinstance(registry, Path) else registry
    )
    if research_period is not None and research_period not in {"discovery", "validation", "test"}:
        raise ValueError("research_period must be discovery, validation or test")
    filters = {
        "ticker": ticker,
        "sector": sector,
        "horizon": horizon,
        "family": family,
        "validation_status": status,
    }
    found = [
        r for r in rows if all(value is None or r[key] == value for key, value in filters.items())
    ]
    if research_period:
        found = [
            {
                **{k: v for k, v in r.items() if k not in {"discovery", "validation", "test"}},
                research_period: r[research_period],
            }
            for r in found
        ]
    return sorted(found, key=lambda r: r["frozen_display_rank"])


def query_events(
    folder: Path,
    *,
    ticker: str,
    start: str | None = None,
    end: str | None = None,
    pattern_id: str | None = None,
) -> pd.DataFrame:
    events = pd.read_parquet(folder / "events.parquet")
    mask = events.ticker.eq(ticker)
    if start:
        mask &= events.event_date.ge(start)
    if end:
        mask &= events.event_date.le(end)
    if pattern_id:
        mask &= events.pattern_id.eq(pattern_id)
    return events[mask].copy()


def evaluate_weekday_pattern(folder: Path, ticker: str, pattern: str, period: str = "test") -> dict:
    """Service adapter returns occurrences AND precomputed conditional diagnostics."""
    rows = query_patterns(
        folder / "pattern_registry.json", ticker=ticker, family="calendar", research_period=period
    )
    rows = [r for r in rows if r["pattern_id"] == pattern]
    return {"results": rows, "events": query_events(folder, ticker=ticker, pattern_id=pattern)}


def _inputs(root: Path, coverage: dict) -> tuple[dict, dict, dict, pd.DatetimeIndex]:
    frames, metadata, blocked = {}, {}, {}
    closed = None
    for item in coverage["instruments"]:
        ticker = item["ticker"]
        if not item.get("snapshot"):
            if item["status"] != "UNAVAILABLE":
                raise ValueError("available instrument lacks pinned snapshot")
            continue
        snapshot = safe_path(root, item["snapshot"])
        try:
            loaded = get_stock_history(
                ticker, coverage["first_date"], coverage["last_date"], snapshot=snapshot
            )
        except ValueError as exc:
            if ticker == "CCOLA" and str(exc) == "price discontinuity requires review":
                blocked[ticker] = {
                    "status": "HARD_BLOCK",
                    "reason": str(exc),
                    "snapshot": item["snapshot"],
                }
                continue
            raise
        meta = loaded["metadata"]
        if meta["provenance"]["source_kind"] == "synthetic_test":
            raise ValueError("synthetic snapshots forbidden in research")
        dates = set(meta["closed_dates"])
        if closed is not None and dates != closed:
            raise ValueError("snapshot session calendars disagree")
        closed = dates
        frame = loaded["data"].copy()
        frame.index = pd.DatetimeIndex(frame.trading_date, name="session")
        factor = frame.adjusted_close / frame.close
        adjusted = frame[["open", "high", "low", "close", "volume"]].copy()
        adjusted[["open", "high", "low", "close"]] = adjusted[["open", "high", "low", "close"]].mul(
            factor, axis=0
        )
        # Source-close x volume is an explicit notional proxy, not verified historical TRY turnover.
        adjusted["source_price_volume_proxy"] = frame.close * frame.volume
        frames[ticker], metadata[ticker] = adjusted, meta
    grid = pd.bdate_range(coverage["first_date"], coverage["last_date"], name="session")
    grid = grid[~grid.strftime("%Y-%m-%d").isin(closed)]
    return {t: f.reindex(grid) for t, f in frames.items()}, metadata, blocked, grid


def _evaluate(record, rule, frame, outcome, partitions, stage, config):
    bounds = getattr(partitions, stage)
    mask = partition_mask(
        frame.index,
        outcome.outcome_date,
        bounds,
        record["horizon"],
        partitions.purge_sessions,
        stage,
    )
    calendar = calendar_outcome_mask(rule, frame.index, record["horizon"])
    return summarize(
        outcome,
        rule.mask,
        rule.eligible & mask & calendar,
        frame.market_regime,
        rule.direction,
        record["horizon"],
        config,
        record["registry_id"] + stage,
        success_relative=rule.family == "sector",
    )


def _write_reports(output: Path, summary: dict, registry: list[dict], rankings: list[dict]) -> None:
    common = (
        "All results are retrospective event studies on recently retrieved adjusted snapshots. "
        "They are not executable backtests, historical-vintage evidence or future probabilities. "
        "No costs, slippage, portfolio allocation or macro/fundamental confirmation is included.\n\n"
    )
    families = {
        "technical_reversal_report.md": ["reversal"],
        "weekday_pattern_report.md": ["calendar"],
        "historical_pattern_report.md": ["combined", "medium_long"],
        "sector_catchup_report.md": ["sector"],
    }
    for name, wanted in families.items():
        chosen = [r for r in registry if r["family"] in wanted]
        text = f"# {name.replace('_', ' ').removesuffix('.md').title()}\n\n" + common
        text += f"Evaluated ticker/rule/horizon combinations: {len(chosen)}. Statuses: {dict(Counter(r['validation_status'] for r in chosen))}.\n\n"
        text += "Examples are selected by predeclared ticker/rule identifiers, not by maximum returns.\n\n"
        examples = {
            "reversal": ("ASELS", "bb_lower_touch", 5),
            "calendar": ("THYAO", "monday_weak_to_friday", 4),
            "combined": ("ASELS", "lower_band_low_rsi", 20),
            "medium_long": ("ASELS", "momentum_persistence", 60),
            "sector": ("AKBNK", "sector_simple_laggard", 20),
        }
        for family in wanted:
            ticker, pattern, horizon = examples[family]
            row = next(
                r
                for r in chosen
                if (r["ticker"], r["pattern_id"], r["horizon"]) == (ticker, pattern, horizon)
            )
            text += f"## {ticker}: {row['description']} ({horizon} sessions)\n\nStatus: **{row['validation_status']}**. Frozen rank {row['frozen_display_rank']}; rank is not a probability.\n\n"
            text += "| Period | Events | Wins / failures | Hit rate | Mean return | Median | Mean relative | Relative effect vs unconditional | BY q | CI95 effect |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---|\n"

            def fmt(value):
                return "unavailable" if value is None else f"{value:.4f}"

            for stage in ("discovery", "validation", "test"):
                s = row[stage]
                text += f"| {stage} | {s['eligible_events']} | {s['successes']} / {s['failures']} | {fmt(s['hit_rate'])} | {fmt(s['returns']['mean'])} | {fmt(s['returns']['median'])} | {fmt(s['relative_returns']['mean'])} | {fmt(s['directional_relative_effect'])} | {fmt(s['q_BY'])} | {s['effect_ci95']} |\n"
            s = row["test"]
            text += f"\nTest diagnostics: {s['event_blocks']} event-containing chronological blocks of {s['block_length']} sessions; {s['nonoverlapping_events']} nonoverlapping events. Test unconditional mean return: {fmt(s['unconditional_returns']['mean'])}. Failure fraction: {fmt(s['false_positive_proxy'])}. Distribution and yearly/regime breakdowns are in the registry.\n\n"
            text += f"Warnings: {', '.join(s['warnings'])}. The failure fraction is not an identifiable classical false-positive rate.\n\n"
        if "sector" in wanted:
            text += "Coverage (available analysis members; CCOLA remains blocked in the mandatory roster):\n\n"
            text += "| Sector | Available members | Other peers | State |\n|---|---|---:|---|\n"
            for sector, coverage in summary["sector_coverage"].items():
                text += f"| {sector} | {', '.join(coverage['members']) or 'none'} | {coverage['other_peers']} | {coverage['status']} |\n"
            text += "\nFifteen unavailable sector indices are not synthesized; XU100 comparisons are explicitly broad-market comparisons. XBANK is a separate banking-index comparison stored in features and sector outcome records.\n\n"
            text += "Latest banking ranking (peer median excludes subject; lower lag score = weaker):\n\n"
            text += "| Stock | Lag score | Other peers | Rank |\n|---|---:|---:|---:|\n"
            for r in rankings:
                text += f"| {r['ticker']} | {r['lag_score']} | {r['peer_count']} | {r['relative_strength_rank']} |\n"
            text += "\nStructural versus temporary laggard classification: PENDING_FUNDAMENTAL_AND_MACRO_VERIFICATION. Historical peer membership is UNVERIFIED.\n"
        if "sector" in wanted or "combined" in wanted:
            ticker = "AKBNK" if "sector" in wanted else "ASELS"
            patterns = (
                ("sector_simple_laggard", "sector_stabilized_laggard")
                if "sector" in wanted
                else ("bb_lower_touch", "lower_band_low_rsi")
            )
            text += f"\n## Fixed 20-session comparison: {ticker}\n\n"
            text += "| Rule | Period | Events | Mean relative | Median relative | Hit rate | Status |\n|---|---|---:|---:|---:|---:|---|\n"
            for pattern in patterns:
                row = next(
                    r
                    for r in registry
                    if r["ticker"] == ticker and r["pattern_id"] == pattern and r["horizon"] == 20
                )
                for stage in ("discovery", "validation", "test"):
                    s = row[stage]
                    text += f"| {pattern} | {stage} | {s['eligible_events']} | {fmt(s['relative_returns']['mean'])} | {fmt(s['relative_returns']['median'])} | {fmt(s['hit_rate'])} | {row['validation_status']} |\n"
            text += "\nSeparate rule-eligibility baselines apply; this descriptive comparison is not a randomized estimate of incremental value.\n"
        (output / name).write_text(text, encoding="utf-8", newline="\n")


def run_research(root: Path, output: Path) -> dict:
    root, output = root.resolve(), output.resolve()
    if not output.is_relative_to(root) or output == root:
        raise ValueError("research output must be a subdirectory of the repository")
    if output.exists() and any(p.is_file() for p in output.rglob("*")):
        raise FileExistsError("use a new output directory; research runs are preserved")
    settings = yaml.safe_load((root / "configs/market_research.yaml").read_text(encoding="utf-8"))
    technical = TechnicalConfig.model_validate(settings["technical"])
    config = ResearchConfig.model_validate(settings["research"])
    partitions = load_partitions(root / "configs/research_partitions.yaml")
    coverage = json.loads((root / "reports/phase02_coverage.json").read_text(encoding="utf-8"))
    frames, metadata, blocked, grid = _inputs(root, coverage)
    output.mkdir(parents=True, exist_ok=True)
    (output / "features").mkdir(exist_ok=True)
    items = {item["ticker"]: item for item in coverage["instruments"]}
    mandatory = sorted(t for t in frames if items[t]["kind"] == "stock")
    banks = ["AKBNK", "GARAN", "ISCTR", "YKBNK"]
    for ticker in banks:
        items[ticker]["sector"] = "Banking"
    closes = pd.DataFrame(
        {t: f.close for t, f in frames.items() if metadata[t]["provenance"]["kind"] != "index"}
    )
    benchmark = calculate_indicators(frames["XU100"], technical)
    regime = market_regime(benchmark, technical)
    sector_groups = {
        s: sorted(t for t in closes if items[t]["sector"] == s)
        for s in sorted({item["sector"] for item in items.values() if item["kind"] == "stock"})
    }
    features, rules, events = {}, {}, []
    for ticker in mandatory + [t for t in banks if t not in mandatory]:
        print(f"Features and causal signals: {ticker}", flush=True)
        f = calculate_indicators(frames[ticker], technical)
        f["market_regime"] = regime
        f["benchmark_trend"] = benchmark.trend_sma
        for horizon in (1, 5, 10, 20, 60, 120):
            f[f"relative_{horizon}"] = f[f"return_{horizon}"] - benchmark[f"return_{horizon}"]
        f["completed_calendar_week_return"] = completed_week_returns(
            f.close, set(metadata[ticker]["closed_dates"])
        )
        group = sector_groups[items[ticker]["sector"]]
        peer = peer_features(ticker, closes, group, config.minimum_other_peers)
        f = pd.concat([f, peer], axis=1)
        for h in (5, 10, 60, 120):
            window = peer_features(ticker, closes, group, config.minimum_other_peers, h)
            for column in ("peer_count", "peer_median_return", "lag_score"):
                f[f"{column}_{h}"] = window[column]
        if ticker in banks:
            for h in (5, 10, 20, 60, 120):
                f[f"relative_XBANK_{h}"] = f[f"return_{h}"] - trailing_return(
                    frames["XBANK"].close, h
                )
        features[ticker] = f
        base = candidate_rules(f, config) if ticker in mandatory else []
        rules[ticker] = base + sector_rules(f, config)
        ev = detect_reversal_events(
            f, config, ticker=ticker, snapshot_id=metadata[ticker]["version"], rules=rules[ticker]
        )
        ev["snapshot_available_at"] = metadata[ticker]["provenance"]["retrieved_at"]
        ev["sector"] = items[ticker]["sector"]
        events.append(ev)
        f.to_parquet(output / "features" / f"{ticker}.parquet")
    definitions = {r.identifier: r.specification() for rs in rules.values() for r in rs}
    sources = {
        t: {"snapshot_id": m["version"], "provenance": m["provenance"], "quality": m["quality"]}
        for t, m in metadata.items()
    }
    code_paths = sorted(
        p
        for package in ("technical", "patterns", "sector", "market", "core")
        for p in (root / "src/macroswing" / package).glob("*.py")
    )
    frozen = {
        "workstream": "MR03",
        "settings": settings,
        "partitions": partitions.model_dump(mode="json"),
        "definitions": definitions,
        "inputs": sources,
        "blocked": blocked,
        "coverage_sha256": digest((root / "reports/phase02_coverage.json").read_bytes()),
        "code_sha256": {p.relative_to(root).as_posix(): digest(p.read_bytes()) for p in code_paths},
        "selection_policy": "discovery and validation sufficient, positive directional relative effect, BY q <= alpha; frozen before test",
        "research_mode": "EXPLORATORY_RETROSPECTIVE",
    }
    write_json(output / "frozen_design.json", frozen)
    all_events = pd.concat(events, ignore_index=True)
    all_events.to_parquet(output / "events.parquet", index=False)
    registry, outcome_cache, evaluations = [], {}, []
    for ticker, rs in rules.items():
        f = features[ticker]
        for r in rs:
            for h in r.horizons:
                cache_key = (ticker, r.family == "sector", h)
                if cache_key not in outcome_cache:
                    outcome_cache[cache_key] = (
                        peer_forward_outcomes(
                            ticker,
                            closes,
                            sector_groups[items[ticker]["sector"]],
                            h,
                            config.minimum_other_peers,
                        )
                        if r.family == "sector"
                        else forward_outcomes(f.close, benchmark.close, h)
                    )
                    if r.family == "sector" and ticker in banks:
                        xbank = forward_outcomes(f.close, frames["XBANK"].close, h)
                        outcome_cache[cache_key]["XBANK_return"] = xbank.benchmark_return
                        outcome_cache[cache_key]["relative_XBANK_return"] = xbank.relative_return
                outcome = outcome_cache[cache_key]
                row = {
                    **r.specification(),
                    "ticker": ticker,
                    "sector": items[ticker]["sector"],
                    "horizon": h,
                    "registry_id": f"{ticker}:{r.identifier}:{h}",
                    "benchmark": "leave_subject_out_peer_median"
                    if r.family == "sector"
                    else "XU100",
                    "snapshot_id": metadata[ticker]["version"],
                    "research_mode": "EXPLORATORY_RETROSPECTIVE",
                }
                for stage in ("discovery", "validation"):
                    row[stage] = _evaluate(row, r, f, outcome, partitions, stage, config)
                registry.append(row)
                evaluations.append((row, r, f, outcome))
        print(f"Discovery/validation complete: {ticker}", flush=True)
    for stage in ("discovery", "validation"):
        corrected_stage(registry, stage)
    selection = freeze_selection(registry, config.fdr_alpha)
    write_json(output / "frozen_selection.json", selection)
    # Protected test evaluation begins only AFTER definitions and selection have been persisted.
    print("Selection frozen; evaluating protected test partition", flush=True)
    for row, r, f, outcome in evaluations:
        row["test"] = _evaluate(row, r, f, outcome, partitions, "test", config)
    corrected_stage(registry, "test")
    for row in registry:
        row.update(selection[row["registry_id"]])
        s = row["test"]
        status = row["frozen_status"]
        if row["selected_for_oos"]:
            if (
                s["sample_sufficient"]
                and s["directional_relative_effect"] > 0
                and s["q_BY"] <= config.fdr_alpha
            ):
                status = "OUT_OF_SAMPLE_SUPPORTED"
            elif s["sample_sufficient"] and s["directional_relative_effect"] <= 0:
                status = "UNSTABLE_PATTERN"
        row["validation_status"] = status
    registry.sort(key=lambda r: r["frozen_display_rank"])
    write_json(output / "pattern_registry.json", registry)
    # Long-form outcomes are kept separate from causal signal features and event metadata.
    linked = []
    event_groups = dict(tuple(all_events.groupby(["ticker", "pattern_id"], sort=False)))
    for row, r, f, outcome in evaluations:
        selected_events = event_groups.get((row["ticker"], r.identifier))
        if selected_events is None:
            continue
        positions = selected_events.session_position.to_numpy(int)
        part = outcome.iloc[positions].copy().reset_index(names="event_session")
        part["event_id"] = selected_events.event_id.to_numpy()
        part["ticker"], part["pattern_id"], part["horizon"] = (
            row["ticker"],
            r.identifier,
            row["horizon"],
        )
        part["benchmark"] = row["benchmark"]
        calendar_valid = (
            calendar_outcome_mask(r, f.index, row["horizon"]).iloc[positions].to_numpy()
        )
        part.loc[~calendar_valid, "outcome_status"] = "HOLIDAY_WEEK_NOT_COMPARABLE"
        metric = part.relative_return if r.family == "sector" else part.forward_return
        part["success"] = (
            (metric * r.direction > 0).astype("boolean").where(part.outcome_status.eq("AVAILABLE"))
        )
        part["research_partition"] = "NONE"
        part["partition_eligible"] = False
        for stage in ("discovery", "validation", "test"):
            bounds = getattr(partitions, stage)
            inside = part.event_session.between(pd.Timestamp(bounds[0]), pd.Timestamp(bounds[1]))
            part.loc[inside, "research_partition"] = stage
            allowed = partition_mask(
                f.index,
                outcome.outcome_date,
                bounds,
                row["horizon"],
                partitions.purge_sessions,
                stage,
            )
            part["partition_eligible"] |= (
                allowed.iloc[positions].to_numpy()
                & calendar_valid
                & part.outcome_status.eq("AVAILABLE")
            )
        linked.append(part)
    all_outcomes = pd.concat(linked, ignore_index=True)
    all_outcomes.to_parquet(output / "event_outcomes.parquet", index=False)
    ranking = rank_sector_relative_strength(
        closes, banks, as_of=str(grid[-1].date()), minimum=config.minimum_other_peers
    )
    ranking.to_csv(output / "banking_rankings.csv", index=False, lineterminator="\n")
    rankings = json.loads(ranking.to_json(orient="records"))
    write_json(output / "banking_rankings.json", rankings)
    sector_coverage = {
        s: {
            "members": group,
            "other_peers": max(0, len(group) - 1),
            "status": "EXPLORATORY_PEER_COMPARISON"
            if len(group) > config.minimum_other_peers
            else "INSUFFICIENT_SECTOR_EVIDENCE",
        }
        for s, group in sector_groups.items()
    }
    summary = {
        "workstream": "MR03",
        "research_mode": "EXPLORATORY_RETROSPECTIVE",
        "mandatory_analyzed": len(mandatory),
        "additional_banking_peers": 3,
        "blocked": blocked,
        "genuine_input_stock_observations": sum(
            int(frames[t].close.notna().sum()) for t in mandatory
        ),
        "synthetic_observations": 0,
        "events": len(all_events),
        "events_by_family": all_events.family.value_counts().to_dict(),
        "events_by_ticker": all_events.ticker.value_counts().to_dict(),
        "outcome_rows": len(all_outcomes),
        "eligible_partition_outcomes": int(all_outcomes.partition_eligible.sum()),
        "outcome_statuses": all_outcomes.outcome_status.value_counts().to_dict(),
        "hypotheses": len(definitions),
        "registry_combinations": len(registry),
        "statuses": dict(Counter(r["validation_status"] for r in registry)),
        "frozen_selected": sum(r["selected_for_oos"] for r in registry),
        "sector_coverage": sector_coverage,
        "first_session": str(grid[0].date()),
        "last_session": str(grid[-1].date()),
        "session_count": len(grid),
        "historically_actionable": False,
    }
    write_json(output / "summary.json", summary)
    _write_reports(output, summary, registry, rankings)
    files = {
        p.relative_to(output).as_posix(): digest(p.read_bytes())
        for p in sorted(output.rglob("*"))
        if p.is_file()
    }
    write_json(
        output / "run_manifest.json",
        {
            "run_id": sha256(canonical(frozen)).hexdigest(),
            "files": files,
            "runtime": {
                "python": platform.python_version(),
                "pandas": pd.__version__,
                "numpy": np.__version__,
            },
            "replay_scope": "same runtime and input/code hashes; no macOS execution claimed",
        },
    )
    return summary


def verify_run(folder: Path) -> int:
    manifest = json.loads((folder / "run_manifest.json").read_text(encoding="utf-8"))
    for name, expected in manifest["files"].items():
        if digest(safe_path(folder, name).read_bytes()) != expected:
            raise ValueError(f"artifact checksum mismatch: {name}")
    return len(manifest["files"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, default=Path("reports/mr03"))
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    folder = args.output if args.output.is_absolute() else args.root / args.output
    if args.verify:
        print(f"Verified {verify_run(folder)} research artifacts")
    else:
        summary = run_research(args.root, folder)
        print(json.dumps({k: v for k, v in summary.items() if k != "sector_coverage"}, indent=2))


if __name__ == "__main__":
    main()
