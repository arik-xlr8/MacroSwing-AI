"""Transparent nominal-TRY metrics and matching-date adjusted-price benchmarks."""

import numpy as np
import pandas as pd


def calculate_performance(
    curve: pd.DataFrame,
    trades: pd.DataFrame,
    *,
    initial_capital: float,
    annual_sessions=252,
    risk_free_annual=0.0,
) -> dict:
    if (
        not np.isfinite(initial_capital)
        or initial_capital <= 0
        or curve.empty
        or not np.isfinite(curve.equity).all()
        or (curve.equity <= 0).any()
    ):
        raise ValueError("positive capital and finite positive equity required")
    r = curve.equity.pct_change(fill_method=None)
    r.iloc[0] = curve.equity.iloc[0] / initial_capital - 1
    daily_rf = (1 + risk_free_annual) ** (1 / annual_sessions) - 1
    std = r.std(ddof=1)
    total = float(curve.equity.iloc[-1] / initial_capital - 1)
    years = (
        pd.Timestamp(curve.session.iloc[-1]) - pd.Timestamp(curve.session.iloc[0])
    ).days / 365.25
    peak = curve.equity.cummax().clip(lower=initial_capital)
    drawdown = curve.equity / peak - 1
    pnl = trades.net_pnl if len(trades) else pd.Series(dtype=float)
    returns = trades.net_return if len(trades) else pd.Series(dtype=float)
    wins, losses = pnl[pnl > 0], pnl[pnl < 0]
    downside = r[r < 0]
    return {
        "cumulative_return": total,
        "ending_capital": float(curve.equity.iloc[-1]),
        "annualized_return": float((1 + total) ** (1 / years) - 1) if years > 0 else None,
        "annualized_volatility": float(std * np.sqrt(annual_sessions)) if len(r) > 1 else None,
        "sharpe": float((r.mean() - daily_rf) / std * np.sqrt(annual_sessions))
        if pd.notna(std) and std > 1e-14
        else None,
        "maximum_drawdown": float(drawdown.min()),
        "win_rate": float((pnl > 0).mean()) if len(pnl) else None,
        "trades": len(pnl),
        "winning_trades": len(wins),
        "losing_trades": len(losses),
        "flat_trades": int(pnl.eq(0).sum()),
        "mean_trade_return": float(returns.mean()) if len(returns) else None,
        "median_trade_return": float(returns.median()) if len(returns) else None,
        "profit_factor": float(wins.sum() / -losses.sum()) if len(losses) else None,
        "average_holding_sessions": float(trades.holding_sessions.mean()) if len(trades) else None,
        "mean_exposure": float(curve.exposure.mean()),
        "exposed_session_fraction": float(curve.open_positions.gt(0).mean()),
        "commissions": float(curve.commission.sum()),
        "slippage_cost": float(curve.slippage_cost.sum()),
        "total_trading_cost": float(curve.commission.sum() + curve.slippage_cost.sum()),
        "worst_daily_return": float(r.min()),
        "trade_return_p05": float(returns.quantile(0.05)) if len(returns) else None,
        "downside_daily_rms": float(np.sqrt((downside**2).sum() / len(r))),
        "stale_valuation_sessions": int(curve.stale_marks.gt(0).sum()),
        "annual_sessions": annual_sessions,
        "risk_free_annual": risk_free_annual,
        "return_basis": "nominal_TRY_adjusted_price_proxy",
    }


def buy_and_hold(
    bars: dict, sessions, *, initial_capital=100000, commission_bps=10, slippage_bps=5
):
    """Equal initial cash per instrument, fixed fractional shares, no rebalance.

    Predeclared entry at first open and liquidation at last open. Missing endpoint
    opens make the benchmark unavailable; intermediate missing closes are flagged
    stale marks, never tradable filled prices.
    """
    index = pd.DatetimeIndex(sessions)
    if len(index) < 2 or not bars:
        return {"status": "NOT_EVALUABLE", "reason": "insufficient_benchmark_sessions"}
    if not np.isfinite(initial_capital) or initial_capital <= 0:
        raise ValueError("positive finite benchmark capital required")
    if any(not np.isfinite(v) or not 0 <= v <= 1000 for v in (commission_bps, slippage_bps)):
        raise ValueError("benchmark costs must be finite basis points between 0 and 1000")
    if index.has_duplicates or not index.is_monotonic_increasing:
        raise ValueError("ordered unique benchmark sessions required")
    c, s = commission_bps / 10000, slippage_bps / 10000
    held, cash, entry_fees, entry_slip = {}, 0.0, 0.0, 0.0
    for ticker, frame in sorted(bars.items()):
        f = frame.reindex(index)
        opening, closing = f.open.iloc[0], f.open.iloc[-1]
        if not (np.isfinite(opening) and opening > 0 and np.isfinite(closing) and closing > 0):
            return {"status": "NOT_EVALUABLE", "reason": f"{ticker}:missing_endpoint_open"}
        allocation = initial_capital / len(bars)
        quantity = allocation / (opening * (1 + s) * (1 + c))
        fee = quantity * opening * (1 + s) * c
        entry_fees += fee
        entry_slip += quantity * opening * s
        held[ticker] = [quantity, float(opening), f]
    rows = []
    for i, day in enumerate(index):
        fees, slip, stale = (entry_fees if i == 0 else 0), (entry_slip if i == 0 else 0), 0
        value = 0.0
        for ticker, position in held.items():
            quantity, mark, f = position
            if i == len(index) - 1:
                raw = f.open.iloc[i]
                proceeds = quantity * raw * (1 - s)
                fee = proceeds * c
                cash += proceeds - fee
                fees += fee
                slip += quantity * raw * s
            else:
                close = f.close.iloc[i]
                if np.isfinite(close) and close > 0:
                    position[1] = close
                else:
                    stale += 1
                value += quantity * position[1]
        equity = cash + value
        rows.append(
            {
                "session": str(day.date()),
                "cash": cash,
                "market_value": value,
                "equity": equity,
                "open_positions": len(held) if value else 0,
                "exposure": value / equity if equity else 0,
                "commission": fees,
                "slippage_cost": slip,
                "stale_marks": stale,
            }
        )
    curve = pd.DataFrame(rows)
    curve["drawdown"] = curve.equity / curve.equity.cummax().clip(lower=initial_capital) - 1
    curve["daily_return"] = curve.equity.pct_change(fill_method=None)
    curve.loc[0, "daily_return"] = curve.equity.iloc[0] / initial_capital - 1
    return {
        "status": "EXECUTED_WITH_WARNINGS" if curve.stale_marks.any() else "EXECUTED_EXPLORATORY",
        "curve": curve,
        "metrics": calculate_performance(curve, pd.DataFrame(), initial_capital=initial_capital),
        "convention": "first_open_to_last_open_fixed_shares_same_costs;not_exposure_matched",
    }


def period_returns(curve, frequency):
    if frequency not in ("M", "Y"):
        raise ValueError("monthly or annual frequency required")
    frame = curve[["session", "daily_return"]].copy()
    frame["period"] = pd.to_datetime(frame.session).dt.to_period(frequency).astype(str)
    return (
        frame.groupby("period")
        .daily_return.agg(lambda x: float((1 + x).prod() - 1))
        .reset_index(name="return")
    )
