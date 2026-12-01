"""Date-aligned peer research; membership history remains unverified."""

import numpy as np
import pandas as pd

from macroswing.patterns.rules import ResearchConfig, Rule
from macroswing.technical.engine import trailing_return
from macroswing.technical.events import forward_outcomes


def peer_features(
    ticker: str, closes: pd.DataFrame, peers: list[str], minimum: int = 2, horizon: int = 20
) -> pd.DataFrame:
    if minimum < 2 or ticker not in closes:
        raise ValueError("subject and at least two other peers required")
    others = sorted(set(peers) - {ticker})
    available = [p for p in others if p in closes]
    returns = closes[available].apply(lambda s: trailing_return(s, horizon))
    count = returns.notna().sum(axis=1)
    median = returns.median(axis=1).where(count >= minimum)
    own = trailing_return(closes[ticker], horizon)
    return pd.DataFrame(
        {
            "peer_count": count,
            "peer_median_return": median,
            "stock_return": own,
            "lag_score": own - median,
            "sector_status": np.where(
                (count >= minimum) & own.notna(),
                "EXPLORATORY_PEER_COMPARISON",
                "INSUFFICIENT_SECTOR_EVIDENCE",
            ),
        }
    )


def peer_forward_outcomes(
    ticker: str,
    closes: pd.DataFrame,
    peers: list[str],
    horizon: int,
    minimum: int = 2,
    lookback: int = 20,
) -> pd.DataFrame:
    """Freeze peer identity at signal time; missing future peer bars censor the outcome.

    Eligibility uses trailing observations, never future survivorship. Future missingness
    cannot cause replacement with better-observed peers or a smaller selected subset.
    """
    others = sorted((set(peers) & set(closes)) - {ticker})
    eligible = closes[others].apply(lambda s: trailing_return(s, lookback)).notna()
    future = pd.DataFrame(
        {p: forward_outcomes(closes[p], closes[p], horizon).forward_return for p in others},
        index=closes.index,
    )
    count = eligible.sum(axis=1)
    complete = (future.notna() | ~eligible).all(axis=1) & (count >= minimum)
    median = future.where(eligible).median(axis=1).where(complete)
    result = forward_outcomes(closes[ticker], closes[ticker], horizon)
    result["benchmark_return"] = median
    result["relative_return"] = result.forward_return - median
    result.loc[result.outcome_status.eq("AVAILABLE") & median.isna(), "outcome_status"] = (
        "MISSING_PEER_OUTCOME"
    )
    result["peer_count_at_signal"] = count
    return result


def sector_rules(features: pd.DataFrame, config: ResearchConfig) -> list[Rule]:
    valid = features.lag_score.notna() & features.peer_median_return.notna()
    lag = (
        valid
        & (features.lag_score < config.lag_threshold)
        & (features.peer_median_return > config.strong_sector_return)
    )
    horizons = (5, 10, 20, 60, 120)
    return [
        Rule(
            "sector_simple_laggard",
            "20-session lag below -5pp in peer sector above +5%",
            "sector",
            1,
            lag,
            valid,
            horizons,
        ),
        Rule(
            "sector_stabilized_laggard",
            "Simple laggard with positive KAMA slope and close above SMA",
            "sector",
            1,
            lag & features.kama_slope.gt(0) & features.close.gt(features.sma),
            valid & features.kama_slope.notna() & features.sma.notna(),
            horizons,
        ),
    ]


def rank_sector_relative_strength(
    closes: pd.DataFrame, peers: list[str], *, as_of: str, horizon: int = 20, minimum: int = 2
) -> pd.DataFrame:
    """Ranks only sufficient groups, computed through as_of; no forward data required."""
    closes = closes.loc[:as_of]
    if closes.empty:
        raise ValueError("no observations on or before as_of")
    rows = []
    for ticker in sorted(set(peers) & set(closes)):
        item = peer_features(ticker, closes, peers, minimum, horizon).iloc[-1].to_dict()
        rows.append(
            {
                "ticker": ticker,
                "as_of": str(closes.index[-1].date()),
                **item,
                "structural_vs_temporary": "PENDING_FUNDAMENTAL_AND_MACRO_VERIFICATION",
            }
        )
    result = pd.DataFrame(rows)
    if not result.empty:
        result["relative_strength_rank"] = result.lag_score.rank(ascending=False, method="min")
    return result
