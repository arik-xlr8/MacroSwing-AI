"""Bounded offline execution experiments; freezes specifications before calculation."""

import argparse
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from macroswing.backtesting.engine import run_backtest
from macroswing.backtesting.performance import buy_and_hold, calculate_performance, period_returns
from macroswing.evidence.research import save_json, verify_context
from macroswing.market.history import canonical, digest, get_stock_history
from macroswing.market.partitions import load_partitions
from macroswing.patterns.research import safe_path, verify_run
from macroswing.patterns.rules import ResearchConfig
from macroswing.risk.strategy import evaluate_strategy
from macroswing.strategies.specification import StrategySpec, generate_strategy_variants


def specifications(config, partitions):
    shared = {
        k: config[k]
        for k in (
            "initial_capital",
            "allocation_per_position",
            "maximum_positions",
            "minimum_trades",
            "maximum_drawdown_limit",
        )
    }
    shared.update(
        {stage: getattr(partitions, stage) for stage in ("discovery", "validation", "test")}
    )
    items = []

    def add(ticker, family, horizon, **kwargs):
        spec = StrategySpec(
            strategy_id=f"{ticker}_{family}_{horizon}",
            hypothesis=f"Does {family} survive next-open execution and costs?",
            family=family,
            universe=(ticker,),
            holding_sessions=horizon,
            **shared,
            **kwargs,
        )
        items.append(spec)
        return spec

    for ticker in config["representative_tickers"]:
        for family, horizon in config["family_horizons"].items():
            add(ticker, family, horizon)
    for horizon in config["additional_momentum_horizons_ASELS"]:
        add("ASELS", "momentum_persistence", horizon)
    add(
        "AKBNK",
        "sector_catchup",
        config["banking_catchup_horizon"],
        required_evidence=("technical", "sector"),
    )
    for ticker in config["representative_tickers"]:
        base = StrategySpec(
            strategy_id=f"{ticker}_variants",
            hypothesis="Incremental cumulative evidence on the same KAMA recovery rule",
            family="variant_comparison",
            universe=(ticker,),
            holding_sessions=config["variant_horizon"],
            **shared,
        )
        items.extend(generate_strategy_variants(base))
    add("THYAO", "fundamental_improvement", 20, required_evidence=("technical", "fundamental"))
    add("THYAO", "macro_conditioned", 20, required_evidence=("technical", "macro"))
    add("CCOLA", "bollinger_reversal", 5)
    items.append(
        StrategySpec(
            strategy_id="representative_portfolio_trend",
            hypothesis="Three-stock trend rule under a shared cash and position limit",
            family="trend_recovery",
            universe=tuple(config["representative_tickers"]),
            holding_sessions=20,
            **shared,
        )
    )
    return items


def verify_backtests(folder: Path, root=None):
    manifest = json.loads((folder / "run_manifest.json").read_text())
    if digest(canonical(manifest["identity"])) != manifest["run_id"]:
        raise ValueError("backtest identity mismatch")
    for name, expected in manifest["files"].items():
        if digest(safe_path(folder, name).read_bytes()) != expected:
            raise ValueError(f"backtest artifact mismatch: {name}")
    if root:
        for name, expected in manifest["identity"]["input_hashes"].items():
            if digest(safe_path(root, name).read_bytes()) != expected:
                raise ValueError(f"backtest input changed: {name}")
    return len(manifest["files"])


def run(root: Path, output: Path | None = None):
    mr03 = root / "reports/mr03"
    verify_run(mr03)
    context_pointer = json.loads((root / "reports/context04/latest.json").read_text())
    context_path = safe_path(root, context_pointer["path"])
    verify_context(context_path, root)
    design = json.loads((mr03 / "frozen_design.json").read_text())
    for name, expected in design["code_sha256"].items():
        if digest(safe_path(root, name).read_bytes()) != expected:
            raise ValueError("MR03 source changed")
    cfg = json.loads((root / "configs/strategy_research.json").read_text())
    partitions = load_partitions(root / "configs/research_partitions.yaml")
    research_cfg = ResearchConfig.model_validate(
        yaml.safe_load((root / "configs/market_research.yaml").read_text())["research"]
    )
    specs = specifications(cfg, partitions)
    paths = [
        root / "configs/strategy_research.json",
        root / "configs/research_partitions.yaml",
        root / "configs/market_research.yaml",
        mr03 / "run_manifest.json",
        mr03 / "frozen_design.json",
        root / "reports/context04/latest.json",
        context_path / "run_manifest.json",
    ]
    for package in ("backtesting", "strategies", "risk"):
        paths += sorted((root / "src/macroswing" / package).glob("*.py"))
    identity = {
        "schema": "execution-research-v1",
        "strategies": [s.model_dump(mode="json") for s in specs],
        "input_hashes": {
            p.relative_to(root).as_posix(): digest(p.read_bytes()) for p in sorted(paths)
        },
        "runtime": {
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
        },
        "config": cfg,
        "partitions": partitions.model_dump(mode="json"),
        "independent_holdout": False,
        "prior_MR03_supported_patterns": 0,
        "selection": "NONE",
        "stage_execution_order": ["discovery", "validation", "test"],
    }
    run_id = digest(canonical(identity))
    folder = output or root / "reports/backtest05/runs" / run_id
    if folder.exists():
        verify_backtests(folder, root)
        return folder
    folder.mkdir(parents=True)
    save_json(folder / "frozen_design.json", identity)  # Written BEFORE any strategy evaluation.
    features = {
        t: pd.read_parquet(mr03 / "features" / f"{t}.parquet")
        for t in cfg["representative_tickers"]
    }
    sessions = features["ASELS"].index
    bars, metadata = {}, {}
    for ticker in [*cfg["representative_tickers"], "XU100", "XBANK"]:
        version = design["inputs"][ticker]["snapshot_id"]
        loaded = get_stock_history(
            ticker,
            str(sessions[0].date()),
            str(sessions[-1].date()),
            snapshot=root / "data/processed/market" / ticker / version,
        )
        raw = loaded["data"].copy()
        raw.index = pd.to_datetime(raw.trading_date)
        factor = raw.adjusted_close / raw.close
        bars[ticker] = raw[["open", "high", "low", "close"]].mul(factor, axis=0).reindex(sessions)
        metadata[ticker] = {
            "ticker": ticker,
            "quality_status": loaded["metadata"]["quality"]["status"],
            "source_snapshot": version,
            "price_basis": "ADJUSTED_OHLC_PROXY",
            "historical_vintage_verified": False,
            "retrieved_at": loaded["metadata"]["provenance"]["retrieved_at"],
        }
        if ticker in features and not np.allclose(
            bars[ticker].close, features[ticker].close, equal_nan=True
        ):
            raise ValueError("MR03 and execution price adjustment disagree")
    metadata["CCOLA"] = {"ticker": "CCOLA", "quality_status": "INVESTIGATE"}
    rows, curves, trades, orders, audits, periods, benchmark_curves = [], [], [], [], [], [], []
    benchmark_cache = {}
    # No contextual snapshot can demonstrate strict historical release/vintage eligibility.
    # Passing an empty verified context fails closed; observed retrospective context is not elevated.
    for stage in ("discovery", "validation", "test"):
        print(f"Execute frozen {stage} scenarios", flush=True)
        for spec in specs:
            for cost_name, costs in cfg["cost_scenarios"].items():
                effective = StrategySpec.model_validate(spec.model_dump() | costs)
                scenario_id = digest(
                    canonical(
                        {
                            "spec": effective.model_dump(mode="json"),
                            "stage": stage,
                            "cost": cost_name,
                        }
                    )
                )[:24]
                result = run_backtest(
                    effective,
                    bars=bars,
                    features=features,
                    metadata=metadata,
                    stage=stage,
                    contexts={},
                    research_config=research_cfg,
                    purge_sessions=partitions.purge_sessions,
                )
                row = {
                    "scenario_id": scenario_id,
                    "strategy_id": spec.strategy_id,
                    "family": spec.family,
                    "variant": spec.variant,
                    "universe": ",".join(spec.universe),
                    "holding_sessions": spec.holding_sessions,
                    "stage": stage,
                    "cost_scenario": cost_name,
                    "status": result["status"],
                    "independent_oos": False,
                    "historically_actionable": False,
                    "missing": result.get("missing", []),
                    "quality": result["quality"],
                }
                if result["status"].startswith("EXECUTED"):
                    curve = result["curve"]
                    metrics = calculate_performance(
                        curve, result["trades"], initial_capital=spec.initial_capital
                    )
                    selected_sessions = pd.to_datetime(curve.session)
                    comparisons = {"buy_and_hold": tuple(spec.universe), "XU100": ("XU100",)}
                    if spec.universe == ("AKBNK",):
                        comparisons["XBANK"] = ("XBANK",)
                    bench = {}
                    for label, tickers in comparisons.items():
                        key = (stage, cost_name, tickers)
                        if key not in benchmark_cache:
                            b = buy_and_hold(
                                {t: bars[t] for t in tickers},
                                selected_sessions,
                                initial_capital=spec.initial_capital,
                                **costs,
                            )
                            benchmark_cache[key] = b
                            if "curve" in b:
                                bc = b["curve"].copy()
                                bc["benchmark_id"] = "|".join([stage, cost_name, ",".join(tickers)])
                                benchmark_curves.append(bc)
                        b = benchmark_cache[key]
                        bench[label] = {k: v for k, v in b.items() if k != "curve"}
                        ret = b.get("metrics", {}).get("cumulative_return")
                        row[f"{label}_return"] = ret
                        row[f"relative_{label}"] = (
                            metrics["cumulative_return"] - ret if ret is not None else None
                        )
                    row.update(
                        metrics=metrics,
                        benchmarks=bench,
                        open_positions=result["open_positions"],
                        entry_count=result["entry_count"],
                        **metrics,
                    )
                    for target, key in [
                        (curves, "curve"),
                        (trades, "trades"),
                        (orders, "orders"),
                        (audits, "audit"),
                    ]:
                        f = result[key].copy()
                        if len(f):
                            f["scenario_id"] = scenario_id
                            target.append(f)
                    for frequency in ("M", "Y"):
                        f = period_returns(curve, frequency)
                        f["scenario_id"], f["frequency"] = scenario_id, frequency
                        periods.append(f)
                rows.append(row)
    lookup = {(r["strategy_id"], r["stage"], r["cost_scenario"]): r for r in rows}
    for row in rows:
        zero = lookup[(row["strategy_id"], row["stage"], "zero")]
        if "cumulative_return" in row and "cumulative_return" in zero:
            row["cost_drag_vs_zero"] = zero["cumulative_return"] - row["cumulative_return"]
        chrono = [
            r["cumulative_return"]
            for r in rows
            if r["strategy_id"] == row["strategy_id"]
            and r["cost_scenario"] == row["cost_scenario"]
            and "cumulative_return" in r
        ]
        row["evaluation"] = evaluate_strategy(
            row,
            row.get("metrics"),
            minimum_trades=cfg["minimum_trades"],
            drawdown_limit=cfg["maximum_drawdown_limit"],
            benchmark_difference=row.get("relative_XU100"),
            cost_drag=row.get("cost_drag_vs_zero"),
            chronological_returns=chrono,
        )
    save_json(folder / "strategy_registry.json", rows)
    flat = pd.DataFrame(
        [
            {k: v for k, v in r.items() if not isinstance(v, (dict, list))}
            | {
                "action": r["evaluation"]["action"],
                "gate": r["evaluation"]["gate"],
                "reasons": ";".join(r["evaluation"]["reasons"]),
            }
            for r in rows
        ]
    )
    flat.to_csv(folder / "performance.csv", index=False, lineterminator="\n")
    for name, frames in [
        ("equity_curves", curves),
        ("trade_logs", trades),
        ("entry_orders", orders),
        ("execution_audit", audits),
        ("period_returns", periods),
        ("benchmark_curves", benchmark_curves),
    ]:
        pd.concat(frames, ignore_index=True).to_parquet(folder / f"{name}.parquet", index=False)
    flat[flat.family.eq("variant_comparison")].to_csv(
        folder / "variant_comparison.csv", index=False, lineterminator="\n"
    )
    flat[
        [
            "scenario_id",
            "strategy_id",
            "stage",
            "cost_scenario",
            "status",
            "cumulative_return",
            "total_trading_cost",
            "cost_drag_vs_zero",
        ]
    ].to_csv(folder / "cost_sensitivity.csv", index=False, lineterminator="\n")
    # Regime attribution is descriptive at signal time, never a future entry filter.
    all_trades = pd.concat(trades, ignore_index=True)
    regimes = pd.read_parquet(context_path / "macro_regimes.parquet")
    regimes["signal_session"] = regimes.date.dt.strftime("%Y-%m-%d")
    regime_trades = all_trades.merge(
        regimes[
            [
                "signal_session",
                "domestic_policy",
                "global_policy",
                "inflation_trend",
                "USDTRY_regime",
            ]
        ],
        on="signal_session",
        validate="many_to_one",
    )
    groups = []
    for dimension in ("domestic_policy", "global_policy", "inflation_trend", "USDTRY_regime"):
        f = (
            regime_trades.groupby(["scenario_id", dimension])
            .net_return.agg(["count", "mean", "median"])
            .reset_index()
        )
        f = f.rename(columns={dimension: "regime"})
        f["dimension"], f["interpretation"] = (
            dimension,
            "retrospective_attribution_not_verified_decision_input",
        )
        groups.append(f)
    pd.concat(groups, ignore_index=True).to_csv(
        folder / "regime_attribution.csv", index=False, lineterminator="\n"
    )
    summary = {
        "run_id": run_id,
        "strategy_definitions": len(specs),
        "scenario_attempts": len(rows),
        "executed_backtests": int(flat.status.str.startswith("EXECUTED").sum()),
        "status_counts": flat.status.value_counts().to_dict(),
        "action_counts": flat.action.value_counts().to_dict(),
        "completed_trades_across_overlapping_experiments": len(all_trades),
        "families": sorted(set(s.family for s in specs)),
        "candidate_eligible": 0,
        "historically_actionable": False,
        "independent_holdout": False,
        "classroom_example": cfg["classroom_example"],
        "synthetic_research_observations": 0,
        "source_snapshots": metadata,
        "roadmap_status": {
            "10": "COMPLETE_WITHIN_AUTHORIZED_EXPLORATORY_SCOPE",
            "11": "PARTIAL_STRICT_AND_CONTEXTUAL_VERIFICATION_BLOCKED",
        },
    }
    save_json(folder / "summary.json", summary)
    save_json(
        folder / "classroom_example.json",
        [r for r in rows if r["strategy_id"] == cfg["classroom_example"]],
    )
    write_reports(folder, flat, summary)
    files = {
        p.relative_to(folder).as_posix(): digest(p.read_bytes())
        for p in sorted(folder.iterdir())
        if p.is_file()
    }
    save_json(
        folder / "run_manifest.json", {"run_id": run_id, "identity": identity, "files": files}
    )
    verify_backtests(folder, root)
    return folder


def write_reports(folder, flat, summary):
    table = flat[
        flat.cost_scenario.eq("baseline")
        & flat.stage.eq("test")
        & flat.status.str.startswith("EXECUTED")
    ]
    lines = [
        "# Strategy performance",
        "",
        "Adjusted-price exploratory simulations. Previously inspected historical test period; no independent OOS claim.",
        "",
        f"{summary['executed_backtests']} executed backtests from {summary['scenario_attempts']} attempts; {summary['strategy_definitions']} frozen definitions. Zero eligible investment candidates.",
        "",
        "| Strategy | Return | XU100 difference | Trades | Max drawdown | Sharpe |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in table.itertuples():
        lines.append(
            f"| {r.strategy_id} | {r.cumulative_return:.4%} | {r.relative_XU100:.4%} | {int(r.trades)} | {r.maximum_drawdown:.4%} | {r.sharpe:.4f} |"
        )
    lines += [
        "",
        "Values are nominal TRY, with 100,000 illustrative starting capital, 25% per-position signal-time equity allocation, at most four positions, 10 bp commission and 5 bp slippage per side. Sharpe uses 252 sessions and zero risk-free rate. B&H is fully invested, not exposure-matched. See performance.csv for all partitions, costs and rejection reasons.",
    ]
    (folder / "strategy_performance_report.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    reports = {
        "backtesting_methodology.md": "Close signals execute at the next observed eligible session open. Missing next opens cancel entries, not defer them; holding h means exit at entry+h session open. A missing exit open defers execution. The calendar is the pinned MR03 grid. Discovery/validation retain a 120-session trailing purge plus one execution-delay session; all planned exits fit the same partition. Cash resets each partition. No optimization, shuffled split, new independent test or selection. Trailing features may use earlier history. Fixed fractional shares use one consistent adjusted OHLC factor; dividends/splits are not credited separately. This is a retrospective total-return-like stock price proxy, not verified historical fills. Open positions remain marked, not fictitiously liquidated. Missing marks are flagged last-known valuations. Entry/exit clocks are session-start bounds and OPEN phase, not historical exchange clock claims. Optional stops/targets are omitted. No leverage, shorting or duplicate holdings. Simultaneous entries sort by ticker; due exits precede entries. Cash accrues zero interest.\n",
        "benchmark_comparison_report.md": "B&H, XU100 and AKBNK's XBANK comparison use identical session dates, initial capital and per-side cost assumptions. Benchmarks buy at the first session open and liquidate at the predeclared last session open. Equal initial weights and fixed shares are used for a multi-stock B&H basket. B&H and indices are fully invested; strategy exposure differs. XU100/XBANK are price indices, while stock adjusted histories may include dividend adjustments. This methodology mismatch remains explicit. No risk-adjusted alpha or strategy superiority is inferred solely from a return difference. Missing endpoint opens make a benchmark NOT_EVALUABLE; intermediate missing closes carry flagged valuation marks. Curves and complete numerical comparisons are in benchmark_curves.parquet and performance.csv.\n",
        "variant_comparison_report.md": "A–E are cumulative strategy evidence variants from assignment section 29, not AI harness experiments. All share KAMA-cross base logic, 20-session hold, capital/cost settings and partitions. B adds sufficient other peers, lag below -5pp and peer median above +5%. C adds verified fundamental improvement; D verified supportive macro context; E verified news AND speech. Missing publication/vintage proof cannot be replaced by retrospective context or favorable booleans. The A/B comparison is restricted to AKBNK, where three other banking peers exist. ASELS/THYAO lack sufficient peers. C–E lack verified fundamentals/context; zero-result placeholders are not used. Full attempted statuses and reasons are in variant_comparison.csv.\n",
        "transaction_cost_report.md": "Zero: 0/0 bp; baseline: 10/5 bp; higher: 25/15 bp commission/slippage per side. These are illustrative assumptions, not broker quotations. Each cost scenario repeats identical signals and sizing rules. Fill = open*(1+slippage) on entry and open*(1-slippage) on exit. Commission applies to fill notional. Quantity = affordable cash/(entry fill*(1+commission)). Slippage is embedded in fill and is not deducted a second time; monetary slippage attribution is reported separately. Because capital compounds, cost drag need not equal summed cash fees. See cost_sensitivity.csv.\n",
        "risk_limitations_report.md": "Simulation execution status and candidate eligibility are separate. CCOLA/unsafe/unknown source quality is blocked even if a requested strategy might appear profitable. Fewer than 20 trades, drawdown below -30%, negative benchmark-relative return, cost drag above 5pp, changing chronological return signs, missing benchmarks, stale marks, unsupported patterns and missing historical vintage evidence produce machine-readable reasons. None of the MR03 patterns were supported and no strategy here qualifies as a verified investment candidate. No p-values or a weakened replacement significance test were introduced. Current-universe survivorship, adjusted-source revisions, missing trading/valuation bars, capacity/liquidity/price-limit omissions, cost assumptions and unverified opening clocks remain. Macro attribution is retrospective only. Real/inflation-adjusted returns are not computed. Human review and native Mac execution remain pending.\n",
    }
    for name, body in reports.items():
        (folder / name).write_text(
            "# " + name.removesuffix(".md").replace("_", " ").title() + "\n\n" + body,
            encoding="utf-8",
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--output", type=Path)
    parser.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.verify:
        print(
            f"Verified {verify_backtests(args.verify, args.root.resolve())} backtesting artifacts"
        )
    else:
        print(run(args.root.resolve(), args.output))


if __name__ == "__main__":
    main()
