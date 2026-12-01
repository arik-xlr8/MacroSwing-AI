"""Synthetic accounting fixtures only; never published as market research data."""

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from pydantic import ValidationError

from macroswing.backtesting.engine import check_data_quality, run_backtest, simulate
from macroswing.backtesting.performance import buy_and_hold, calculate_performance, period_returns
from macroswing.risk.strategy import evaluate_strategy
from macroswing.strategies import specification as specification_module
from macroswing.strategies.specification import StrategySpec, generate_strategy_variants


def specification(**changes):
    data = dict(
        strategy_id="synthetic_accounting",
        hypothesis="Synthetic fixture, not research",
        family="bollinger_reversal",
        universe=("ASELS",),
        holding_sessions=1,
        initial_capital=1000,
        allocation_per_position=1,
        commission_bps=0,
        slippage_bps=0,
    )
    data.update(changes)
    return StrategySpec(**data)


def fixture(spec=None, n=8):
    spec = spec or specification()
    index = pd.bdate_range("2024-01-02", periods=n)
    bars = {t: pd.DataFrame({"open": 100.0, "close": 100.0}, index=index) for t in spec.universe}
    signals = pd.DataFrame(False, index=index, columns=list(spec.universe))
    signals.iloc[0] = True
    return bars, signals


def execute(spec, bars, signals, **kwargs):
    return simulate(
        spec,
        bars,
        signals,
        start=str(signals.index[0].date()),
        end=str(signals.index[-1].date()),
        **kwargs,
    )


def metrics(result, capital=1000):
    return calculate_performance(result["curve"], result["trades"], initial_capital=capital)


@pytest.mark.parametrize(
    "changes",
    [
        {"holding_sessions": 2},
        {"commission_bps": -1},
        {"slippage_bps": -1},
        {"allocation_per_position": 1.1},
        {"initial_capital": 0},
        {"variant": "E"},
        {"universe": ()},
        {"universe": ("ASELS", "ASELS")},
        {"research_mode": "LIVE"},
        {"allow_investigate": True},
        {"minimum_trades": 1},
        {"test": ("2019-01-01", "2026-01-01")},
        {"initial_capital": float("nan")},
    ],
)
def test_invalid_specification(changes):
    with pytest.raises(ValidationError):
        specification(**changes)


def test_variants_serialize_and_cannot_drop_evidence():
    variants = generate_strategy_variants(specification())
    assert [v.variant for v in variants] == list("ABCDE")
    assert [len(v.required_evidence) for v in variants] == [1, 2, 3, 4, 6]
    assert variants[-1].required_evidence[-2:] == ("news", "speech")
    for variant in variants:
        assert StrategySpec.model_validate_json(variant.model_dump_json()) == variant


def test_hand_calculated_round_trip_and_timing():
    spec = specification(commission_bps=100, slippage_bps=100)
    bars, signals = fixture(spec)
    bars["ASELS"].iloc[2, 0] = 110
    result = execute(spec, bars, signals)
    trade = result["trades"].iloc[0]
    quantity = 1000 / (101 * 1.01)
    expected_cash = quantity * 108.9 * 0.99
    assert trade.quantity == pytest.approx(quantity)
    assert trade.entry_fill == 101
    assert trade.exit_fill == pytest.approx(108.9)
    assert trade.net_pnl == pytest.approx(expected_cash - 1000)
    assert result["curve"].iloc[-1].cash == pytest.approx(expected_cash)
    assert trade.entry_session == str(signals.index[1].date())
    assert trade.exit_session == str(signals.index[2].date())
    assert result["curve"].iloc[0].cash == 1000
    assert result["commissions"] == pytest.approx(quantity * 101 * 0.01 + quantity * 108.9 * 0.01)
    assert result["slippage_cost"] == pytest.approx(quantity * (100 + 110) * 0.01)


@pytest.mark.parametrize("holding", [1, 3, 5, 10, 20, 60, 120])
def test_all_holding_horizons(holding):
    spec = specification(holding_sessions=holding)
    bars, signals = fixture(spec, n=holding + 4)
    result = execute(spec, bars, signals)
    assert result["trades"].iloc[0].holding_sessions == holding
    assert result["curve"].iloc[-1].equity == 1000


def test_future_prices_cannot_change_entry_size_or_prior_curves():
    spec = specification(holding_sessions=3, allocation_per_position=0.25)
    bars, signals = fixture(spec)
    before = execute(spec, bars, signals)
    bars["ASELS"].iloc[3:] *= 20
    after = execute(spec, bars, signals)
    pd.testing.assert_frame_equal(before["orders"], after["orders"])
    pd.testing.assert_frame_equal(before["curve"].iloc[:3], after["curve"].iloc[:3])


def test_shared_cash_limits_and_deterministic_priority():
    spec = specification(
        universe=("THYAO", "ASELS", "AKBNK"),
        holding_sessions=3,
        allocation_per_position=0.75,
        maximum_positions=2,
    )
    bars, signals = fixture(spec)
    signals.iloc[:4] = True
    result = execute(spec, bars, signals)
    assert list(result["orders"].ticker[:2]) == ["AKBNK", "ASELS"]
    assert list(result["orders"].entry_cash[:2]) == [750, 250]
    assert result["curve"].cash.min() >= 0
    assert result["curve"].open_positions.max() == 2
    assert "POSITION_LIMIT" in set(result["audit"].reason)
    assert "DUPLICATE_SIGNAL_IGNORED" in set(result["audit"].reason)
    np.testing.assert_allclose(
        result["curve"].equity, result["curve"].cash + result["curve"].market_value
    )


def test_missing_entry_is_canceled_not_retried():
    spec = specification()
    bars, signals = fixture(spec)
    bars["ASELS"].iloc[1, 0] = np.nan
    result = execute(spec, bars, signals)
    assert result["orders"].empty
    assert "ENTRY_CANCELED_MISSING_OPEN" in set(result["audit"].reason)
    assert metrics(result)["ending_capital"] == 1000


def test_future_missing_exit_does_not_block_entry_and_defers_exit():
    spec = specification()
    bars, signals = fixture(spec)
    bars["ASELS"].iloc[2, 0] = np.nan
    result = execute(spec, bars, signals)
    assert len(result["orders"]) == 1
    assert result["trades"].iloc[0].holding_sessions == 2
    assert bool(result["trades"].iloc[0].exit_delayed)


def test_missing_terminal_exit_keeps_marked_position_without_fabricated_cash():
    spec = specification()
    bars, signals = fixture(spec)
    bars["ASELS"].iloc[2:, 0] = np.nan
    bars["ASELS"].iloc[2:, 1] = 90
    bars["ASELS"].iloc[-1, 1] = np.nan
    result = execute(spec, bars, signals)
    assert result["trades"].empty
    assert result["curve"].iloc[-1].cash == 0
    assert result["curve"].iloc[-1].equity == 900
    assert result["open_positions"][0]["unrealized_pnl"] == -100
    assert result["status"] == "EXECUTED_WITH_WARNINGS"
    assert result["curve"].iloc[-1].stale_marks == 1


def test_purge_includes_next_open_delay_and_no_cross_boundary_entry():
    spec = specification()
    bars, signals = fixture(spec, n=130)
    signals[:] = False
    signals.iloc[8] = True  # 129 - 120 - 1 = last eligible signal position.
    signals.iloc[9] = True
    signals.iloc[-1] = True
    result = execute(spec, bars, signals, stage="discovery")
    assert len(result["orders"]) == 1
    assert result["orders"].iloc[0].signal_session == str(signals.index[8].date())
    assert len(result["audit"].query("reason == 'PARTITION_HORIZON_PURGE'")) == 2


@pytest.mark.parametrize("corruption", ["nonboolean", "mismatched_grid", "unknown_stage"])
def test_kernel_rejects_invalid_contracts(corruption):
    spec = specification()
    bars, signals = fixture(spec)
    kwargs = {}
    if corruption == "nonboolean":
        signals = signals.astype(int)
    elif corruption == "mismatched_grid":
        bars["ASELS"] = bars["ASELS"].iloc[1:]
    else:
        kwargs["stage"] = "future"
    with pytest.raises(ValueError):
        execute(spec, bars, signals, **kwargs)


def test_drawdown_includes_initial_capital_and_undefined_metrics_are_null():
    spec = specification(commission_bps=100)
    bars, signals = fixture(spec)
    result = execute(spec, bars, signals)
    m = metrics(result)
    assert m["maximum_drawdown"] == pytest.approx(0.99 / 1.01 - 1)
    assert m["win_rate"] == 0
    assert m["profit_factor"] == 0
    signals[:] = False
    m = metrics(execute(spec, bars, signals))
    assert m["sharpe"] is None and m["win_rate"] is None and m["profit_factor"] is None


def test_performance_wins_losses_and_period_compounding():
    spec = specification()
    bars, signals = fixture(spec)
    result = execute(spec, bars, signals)
    curve = result["curve"].copy()
    curve["equity"] = [1000, 1100, 880, 990, 990, 990, 990, 990]
    trades = pd.DataFrame(
        {"net_pnl": [100, -50], "net_return": [0.1, -0.05], "holding_sessions": [1, 3]}
    )
    m = calculate_performance(curve, trades, initial_capital=1000)
    assert m["maximum_drawdown"] == pytest.approx(-0.2)
    assert m["win_rate"] == 0.5 and m["profit_factor"] == 2
    assert m["average_holding_sessions"] == 2
    curve["daily_return"] = curve.equity.pct_change().fillna(0)
    assert period_returns(curve, "M")["return"].iloc[0] == pytest.approx(-0.01)
    with pytest.raises(ValueError):
        period_returns(curve, "W")


def test_benchmark_uses_same_cost_formula_and_declared_endpoint_opens():
    bars, signals = fixture()
    bars["ASELS"].iloc[-1, 0] = 110
    bars["ASELS"].iloc[-1, 1] = 10000
    result = buy_and_hold(
        bars, signals.index, initial_capital=1000, commission_bps=100, slippage_bps=100
    )
    assert result["metrics"]["ending_capital"] == pytest.approx(1000 / 101 / 1.01 * 108.9 * 0.99)
    bars["ASELS"].iloc[-1, 0] = np.nan
    assert buy_and_hold(bars, signals.index)["status"] == "NOT_EVALUABLE"


def test_strict_quality_and_ccola_cannot_be_overridden_by_high_returns():
    spec = specification(research_mode="STRICT")
    bars, signals = fixture(spec)
    metadata = {
        "ASELS": {
            "ticker": "ASELS",
            "quality_status": "PASS_WITH_WARNINGS",
            "price_basis": "ADJUSTED_OHLC_PROXY",
            "source_snapshot": "synthetic",
            "historical_vintage_verified": False,
        }
    }
    assert check_data_quality(spec, bars, metadata)["status"] == "HARD_BLOCK"
    blocked = run_backtest(spec, bars=bars, features={}, metadata=metadata)
    gate = evaluate_strategy(blocked, {"cumulative_return": 100})
    assert gate["action"] == "ANALYSIS_UNSAFE" and not gate["candidate_eligible"]
    ccola = specification(universe=("CCOLA",))
    bars, _ = fixture(ccola)
    metadata = {"CCOLA": dict(metadata["ASELS"], ticker="CCOLA", historical_vintage_verified=True)}
    assert check_data_quality(ccola, bars, metadata)["status"] == "HARD_BLOCK"


def test_positive_returns_do_not_override_support_and_risk_checks():
    gate = evaluate_strategy(
        {"status": "EXECUTED_EXPLORATORY"},
        {"trades": 3, "maximum_drawdown": -0.4},
        benchmark_difference=-0.1,
        cost_drag=0.1,
        chronological_returns=[-0.1, 0.5, 0.1],
    )
    assert gate["action"] == "REJECT_SIGNAL"
    assert gate["strict_historical_gate"] == "HARD_BLOCK"
    assert not gate["candidate_eligible"]
    assert {
        "insufficient_trades",
        "excessive_drawdown",
        "unsupported_pattern_hypothesis",
        "high_cost_sensitivity",
        "unstable_chronological_returns",
    } <= set(gate["reasons"])


def test_deterministic_kernel_replay():
    spec = specification(commission_bps=10, slippage_bps=5)
    bars, signals = fixture(spec)
    first, second = execute(spec, bars, signals), execute(spec, bars, signals)
    for key in ("curve", "trades", "orders", "audit"):
        pd.testing.assert_frame_equal(first[key], second[key])


@pytest.mark.parametrize("proof", ["missing", "blank", "future", "valid"])
def test_context_release_and_vintage_proof_fail_closed(monkeypatch, proof):
    spec = specification(family="macro_conditioned", required_evidence=("technical", "macro"))
    bars, signals = fixture(spec)
    monkeypatch.setattr(
        specification_module,
        "candidate_rules",
        lambda f, c: [
            SimpleNamespace(identifier="kama_cross_up", mask=pd.Series(True, index=f.index))
        ],
    )
    monkeypatch.setattr(specification_module, "sector_rules", lambda f, c: [])
    context = pd.DataFrame(
        {
            "macro_eligible": True,
            "macro_supportive": True,
            "macro_available_at": "2023-12-01T00:00:00Z",
            "macro_source_snapshot": "synthetic_proof",
            "macro_vintage_reference": "synthetic_vintage",
        },
        index=signals.index,
    )
    if proof == "missing":
        context = context.drop(columns="macro_vintage_reference")
    elif proof == "blank":
        context["macro_vintage_reference"] = " "
    elif proof == "future":
        context["macro_available_at"] = "2027-01-01T00:00:00Z"
    if proof == "future":
        with pytest.raises(ValueError, match="future contextual"):
            specification_module.strategy_signals(spec, bars, contexts={"ASELS": context})
    else:
        masks, missing = specification_module.strategy_signals(
            spec, bars, contexts={"ASELS": context}
        )
        assert bool(masks.ASELS.any()) == (proof == "valid")
        assert bool(missing) == (proof != "valid")


@pytest.mark.parametrize("value", [float("inf"), float("nan"), -1, 0])
def test_benchmark_invalid_execution_prices_are_unavailable(value):
    bars, signals = fixture()
    bars["ASELS"].iloc[-1, 0] = value
    assert buy_and_hold(bars, signals.index)["status"] == "NOT_EVALUABLE"


def test_portable_manifest_tampering_and_path_escape(tmp_path):
    from macroswing.backtesting.research import verify_backtests
    from macroswing.market.history import canonical, digest

    identity = {"input_hashes": {}}
    artifact = tmp_path / "portable.json"
    artifact.write_text('{"fixture":"synthetic"}', encoding="utf-8")
    manifest = {
        "identity": identity,
        "run_id": digest(canonical(identity)),
        "files": {"portable.json": digest(artifact.read_bytes())},
    }
    (tmp_path / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    assert verify_backtests(tmp_path) == 1
    artifact.write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError, match="artifact mismatch"):
        verify_backtests(tmp_path)
    manifest["files"] = {"../escape.json": "bad"}
    (tmp_path / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError):
        verify_backtests(tmp_path)


def test_genuine_artifact_accounting_and_no_eligible_candidates():
    root = Path(__file__).resolve().parents[1]
    pointer = root / "reports/backtest05/latest.json"
    if not pointer.exists():
        pytest.skip("genuine run pointer has not yet been published")
    run = root / json.loads(pointer.read_text())["path"]
    summary = json.loads((run / "summary.json").read_text())
    assert summary["scenario_attempts"] == 450 and summary["executed_backtests"] == 324
    assert summary["candidate_eligible"] == summary["synthetic_research_observations"] == 0
    curve = pd.read_parquet(run / "equity_curves.parquet")
    np.testing.assert_allclose(curve.equity, curve.cash + curve.market_value)
    assert curve.cash.min() >= 0
    orders = pd.read_parquet(run / "entry_orders.parquet")
    assert (orders.entry_session > orders.signal_session).all()
    assert "CCOLA" not in set(orders.ticker)
    trades = pd.read_parquet(run / "trade_logs.parquet")
    assert (trades.holding_sessions >= trades.planned_holding_sessions).all()
    np.testing.assert_allclose(trades.net_pnl, trades.net_exit_cash - trades.entry_cash, atol=1e-8)
