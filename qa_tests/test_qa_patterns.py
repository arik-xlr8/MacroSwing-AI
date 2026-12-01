"""QA edge cases: pattern rules and statistics.

SYNTHETIC FIXTURES ONLY. Hand-computed BH/BY values are derived in the comments.
"""

import copy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from macroswing.market.partitions import ResearchPartitions, label_fits_partition, load_partitions
from macroswing.patterns import rules  # module import: rules.test_weekday_pattern is not a test
from macroswing.patterns.rules import ResearchConfig, candidate_rules
from macroswing.patterns.statistics import (
    adjust_pvalues,
    freeze_selection,
    partition_mask,
    summarize,
)
from macroswing.technical.engine import calculate_indicators

REPO = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------- multiple testing


def test_bh_hand_values():
    # sorted p = .01,.03,.04,.20 ; p*n/rank = .04,.06,.0533,.20 ; running min from the top
    # -> .04,.0533,.0533,.20 ; mapped back to input order
    out = adjust_pvalues([0.01, 0.04, 0.03, 0.20], "BH")
    assert out.tolist() == pytest.approx([0.04, 0.16 / 3, 0.16 / 3, 0.20])


def test_by_is_bh_times_harmonic_number_capped_at_one():
    c4 = 1 + 1 / 2 + 1 / 3 + 1 / 4  # 2.0833
    by = adjust_pvalues([0.01, 0.04, 0.03, 0.20], "BY")
    assert by.tolist() == pytest.approx([0.04 * c4, 0.16 / 3 * c4, 0.16 / 3 * c4, min(1, 0.2 * c4)])
    assert adjust_pvalues([0.9, 1.0], "BY").max() == 1.0


def test_pvalue_edges():
    assert adjust_pvalues([], "BH").size == 0
    assert adjust_pvalues([0.05], "BH").tolist() == [0.05]
    assert adjust_pvalues([0.02, 0.02, 0.02], "BH").tolist() == pytest.approx([0.02] * 3)
    for bad in ([np.nan], [-0.1], [1.1], [np.inf]):
        with pytest.raises(ValueError):
            adjust_pvalues(bad, "BH")
    with pytest.raises(ValueError):
        adjust_pvalues([0.1], "bonferroni")


# ---------------------------------------------------------------- partitions


def test_repo_partitions_load_and_are_ordered():
    p = load_partitions(REPO / "configs/research_partitions.yaml")
    assert p.horizons == (1, 3, 5, 10, 20, 60, 120)
    assert p.discovery[1] < p.validation[0] and p.validation[1] < p.test[0]
    assert p.purge_sessions >= 120 and p.shuffle is False


@pytest.mark.parametrize(
    "change",
    [
        {"purge_sessions": 119},
        {"shuffle": True},
        {"horizons": (1, 3, 5, 10, 20, 60)},
        {"validation": ("2020-06-01", "2023-12-31")},  # overlaps discovery
        {"test": ("2023-12-31", "2026-11-23")},  # touches validation end
    ],
)
def test_partition_violations_rejected(change):
    data = load_partitions(REPO / "configs/research_partitions.yaml").model_dump()
    data.update(change)
    with pytest.raises(ValueError):
        ResearchPartitions.model_validate(data)


def test_label_fits_partition_boundaries():
    from datetime import date

    b = (date(2020, 1, 1), date(2020, 12, 31))
    assert label_fits_partition(date(2020, 1, 1), date(2020, 12, 31), b)
    assert not label_fits_partition(date(2020, 6, 1), date(2021, 1, 1), b)  # matures outside
    assert not label_fits_partition(date(2019, 12, 31), date(2020, 1, 5), b)
    assert not label_fits_partition(date(2020, 6, 1), date(2020, 6, 1), b)  # zero horizon


def test_partition_mask_embargo_hand_case():
    idx = pd.bdate_range("2024-01-01", periods=10)
    outcome = pd.Series(idx, index=idx).shift(-2)  # 2-session horizon
    bounds = [idx[0], idx[9]]
    # discovery: last inside position 9, embargo max(purge=3, horizon=2)=3 -> allow <= 6
    # and outcome must stay inside -> positions 0..7 ; combined 0..6
    m = partition_mask(idx, outcome, bounds, horizon=2, purge=3, stage="discovery")
    assert m.to_numpy().nonzero()[0].tolist() == list(range(0, 7))
    # test stage: no embargo, only maturity inside -> 0..7
    t = partition_mask(idx, outcome, bounds, horizon=2, purge=3, stage="test")
    assert t.to_numpy().nonzero()[0].tolist() == list(range(0, 8))
    # empty partition
    e = partition_mask(idx, outcome, ["2030-01-01", "2030-12-31"], 2, 3, "discovery")
    assert not e.any()


# ---------------------------------------------------------------- summarize


def outcomes_frame(n=60, seed=1):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2021-01-01", periods=n)
    fwd = rng.normal(0.01, 0.02, n)
    return pd.DataFrame({"forward_return": fwd, "relative_return": fwd - 0.005}, index=idx)


def test_summarize_with_zero_selected_events():
    o = outcomes_frame()
    none = pd.Series(False, index=o.index)
    s = summarize(o, none, ~none, pd.Series("UP", index=o.index), 1, 5, ResearchConfig(), "qa_zero")
    assert s["eligible_events"] == 0 and s["hit_rate"] is None
    assert s["directional_relative_effect"] is None and s["sample_sufficient"] is False
    assert s["returns"]["mean"] is None and s["by_year"] == {}


def test_summarize_hand_counts_and_nan_outcomes_excluded():
    o = outcomes_frame(10)
    o.iloc[1, :] = np.nan  # an unavailable outcome cannot count as an event
    selected = pd.Series([True, True, False, True] + [False] * 6, index=o.index)
    s = summarize(
        o,
        selected,
        pd.Series(True, index=o.index),
        pd.Series("R", index=o.index),
        1,
        1,
        ResearchConfig(),
        "qa_hand",
    )
    expected = o.forward_return.iloc[[0, 3]]
    assert s["eligible_events"] == 2
    assert s["successes"] == int((expected > 0).sum())
    assert s["returns"]["mean"] == pytest.approx(expected.mean())
    assert s["unconditional_observations"] == 9


def test_summarize_bootstrap_is_seeded_and_deterministic():
    o = outcomes_frame(400, seed=4)
    sel = pd.Series(np.arange(400) % 3 == 0, index=o.index)
    args = (o, sel, pd.Series(True, index=o.index), pd.Series("R", index=o.index), 1, 5)
    a = summarize(*args, ResearchConfig(), "same_key")
    b = summarize(*args, ResearchConfig(), "same_key")
    assert a["sample_sufficient"] and a == b
    assert a["effect_ci95"][0] <= a["effect_ci95"][1]
    assert 0 < a["block_bootstrap_p_diagnostic"] <= 1


# ---------------------------------------------------------------- frozen selection


def stage(sufficient, effect, q):
    return {"sample_sufficient": sufficient, "directional_relative_effect": effect, "q_BY": q}


def test_freeze_selection_ignores_test_partition():
    records = [
        {
            "registry_id": "r1",
            "discovery": stage(True, 0.02, 0.01),
            "validation": stage(True, 0.01, 0.05),
            "test": stage(True, -0.5, 1.0),
        },
        {
            "registry_id": "r2",
            "discovery": stage(True, 0.02, 0.01),
            "validation": stage(True, -0.01, 0.5),
            "test": stage(True, 9.9, 0.0),
        },
        {
            "registry_id": "r3",
            "discovery": stage(False, None, 1.0),
            "validation": stage(True, 0.03, 0.01),
            "test": stage(True, 9.9, 0.0),
        },
    ]
    first = freeze_selection(records, 0.10)
    tampered = copy.deepcopy(records)
    for r in tampered:
        r["test"] = stage(True, 123.0, 0.0)
    assert freeze_selection(tampered, 0.10) == first
    assert first["r1"]["frozen_status"] == "VALIDATION_SUPPORTED"
    assert first["r2"]["frozen_status"] == "UNSTABLE_PATTERN"
    assert first["r3"]["frozen_status"] == "INSUFFICIENT_SAMPLE"
    assert first["r1"]["frozen_display_rank"] == 1


def test_q_exactly_alpha_is_supported():
    rec = [
        {
            "registry_id": "edge",
            "discovery": stage(True, 0.01, 0.10),
            "validation": stage(True, 0.01, 0.10),
        }
    ]
    assert freeze_selection(rec, 0.10)["edge"]["selected_for_oos"] is True


# ---------------------------------------------------------------- causal rule masks


def pattern_features(frame):
    """SYNTHETIC: adds the benchmark-derived columns that candidate_rules expects."""
    f = calculate_indicators(frame)
    f["relative_20"], f["relative_60"] = f.return_20 / 2, f.return_60 / 2
    f["benchmark_trend"] = f.trend_sma
    f["market_regime"] = np.where(f.close > f.trend_sma, "UP_LOW_VOL", "DOWN_LOW_VOL")
    return f


def wave(n=260, seed=11):
    rng = np.random.default_rng(seed)
    close = 100 + 10 * np.sin(np.arange(n) / 6) + np.cumsum(rng.normal(0, 1, n))
    idx = pd.bdate_range("2021-01-04", periods=n)
    return pd.DataFrame(
        {
            "open": close,
            "high": close + 1.5,
            "low": close - 1.5,
            "close": close,
            "volume": 1000 + (np.arange(n) % 17) * 50.0,
        },
        index=idx,
    )


def test_rule_masks_are_prefix_invariant():
    frame = wave()
    cfg = ResearchConfig()
    full = {r.identifier: r for r in candidate_rules(pattern_features(frame), cfg)}
    assert len(full) >= 20
    for t in (150, 200, 259):
        prefix = {
            r.identifier: r for r in candidate_rules(pattern_features(frame.iloc[: t + 1]), cfg)
        }
        for name, rule in full.items():
            assert bool(prefix[name].mask.iloc[-1]) == bool(rule.mask.iloc[t]), (name, t)
            assert bool(prefix[name].eligible.iloc[-1]) == bool(rule.eligible.iloc[t]), (name, t)


def test_weekday_pattern_period_and_unknown():
    f = pattern_features(wave())
    calendar = [
        r.identifier for r in candidate_rules(f, ResearchConfig()) if r.family == "calendar"
    ]
    assert calendar
    rule = rules.test_weekday_pattern(f, calendar[0], period=("2021-03-01", "2021-03-31"))
    outside = ~rule.mask.index.to_series().between("2021-03-01", "2021-03-31")
    assert not rule.mask[outside].any() and not rule.eligible[outside].any()
    with pytest.raises(ValueError):
        rules.test_weekday_pattern(f, "friday_moonphase")
