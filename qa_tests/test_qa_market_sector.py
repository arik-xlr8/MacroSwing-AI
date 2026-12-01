"""QA edge cases: market calendar parser and sector relative strength.

SYNTHETIC FIXTURES ONLY. The holiday HTML is hand-written in tmp_path and is not the
official calendar. Peer closes are small arithmetic sequences.
"""

from datetime import date

import numpy as np
import pandas as pd
import pytest

from macroswing.market.calendar import closed_dates
from macroswing.sector.relative import (
    peer_features,
    peer_forward_outcomes,
    rank_sector_relative_strength,
)


def calendar_html(tmp_path, extra_rows=(), years=range(2015, 2027)):
    rows = [
        f"<tr><td>1 January {y}, day</td><td>QA</td><td>Closed</td></tr>" for y in years
    ] + list(extra_rows)
    path = tmp_path / "qa_synthetic_calendar.html"
    path.write_text("<table>" + "".join(rows) + "</table>", encoding="utf-8")
    return path


def test_two_day_range_and_half_day(tmp_path):
    path = calendar_html(
        tmp_path,
        [
            "<tr><td>15-16 June 2024, days</td><td>QA</td><td>Closed</td></tr>",
            "<tr><td>14 June 2024, day</td><td>QA</td><td>Until 12:30</td></tr>",
        ],
    )
    d = closed_dates(path)
    assert {date(2024, 6, 15), date(2024, 6, 16)} <= d
    assert date(2024, 6, 14) not in d  # half day remains a session


def test_february_2023_closure_always_added(tmp_path):
    d = closed_dates(calendar_html(tmp_path))
    assert {date(2023, 2, k) for k in range(8, 15)} <= d


def test_missing_study_year_rejected(tmp_path):
    with pytest.raises(ValueError, match="does not cover"):
        closed_dates(calendar_html(tmp_path, years=range(2015, 2026)))


def test_unrecognized_year_rejected(tmp_path):
    path = calendar_html(tmp_path, ["<tr><td>Some holiday</td><td>QA</td><td>Closed</td></tr>"])
    with pytest.raises(ValueError, match="unrecognized holiday year"):
        closed_dates(path)


@pytest.mark.xfail(
    strict=True,
    reason="BUG F-19: market/calendar.py:35 splits '9-12 July' on '-' and adds only the "
    "endpoints 9 and 12; days 10 and 11 are not treated as closed.",
)
def test_multi_day_hyphen_range_includes_interior_days(tmp_path):
    path = calendar_html(
        tmp_path, ["<tr><td>9-12 July 2024, days</td><td>QA</td><td>Closed</td></tr>"]
    )
    d = closed_dates(path)
    assert {date(2024, 7, k) for k in (9, 10, 11, 12)} <= d


@pytest.mark.xfail(
    strict=True,
    reason="BUG F-19: a cross-month range '30 June - 3 July' yields only 30 June and 3 July.",
)
def test_cross_month_range_includes_interior_days(tmp_path):
    path = calendar_html(
        tmp_path, ["<tr><td>30 June - 3 July 2025, days</td><td>QA</td><td>Closed</td></tr>"]
    )
    d = closed_dates(path)
    assert {date(2025, 6, 30), date(2025, 7, 1), date(2025, 7, 2), date(2025, 7, 3)} <= d


# ---------------------------------------------------------------- sector


def closes(n=12):
    """SYNTHETIC: A rises 1/day, B and C rise 2/day, D rises 3/day (all from 100)."""
    idx = pd.bdate_range("2024-01-01", periods=n)
    t = np.arange(n, dtype=float)
    return pd.DataFrame(
        {"A": 100 + t, "B": 100 + 2 * t, "C": 100 + 2 * t, "D": 100 + 3 * t}, index=idx
    )


def test_peer_features_hand_values():
    c = closes()
    out = peer_features("A", c, ["A", "B", "C", "D"], minimum=2, horizon=2)
    # at t=2: A 100->102 = 2% ; peers B,C 100->104 = 4%, D 100->106 = 6% -> median 4%
    row = out.iloc[2]
    assert row.peer_count == 3
    assert row.stock_return == pytest.approx(0.02)
    assert row.peer_median_return == pytest.approx(0.04)
    assert row.lag_score == pytest.approx(-0.02)
    assert row.sector_status == "EXPLORATORY_PEER_COMPARISON"
    assert out.sector_status.iloc[1] == "INSUFFICIENT_SECTOR_EVIDENCE"  # warm-up


def test_peer_features_insufficient_peers():
    c = closes()[["A", "B"]]
    out = peer_features("A", c, ["A", "B"], minimum=2, horizon=2)
    assert out.peer_median_return.isna().all()
    assert set(out.sector_status) == {"INSUFFICIENT_SECTOR_EVIDENCE"}
    with pytest.raises(ValueError):
        peer_features("A", c, ["A", "B"], minimum=1)
    with pytest.raises(ValueError):
        peer_features("Z", c, ["A", "B"])


def test_rank_uses_only_data_through_as_of():
    c = closes(20)
    as_of = str(c.index[9].date())
    base = rank_sector_relative_strength(c, list("ABCD"), as_of=as_of, horizon=3)
    shocked = c.copy()
    shocked.iloc[10:] *= np.array([10.0, 0.1, 5.0, 0.2])  # change only the future
    after = rank_sector_relative_strength(shocked, list("ABCD"), as_of=as_of, horizon=3)
    pd.testing.assert_frame_equal(base, after)
    assert set(base.as_of) == {as_of}
    # D grows fastest -> highest lag_score -> rank 1 ; A slowest -> rank 4
    ranks = dict(zip(base.ticker, base.relative_strength_rank, strict=True))
    assert ranks["D"] == 1 and ranks["A"] == 4


def test_rank_before_any_data_raises():
    with pytest.raises(ValueError, match="no observations"):
        rank_sector_relative_strength(closes(), list("ABCD"), as_of="2023-01-01")


def test_rank_with_single_row_has_no_lag_scores():
    c = closes(1)
    out = rank_sector_relative_strength(c, list("ABCD"), as_of=str(c.index[0].date()))
    assert out.lag_score.isna().all()


@pytest.mark.xfail(
    strict=True,
    reason="BUG F-20: sector/relative.py:104 uses closes.loc[:as_of] without checking "
    "order; on an unsorted index with a Timestamp as_of it slices by position and "
    "silently includes rows dated AFTER as_of (look-ahead), reported as as_of.",
)
def test_rank_on_unsorted_index_does_not_use_future_rows():
    c = closes(40)
    # deterministic unsorted order: five FUTURE rows (30..34) placed just before as_of (29)
    order = [*range(0, 24), *range(30, 35), 29, *range(24, 29), *range(35, 40)]
    shuffled = c.iloc[order]
    as_of = c.index[29]
    shocked = shuffled.copy()
    shocked.loc[shocked.index > as_of, "A"] *= 50.0  # change one ticker's future only
    try:
        a = rank_sector_relative_strength(shuffled, list("ABCD"), as_of=as_of, horizon=5)
        b = rank_sector_relative_strength(shocked, list("ABCD"), as_of=as_of, horizon=5)
    except (ValueError, KeyError):
        return  # rejecting unsorted input would be an acceptable fix
    pd.testing.assert_frame_equal(a, b)


@pytest.mark.xfail(
    strict=True,
    reason="F-21: peer_features/trailing_return accept zero/negative closes and produce "
    "+/-inf returns that count as valid peers (calculate_indicators rejects such prices).",
)
def test_zero_peer_price_is_rejected_or_excluded():
    c = closes()
    c.iloc[5, 1] = 0.0
    out = peer_features("A", c, list("ABCD"), horizon=2)
    assert (
        np.isfinite(out.peer_median_return.dropna()).all() and (out.peer_count.iloc[5:8] < 3).all()
    )


def test_peer_forward_outcome_censored_when_future_peer_missing():
    c = closes()
    c.iloc[8, 1] = np.nan  # peer B missing inside the forward window of t=6 (h=2)
    out = peer_forward_outcomes("A", c, list("ABCD"), horizon=2, lookback=2)
    assert np.isnan(out.relative_return.iloc[6])
    assert out.outcome_status.iloc[6] in ("MISSING_PEER_OUTCOME", "MISSING_FUTURE_PRICE")
    assert np.isfinite(out.relative_return.iloc[2])
