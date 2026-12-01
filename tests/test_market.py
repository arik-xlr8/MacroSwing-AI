"""Synthetic fixtures only; all generated prices stay in pytest temporary directories."""

import json
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import pytest

from macroswing.market.calendar import closed_dates
from macroswing.market.coverage import build_coverage, write_coverage
from macroswing.market.history import (
    Provenance,
    get_index_history,
    get_stock_history,
    ingest,
    normalize,
    verify_snapshot,
)
from macroswing.market.partitions import ResearchPartitions, label_fits_partition, load_partitions

ROOT = Path(__file__).resolve().parents[1]
START, END = date(2020, 1, 1), date(2020, 1, 31)


@pytest.fixture
def meta():
    return Provenance(
        ticker="ASELS",
        provider_symbol="ASELS.IS",
        kind="stock",
        provider="SYNTHETIC_TEST_ONLY",
        source_reference="synthetic://unit-test",
        retrieved_at="2020-02-01T12:00:00Z",
        currency="TRY",
        adjustment_method="synthetic already split adjusted",
        license_reference="synthetic://unit-test",
        source_kind="synthetic_test",
        mapping_reference="synthetic://unit-test",
    )


@pytest.fixture
def frame():
    return pd.DataFrame(
        {
            "Date": ["2020-01-02 00:00:00+03:00", "2020-01-03 00:00:00+03:00"],
            "Open": [10.0, 11.0],
            "High": [12.0, 13.0],
            "Low": [9.0, 10.0],
            "Close": [11.0, 12.0],
            "Adj Close": [9.0, 10.0],
            "Volume": [100, 110],
            "Stock Splits": [2.0, 0.0],
            "Dividends": [0.0, 1.0],
        }
    )


def snapshot(tmp_path, frame, meta):
    source = tmp_path / "synthetic.csv"
    frame.to_csv(source, index=False)
    result = ingest(
        source, meta, tmp_path / "synthetic_store", set(), START, END, allow_synthetic=True
    )
    return tmp_path / "synthetic_store" / meta.ticker / result["version"]


def test_preserves_prices_adjustments_and_local_date(frame, meta):
    out, quality = normalize(frame, meta, set(), START, END)
    assert out.trading_date.tolist() == ["2020-01-02", "2020-01-03"]
    assert out.close.tolist() == [11.0, 12.0]
    assert out.adjusted_close.tolist() == [9.0, 10.0]
    assert out.splits.tolist() == [2.0, 0.0]  # Never apply a split twice.
    assert out.published_at.isna().all()
    assert quality["point_in_time_eligible_before_retrieval"] is False
    assert quality["split_events"] == quality["dividend_events"] == 1


@pytest.mark.parametrize(
    "column,value,reason",
    [
        ("High", 1.0, "invalid_ohlc"),
        ("Low", 99.0, "invalid_ohlc"),
        ("Open", 0.0, "nonpositive_price"),
        ("Close", None, "missing_ohlc"),
        ("Volume", -1, "negative_volume"),
        ("Volume", 0, "zero_volume_no_confirmed_trade"),
        ("Adj Close", -1.0, "nonpositive_adjusted_close"),
        ("Stock Splits", -2.0, "invalid_action"),
    ],
)
def test_quarantines_invalid_bars(frame, meta, column, value, reason):
    frame.loc[0, column] = value
    out, quality = normalize(frame, meta, set(), START, END)
    assert len(out) == 1
    assert reason in quality["quarantined_rows"][0]["reasons"]


@pytest.mark.parametrize("column", ["Volume", "Adj Close"])
def test_missing_optional_fields_are_null_not_fabricated(frame, meta, column):
    out, quality = normalize(frame.drop(columns=column), meta, set(), START, END)
    field = "volume" if column == "Volume" else "adjusted_close"
    assert out[field].isna().all()
    assert quality["missing_values"][field] == 2


def test_index_zero_volume_unknown(frame, meta):
    frame["Volume"] = 0
    out, quality = normalize(frame, meta.model_copy(update={"kind": "index"}), set(), START, END)
    assert len(out) == 2 and out.volume.isna().all()
    assert quality["index_zero_volume_marked_unknown"] == 2


@pytest.mark.parametrize(
    "mutation,match",
    [
        ("duplicate", "duplicate"),
        ("ticker", "wrong ticker"),
        ("currency", "wrong currency"),
        ("infinity", "nonfinite"),
        ("bad_date", "Unknown datetime"),
    ],
)
def test_hard_blocks_ambiguous_input(frame, meta, mutation, match):
    if mutation == "duplicate":
        frame.loc[1, "Date"] = frame.loc[0, "Date"]
    elif mutation == "ticker":
        frame["ticker"] = "OTHER"
    elif mutation == "currency":
        frame["currency"] = "USD"
    elif mutation == "infinity":
        frame.loc[0, "Close"] = float("inf")
    else:
        frame.loc[0, "Date"] = "bad date"
    with pytest.raises(ValueError, match=match):
        normalize(frame, meta, set(), START, END)


def test_closed_weekend_and_outside_window(frame, meta):
    out, quality = normalize(frame, meta, {date(2020, 1, 2)}, START, END)
    assert len(out) == 1
    frame.loc[1, "Date"] = "2020-01-04"
    out, quality = normalize(frame, meta, {date(2020, 1, 2)}, START, END)
    assert out.empty and quality["status"] == "UNAVAILABLE"
    out, quality = normalize(frame, meta, set(), date(2020, 1, 10), END)
    assert out.empty


def test_future_and_incomplete_day_quarantined(frame, meta):
    frame.loc[0, "Date"] = "2020-02-03"
    out, quality = normalize(frame, meta, set(), START, date(2020, 2, 28))
    assert len(out) == 1
    assert "not_completed_at_retrieval" in quality["quarantined_rows"][-1]["reasons"]


def test_extreme_move_requires_review(frame, meta, tmp_path):
    frame.loc[1, ["Open", "High", "Low", "Close", "Adj Close"]] = [100.0, 120.0, 90.0, 110.0, 100.0]
    folder = snapshot(tmp_path, frame, meta)
    with pytest.raises(ValueError, match="discontinuity"):
        get_stock_history("ASELS", str(START), str(END), snapshot=folder)
    assert (
        len(
            get_stock_history(
                "ASELS", str(START), str(END), snapshot=folder, allow_investigate=True
            )["data"]
        )
        == 2
    )


def test_immutable_replay_and_tamper_detection(frame, meta, tmp_path):
    folder = snapshot(tmp_path, frame, meta)
    source = tmp_path / "synthetic.csv"
    replay = ingest(
        source, meta, tmp_path / "synthetic_store", set(), START, END, allow_synthetic=True
    )
    assert replay == verify_snapshot(folder)
    (folder / "history.csv").write_text("corrupted", encoding="utf-8")
    with pytest.raises(ValueError, match="checksum"):
        verify_snapshot(folder)


def test_quality_manifest_tamper_detection(frame, meta, tmp_path):
    folder = snapshot(tmp_path, frame, meta)
    path = folder / "manifest.json"
    manifest = json.loads(path.read_text())
    manifest["quality"]["status"] = "PASS"
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="checksum"):
        verify_snapshot(folder)


def test_csv_parquet_import_equivalence(frame, meta, tmp_path):
    csv_folder = snapshot(tmp_path, frame, meta)
    source = tmp_path / "synthetic.parquet"
    frame.to_parquet(source, index=False)
    parquet_result = ingest(
        source, meta, tmp_path / "synthetic_store", set(), START, END, allow_synthetic=True
    )
    assert parquet_result["quality"] == verify_snapshot(csv_folder)["quality"]
    assert parquet_result["version"] != csv_folder.name  # Distinct original source bytes.


def test_no_synthetic_research_data_or_reports(frame, meta, tmp_path):
    source = tmp_path / "synthetic.csv"
    frame.to_csv(source, index=False)
    with pytest.raises(ValueError, match="synthetic"):
        ingest(source, meta, tmp_path, set(), START, END)
    folder = snapshot(tmp_path, frame, meta)
    with pytest.raises(ValueError, match="synthetic"):
        build_coverage([folder], ROOT / "configs", [])


def test_asof_and_identity_guards(frame, meta, tmp_path):
    folder = snapshot(tmp_path, frame, meta)
    with pytest.raises(ValueError, match="vintage"):
        get_stock_history(
            "ASELS",
            str(START),
            str(END),
            snapshot=folder,
            decision_at=datetime(2020, 1, 31, tzinfo=timezone.utc),
        )
    with pytest.raises(ValueError, match="timezone"):
        get_stock_history(
            "ASELS", str(START), str(END), snapshot=folder, decision_at=datetime(2020, 3, 1)
        )
    with pytest.raises(ValueError, match="ticker"):
        get_stock_history("OTHER", str(START), str(END), snapshot=folder)
    with pytest.raises(ValueError, match="not an index"):
        get_index_history("ASELS", str(START), str(END), snapshot=folder)
    assert len(get_stock_history("ASELS", str(START), "2020-01-02", snapshot=folder)["data"]) == 1


def test_coverage_never_silently_shrinks_universe(tmp_path):
    report = build_coverage([], ROOT / "configs", [])
    assert report["acquired_stocks"] == 0 and len(report["missing_stocks"]) == 30
    assert len(report["instruments"]) == 31 and len(report["sector_coverage"]) == 24
    assert not report["benchmark_available"]
    write_coverage(report, tmp_path / "coverage")
    write_coverage(report, tmp_path / "coverage")  # Idempotent.
    report["phase_status"] = "changed"
    with pytest.raises(FileExistsError):
        write_coverage(report, tmp_path / "coverage")


def test_partitions_and_boundary_purge():
    settings = load_partitions(ROOT / "configs/research_partitions.yaml")
    assert settings.horizons == (1, 3, 5, 10, 20, 60, 120)
    assert label_fits_partition(date(2020, 1, 2), date(2020, 12, 31), settings.discovery)
    assert not label_fits_partition(date(2020, 12, 31), date(2021, 1, 4), settings.discovery)
    for change in (
        {"shuffle": True},
        {"purge_sessions": 10},
        {"validation": settings.discovery},
        {"horizons": [1, 5]},
    ):
        with pytest.raises(ValueError):
            ResearchPartitions.model_validate({**settings.model_dump(), **change})


def test_calendar_cross_month_and_half_days(tmp_path):
    # Synthetic HTML tests parser behavior, not a substitute for a source calendar.
    rows = [
        f"<tr><td>1 January {y}, day</td><td>test</td><td>Closed</td></tr>"
        for y in range(2015, 2027)
    ]
    rows += [
        "<tr><td>30-31 March, 1 April 2025, days</td><td>test</td><td>Closed</td></tr>",
        "<tr><td>28 October 2025, day</td><td>test</td><td>Until 13:00</td></tr>",
    ]
    path = tmp_path / "synthetic_calendar.html"
    path.write_text("<table>" + "".join(rows) + "</table>")
    dates = closed_dates(path)
    assert {date(2025, 3, 30), date(2025, 3, 31), date(2025, 4, 1)} <= dates
    assert date(2025, 10, 28) not in dates
    assert date(2023, 2, 8) in dates


def test_yahoo_stops_on_rate_limit(tmp_path, monkeypatch):
    from yfinance.exceptions import YFRateLimitError

    from macroswing.data_sources import yahoo

    calls = []

    class BlockedTicker:
        def history(self, **kwargs):
            calls.append(kwargs)
            raise YFRateLimitError()

    monkeypatch.setattr(yahoo.yf, "Ticker", lambda symbol: BlockedTicker())
    monkeypatch.setattr(yahoo.yf, "set_tz_cache_location", lambda path: None)
    path = yahoo.acquire(tmp_path / "synthetic_run", ROOT / "configs")
    assert len(calls) == 1
    assert calls[0]["auto_adjust"] is False and calls[0]["repair"] is False
    assert json.loads(path.read_text())["attempts"][0]["status"] == "unavailable"


def test_alignment_exposes_gaps_without_inventing_prices(frame, meta):
    from macroswing.market.history import align_to_sessions

    out, _ = normalize(frame, meta, set(), START, END)
    aligned = align_to_sessions(out, ["2020-01-02", "2020-01-03", "2020-01-06"])
    assert aligned.missing_observation.tolist() == [False, False, True]
    assert pd.isna(aligned.loc[2, "close"]) and pd.isna(aligned.loc[2, "volume"])
    with pytest.raises(ValueError, match="chronological"):
        align_to_sessions(out, ["2020-01-03", "2020-01-02"])


def test_historical_timezone_offset(frame, meta):
    frame["Date"] = ["2015-01-02 00:00:00+02:00", "2015-01-05 00:00:00+02:00"]
    out, _ = normalize(frame, meta, set(), date(2015, 1, 1), END)
    assert out.observed_at.str.endswith("+02:00").all()
