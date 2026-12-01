"""QA edge cases: backtesting kernel, performance math and benchmark.

SYNTHETIC PRICE FIXTURES ONLY (tiny hand-made open/close sequences). Every expected
number is derived by hand in the comments: commission c = 10 bp = 0.001,
slippage s = 5 bp = 0.0005.
"""

import statistics

import numpy as np
import pandas as pd
import pytest

from macroswing.backtesting.engine import check_data_quality, run_backtest, simulate
from macroswing.backtesting.performance import buy_and_hold, calculate_performance, period_returns
from macroswing.strategies.specification import StrategySpec

C, S = 0.001, 0.0005


def spec(**kw):
    data = dict(
        strategy_id="qa_synthetic",
        hypothesis="QA synthetic fixture, not research",
        family="bollinger_reversal",
        universe=("ASELS",),
        holding_sessions=1,
        initial_capital=1000,
        allocation_per_position=1,
        commission_bps=10,
        slippage_bps=5,
    )
    return StrategySpec(**(data | kw))


def market(opens, closes, tickers=("ASELS",), start="2024-01-02"):
    idx = pd.bdate_range(start, periods=len(opens))
    bars = {
        t: pd.DataFrame({"open": np.asarray(opens, float), "close": np.asarray(closes, float)}, idx)
        for t in tickers
    }
    signals = pd.DataFrame(False, index=idx, columns=list(tickers))
    return bars, signals


def run(sp, bars, signals, **kw):
    i = signals.index
    return simulate(sp, bars, signals, start=str(i[0].date()), end=str(i[-1].date()), **kw)


OPENS = [100, 110, 120, 130, 140, 150]
CLOSES = [105, 115, 125, 135, 145, 155]


def test_hand_calculated_round_trip_with_costs():
    bars, sig = market(OPENS, CLOSES)
    sig.iloc[0, 0] = True  # signal at day-0 close -> enter day-1 open -> exit day-2 open
    r = run(spec(), bars, sig)
    t = r["trades"].iloc[0]
    # entry fill = 110*(1+s) = 110.055 ; qty = 1000 / (110.055*(1+c)) = 9.0772886193
    qty = 1000 / (110 * (1 + S) * (1 + C))
    assert t.quantity == pytest.approx(9.077288619335778)
    assert t.quantity == pytest.approx(qty)
    assert t.entry_fill == pytest.approx(110.055)
    assert t.entry_commission == pytest.approx(0.999000999)  # 999.000999 * 0.001
    # exit fill = 120*(1-s) = 119.94 ; proceeds = qty*119.94 = 1088.7299970
    assert t.exit_fill == pytest.approx(119.94)
    assert t.exit_commission == pytest.approx(1.0887299970)
    # pnl = 1088.7299970 - 1.0887300 - 1000 = 87.6412670
    assert t.net_pnl == pytest.approx(87.64126700613019)
    assert t.net_return == pytest.approx(0.08764126700613019)
    assert (t.signal_session, t.entry_session, t.exit_session) == (
        "2024-01-02",
        "2024-01-03",
        "2024-01-04",
    )
    curve = r["curve"]
    assert curve.equity.iloc[0] == 1000  # no position at signal close
    assert curve.equity.iloc[1] == pytest.approx(qty * 115)  # marked at day-1 close: 1043.888
    assert curve.equity.iloc[-1] == pytest.approx(1087.64126700613)
    assert r["commissions"] == pytest.approx(0.999000999 + 1.0887299970)
    assert r["slippage_cost"] == pytest.approx(qty * 110 * S + qty * 120 * S)  # .49925+.54464
    assert r["status"] == "EXECUTED_EXPLORATORY" and r["open_positions"] == []


def test_zero_costs_round_trip_is_pure_price_change():
    bars, sig = market(OPENS, CLOSES)
    sig.iloc[1, 0] = True  # enter day-2 open 120, exit day-3 open 130
    r = run(spec(commission_bps=0, slippage_bps=0), bars, sig)
    assert r["trades"].net_return.iloc[0] == pytest.approx(130 / 120 - 1)


def test_signal_on_last_sessions_is_purged_not_filled():
    bars, sig = market(OPENS, CLOSES)
    sig.iloc[-1, 0] = True  # no next open inside the period
    sig.iloc[-2, 0] = True  # next open exists but exit would fall outside
    r = run(spec(), bars, sig)
    assert r["entry_count"] == 0 and r["trades"].empty
    assert set(r["audit"].reason) == {"PARTITION_HORIZON_PURGE"}


@pytest.mark.parametrize("bad_open", [0.0, -5.0, np.nan, np.inf])
def test_invalid_entry_open_cancels_entry(bad_open):
    opens = list(OPENS)
    opens[1] = bad_open
    bars, sig = market(opens, CLOSES)
    sig.iloc[0, 0] = True
    r = run(spec(), bars, sig)
    assert r["entry_count"] == 0
    assert "ENTRY_CANCELED_MISSING_OPEN" in set(r["audit"].reason)
    assert r["curve"].equity.eq(1000).all()


def test_invalid_close_marks_stale_and_keeps_last_mark():
    closes = list(CLOSES)
    closes[1] = 0.0
    bars, sig = market(OPENS, closes)
    sig.iloc[0, 0] = True
    r = run(spec(holding_sessions=3), bars, sig)
    qty = r["trades"].quantity.iloc[0]
    assert r["curve"].stale_marks.iloc[1] == 1
    assert r["curve"].market_value.iloc[1] == pytest.approx(qty * 110)  # last mark = entry open
    assert r["status"] == "EXECUTED_WITH_WARNINGS"


def test_future_prices_cannot_change_past_curve():
    bars, sig = market(OPENS, CLOSES)
    sig.iloc[0, 0] = True
    base = run(spec(holding_sessions=3), bars, sig)
    shocked = {k: v.copy() for k, v in bars.items()}
    shocked["ASELS"].iloc[3:] *= 10  # change everything after the decision days
    after = run(spec(holding_sessions=3), shocked, sig)
    pd.testing.assert_frame_equal(base["curve"].iloc[:3], after["curve"].iloc[:3])
    assert base["orders"].quantity.iloc[0] == after["orders"].quantity.iloc[0]


def nan_signal(signals):
    out = signals.astype(object)
    out.iloc[2, 0] = None
    return out


@pytest.mark.parametrize(
    "corrupt",
    [
        lambda b, s: (b, s.iloc[::-1]),  # unsorted sessions
        lambda b, s: (b, s.astype(int)),  # non-boolean signals
        lambda b, s: (b, nan_signal(s)),  # NaN signal
        lambda b, s: (b, s.rename(columns={"ASELS": "THYAO"})),  # universe mismatch
        lambda b, s: ({"ASELS": b["ASELS"].iloc[1:]}, s),  # misaligned bars
    ],
)
def test_kernel_rejects_bad_inputs(corrupt):
    bars, sig = market(OPENS, CLOSES)
    bars, sig = corrupt(bars, sig)
    with pytest.raises((ValueError, KeyError)):
        run(spec(), bars, sig)


def test_empty_period_and_unknown_stage_rejected():
    bars, sig = market(OPENS, CLOSES)
    with pytest.raises(ValueError, match="empty research period"):
        simulate(spec(), bars, sig, start="2030-01-01", end="2030-02-01")
    with pytest.raises(ValueError, match="unknown chronological stage"):
        run(spec(), bars, sig, stage="holdout")


def test_single_session_period_runs_without_trades():
    bars, sig = market([100], [101])
    sig.iloc[0, 0] = True
    r = run(spec(), bars, sig)
    assert len(r["curve"]) == 1 and r["entry_count"] == 0


def test_discovery_stage_purge_uses_max_of_purge_and_holding():
    n = 30
    bars, sig = market(list(range(100, 100 + n)), list(range(101, 101 + n)))
    sig.iloc[:, 0] = True
    r = run(spec(holding_sessions=3), bars, sig, stage="discovery", purge_sessions=10)
    # last = 29 ; signals allowed only while i <= 29 - max(10,3) - 1 = 18
    last_signal = pd.Timestamp(r["orders"].signal_session.max())
    assert last_signal <= sig.index[18]


def test_data_quality_gate_blocks_ccola_unknown_and_strict():
    bars, _ = market(OPENS, CLOSES, tickers=("ASELS", "CCOLA"))
    good = {
        "quality_status": "PASS",
        "price_basis": "ADJUSTED_OHLC_PROXY",
        "source_snapshot": "qa",
        "historical_vintage_verified": False,
    }
    meta = {"ASELS": good | {"ticker": "ASELS"}, "CCOLA": good | {"ticker": "CCOLA"}}
    q = check_data_quality(spec(universe=("ASELS", "CCOLA")), bars, meta)
    assert q["status"] == "HARD_BLOCK" and "CCOLA:blocked_or_unknown_source_quality" in q["blocks"]
    strict = check_data_quality(spec(research_mode="STRICT"), bars, meta)
    assert "ASELS:strict_historical_vintage_block" in strict["blocks"]
    exploratory = check_data_quality(spec(), bars, meta)
    assert exploratory["status"] == "PASS_WITH_WARNINGS"
    missing = check_data_quality(
        spec(), bars, {"ASELS": good | {"ticker": "ASELS"} | {"quality_status": None}}
    )
    assert missing["status"] == "HARD_BLOCK"


def test_run_backtest_blocked_quality_never_simulates():
    bars, _ = market(OPENS, CLOSES)
    out = run_backtest(spec(), bars=bars, features={}, metadata={})
    assert out["status"] == "BLOCKED_DATA_QUALITY" and "curve" not in out


# ---------------------------------------------------------------- performance math


def curve(equities, start="2024-01-02"):
    n = len(equities)
    return pd.DataFrame(
        {
            "session": [str(d.date()) for d in pd.bdate_range(start, periods=n)],
            "equity": equities,
            "exposure": [0.5] * n,
            "open_positions": [1] + [0] * (n - 1),
            "commission": [1.0] * n,
            "slippage_cost": [0.5] * n,
            "stale_marks": [0] * n,
        }
    )


def test_performance_hand_values():
    trades = pd.DataFrame(
        {
            "net_pnl": [10.0, -5.0, 0.0],
            "net_return": [0.01, -0.005, 0.0],
            "holding_sessions": [1, 2, 3],
        }
    )
    m = calculate_performance(curve([1100.0, 990.0, 1210.0]), trades, initial_capital=1000)
    assert m["cumulative_return"] == pytest.approx(0.21)
    assert m["maximum_drawdown"] == pytest.approx(990 / 1100 - 1)  # -0.1
    assert m["worst_daily_return"] == pytest.approx(-0.1)
    r = [0.1, -0.1, 1210 / 990 - 1]
    assert m["sharpe"] == pytest.approx(statistics.mean(r) / statistics.stdev(r) * 252**0.5)
    assert m["sharpe"] == pytest.approx(7.2287657613418626)
    assert m["annualized_volatility"] == pytest.approx(2.582275769190454)
    assert m["win_rate"] == pytest.approx(1 / 3) and m["flat_trades"] == 1
    assert m["profit_factor"] == pytest.approx(2.0)  # 10 / 5
    assert m["average_holding_sessions"] == 2 and m["trades"] == 3
    assert m["total_trading_cost"] == pytest.approx(4.5)  # 3*1 + 3*0.5
    assert m["exposed_session_fraction"] == pytest.approx(1 / 3)
    # downside RMS over all sessions: sqrt(0.1^2 / 3)
    assert m["downside_daily_rms"] == pytest.approx((0.01 / 3) ** 0.5)
    # 2 calendar days -> years = 2/365.25 -> annualized = 1.21**(365.25/2) - 1 (finite)
    assert m["annualized_return"] == pytest.approx(1.21 ** (365.25 / 2) - 1)


def test_drawdown_measured_from_initial_capital():
    m = calculate_performance(curve([900.0, 950.0]), pd.DataFrame(), initial_capital=1000)
    assert m["maximum_drawdown"] == pytest.approx(-0.10)


def test_single_session_metrics_are_null_not_nan():
    m = calculate_performance(curve([1010.0]), pd.DataFrame(), initial_capital=1000)
    assert m["cumulative_return"] == pytest.approx(0.01)
    for key in (
        "annualized_return",
        "annualized_volatility",
        "sharpe",
        "win_rate",
        "profit_factor",
    ):
        assert m[key] is None, key


def test_flat_equity_sharpe_is_null():
    m = calculate_performance(curve([1000.0] * 5), pd.DataFrame(), initial_capital=1000)
    assert m["sharpe"] is None and m["maximum_drawdown"] == 0


def test_only_winning_trades_profit_factor_is_null():
    t = pd.DataFrame({"net_pnl": [1.0, 2.0], "net_return": [0.1, 0.2], "holding_sessions": [1, 1]})
    m = calculate_performance(curve([1000.0, 1003.0]), t, initial_capital=1000)
    assert m["profit_factor"] is None and m["win_rate"] == 1.0


@pytest.mark.parametrize(
    ("equities", "capital"),
    [
        ([], 1000),
        ([1000.0, 0.0], 1000),
        ([1000.0, -1.0], 1000),
        ([np.nan], 1000),
        ([1.0], 0),
        ([1.0], -5),
        ([1.0], np.nan),
        ([1.0], np.inf),
    ],
)
def test_performance_rejects_invalid(equities, capital):
    with pytest.raises(ValueError):
        calculate_performance(curve(equities), pd.DataFrame(), initial_capital=capital)


def test_period_returns_compound_within_month():
    c = pd.DataFrame(
        {"session": ["2024-01-30", "2024-01-31", "2024-02-01"], "daily_return": [0.1, -0.1, 0.05]}
    )
    out = period_returns(c, "M").set_index("period")["return"]
    assert out["2024-01"] == pytest.approx(1.1 * 0.9 - 1)  # -0.01
    assert out["2024-02"] == pytest.approx(0.05)
    with pytest.raises(ValueError):
        period_returns(c, "W")


# ---------------------------------------------------------------- benchmark


def bh_bars(opens, closes):
    idx = pd.bdate_range("2024-01-02", periods=len(opens))
    return {"XU100": pd.DataFrame({"open": opens, "close": closes}, idx)}, idx


def test_buy_and_hold_hand_values():
    bars, idx = bh_bars([100.0, 105.0, 120.0], [102.0, 110.0, 118.0])
    out = buy_and_hold(bars, idx, initial_capital=1000, commission_bps=0, slippage_bps=0)
    # qty 10; equity 1020 (close 102), 1100 (close 110), liquidate at last open 120 -> 1200
    assert out["curve"].equity.tolist() == pytest.approx([1020, 1100, 1200])
    assert out["metrics"]["cumulative_return"] == pytest.approx(0.20)
    costly = buy_and_hold(bars, idx, initial_capital=1000, commission_bps=10, slippage_bps=5)
    q = 1000 / (100 * (1 + S) * (1 + C))
    assert costly["curve"].equity.iloc[-1] == pytest.approx(q * 120 * (1 - S) * (1 - C))
    assert costly["metrics"]["cumulative_return"] == pytest.approx(0.19640539370674337)


@pytest.mark.parametrize("bad", [0.0, -1.0, np.nan])
def test_buy_and_hold_bad_endpoint_open_not_evaluable(bad):
    bars, idx = bh_bars([bad, 105.0, 120.0], [102.0, 110.0, 118.0])
    assert buy_and_hold(bars, idx)["status"] == "NOT_EVALUABLE"


def test_buy_and_hold_rejects_unsorted_sessions_and_needs_two():
    bars, idx = bh_bars([100.0, 105.0, 120.0], [102.0, 110.0, 118.0])
    with pytest.raises(ValueError):
        buy_and_hold(bars, idx[::-1])
    assert buy_and_hold(bars, idx[:1])["status"] == "NOT_EVALUABLE"
    assert buy_and_hold({}, idx)["status"] == "NOT_EVALUABLE"
