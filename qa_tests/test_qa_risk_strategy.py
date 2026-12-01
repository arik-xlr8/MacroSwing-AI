"""QA edge cases: risk gate and strategy specification. SYNTHETIC FIXTURES ONLY."""

import numpy as np
import pandas as pd
import pytest
from pydantic import ValidationError

from macroswing.risk.strategy import evaluate_strategy
from macroswing.strategies.specification import (
    StrategySpec,
    generate_strategy_variants,
    required_layers,
    strategy_signals,
)

BASE = dict(
    strategy_id="qa_synthetic",
    hypothesis="QA synthetic fixture",
    family="bollinger_reversal",
    universe=("ASELS",),
)
PERFECT = {"trades": 500, "maximum_drawdown": -0.01, "stale_valuation_sessions": 0}


def executed(**kw):
    return {"status": "EXECUTED_EXPLORATORY", "quality": {"blocks": []}} | kw


def test_quality_block_is_analysis_unsafe_even_with_perfect_metrics():
    out = evaluate_strategy(
        executed(quality={"blocks": ["CCOLA:x"]}),
        PERFECT,
        benchmark_difference=1.0,
        pattern_supported=True,
        historically_valid=True,
    )
    assert (out["action"], out["gate"], out["candidate_eligible"]) == (
        "ANALYSIS_UNSAFE",
        "HARD_BLOCK",
        False,
    )


@pytest.mark.parametrize("status", ["BLOCKED_MISSING_CONTEXT", "NOT_EVALUABLE"])
def test_missing_context_is_investigate(status):
    out = evaluate_strategy({"status": status, "quality": {"blocks": []}})
    assert out["action"] == "INVESTIGATE" and out["candidate_eligible"] is False


def test_no_candidate_is_ever_eligible_even_with_ideal_inputs():
    out = evaluate_strategy(
        executed(),
        PERFECT,
        benchmark_difference=0.5,
        pattern_supported=True,
        historically_valid=True,
        cost_drag=0.0,
        chronological_returns=[0.1, 0.2, 0.3],
    )
    assert out["candidate_eligible"] is False
    assert out["action"] == "INVESTIGATE" and out["human_review"] == "PENDING"
    assert out["strict_historical_gate"] == "PENDING_REVIEW"
    assert out["reasons"] == []


@pytest.mark.parametrize(
    ("metrics", "kw", "reason", "rejected"),
    [
        ({"trades": 19}, {}, "insufficient_trades", False),
        ({"trades": 20}, {}, None, False),  # boundary: exactly minimum is enough
        ({"trades": 500, "maximum_drawdown": -0.30}, {}, None, False),  # boundary
        ({"trades": 500, "maximum_drawdown": -0.3001}, {}, "excessive_drawdown", True),
        (PERFECT, {"cost_drag": 0.05}, None, False),  # boundary
        (PERFECT, {"cost_drag": 0.0501}, "high_cost_sensitivity", True),
        (PERFECT, {"benchmark_difference": 0.0}, None, False),  # equal is not negative
        (PERFECT, {"benchmark_difference": -1e-9}, "negative_benchmark_relative_performance", True),
        (PERFECT, {"chronological_returns": [0.0, 0.1]}, None, False),
        (PERFECT, {"chronological_returns": [-0.01, 0.1]}, "unstable_chronological_returns", True),
        ({"trades": 500, "stale_valuation_sessions": 1}, {}, "stale_valuation_marks", False),
    ],
)
def test_gate_thresholds_and_boundaries(metrics, kw, reason, rejected):
    kw = {"benchmark_difference": 0.1, "pattern_supported": True, "historically_valid": True} | kw
    out = evaluate_strategy(executed(), metrics, **kw)
    if reason:
        assert reason in out["reasons"]
    else:
        assert out["reasons"] == []
    assert (out["action"] == "REJECT_SIGNAL") is rejected


def test_missing_benchmark_and_unverified_history_reasons():
    out = evaluate_strategy(executed(), PERFECT)
    assert {
        "benchmark_unavailable",
        "unsupported_pattern_hypothesis",
        "historical_publication_or_vintage_unverified",
    } <= set(out["reasons"])
    assert out["strict_historical_gate"] == "HARD_BLOCK"


def test_unliquidated_position_flagged():
    out = evaluate_strategy(executed(open_positions=[{"ticker": "ASELS"}]), PERFECT)
    assert "unliquidated_terminal_position" in out["reasons"]


# ---------------------------------------------------------------- specification


@pytest.mark.parametrize(
    "change",
    [
        {"holding_sessions": 7},
        {"holding_sessions": 0},
        {"family": "astrology"},
        {"universe": ()},
        {"universe": ("ASELS", "ASELS")},
        {"universe": ("asels",)},
        {"initial_capital": 0},
        {"initial_capital": float("nan")},
        {"allocation_per_position": 1.01},
        {"allocation_per_position": 0},
        {"maximum_positions": 31},
        {"commission_bps": -1},
        {"commission_bps": 1001},
        {"slippage_bps": float("inf")},
        {"minimum_trades": 19},
        {"maximum_drawdown_limit": 1},
        {"allow_investigate": True},
        {"validation": ("2020-06-01", "2023-12-31")},  # overlaps discovery
        {"variant": "C"},  # C without fundamental evidence
        {"variant": "B", "required_evidence": ("technical",)},
        {"broker": "x"},
    ],
)
def test_invalid_specifications(change):
    with pytest.raises(ValidationError):
        StrategySpec(**(BASE | change))


def test_variants_add_evidence_cumulatively():
    variants = generate_strategy_variants(StrategySpec(**BASE))
    layers = [len(v.required_evidence) for v in variants]
    assert [v.variant for v in variants] == list("ABCDE") and layers == [1, 2, 3, 4, 6]
    assert required_layers(variants[-1]) == [
        "technical",
        "sector",
        "fundamental",
        "macro",
        "news",
        "speech",
    ]


def _features(n=80):
    """SYNTHETIC feature frame with the columns the rule engine and sector layer read."""
    from macroswing.technical.engine import calculate_indicators

    idx = pd.bdate_range("2024-01-01", periods=n)
    close = 100 + 5 * np.sin(np.arange(n) / 4)
    f = calculate_indicators(
        pd.DataFrame(
            {"open": close, "high": close + 1, "low": close - 1, "close": close, "volume": 1e3},
            index=idx,
        )
    )
    f["relative_20"], f["relative_60"] = f.return_20, f.return_60
    f["benchmark_trend"], f["market_regime"] = f.trend_sma, "UP_LOW_VOL"
    f["peer_count"], f["lag_score"], f["peer_median_return"] = 3, -0.1, 0.1
    return f


def test_context_available_after_decision_cutoff_is_hard_error():
    f = _features()
    spec = generate_strategy_variants(StrategySpec(**BASE))[3]  # variant D
    ctx = pd.DataFrame(index=f.index)
    for layer in ("fundamental", "macro"):
        ctx[f"{layer}_eligible"] = True
        ctx[f"{layer}_supportive"] = True
        ctx[f"{layer}_source_snapshot"] = "qa"
        ctx[f"{layer}_vintage_reference"] = "qa"
        # available one second AFTER the session's 23:59:59 Istanbul cutoff
        ctx[f"{layer}_available_at"] = [
            (pd.Timestamp(d).tz_localize("Europe/Istanbul") + pd.Timedelta(days=1)).isoformat()
            for d in f.index
        ]
    with pytest.raises(ValueError, match="future contextual evidence"):
        strategy_signals(spec, {"ASELS": f}, contexts={"ASELS": ctx})


def test_missing_context_columns_reported_not_guessed():
    f = _features()
    spec = generate_strategy_variants(StrategySpec(**BASE))[2]  # C
    signals, missing = strategy_signals(spec, {"ASELS": f})
    assert missing == ["ASELS:missing_verified_fundamental"]
    assert not signals.ASELS.any()
