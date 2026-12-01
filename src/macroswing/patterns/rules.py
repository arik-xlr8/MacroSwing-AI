"""Finite predeclared hypotheses. Masks consume causal features, never future outcomes."""

from dataclasses import dataclass

import pandas as pd
from pydantic import Field

from macroswing.core.contracts import Contract


class ResearchConfig(Contract):
    minimum_events: int = Field(20, ge=5)
    minimum_blocks: int = Field(8, ge=4)
    bootstrap_repetitions: int = Field(499, ge=99)
    seed: int = 481
    fdr_alpha: float = Field(0.10, gt=0, lt=0.5)
    minimum_other_peers: int = Field(2, ge=2)
    large_return: float = Field(0.03, gt=0)
    oversold_rsi: float = Field(35.0, gt=0, lt=100)
    lag_threshold: float = Field(-0.05, lt=0)
    strong_sector_return: float = Field(0.05, gt=0)
    substantial_drawdown: float = Field(-0.25, gt=-1, lt=0)
    consolidation_width: float = Field(0.12, gt=0)
    minimum_block_sessions: int = Field(20, ge=2)


@dataclass
class Rule:
    identifier: str
    description: str
    family: str
    direction: int
    mask: pd.Series
    eligible: pd.Series
    horizons: tuple[int, ...] = (1, 3, 5, 10, 20, 60, 120)
    observation_lag: int = 0

    def specification(self) -> dict:
        return {
            "pattern_id": self.identifier,
            "description": self.description,
            "family": self.family,
            "direction": self.direction,
            "horizons": list(self.horizons),
            "observation_lag": self.observation_lag,
        }


def cross_up(left, right):
    return left.gt(right) & left.shift().le(right.shift())


def cross_down(left, right):
    return left.lt(right) & left.shift().ge(right.shift())


def candidate_rules(f: pd.DataFrame, cfg: ResearchConfig) -> list[Rule]:
    rules = []

    def add(name, description, mask, columns, direction=1, family="reversal", horizons=None, lag=0):
        eligible = f[list(columns)].notna().all(axis=1) & f.price_available
        # Every rule with previous-state comparisons also requires the previous required features.
        if lag:
            for k in range(1, lag + 2):
                eligible &= f[list(columns)].shift(k).notna().all(axis=1)
        rule = Rule(
            name,
            description,
            family,
            direction,
            mask.fillna(False) & eligible,
            eligible,
            observation_lag=lag,
        )
        if horizons is not None:
            rule.horizons = horizons
        rules.append(rule)
        return rule.mask

    lower = add(
        "bb_lower_touch",
        "Lower Bollinger touch; subsequent upward outcome",
        f.low <= f.bb_lower,
        ["bb_lower"],
    )
    add(
        "bb_upper_touch",
        "Upper Bollinger touch; subsequent downward outcome",
        f.high >= f.bb_upper,
        ["bb_upper"],
        -1,
    )
    middle_touch = f.low.le(f.bb_middle) & f.high.ge(f.bb_middle)
    add(
        "bb_middle_from_above",
        "Middle band test from above; upward continuation",
        middle_touch & f.close.shift().gt(f.bb_middle.shift()),
        ["bb_middle"],
    )
    add(
        "bb_middle_from_below",
        "Middle band test from below; downward rejection",
        middle_touch & f.close.shift().lt(f.bb_middle.shift()),
        ["bb_middle"],
        -1,
    )
    trough = add(
        "rsi_confirmed_trough",
        "RSI trough at t-1 confirmed by rising RSI at t",
        f.rsi.shift().lt(f.rsi.shift(2)) & f.rsi.gt(f.rsi.shift()),
        ["rsi"],
        lag=1,
    )
    add(
        "rsi_confirmed_peak",
        "RSI peak at t-1 confirmed by falling RSI at t",
        f.rsi.shift().gt(f.rsi.shift(2)) & f.rsi.lt(f.rsi.shift()),
        ["rsi"],
        -1,
        lag=1,
    )
    bullish_flip = add(
        "supertrend_up",
        "Supertrend changes from bearish to bullish",
        f.supertrend_direction.eq(1) & f.supertrend_direction.shift().eq(-1),
        ["supertrend_direction"],
    )
    add(
        "supertrend_down",
        "Supertrend changes from bullish to bearish",
        f.supertrend_direction.eq(-1) & f.supertrend_direction.shift().eq(1),
        ["supertrend_direction"],
        -1,
    )
    add(
        "kama_slope_up",
        "KAMA slope becomes positive",
        f.kama_slope.gt(0) & f.kama_slope.shift().le(0),
        ["kama_slope"],
    )
    add(
        "kama_slope_down",
        "KAMA slope becomes negative",
        f.kama_slope.lt(0) & f.kama_slope.shift().ge(0),
        ["kama_slope"],
        -1,
    )
    kama_up = add("kama_cross_up", "Price crosses above KAMA", cross_up(f.close, f.kama), ["kama"])
    add("kama_cross_down", "Price crosses below KAMA", cross_down(f.close, f.kama), ["kama"], -1)
    cloud_up = add(
        "cloud_breakout_up",
        "Close breaks above the causally displayed cloud",
        cross_up(f.close, f.cloud_top),
        ["cloud_top", "cloud_bottom"],
    )
    add(
        "cloud_breakout_down",
        "Close breaks below the causally displayed cloud",
        cross_down(f.close, f.cloud_bottom),
        ["cloud_top", "cloud_bottom"],
        -1,
    )
    add(
        "cloud_rejection_top",
        "High tests cloud top but close remains below it",
        f.high.ge(f.cloud_top) & f.close.lt(f.cloud_top) & f.close.shift().lt(f.cloud_top.shift()),
        ["cloud_top", "cloud_bottom"],
        -1,
    )
    add(
        "cloud_rejection_bottom",
        "Low tests cloud bottom but close remains above it",
        f.low.le(f.cloud_bottom)
        & f.close.gt(f.cloud_bottom)
        & f.close.shift().gt(f.cloud_bottom.shift()),
        ["cloud_top", "cloud_bottom"],
    )
    inside = f.close.between(f.cloud_bottom, f.cloud_top)
    add(
        "cloud_return_from_above",
        "Close returns into cloud from above",
        inside & f.close.shift().gt(f.cloud_top.shift()),
        ["cloud_top", "cloud_bottom"],
        -1,
    )
    add(
        "cloud_return_from_below",
        "Close returns into cloud from below",
        inside & f.close.shift().lt(f.cloud_bottom.shift()),
        ["cloud_top", "cloud_bottom"],
    )
    add(
        "tenkan_cross_up",
        "Tenkan crosses above Kijun",
        cross_up(f.tenkan, f.kijun),
        ["tenkan", "kijun"],
    )
    add(
        "tenkan_cross_down",
        "Tenkan crosses below Kijun",
        cross_down(f.tenkan, f.kijun),
        ["tenkan", "kijun"],
        -1,
    )
    support = f.prior_support_level
    resistance = f.prior_resistance_level
    support_touch = add(
        "support_touch",
        "Price overlaps prior confirmed support zone",
        f.low.le(support * 1.01) & f.high.ge(support * 0.99),
        ["prior_support_level"],
    )
    add(
        "resistance_touch",
        "Price overlaps prior confirmed resistance zone",
        f.high.ge(resistance * 0.99) & f.low.le(resistance * 1.01),
        ["prior_resistance_level"],
        -1,
    )

    weekday = pd.Series(f.index.day_of_week, index=f.index)
    add(
        "monday_weak_to_friday",
        "Negative Monday close to Friday close in a full five-session week",
        weekday.eq(0) & f.return_1.lt(0),
        ["return_1"],
        family="calendar",
        horizons=(4,),
    )
    add(
        "three_down_rebound",
        "Three consecutive negative session returns",
        f.return_1.lt(0) & f.return_1.shift().lt(0) & f.return_1.shift(2).lt(0),
        ["return_1"],
        family="calendar",
    )
    exact_mtw = weekday.eq(2) & weekday.shift().eq(1) & weekday.shift(2).eq(0)
    add(
        "mtw_down_to_friday",
        "Negative Monday Tuesday Wednesday; subsequent Thursday-Friday outcome",
        exact_mtw & f.return_1.lt(0) & f.return_1.shift().lt(0) & f.return_1.shift(2).lt(0),
        ["return_1"],
        family="calendar",
        horizons=(2,),
    )
    add(
        "large_down_rebound",
        "Large negative daily return followed by upward mean reversion",
        f.return_1.le(-cfg.large_return),
        ["return_1"],
        family="calendar",
    )
    add(
        "large_up_continuation",
        "Large positive daily return followed by continuation",
        f.return_1.ge(cfg.large_return),
        ["return_1"],
        family="calendar",
    )
    add(
        "large_up_reversal",
        "Large positive daily return followed by downward reversal",
        f.return_1.ge(cfg.large_return),
        ["return_1"],
        -1,
        "calendar",
    )
    add(
        "friday_continuation",
        "Positive Friday followed by upward continuation",
        weekday.eq(4) & f.return_1.gt(0),
        ["return_1"],
        family="calendar",
    )
    add(
        "friday_reversal",
        "Positive Friday followed by downward reversal",
        weekday.eq(4) & f.return_1.gt(0),
        ["return_1"],
        -1,
        "calendar",
    )
    add(
        "down_in_up_market",
        "Large negative stock day while XU100 trend is up",
        f.return_1.le(-cfg.large_return) & f.market_regime.str.startswith("UP"),
        ["return_1", "benchmark_trend"],
        family="calendar",
    )

    add(
        "lower_band_low_rsi",
        "Lower band touch plus RSI below configured oversold threshold",
        lower & f.rsi.lt(cfg.oversold_rsi),
        ["bb_lower", "rsi"],
        family="combined",
    )
    add(
        "lower_band_trough_kama",
        "Lower-band touch yesterday plus confirmed trough and improving KAMA today",
        lower.shift(fill_value=False) & trough & f.kama_slope.gt(0),
        ["bb_lower", "rsi", "kama_slope"],
        family="combined",
    )
    add(
        "supertrend_volume",
        "Bullish Supertrend flip with positive volume z-score",
        bullish_flip & f.volume_zscore.gt(0),
        ["supertrend_direction", "volume_zscore"],
        family="combined",
    )
    add(
        "kama_relative_recovery",
        "KAMA up-cross with improving 20-session relative strength",
        kama_up & f.relative_20.diff().gt(0),
        ["kama", "relative_20"],
        family="combined",
    )
    add(
        "support_oversold",
        "Confirmed support touch with low RSI",
        support_touch & f.rsi.lt(cfg.oversold_rsi),
        ["prior_support_level", "rsi"],
        family="combined",
    )
    add(
        "cloud_positive_market",
        "Cloud up-breakout while XU100 trend is up",
        cloud_up & f.market_regime.str.startswith("UP"),
        ["cloud_top", "cloud_bottom", "benchmark_trend"],
        family="combined",
    )
    persistent = f.close.gt(f.trend_sma).rolling(10).sum().eq(10) & f.trend_sma.notna()
    add(
        "persistent_relative_trend",
        "Ten sessions above trend average and positive 60-session relative return",
        persistent & f.relative_60.gt(0),
        ["trend_sma", "relative_60"],
        family="combined",
    )
    long_horizons = (20, 60, 120)
    add(
        "underperformance_recovery",
        "Negative 60-session relative performance plus upward KAMA cross",
        f.relative_60.lt(cfg.lag_threshold) & kama_up,
        ["relative_60", "kama"],
        family="medium_long",
        horizons=long_horizons,
    )
    add(
        "momentum_persistence",
        "Positive 60/120-session momentum with rising trend",
        f.return_60.gt(0) & f.return_120.gt(0) & f.sma_slope.gt(0),
        ["return_60", "return_120", "sma_slope"],
        family="medium_long",
        horizons=long_horizons,
    )
    add(
        "drawdown_recovery",
        "Substantial trailing drawdown plus price crossing above SMA",
        f.drawdown_120.le(cfg.substantial_drawdown) & cross_up(f.close, f.sma),
        ["drawdown_120", "sma"],
        family="medium_long",
        horizons=long_horizons,
    )
    add(
        "consolidation_breakout",
        "Break above prior 20-session high after narrow 20-session range",
        f.prior_range_20.le(cfg.consolidation_width) & f.close.gt(f.prior_high_20),
        ["prior_range_20", "prior_high_20"],
        family="medium_long",
        horizons=long_horizons,
    )
    bearish = f.close.lt(f.trend_sma).rolling(20).sum().shift().ge(15)
    add(
        "extended_bear_recovery",
        "SMA up-cross after at least 15 of 20 sessions below trend average",
        bearish & cross_up(f.close, f.sma),
        ["trend_sma", "sma"],
        family="medium_long",
        horizons=long_horizons,
    )
    add(
        "trend_market_agreement",
        "Stock KAMA up-cross with positive momentum and upward market trend",
        kama_up & f.return_20.gt(0) & f.market_regime.str.startswith("UP"),
        ["kama", "return_20", "benchmark_trend"],
        family="medium_long",
        horizons=long_horizons,
    )
    return rules


def test_weekday_pattern(
    series: pd.DataFrame, pattern: str, period=None, config: ResearchConfig | None = None
) -> Rule:
    """Deterministic calendar-mask service; stats are supplied by the research evaluator."""
    candidates = candidate_rules(series, config or ResearchConfig())
    for rule in candidates:
        if rule.family == "calendar" and rule.identifier == pattern:
            if period:
                inside = rule.mask.index.to_series().between(
                    pd.Timestamp(period[0]), pd.Timestamp(period[1])
                )
                rule.mask &= inside
                rule.eligible &= inside
            return rule
    raise ValueError("unknown calendar hypothesis")
