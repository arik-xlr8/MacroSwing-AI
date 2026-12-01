"""QA edge cases: technical indicator engine.

SYNTHETIC PRICE SERIES ONLY (arithmetic sequences and a seeded random walk). They are
fixtures for checking calculations, never market data. Expected values are worked out
by hand in the comments.
"""

import numpy as np
import pandas as pd
import pytest

from macroswing.technical.engine import (
    TechnicalConfig,
    calculate_indicators,
    find_support_resistance,
    smooth,
    trailing_return,
)


def bars(close, start="2024-01-01", spread=1.0):
    """SYNTHETIC OHLCV: open=close, high/low = close +/- spread, volume 1000."""
    c = np.asarray(close, dtype=float)
    idx = pd.bdate_range(start, periods=len(c))
    return pd.DataFrame(
        {"open": c, "high": c + spread, "low": c - spread, "close": c, "volume": 1000.0},
        index=idx,
    )


def random_walk(n=300, seed=7):
    """SYNTHETIC seeded random walk, used only for the causality checks."""
    rng = np.random.default_rng(seed)
    close = 100 * np.cumprod(1 + rng.normal(0, 0.02, n))
    frame = pd.DataFrame(
        {"open": close * (1 + rng.normal(0, 0.003, n)), "close": close},
        index=pd.bdate_range("2020-01-01", periods=n),
    )
    frame["high"] = frame[["open", "close"]].max(axis=1) * 1.01
    frame["low"] = frame[["open", "close"]].min(axis=1) * 0.99
    frame["volume"] = rng.integers(1000, 5000, n).astype(float)
    return frame


# ---------------------------------------------------------------- boundaries


def test_empty_input_rejected():
    with pytest.raises(ValueError, match="no complete price observations"):
        calculate_indicators(bars([]))


def test_single_row_is_warmup_only():
    out = calculate_indicators(bars([100.0]))
    assert out.feature_status.tolist() == ["PARTIAL_WARMUP"]
    assert np.isnan(out.sma.iloc[0]) and np.isnan(out.rsi.iloc[0]) and np.isnan(out.atr.iloc[0])


def test_all_nan_prices_rejected():
    with pytest.raises(ValueError, match="no complete price observations"):
        calculate_indicators(bars([np.nan, np.nan, np.nan]))


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda f: f.iloc[::-1], "chronological"),  # unsorted (descending)
        (lambda f: pd.concat([f, f.iloc[[-1]]]), "chronological"),  # duplicate date
        (lambda f: f.assign(close=f.close.where(f.index != f.index[3], 0.0)), "invalid prices"),
        (lambda f: f.assign(low=f.low.where(f.index != f.index[3], -1.0)), "invalid prices"),
        (lambda f: f.assign(open=f.open.where(f.index != f.index[3], np.inf)), "invalid prices"),
        (lambda f: f.assign(volume=-1.0), "invalid volume"),
        (lambda f: f.assign(volume=np.inf), "invalid volume"),
        (lambda f: f.assign(high=f.close - 0.5), "OHLC"),  # high below close
        (lambda f: f.drop(columns="volume"), "OHLCV"),
    ],
)
def test_invalid_inputs_rejected(mutate, message):
    with pytest.raises(ValueError, match=message):
        calculate_indicators(mutate(bars(np.arange(100.0, 110.0))))


def test_nan_volume_allowed_and_nan_price_row_restarts_warmup():
    c = list(np.linspace(100, 120, 10))
    c[4] = np.nan
    frame = bars(c).assign(volume=np.nan)
    out = calculate_indicators(frame, TechnicalConfig(sma_period=3))
    # SMA(3): rows 2,3 valid; row 4 missing; rows 5,6 warm-up again; row 7 = mean(c5..c7)
    assert out.feature_status.iloc[4] == "MISSING_PRICE"
    assert np.isnan(out.sma.iloc[5]) and np.isnan(out.sma.iloc[6])
    assert out.sma.iloc[7] == pytest.approx(np.mean(c[5:8]))
    assert out.sma.iloc[3] == pytest.approx(np.mean(c[1:4]))


# ---------------------------------------------------------------- hand calculations


def test_sma_and_trailing_return_hand_values():
    out = calculate_indicators(bars([100.0, 110.0, 121.0, 133.1]), TechnicalConfig(sma_period=3))
    assert out.sma.iloc[2] == pytest.approx((100 + 110 + 121) / 3)  # 110.333...
    assert out.return_1.iloc[1] == pytest.approx(0.10)
    r2 = trailing_return(pd.Series([100.0, 110.0, 121.0]), 2)
    assert np.isnan(r2.iloc[1]) and r2.iloc[2] == pytest.approx(0.21)


def test_trailing_return_requires_all_intermediate_prices():
    r = trailing_return(pd.Series([100.0, np.nan, 121.0]), 2)
    assert np.isnan(r.iloc[2])
    with pytest.raises(ValueError):
        trailing_return(pd.Series([1.0, 2.0]), 0)


def test_smooth_seed_recursion_and_reset():
    # period 2, alpha .5: seed mean(1,2)=1.5; .5*3+.5*1.5=2.25; .5*4+.5*2.25=3.125
    out = smooth(pd.Series([1.0, 2.0, 3.0, 4.0]), 2, 0.5)
    assert np.isnan(out.iloc[0])
    assert out.iloc[1:].tolist() == pytest.approx([1.5, 2.25, 3.125])
    # missing value resets seed: [1,2,nan,4,5] -> idx3 nan (seed [4]), idx4 = mean(4,5)
    out = smooth(pd.Series([1.0, 2.0, np.nan, 4.0, 5.0]), 2, 0.5)
    assert np.isnan(out.iloc[2]) and np.isnan(out.iloc[3]) and out.iloc[4] == 4.5


def test_rsi_extremes_and_flat_bollinger_and_constant_atr():
    rising = calculate_indicators(bars(np.arange(100.0, 140.0)))
    assert rising.rsi.dropna().eq(100.0).all()  # no losses -> 100
    flat = calculate_indicators(bars([100.0] * 40))
    assert flat.rsi.dropna().eq(50.0).all()  # no gains/losses -> 50
    assert flat.bb_width.dropna().eq(0.0).all()  # zero dispersion
    # constant close, high-low = 2 -> every true range = 2 -> ATR = 2
    assert flat.atr.dropna().to_numpy() == pytest.approx(2.0)
    assert flat.volume_zscore.isna().all()  # zero volume std -> undefined, not inf


def test_indicator_outputs_are_finite_where_defined():
    out = calculate_indicators(random_walk())
    numeric = out.select_dtypes("number")
    assert not np.isinf(numeric.to_numpy()).any()


# ---------------------------------------------------------------- look-ahead bias


def test_every_indicator_is_prefix_invariant():
    """A value at session t computed on the full series must equal the value computed
    when the data ends at t. If it doesn't, the feature used future observations."""
    frame = random_walk()
    full = calculate_indicators(frame)
    columns = full.select_dtypes("number").columns
    assert len(columns) >= 60
    for t in range(30, len(frame), 9):
        prefix = calculate_indicators(frame.iloc[: t + 1]).iloc[-1]
        for col in columns:
            a, b = prefix[col], full[col].iloc[t]
            assert (pd.isna(a) and pd.isna(b)) or np.isclose(a, b, rtol=1e-9), (col, t)


def test_future_shock_does_not_change_past_features():
    frame = random_walk()
    base = calculate_indicators(frame)
    shocked = frame.copy()
    shocked.iloc[200:, :4] *= 3.0  # extreme future regime change
    after = calculate_indicators(shocked)
    pd.testing.assert_frame_equal(
        base.iloc[:200].select_dtypes("number"), after.iloc[:200].select_dtypes("number")
    )


def test_support_resistance_never_backdates_pivots():
    frame = random_walk(120, seed=3)
    zones = find_support_resistance(frame, radius=2, lookback=60)
    for t in range(10, 120, 11):
        prefix = find_support_resistance(frame.iloc[: t + 1], radius=2, lookback=60).iloc[-1]
        pd.testing.assert_series_equal(prefix, zones.iloc[t], check_names=False)
    # a pivot needs `radius` later sessions: nothing can be confirmed in the first 2r rows
    assert zones.iloc[:4].isna().all().all()


@pytest.mark.parametrize(
    "kw",
    [
        {"tolerance": 0},
        {"tolerance": 0.2},
        {"radius": 0},
        {"lookback": 4, "radius": 2},
    ],
)
def test_support_resistance_config_bounds(kw):
    with pytest.raises(ValueError):
        find_support_resistance(random_walk(30), **kw)


@pytest.mark.parametrize(
    "kw", [{"sma_period": 1}, {"macd_fast": 26, "macd_slow": 26}, {"bollinger_sigma": 0}]
)
def test_technical_config_bounds(kw):
    with pytest.raises(ValueError):
        TechnicalConfig(**kw)
