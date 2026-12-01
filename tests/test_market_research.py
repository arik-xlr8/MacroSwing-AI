"""SYNTHETIC TEST FIXTURES ONLY. No fixture is published as market research."""

import copy
import json

import numpy as np
import pandas as pd
import pytest

from macroswing.patterns.research import query_patterns, safe_path, verify_run
from macroswing.patterns.rules import ResearchConfig, Rule, candidate_rules
from macroswing.patterns.statistics import (
    adjust_pvalues,
    freeze_selection,
    partition_mask,
    summarize,
)
from macroswing.sector.relative import (
    peer_features,
    peer_forward_outcomes,
    rank_sector_relative_strength,
)
from macroswing.technical.engine import (
    TechnicalConfig,
    calculate_indicators,
    completed_week_returns,
    find_support_resistance,
    smooth,
)
from macroswing.technical.events import (
    calendar_outcome_mask,
    detect_reversal_events,
    forward_outcomes,
)


def synthetic_prices(n=180, wave=False):
    index = pd.bdate_range("2020-01-01", periods=n)
    close = 100 + np.arange(n, dtype=float)
    if wave:
        close = 100 + np.sin(np.arange(n) / 3) * 8 + np.arange(n) / 10
    return pd.DataFrame(
        {
            "open": close,
            "high": close + 1,
            "low": close - 1,
            "close": close,
            "volume": 1000 + np.arange(n) % 13 * 100,
        },
        index=index,
    )


def pattern_features(n=180):
    frame = calculate_indicators(synthetic_prices(n, True))
    frame["relative_20"], frame["relative_60"] = frame.return_20 / 2, frame.return_60 / 2
    frame["benchmark_trend"] = frame.trend_sma
    frame["market_regime"] = "UP_LOW_VOL"
    return frame


def test_indicator_numerical_reference_and_warmups():
    f = calculate_indicators(synthetic_prices())
    assert f.sma.iloc[:19].isna().all()
    assert f.sma.iloc[19] == 109.5
    assert f.ema.iloc[19] == 109.5
    assert f.ema.iloc[20] == pytest.approx(110.5)
    assert f.rsi.iloc[:14].isna().all()
    assert f.rsi.iloc[14] == 100
    assert f.atr.iloc[14] == 2
    assert f.macd.iloc[25] == pytest.approx(7)
    assert f.macd_signal.iloc[33] == pytest.approx(7)
    assert f.macd_histogram.iloc[33] == pytest.approx(0)
    assert f.bb_lower.iloc[19] == pytest.approx(109.5 - 2 * np.std(np.arange(100, 120)))
    assert f.kama.iloc[10] == pytest.approx(109 + 4 / 9)
    assert f.supertrend_direction.iloc[14] == 1
    assert f.supertrend.iloc[14] == 108
    assert f.tenkan.iloc[8] == 104
    assert f.kijun.iloc[25] == 112.5
    assert f.cloud_b.iloc[:77].isna().all()
    assert f.cloud_b.iloc[77] == 125.5
    assert f.cloud_a.iloc[51] == pytest.approx((121 + 112.5) / 2)
    assert f.return_5.iloc[5] == pytest.approx(0.05)


def test_zero_denominators_and_unknown_volume():
    raw = synthetic_prices(90)
    raw[["open", "close"]] = 100.0
    raw["high"], raw["low"], raw["volume"] = 101.0, 99.0, np.nan
    f = calculate_indicators(raw)
    assert f.rsi.iloc[-1] == 50
    assert f.kama.iloc[-1] == 100
    assert f.volume_zscore.isna().all()
    assert not np.isinf(f.select_dtypes("number").to_numpy()).any()


def test_gap_resets_recursive_and_rolling_state():
    raw = synthetic_prices()
    raw.iloc[90] = np.nan
    f = calculate_indicators(raw)
    assert f.feature_status.iloc[90] == "MISSING_PRICE"
    assert f.ema.iloc[91:110].isna().all()
    assert f.return_5.iloc[91:96].isna().all()
    assert f.ema.iloc[110] == pytest.approx(raw.close.iloc[91:111].mean())


@pytest.mark.parametrize(
    "failure", ["zero", "negative", "infinite", "invalid_high", "duplicate", "reverse"]
)
def test_invalid_prices_rejected(failure):
    raw = synthetic_prices()
    if failure in {"zero", "negative", "infinite"}:
        raw.iloc[5, raw.columns.get_loc("close")] = {"zero": 0, "negative": -1, "infinite": np.inf}[
            failure
        ]
    elif failure == "invalid_high":
        raw.iloc[5, raw.columns.get_loc("high")] = 1
    elif failure == "duplicate":
        raw.index = pd.DatetimeIndex([raw.index[0]] + list(raw.index[:-1]))
    else:
        raw = raw.iloc[::-1]
    with pytest.raises(ValueError):
        calculate_indicators(raw)


def test_all_features_and_rules_are_prefix_invariant():
    raw = synthetic_prices(180, True)
    full = calculate_indicators(raw)
    prefix = calculate_indicators(raw.iloc[:130])
    pd.testing.assert_frame_equal(full.iloc[:130], prefix)
    mutated = raw.copy()
    mutated.iloc[130:, :4] *= 9
    pd.testing.assert_frame_equal(calculate_indicators(mutated).iloc[:130], prefix)
    f = pattern_features()
    for a, b in zip(
        candidate_rules(f, ResearchConfig()),
        candidate_rules(f.iloc[:130], ResearchConfig()),
        strict=True,
    ):
        pd.testing.assert_series_equal(a.mask.iloc[:130], b.mask)


def test_pivot_is_not_visible_before_confirmation():
    raw = synthetic_prices(7)
    raw["close"] = [105, 104, 103, 100, 103, 104, 105]
    raw["open"], raw["high"], raw["low"] = raw.close, raw.close + 1, raw.close - 1
    zones = find_support_resistance(raw)
    assert zones.support_level.iloc[:5].isna().all()
    assert zones.support_level.iloc[5] == 99
    assert zones.support_age.iloc[5] == 2


def test_confirmed_rsi_event_never_backdated():
    f = pattern_features()
    rules = [
        r for r in candidate_rules(f, ResearchConfig()) if r.identifier == "rsi_confirmed_trough"
    ]
    events = detect_reversal_events(
        f, ticker="TEST", snapshot_id="synthetic_test_only", rules=rules
    )
    assert not events.empty
    for r in events.itertuples():
        assert r.observation_date == str(f.index[r.session_position - 1].date())
        assert r.observed_at < r.confirmation_at == r.decision_not_before
        assert not r.historically_actionable
    again = detect_reversal_events(f, ticker="TEST", snapshot_id="synthetic_test_only", rules=rules)
    pd.testing.assert_frame_equal(events, again)
    assert events.event_id.is_unique


@pytest.mark.parametrize("horizon", [1, 3, 5, 10, 20, 60, 120])
def test_horizons_censoring_and_missing_sessions(horizon):
    price = synthetic_prices(180).close
    result = forward_outcomes(price, price, horizon)
    assert result.forward_return.iloc[0] == pytest.approx(horizon / 100)
    assert result.outcome_date.iloc[0] == price.index[horizon]
    assert result.outcome_status.iloc[-horizon:].eq("RIGHT_CENSORED").all()
    broken = price.copy()
    broken.iloc[horizon // 2] = np.nan
    assert pd.isna(forward_outcomes(broken, price, horizon).forward_return.iloc[0])
    assert (
        forward_outcomes(price, broken, horizon).outcome_status.iloc[0]
        == "MISSING_BENCHMARK_SESSION"
    )


def test_named_weekday_rejects_holiday_shift():
    index = pd.bdate_range("2024-01-01", periods=12).delete(2)
    yes = pd.Series(True, index=index)
    rule = Rule("monday_weak_to_friday", "synthetic", "calendar", 1, yes, yes, (4,))
    mask = calendar_outcome_mask(rule, index, 4)
    assert not mask.iloc[0]  # Wednesday missing: fourth future session is Monday.
    assert mask.loc["2024-01-08"]


def test_partition_boundary_and_fixed_purge():
    index = pd.bdate_range("2020-01-01", periods=300)
    outcome = pd.Series(index, index=index).shift(-10)
    bounds = [index[0], index[199]]
    mask = partition_mask(index, outcome, bounds, 10, 120, "discovery")
    assert mask.sum() == 80
    assert not mask.iloc[80:].any()
    test = partition_mask(index, outcome, bounds, 10, 120, "test")
    assert test.sum() == 190


def test_known_bh_by_correction():
    p = [0.01, 0.04, 0.03, 0.002]
    np.testing.assert_allclose(adjust_pvalues(p, "BH"), [0.02, 0.04, 0.04, 0.008])
    np.testing.assert_allclose(
        adjust_pvalues(p, "BY"), np.array([0.02, 0.04, 0.04, 0.008]) * (1 + 1 / 2 + 1 / 3 + 1 / 4)
    )
    with pytest.raises(ValueError):
        adjust_pvalues([np.nan])


def test_block_diagnostics_repeat_and_reject_concentrated_events():
    f = synthetic_prices(400, True)
    out = forward_outcomes(f.close, pd.Series(100.0, index=f.index), 5)
    eligible = pd.Series(True, index=f.index)
    selected = pd.Series(np.arange(len(f)) % 3 == 0, index=f.index)
    regime = pd.Series("TEST_FIXTURE", index=f.index)
    args = (out, selected, eligible, regime, 1, 5, ResearchConfig(), "test-fixture")
    one, two = summarize(*args), summarize(*args)
    assert one == two
    assert one["sample_sufficient"] and one["effect_ci95"] is not None
    selected[:] = False
    selected.iloc[:30] = True
    concentrated = summarize(*args)
    assert not concentrated["sample_sufficient"]
    assert concentrated["block_bootstrap_p_diagnostic"] is None


def test_test_results_cannot_change_frozen_selection():
    stage = {"sample_sufficient": True, "directional_relative_effect": 0.02, "q_BY": 0.01}
    rows = [
        {
            "registry_id": "TEST:rule:5",
            "discovery": stage.copy(),
            "validation": stage.copy(),
            "test": stage.copy(),
        }
    ]
    before = freeze_selection(rows, 0.1)
    rows[0]["test"] = {"directional_relative_effect": -100, "q_BY": 1}
    assert freeze_selection(rows, 0.1) == before
    assert before["TEST:rule:5"]["selected_for_oos"]


def test_peer_subject_exclusion_and_minimum():
    index = pd.bdate_range("2020-01-01", periods=50)
    prices = pd.DataFrame({"A": np.arange(100, 150), "B": 100.0, "C": 100.0}, index=index)
    peers = peer_features("A", prices, ["A", "B", "C"])
    assert peers.peer_median_return.iloc[-1] == 0
    assert peers.peer_count.iloc[-1] == 2
    assert peers.lag_score.iloc[-1] == pytest.approx(149 / 129 - 1)
    insufficient = peer_features("A", prices, ["A", "B"])
    assert insufficient.lag_score.isna().all()
    prices.loc[index[-2], "B"] = np.nan
    assert np.isnan(peer_features("A", prices, ["A", "B", "C"]).lag_score.iloc[-1])


def test_peers_frozen_before_future_missingness():
    index = pd.bdate_range("2020-01-01", periods=80)
    closes = pd.DataFrame(
        {k: 100 + np.arange(80) * slope for k, slope in zip("ABCD", [1, 0, 0.5, 2])}, index=index
    )
    peers = ["A", "B", "C", "D"]
    original = peer_forward_outcomes("A", closes, peers, 5)
    assert original.outcome_status.iloc[30] == "AVAILABLE"
    closes.loc[index[32], "D"] = np.nan
    broken = peer_forward_outcomes("A", closes, peers, 5)
    assert broken.peer_count_at_signal.iloc[30] == 3
    assert broken.outcome_status.iloc[30] == "MISSING_PEER_OUTCOME"  # cannot silently drop D
    before = rank_sector_relative_strength(closes, peers, as_of=str(index[30].date()))
    closes.iloc[31:] *= 10
    after = rank_sector_relative_strength(closes, peers, as_of=str(index[30].date()))
    pd.testing.assert_frame_equal(before, after)


@pytest.mark.parametrize("bad", ["../escape", "C:/Users/name/data", "data\\history", "/absolute"])
def test_portable_paths_reject_escape(tmp_path, bad):
    with pytest.raises(ValueError):
        safe_path(tmp_path, bad)


def test_registry_queries_and_artifact_integrity(tmp_path):
    row = {
        "ticker": "TEST",
        "sector": "Fixture",
        "horizon": 5,
        "family": "calendar",
        "validation_status": "REJECTED_PATTERN",
        "frozen_display_rank": 1,
        "discovery": {},
        "validation": {},
        "test": {"eligible_events": 0},
    }
    registry = [copy.deepcopy(row)]
    result = query_patterns(registry, ticker="TEST", horizon=5, research_period="test")
    assert result[0]["test"]["eligible_events"] == 0
    assert "discovery" not in result[0] and "discovery" in registry[0]
    assert query_patterns(registry, sector="Other") == []
    assert safe_path(tmp_path, "data/history.parquet") == tmp_path / "data/history.parquet"
    (tmp_path / "run_manifest.json").write_text(json.dumps({"files": {"artifact": "wrong"}}))
    (tmp_path / "artifact").write_text("fixture")
    with pytest.raises(ValueError, match="checksum"):
        verify_run(tmp_path)


def test_config_constraints_and_recursive_missing():
    with pytest.raises(ValueError):
        TechnicalConfig(macd_fast=30, macd_slow=20)
    values = pd.Series([1.0, 2.0, 3.0, np.nan, 10.0, 12.0, 14.0])
    result = smooth(values, 3, 0.5)
    assert result.iloc[2] == 2 and result.iloc[6] == 12
    assert result.iloc[3:6].isna().all()


def test_completed_week_returns_do_not_wait_for_future_prices():
    index = pd.bdate_range("2024-01-01", periods=20)
    close = pd.Series(np.arange(100.0, 120.0), index=index)
    full = completed_week_returns(close, set())
    prefix = completed_week_returns(close.iloc[:10], set())
    pd.testing.assert_series_equal(full.iloc[:10], prefix)
    assert full.iloc[9] == pytest.approx(109 / 104 - 1)
    assert full.iloc[5:9].isna().all()
    # Known Friday holiday: publish on Thursday, without a future Friday observation.
    short = close.drop(index[9])
    result = completed_week_returns(short, {"2024-01-12"})
    assert result.loc["2024-01-11"] == pytest.approx(108 / 104 - 1)
    close.iloc[6] = np.nan
    assert pd.isna(completed_week_returns(close, set()).iloc[9])


@pytest.mark.parametrize("volume", [-1, np.inf])
def test_invalid_volume_rejected(volume):
    raw = synthetic_prices()
    raw["volume"] = float(volume)
    with pytest.raises(ValueError, match="volume"):
        calculate_indicators(raw)


def test_broken_support_still_counts_as_a_touch_signal():
    f = pattern_features()
    when = f.index[-1]
    f.loc[when, ["prior_support_level", "support_level", "low", "high", "close"]] = [
        100,
        np.nan,
        97,
        101,
        98,
    ]
    support = next(
        r for r in candidate_rules(f, ResearchConfig()) if r.identifier == "support_touch"
    )
    assert support.mask.loc[when]  # failure-prone breaks must not vanish from the sample
