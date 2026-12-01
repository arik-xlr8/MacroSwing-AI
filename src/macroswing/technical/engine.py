"""Causal technical features on an explicit session grid; no implicit gap filling."""

import numpy as np
import pandas as pd
from pydantic import Field, model_validator

from macroswing.core.contracts import Contract


class TechnicalConfig(Contract):
    sma_period: int = 20
    trend_period: int = 60
    ema_period: int = 20
    rsi_period: int = 14
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9
    bollinger_period: int = 20
    bollinger_sigma: float = Field(2.0, gt=0)
    atr_period: int = 14
    kama_period: int = 10
    kama_fast: int = 2
    kama_slow: int = 30
    supertrend_multiplier: float = Field(3.0, gt=0)
    ichimoku_fast: int = 9
    ichimoku_base: int = 26
    ichimoku_span: int = 52
    ichimoku_displacement: int = 26
    pivot_radius: int = 2
    support_lookback: int = 120
    zone_tolerance: float = Field(0.01, gt=0, lt=0.2)
    volume_period: int = 20
    volatility_period: int = 20
    high_volatility: float = Field(0.35, gt=0)

    @model_validator(mode="after")
    def valid_periods(self):
        for name, value in self.model_dump().items():
            if isinstance(value, int) and value < 2:
                raise ValueError(f"{name} must be >= 2")
        if self.macd_fast >= self.macd_slow or self.kama_fast >= self.kama_slow:
            raise ValueError("fast period must precede slow period")
        return self


def smooth(values: pd.Series, period: int, alpha: float) -> pd.Series:
    """SMA-seeded recursion; missing observations reset both seed and state."""
    out = np.full(len(values), np.nan)
    seed, previous = [], np.nan
    for i, value in enumerate(values.to_numpy(dtype=float)):
        if not np.isfinite(value):
            seed, previous = [], np.nan
        elif np.isnan(previous):
            seed.append(value)
            if len(seed) == period:
                previous = out[i] = float(np.mean(seed))
        else:
            previous = out[i] = alpha * value + (1 - alpha) * previous
    return pd.Series(out, index=values.index)


def trailing_return(close: pd.Series, horizon: int) -> pd.Series:
    if horizon < 1:
        raise ValueError("positive session horizon required")
    complete = close.rolling(horizon + 1).count().eq(horizon + 1)
    return (close / close.shift(horizon) - 1).where(complete)


def completed_week_returns(close: pd.Series, closed_dates: set[str]) -> pd.Series:
    """Only the last scheduled session of a week publishes its completed return.

    Uses the known calendar, never future prices. Missing observations in the current
    week or a missing previous week-end close invalidate the return.
    """
    index = close.index
    schedule = pd.bdate_range(index[0], index[-1] + pd.Timedelta(days=7))
    schedule = schedule[~schedule.strftime("%Y-%m-%d").isin(closed_dates)]
    weeks = schedule.to_period("W-FRI")
    ends = schedule[:-1][weeks[:-1] != weeks[1:]]
    ends = ends.intersection(index)
    complete = close.notna().groupby(index.to_period("W-FRI")).transform("all")
    weekly = close.reindex(ends).pct_change(fill_method=None).where(complete.reindex(ends))
    return weekly.reindex(index)


def find_support_resistance(
    ohlcv: pd.DataFrame, tolerance: float = 0.01, radius: int = 2, lookback: int = 120
) -> pd.DataFrame:
    """Cluster only pivots confirmed radius sessions later; never backdate levels."""
    if not 0 < tolerance < 0.2 or radius < 1 or lookback < 2 * radius + 1:
        raise ValueError("invalid pivot configuration")
    columns = [
        f"{side}_{field}"
        for side in ("support", "resistance")
        for field in ("level", "touches", "age", "volume_weight", "strength")
    ]
    result = np.full((len(ohlcv), len(columns)), np.nan)
    low, high, close = (ohlcv[c].to_numpy(float) for c in ("low", "high", "close"))
    volume = ohlcv.volume.to_numpy(float)
    pivots = {"support": [], "resistance": []}
    for t in range(len(ohlcv)):
        if not np.isfinite(close[t]):
            pivots = {"support": [], "resistance": []}
            continue
        for offset, (side, values) in enumerate((("support", low), ("resistance", high))):
            center = t - radius
            if center >= radius:
                window = values[center - radius : t + 1]
                if np.isfinite(window).all():
                    extreme = min(window) if side == "support" else max(window)
                    if values[center] == extreme and np.count_nonzero(window == extreme) == 1:
                        pivots[side].append((values[center], center, volume[center]))
            pivots[side] = [p for p in pivots[side] if t - p[1] <= lookback]
            groups = []
            for pivot in sorted(pivots[side]):
                if (
                    groups
                    and abs(pivot[0] / (sum(p[0] for p in groups[-1]) / len(groups[-1])) - 1)
                    <= tolerance
                ):
                    groups[-1].append(pivot)
                else:
                    groups.append([pivot])
            candidates = []
            for group in groups:
                level = float(sum(p[0] for p in group) / len(group))
                if (side == "support" and level <= close[t]) or (
                    side == "resistance" and level >= close[t]
                ):
                    candidates.append((abs(level / close[t] - 1), level, group))
            if candidates:
                _, level, group = min(candidates, key=lambda x: x[0])
                age = t - max(p[1] for p in group)
                vols = [p[2] for p in group if np.isfinite(p[2])]
                result[t, offset * 5 : offset * 5 + 5] = [
                    level,
                    len(group),
                    age,
                    sum(vols) if vols else np.nan,
                    sum(1 / (1 + t - p[1]) for p in group),
                ]
    return pd.DataFrame(result, index=ohlcv.index, columns=columns)


def _segment_features(frame: pd.DataFrame, c: TechnicalConfig) -> pd.DataFrame:
    out = frame.copy()
    close, high, low = out.close, out.high, out.low
    out["sma"] = close.rolling(c.sma_period).mean()
    out["trend_sma"] = close.rolling(c.trend_period).mean()
    out["ema"] = smooth(close, c.ema_period, 2 / (c.ema_period + 1))
    delta = close.diff()
    gain = smooth(delta.clip(lower=0), c.rsi_period, 1 / c.rsi_period)
    loss = smooth(-delta.clip(upper=0), c.rsi_period, 1 / c.rsi_period)
    out["rsi"] = 100 - 100 / (1 + gain / loss.replace(0, np.nan))
    out.loc[loss.eq(0) & gain.gt(0), "rsi"] = 100.0
    out.loc[loss.eq(0) & gain.eq(0), "rsi"] = 50.0
    out["macd"] = smooth(close, c.macd_fast, 2 / (c.macd_fast + 1)) - smooth(
        close, c.macd_slow, 2 / (c.macd_slow + 1)
    )
    out["macd_signal"] = smooth(out.macd, c.macd_signal, 2 / (c.macd_signal + 1))
    out["macd_histogram"] = out.macd - out.macd_signal
    out["bb_middle"] = close.rolling(c.bollinger_period).mean()
    deviation = close.rolling(c.bollinger_period).std(ddof=0) * c.bollinger_sigma
    out["bb_lower"], out["bb_upper"] = out.bb_middle - deviation, out.bb_middle + deviation
    out["bb_width"] = (out.bb_upper - out.bb_lower) / out.bb_middle
    tr = pd.concat(
        [high - low, (high - close.shift()).abs(), (low - close.shift()).abs()], axis=1
    ).max(axis=1)
    tr.iloc[0] = np.nan  # Wilder seed uses true ranges with a preceding close.
    out["atr"] = smooth(tr, c.atr_period, 1 / c.atr_period)
    efficiency = close.diff(c.kama_period).abs() / delta.abs().rolling(c.kama_period).sum().replace(
        0, np.nan
    )
    efficiency = efficiency.mask(delta.abs().rolling(c.kama_period).sum().eq(0), 0)
    sc = (efficiency * (2 / (c.kama_fast + 1) - 2 / (c.kama_slow + 1)) + 2 / (c.kama_slow + 1)) ** 2
    kama = np.full(len(out), np.nan)
    for i in range(c.kama_period, len(out)):
        previous = close.iloc[i - 1] if i == c.kama_period else kama[i - 1]
        kama[i] = previous + sc.iloc[i] * (close.iloc[i] - previous)
    out["kama"] = kama
    upper = ((high + low) / 2 + c.supertrend_multiplier * out.atr).to_numpy(copy=True)
    lower = ((high + low) / 2 - c.supertrend_multiplier * out.atr).to_numpy(copy=True)
    trend, line = np.full(len(out), np.nan), np.full(len(out), np.nan)
    prices = close.to_numpy()
    for i in range(c.atr_period, len(out)):
        if i == c.atr_period:
            trend[i] = 1 if prices[i] >= (high.iloc[i] + low.iloc[i]) / 2 else -1
        else:
            if not (upper[i] < upper[i - 1] or prices[i - 1] > upper[i - 1]):
                upper[i] = upper[i - 1]
            if not (lower[i] > lower[i - 1] or prices[i - 1] < lower[i - 1]):
                lower[i] = lower[i - 1]
            trend[i] = (
                (-1 if prices[i] < lower[i] else 1)
                if trend[i - 1] == 1
                else (1 if prices[i] > upper[i] else -1)
            )
        line[i] = lower[i] if trend[i] == 1 else upper[i]
    out["supertrend"], out["supertrend_direction"] = line, trend

    def midpoint(n):
        return (high.rolling(n).max() + low.rolling(n).min()) / 2

    out["tenkan"], out["kijun"] = midpoint(c.ichimoku_fast), midpoint(c.ichimoku_base)
    # Today's displayed cloud was computed in the past. No negative/chikou shift in features.
    out["cloud_a"] = ((out.tenkan + out.kijun) / 2).shift(c.ichimoku_displacement)
    out["cloud_b"] = midpoint(c.ichimoku_span).shift(c.ichimoku_displacement)
    out["cloud_top"] = out[["cloud_a", "cloud_b"]].max(axis=1, skipna=False)
    out["cloud_bottom"] = out[["cloud_a", "cloud_b"]].min(axis=1, skipna=False)
    out["tenkan_kijun_distance"] = out.tenkan / out.kijun - 1
    for horizon in (1, 5, 10, 20, 60, 120):
        out[f"return_{horizon}"] = trailing_return(close, horizon)
    out["weekly_return_5_sessions"] = out.return_5
    out["rolling_volatility"] = out.return_1.rolling(c.volatility_period).std(ddof=1) * np.sqrt(252)
    vol_mean = out.volume.rolling(c.volume_period).mean()
    vol_std = out.volume.rolling(c.volume_period).std(ddof=0)
    out["volume_zscore"] = (out.volume - vol_mean) / vol_std.replace(0, np.nan)
    out["drawdown_120"] = close / close.rolling(120).max() - 1
    out["prior_high_20"] = high.rolling(20).max().shift(1)
    out["prior_range_20"] = (high.rolling(20).max() / low.rolling(20).min() - 1).shift(1)
    zones = find_support_resistance(out, c.zone_tolerance, c.pivot_radius, c.support_lookback)
    out = pd.concat([out, zones], axis=1)
    out["prior_support_level"] = out.support_level.shift()
    out["prior_resistance_level"] = out.resistance_level.shift()
    for name in (
        "sma",
        "ema",
        "kama",
        "bb_lower",
        "bb_middle",
        "bb_upper",
        "support_level",
        "resistance_level",
        "cloud_top",
        "cloud_bottom",
    ):
        out[f"distance_{name}"] = close / out[name].replace(0, np.nan) - 1
    for name in ("sma", "ema", "kama"):
        out[f"{name}_slope"] = out[name].pct_change(fill_method=None)
        out[f"{name}_direction"] = np.sign(out[f"{name}_slope"])
    out["trend_up"] = (close > out.trend_sma).where(out.trend_sma.notna())
    return out


def calculate_indicators(
    series: pd.DataFrame, config: TechnicalConfig | None = None
) -> pd.DataFrame:
    """Input OHLC must share one adjusted basis; caller records its provenance."""
    config = config or TechnicalConfig()
    if not {"open", "high", "low", "close", "volume"} <= set(series):
        raise ValueError("OHLCV columns required; missing volume may be NaN")
    if not series.index.is_unique or not series.index.is_monotonic_increasing:
        raise ValueError("unique chronological session index required")
    prices = series[["open", "high", "low", "close"]]
    if np.isinf(series.volume.to_numpy(float)).any() or series.volume.lt(0).any():
        raise ValueError("invalid volume")
    if np.isinf(prices.to_numpy()).any() or (prices <= 0).any().any():
        raise ValueError("invalid prices")
    if ((series.high < prices.max(axis=1)) | (series.low > prices.min(axis=1))).any():
        raise ValueError("invalid OHLC relationships")
    valid = prices.notna().all(axis=1)
    groups = valid.ne(valid.shift()).cumsum()
    parts = [
        _segment_features(series.loc[index], config)
        for _, index in series[valid].groupby(groups[valid]).groups.items()
    ]
    if not parts:
        raise ValueError("no complete price observations")
    out = pd.concat(parts).reindex(series.index)
    out["price_available"] = valid
    out["feature_status"] = np.where(
        ~valid,
        "MISSING_PRICE",
        np.where(out.cloud_top.isna(), "PARTIAL_WARMUP", "AVAILABLE_RETROSPECTIVE"),
    )
    return out


def market_regime(features: pd.DataFrame, config: TechnicalConfig) -> pd.Series:
    known = features.trend_sma.notna() & features.rolling_volatility.notna()
    direction = np.where(features.close > features.trend_sma, "UP", "DOWN")
    vol = np.where(features.rolling_volatility > config.high_volatility, "HIGH_VOL", "LOW_VOL")
    return pd.Series(
        np.where(known, np.char.add(np.char.add(direction, "_"), vol), "UNKNOWN"),
        index=features.index,
        name="market_regime",
    )
