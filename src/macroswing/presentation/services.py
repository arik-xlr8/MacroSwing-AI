"""Lazy verified research read models and bounded existing-engine simulation adapter."""

import asyncio
import json
import os
from functools import lru_cache
from pathlib import Path

import pandas as pd
import yaml

from macroswing.agents.provider import Provider, ProviderSettings
from macroswing.backtesting.engine import run_backtest
from macroswing.backtesting.performance import buy_and_hold, calculate_performance
from macroswing.harness.application import ROOT, ResearchApplication
from macroswing.market.history import digest, get_stock_history
from macroswing.memory.store import DecisionStore
from macroswing.patterns.research import safe_path
from macroswing.risk.strategy import evaluate_strategy
from macroswing.strategies.specification import StrategySpec


class Repository:
    def __init__(self, root=ROOT):
        self.root = Path(root).resolve()

    @lru_cache(maxsize=64)
    def json(self, relative):
        return json.loads(safe_path(self.root, relative).read_text(encoding="utf-8"))

    def directory(self, phase):
        return self.json(f"reports/{phase}/latest.json")["path"]

    def manifest(self, directory):
        return self.json(directory + "/run_manifest.json")["files"]

    @lru_cache(maxsize=80)
    def verified_path(self, directory, name):
        path = safe_path(self.root, directory + "/" + name)
        if digest(path.read_bytes()) != self.manifest(directory)[name]:
            raise ValueError("Research artifact hash mismatch: " + name)
        return path

    @lru_cache(maxsize=32)
    def artifact_json(self, directory, name):
        return json.loads(self.verified_path(directory, name).read_text(encoding="utf-8"))

    def parquet(self, directory, name, filters=None, columns=None):
        return pd.read_parquet(
            self.verified_path(directory, name), filters=filters, columns=columns
        )

    @property
    def universe(self):
        return yaml.safe_load((self.root / "configs/universe.yaml").read_text(encoding="utf-8"))[
            "stocks"
        ]

    def summaries(self):
        return {
            "market": self.json("reports/phase02_coverage.json"),
            "patterns": self.artifact_json("reports/mr03", "summary.json"),
            "context": self.artifact_json(self.directory("context04"), "summary.json"),
            "backtests": self.artifact_json(self.directory("backtest05"), "summary.json"),
        }

    def instrument(self, ticker):
        return next(
            x
            for x in self.json("reports/phase02_coverage.json")["instruments"]
            if x["ticker"] == ticker
        )

    @lru_cache(maxsize=40)
    def history(self, ticker, start, end):
        instrument = self.instrument(ticker)
        if ticker == "CCOLA" or instrument["status"] not in ("PASS", "PASS_WITH_WARNINGS"):
            raise ValueError("HARD_BLOCK: unresolved price quality; analysis unavailable")
        return get_stock_history(
            ticker, str(start), str(end), snapshot=safe_path(self.root, instrument["snapshot"])
        )

    @lru_cache(maxsize=12)
    def features(self, ticker):
        self.history(ticker, "2015-01-01", "2026-11-23")
        return self.parquet("reports/mr03", f"features/{ticker}.parquet")

    def stock_comparison(self, ticker, start, end):
        stock = self.history(ticker, start, end)["data"].copy()
        index = self.history("XU100", start, end)["data"].copy()
        frame = stock.set_index("trading_date")[["adjusted_close"]].rename(
            columns={"adjusted_close": ticker}
        )
        frame = frame.join(
            index.set_index("trading_date")[["close"]].rename(columns={"close": "XU100"}),
            how="inner",
        ).dropna()
        if frame.empty:
            raise ValueError("No paired observations in selected period")
        normalized = frame.div(frame.iloc[0]).sub(1).mul(100)
        normalized.index = pd.to_datetime(normalized.index)
        return stock, normalized, normalized.iloc[-1].to_dict()

    def pattern_rows(self, ticker, family, horizon):
        return [
            r
            for r in self.artifact_json("reports/mr03", "pattern_registry.json")
            if r["ticker"] == ticker
            and (family == "All" or r["family"] == family)
            and r["horizon"] == horizon
        ]

    def outcomes(self, ticker, pattern, horizon):
        return self.parquet(
            "reports/mr03",
            "event_outcomes.parquet",
            filters=[
                ("ticker", "=", ticker),
                ("pattern_id", "=", pattern),
                ("horizon", "=", horizon),
            ],
        )

    def events(self, ticker, family="reversal"):
        return self.parquet(
            "reports/mr03",
            "events.parquet",
            filters=[("ticker", "=", ticker), ("family", "=", family)],
        )

    def registry(self):
        return self.artifact_json(self.directory("backtest05"), "strategy_registry.json")

    def specs(self):
        return self.artifact_json(self.directory("backtest05"), "frozen_design.json")["strategies"]

    def cached_backtest(self, row):
        directory = self.directory("backtest05")
        result = {
            "status": row["status"],
            "metrics": row.get("metrics", row),
            "evaluation": row["evaluation"],
            "record": row,
        }
        if row["status"].startswith("EXECUTED"):
            result["curve"] = self.parquet(
                directory,
                "equity_curves.parquet",
                filters=[("scenario_id", "=", row["scenario_id"])],
            )
            result["trades"] = self.parquet(
                directory, "trade_logs.parquet", filters=[("scenario_id", "=", row["scenario_id"])]
            )
            benchmarks = {}
            ticker = row["universe"] if isinstance(row.get("universe"), str) else row["universe"][0]
            for name, code in [("Buy-and-Hold", ticker), ("XU100", "XU100")]:
                bid = f"{row['stage']}|{row['cost_scenario']}|{code}"
                benchmarks[name] = {
                    "curve": self.parquet(
                        directory, "benchmark_curves.parquet", filters=[("benchmark_id", "=", bid)]
                    )
                }
            result["benchmarks"] = benchmarks
        return result

    def simulate(
        self, ticker, strategy_id, stage, start, end, horizon, capital, commission, slippage
    ):
        """Use the unchanged execution kernel; no performance math in the frontend."""
        if ticker == "CCOLA":
            return {
                "status": "BLOCKED_DATA_QUALITY",
                "evaluation": {
                    "action": "ANALYSIS_UNSAFE",
                    "reasons": ["CCOLA price discontinuity"],
                    "candidate_eligible": False,
                },
            }
        original = next(s for s in self.specs() if s["strategy_id"] == strategy_id)
        if original["universe"] != [ticker]:
            raise ValueError("Strategy and stock must match the frozen specification")
        spec = StrategySpec.model_validate(
            original
            | {
                "holding_sessions": horizon,
                "initial_capital": capital,
                "commission_bps": commission,
                "slippage_bps": slippage,
            }
        )
        bounds = getattr(spec, stage)
        if str(start) < str(bounds[0]) or str(end) > str(bounds[1]) or str(start) >= str(end):
            raise ValueError("Select an ordered range inside the chosen chronological partition")
        feature = self.features(ticker)
        bars, metadata = {}, {}
        for t in [ticker, "XU100"]:
            h = self.history(t, "2015-01-01", "2026-11-23")
            raw = h["data"].copy()
            raw.index = pd.to_datetime(raw.trading_date)
            bars[t] = (
                raw[["open", "close"]]
                .mul(raw.adjusted_close / raw.close, axis=0)
                .reindex(feature.index)
            )
            metadata[t] = {
                "ticker": t,
                "quality_status": h["metadata"]["quality"]["status"],
                "source_snapshot": self.instrument(t)["version"],
                "price_basis": "ADJUSTED_OHLC_PROXY",
                "historical_vintage_verified": False,
            }
        result = run_backtest(
            spec,
            bars=bars,
            features={ticker: feature},
            metadata=metadata,
            period=(str(start), str(end)),
            stage=stage,
        )
        result["spec"] = spec.model_dump(mode="json")
        if "curve" in result:
            metrics = calculate_performance(
                result["curve"], result["trades"], initial_capital=capital
            )
            benchmarks = {
                name: buy_and_hold(
                    {t: bars[t]},
                    pd.to_datetime(result["curve"].session),
                    initial_capital=capital,
                    commission_bps=commission,
                    slippage_bps=slippage,
                )
                for name, t in [("Buy-and-Hold", ticker), ("XU100", "XU100")]
            }
            difference = (
                metrics["cumulative_return"] - benchmarks["XU100"]["metrics"]["cumulative_return"]
                if "metrics" in benchmarks["XU100"]
                else None
            )
            result.update(metrics=metrics, benchmarks=benchmarks, relative_XU100=difference)
            result["evaluation"] = evaluate_strategy(
                result, metrics, benchmark_difference=difference
            )
        else:
            result["evaluation"] = evaluate_strategy(result)
        return result

    def recorded_demo(self, number):
        directory = self.directory("agent06")
        manifest = self.json(directory + "/manifest.json")
        name = f"scenario_{number}.json"
        path = safe_path(self.root, directory + "/" + name)
        if digest(path.read_bytes()) != manifest["files"][name]:
            raise ValueError("Recorded classroom export changed")
        case = json.loads(path.read_text())
        refs = {
            ref["path"]: ref["sha256"]
            for call in case["tool_calls"]
            for ref in call.get("result", {}).get("artifacts", [])
        }
        for p, expected in refs.items():
            if digest(safe_path(self.root, p).read_bytes()) != expected:
                raise ValueError("Recorded source artifact changed")
        return case


def application(root=ROOT, provider_name="offline"):
    settings = ProviderSettings.environment(Path(root))
    if provider_name == "offline":
        settings = ProviderSettings()
    elif provider_name != settings.provider:
        raise ValueError("Select the configured provider or offline mode")
    path = Path(
        os.environ.get("MACROSWING_MEMORY_PATH", str(Path(root) / "data/memory/analyses.sqlite3"))
    )
    return ResearchApplication(root, provider=Provider(settings), store=DecisionStore(path))


def run_query(app, question, ticker, horizon, progress=None):
    """Fresh event loop owns and closes the MCP subprocess for each explicit submission."""
    return asyncio.run(
        app.analyze_query(question, ticker=ticker, horizon=horizon, progress=progress)
    )
