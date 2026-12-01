"""Long-only next-open accounting on explicit sessions. No order or broker interfaces."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from macroswing.strategies.specification import StrategySpec, strategy_signals


def session_stamp(value):
    """Session-date start bound; not an asserted historical exchange opening clock."""
    return pd.Timestamp(value).normalize().tz_localize("Europe/Istanbul").isoformat()


def check_data_quality(spec: StrategySpec, bars: dict, metadata: dict) -> dict:
    blocks, warnings = [], []
    reference = None
    for ticker in spec.universe:
        meta = metadata.get(ticker, {})
        if ticker == "CCOLA" or meta.get("quality_status") not in ("PASS", "PASS_WITH_WARNINGS"):
            blocks.append(f"{ticker}:blocked_or_unknown_source_quality")
        if ticker not in bars:
            blocks.append(f"{ticker}:missing_prices")
            continue
        frame = bars[ticker]
        if (
            not isinstance(frame.index, pd.DatetimeIndex)
            or frame.index.has_duplicates
            or not frame.index.is_monotonic_increasing
        ):
            blocks.append(f"{ticker}:invalid_session_grid")
        if not {"open", "close"} <= set(frame):
            blocks.append(f"{ticker}:missing_open_close")
        if reference is not None and not frame.index.equals(reference):
            blocks.append(f"{ticker}:incompatible_session_grid")
        reference = frame.index
        if meta.get("ticker") != ticker or meta.get("price_basis") != spec.price_basis:
            blocks.append(f"{ticker}:identity_or_price_basis_mismatch")
        if not meta.get("source_snapshot"):
            blocks.append(f"{ticker}:missing_provenance")
        if meta.get("historical_vintage_verified") is not True:
            warnings.append(f"{ticker}:historical_vintage_unverified")
            if spec.research_mode == "STRICT":
                blocks.append(f"{ticker}:strict_historical_vintage_block")
    return {
        "status": "HARD_BLOCK" if blocks else "PASS_WITH_WARNINGS",
        "blocks": blocks,
        "warnings": warnings
        + ["adjusted_price_execution_proxy", "nominal_TRY", "no_capacity_or_limit_order_model"],
    }


@dataclass
class Position:
    ticker: str
    quantity: float
    entry_position: int
    due_position: int
    signal_position: int
    raw_entry: float
    entry_fill: float
    entry_fee: float
    entry_cash: float
    last_mark: float


def simulate(
    spec: StrategySpec,
    bars: dict,
    signals: pd.DataFrame,
    *,
    start: str,
    end: str,
    stage="test",
    purge_sessions=120,
) -> dict:
    """Accounting kernel. Caller supplies already-validated causal signal masks.

    Entry budget is set using equity at the preceding close. Entries canceled on a
    missing next open are not retried. Due exits defer until an observed valid open.
    Missing closes use the last mark solely for valuation and are explicitly flagged.
    """
    if stage not in ("discovery", "validation", "test"):
        raise ValueError("unknown chronological stage")
    index = signals.index
    if (
        not isinstance(index, pd.DatetimeIndex)
        or index.has_duplicates
        or not index.is_monotonic_increasing
    ):
        raise ValueError("ordered unique sessions required")
    if set(signals.columns) != set(spec.universe):
        raise ValueError("signal universe mismatch")
    if signals.isna().any().any() or any(signals[c].dtype != bool for c in signals):
        raise ValueError("explicit boolean signals required")
    for ticker in spec.universe:
        if not bars[ticker].index.equals(index):
            raise ValueError("price and signal sessions must agree")
    selected = np.flatnonzero((index >= pd.Timestamp(start)) & (index <= pd.Timestamp(end)))
    if not len(selected):
        raise ValueError("empty research period")
    first, last = int(selected[0]), int(selected[-1])
    opens = {t: bars[t].open.to_numpy(float) for t in spec.universe}
    closes = {t: bars[t].close.to_numpy(float) for t in spec.universe}
    signals_array = {t: signals[t].to_numpy(bool) for t in spec.universe}
    dates = [str(d.date()) for d in index]
    stamps = [session_stamp(d) for d in index]
    commission, slippage = spec.commission_bps / 10000, spec.slippage_bps / 10000
    cash, equity = float(spec.initial_capital), float(spec.initial_capital)
    positions, pending = {}, []
    curves, trades, audit, orders = [], [], [], []
    commissions = slippage_cost = 0.0

    def valid(value):
        return np.isfinite(value) and value > 0

    for i in range(first, last + 1):
        day_fees = day_slippage = 0.0
        # Existing scheduled exits take priority; no same-close execution.
        for ticker, position in list(sorted(positions.items())):
            if i < position.due_position:
                continue
            raw = opens[ticker][i]
            if not valid(raw):
                audit.append(
                    {"session": dates[i], "ticker": ticker, "reason": "EXIT_DEFERRED_MISSING_OPEN"}
                )
                continue
            fill = raw * (1 - slippage)
            proceeds = position.quantity * fill
            fee = proceeds * commission
            cash += proceeds - fee
            day_fees += fee
            slip = position.quantity * raw * slippage
            day_slippage += slip
            pnl = proceeds - fee - position.entry_cash
            trades.append(
                {
                    "ticker": ticker,
                    "signal_session": dates[position.signal_position],
                    "entry_session": dates[position.entry_position],
                    "exit_session": dates[i],
                    "entry_at": stamps[position.entry_position],
                    "exit_at": stamps[i],
                    "execution_phase": "OPEN",
                    "clock_basis": "session_start_bound_not_actual_fill_clock",
                    "quantity": position.quantity,
                    "entry_reference_open": position.raw_entry,
                    "entry_fill": position.entry_fill,
                    "exit_reference_open": raw,
                    "exit_fill": fill,
                    "entry_commission": position.entry_fee,
                    "exit_commission": fee,
                    "entry_cash": position.entry_cash,
                    "net_exit_cash": proceeds - fee,
                    "net_pnl": pnl,
                    "net_return": pnl / position.entry_cash,
                    "holding_sessions": i - position.entry_position,
                    "planned_holding_sessions": spec.holding_sessions,
                    "exit_delayed": i > position.due_position,
                    "historically_actionable": False,
                }
            )
            del positions[ticker]
        for ticker, signal_i, budget in pending:
            reason = None
            raw = opens[ticker][i]
            if ticker in positions:
                reason = "DUPLICATE_POSITION"
            elif len(positions) >= spec.maximum_positions:
                reason = "POSITION_LIMIT"
            elif not valid(raw):
                reason = "ENTRY_CANCELED_MISSING_OPEN"
            elif cash <= 1e-10:
                reason = "INSUFFICIENT_CASH"
            if reason:
                audit.append({"session": dates[i], "ticker": ticker, "reason": reason})
                continue
            spend = min(budget, cash)
            fill = raw * (1 + slippage)
            quantity = spend / (fill * (1 + commission))
            fee = quantity * fill * commission
            actual_cash = quantity * fill + fee
            cash -= actual_cash
            if cash < -1e-7:
                raise ArithmeticError("negative cash")
            cash = max(0.0, cash)
            day_fees += fee
            day_slippage += quantity * raw * slippage
            positions[ticker] = Position(
                ticker,
                quantity,
                i,
                i + spec.holding_sessions,
                signal_i,
                raw,
                fill,
                fee,
                actual_cash,
                raw,
            )
            orders.append(
                {
                    "ticker": ticker,
                    "signal_session": dates[signal_i],
                    "entry_session": dates[i],
                    "budget_at_signal": budget,
                    "entry_cash": actual_cash,
                    "quantity": quantity,
                    "entry_at": stamps[i],
                    "signal_available_bound": (
                        pd.Timestamp(index[signal_i]).tz_localize("Europe/Istanbul")
                        + pd.Timedelta(hours=23, minutes=59, seconds=59)
                    ).isoformat(),
                }
            )
        stale = 0
        for ticker, position in positions.items():
            mark = closes[ticker][i]
            if valid(mark):
                position.last_mark = mark
            else:
                stale += 1
                audit.append(
                    {"session": dates[i], "ticker": ticker, "reason": "STALE_VALUATION_MARK"}
                )
        market_value = sum(p.quantity * p.last_mark for p in positions.values())
        equity = cash + market_value
        commissions += day_fees
        slippage_cost += day_slippage
        curves.append(
            {
                "session": dates[i],
                "cash": cash,
                "market_value": market_value,
                "equity": equity,
                "open_positions": len(positions),
                "exposure": market_value / equity if equity else 0,
                "commission": day_fees,
                "slippage_cost": day_slippage,
                "stale_marks": stale,
            }
        )
        pending = []
        for ticker in sorted(spec.universe):
            if not signals_array[ticker][i]:
                continue
            # Purge by calendar positions, never by inspection of future prices/outcomes.
            if i + 1 + spec.holding_sessions > last or (
                stage != "test" and i > last - max(purge_sessions, spec.holding_sessions) - 1
            ):
                audit.append(
                    {"session": dates[i], "ticker": ticker, "reason": "PARTITION_HORIZON_PURGE"}
                )
                continue
            if ticker in positions:
                audit.append(
                    {"session": dates[i], "ticker": ticker, "reason": "DUPLICATE_SIGNAL_IGNORED"}
                )
                continue
            pending.append((ticker, i, equity * spec.allocation_per_position))
    curve = pd.DataFrame(curves)
    peak = curve.equity.cummax().clip(lower=spec.initial_capital)
    curve["drawdown"] = curve.equity / peak - 1
    curve["daily_return"] = curve.equity.pct_change(fill_method=None)
    curve.loc[0, "daily_return"] = curve.iloc[0].equity / spec.initial_capital - 1
    open_records = [
        {
            "ticker": p.ticker,
            "quantity": p.quantity,
            "entry_cash": p.entry_cash,
            "mark": p.last_mark,
            "market_value": p.quantity * p.last_mark,
            "unrealized_pnl": p.quantity * p.last_mark - p.entry_cash,
            "entry_session": dates[p.entry_position],
            "due_session": dates[p.due_position],
            "status": "OPEN_UNLIQUIDATED",
        }
        for p in positions.values()
    ]
    return {
        "curve": curve,
        "trades": pd.DataFrame(trades),
        "orders": pd.DataFrame(orders),
        "audit": pd.DataFrame(audit),
        "open_positions": open_records,
        "commissions": commissions,
        "slippage_cost": slippage_cost,
        "entry_count": len(orders),
        "status": "EXECUTED_WITH_WARNINGS"
        if open_records or any(curve.stale_marks)
        else "EXECUTED_EXPLORATORY",
    }


def run_backtest(
    spec: StrategySpec,
    *,
    bars,
    features,
    metadata,
    period=None,
    stage="test",
    contexts=None,
    research_config=None,
    purge_sessions=120,
):
    quality = check_data_quality(spec, bars, metadata)
    if quality["blocks"]:
        return {
            "status": "BLOCKED_DATA_QUALITY",
            "quality": quality,
            "spec": spec.model_dump(mode="json"),
        }
    if any(not features[t].index.equals(bars[t].index) for t in spec.universe):
        raise ValueError("feature/price session mismatch")
    kwargs = {"config": research_config} if research_config is not None else {}
    try:
        signals, missing = strategy_signals(spec, features, contexts=contexts, **kwargs)
    except ValueError as exc:
        return {
            "status": "BLOCKED_DATA_QUALITY",
            "quality": {"blocks": [str(exc)], "warnings": []},
            "spec": spec.model_dump(mode="json"),
        }
    if missing:
        return {
            "status": "BLOCKED_MISSING_CONTEXT",
            "quality": quality,
            "missing": missing,
            "spec": spec.model_dump(mode="json"),
        }
    start, end = period or getattr(spec, stage)
    result = simulate(
        spec,
        bars,
        signals,
        start=str(start),
        end=str(end),
        stage=stage,
        purge_sessions=purge_sessions,
    )
    return {
        **result,
        "quality": quality,
        "spec": spec.model_dump(mode="json"),
        "historically_actionable": False,
    }
