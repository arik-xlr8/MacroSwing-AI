"""Signal records and separately matured forward outcomes."""

from datetime import datetime, time
from hashlib import sha256
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from macroswing.patterns.rules import ResearchConfig, Rule, candidate_rules


def date_bound(value) -> str:
    return datetime.combine(
        pd.Timestamp(value).date(), time(23, 59, 59), ZoneInfo("Europe/Istanbul")
    ).isoformat()


def detect_reversal_events(
    series: pd.DataFrame,
    event_config: ResearchConfig | None = None,
    *,
    ticker: str,
    snapshot_id: str,
    source: str = "yahoo_finance",
    rules: list[Rule] | None = None,
) -> pd.DataFrame:
    """No forward outcomes are consulted. Observation/confirmation times are distinct."""
    rules = (
        rules
        if rules is not None
        else [
            r
            for r in candidate_rules(series, event_config or ResearchConfig())
            if r.family == "reversal"
        ]
    )
    records = []
    context = [
        "close",
        "rsi",
        "kama_slope",
        "supertrend_direction",
        "volume_zscore",
        "relative_20",
        "bb_width",
        "support_strength",
        "resistance_strength",
        "prior_support_level",
        "prior_resistance_level",
        "bb_lower",
        "bb_middle",
        "bb_upper",
        "atr",
        "macd",
        "macd_signal",
        "kama",
        "sma",
        "ema",
        "cloud_top",
        "cloud_bottom",
        "tenkan",
        "kijun",
    ]
    context_values = series[context].to_numpy(float)
    regimes = series.market_regime.to_numpy()
    dates = [str(d.date()) for d in series.index]
    bounds = [date_bound(d) for d in series.index]
    for rule in rules:
        prior_count = rule.mask.astype(int).rolling(252, min_periods=1).sum().shift(fill_value=0)
        for position in np.flatnonzero(rule.mask.to_numpy()):
            when = dates[position]
            observed = position - rule.observation_lag
            record = {
                "event_id": sha256(
                    f"{snapshot_id}|{ticker}|{rule.identifier}|{when}".encode()
                ).hexdigest(),
                "ticker": ticker,
                "pattern_id": rule.identifier,
                "family": rule.family,
                "session_position": int(position),
                "event_date": when,
                "observation_date": dates[observed],
                "observed_at": bounds[observed],
                "confirmation_at": bounds[position],
                "decision_not_before": bounds[position],
                "timestamp_basis": "conservative_session_date_bound_not_verified_publication",
                "historically_actionable": False,
                "research_mode": "EXPLORATORY_RETROSPECTIVE",
                "market_regime": regimes[position],
                "source": source,
                "snapshot_id": snapshot_id,
                "direction": rule.direction,
                "prior_comparable_events_252": int(prior_count.iloc[position]),
            }
            record.update(
                {
                    c: float(v) if np.isfinite(v) else None
                    for c, v in zip(context, context_values[position], strict=True)
                }
            )
            records.append(record)
    return pd.DataFrame(records)


def forward_outcomes(close: pd.Series, benchmark: pd.Series, horizon: int) -> pd.DataFrame:
    """h sessions on the declared grid; reject any missing bar across the whole span."""
    if horizon < 1 or not close.index.equals(benchmark.index):
        raise ValueError("positive horizon and identical session grids required")
    complete = close.notna().rolling(horizon + 1).sum().shift(-horizon).eq(horizon + 1)
    bench_complete = benchmark.notna().rolling(horizon + 1).sum().shift(-horizon).eq(horizon + 1)
    result = pd.DataFrame(index=close.index)
    result["forward_return"] = (close.shift(-horizon) / close - 1).where(complete)
    result["benchmark_return"] = (benchmark.shift(-horizon) / benchmark - 1).where(bench_complete)
    result["relative_return"] = result.forward_return - result.benchmark_return
    result["outcome_date"] = pd.Series(close.index, index=close.index).shift(-horizon)
    result["outcome_status"] = np.where(
        result.outcome_date.isna(),
        "RIGHT_CENSORED",
        np.where(
            ~complete,
            "MISSING_STOCK_SESSION",
            np.where(~bench_complete, "MISSING_BENCHMARK_SESSION", "AVAILABLE"),
        ),
    )
    return result


def calendar_outcome_mask(rule: Rule, index: pd.DatetimeIndex, horizon: int) -> pd.Series:
    """Exact named weekdays must not silently turn into different dates in shortened weeks."""
    allowed = pd.Series(True, index=index)
    if rule.identifier not in ("monday_weak_to_friday", "mtw_down_to_friday"):
        return allowed
    start_day = 0 if horizon == 4 else 2
    for k in range(horizon + 1):
        future = pd.Series(index, index=index).shift(-k)
        allowed &= future.dt.day_of_week.eq(start_day + k)
        allowed &= (future - pd.Series(index, index=index)).dt.days.eq(k)
    return allowed
