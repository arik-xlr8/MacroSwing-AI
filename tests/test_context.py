"""Clearly synthetic unit fixtures; never written into research storage."""

import json

import numpy as np
import pandas as pd
import pytest

from macroswing.evidence.context import (
    Observation,
    asof_observations,
    evidence_bundle,
    import_observations,
)
from macroswing.evidence.research import attach_fundamentals, describe, verify_context
from macroswing.fundamentals.context import (
    FIELDS,
    calculate_fundamental_change,
    disclosure_reactions,
    get_fundamental_metrics,
    import_statements,
    quarterly_values,
    ratio,
    validate_statements,
    visible_statements,
)
from macroswing.macro.context import RegimeConfig, classify_change, date_end, regime_history
from macroswing.market.history import canonical, digest
from macroswing.news.context import NewsEvent, get_news_events
from macroswing.speech.context import (
    Segment,
    Transcript,
    get_speech_features,
    import_transcript,
    transcribe_finance_video_segment,
)


def observation(**changes):
    row = dict(
        series_id="TR_CPI_YOY",
        observation_period="2024-01-31",
        value=50.0,
        unit="percent",
        frequency="monthly",
        source_url="https://example.org/synthetic-test",
        source_snapshot="a" * 64,
        retrieved_at="2025-01-01T00:00:00Z",
        published_at="2024-02-05T07:00:00Z",
        available_at="2024-02-05T07:00:00Z",
        availability_basis="synthetic_test",
        vintage="VERIFIED_RELEASE",
        vintage_reference="synthetic_fixture",
    )
    return Observation(**(row | changes)).model_dump(mode="json")


def statements():
    rows = []
    for q in range(1, 5):
        p = pd.Period(f"2024Q{q}")
        available = (p.end_time + pd.Timedelta(days=30)).normalize().tz_localize("UTC").isoformat()
        rows.append(
            dict(
                ticker="TEST",
                sector="Industrial",
                period=str(p),
                period_start="2024-01-01",
                period_end=str(p.end_time.date()),
                flow_basis="YTD",
                currency="USD",
                scale=1000000,
                accounting_basis="SYNTHETIC_TEST_IFRS",
                published_at=available,
                available_at=available,
                retrieved_at="2026-01-01T00:00:00Z",
                source_url="https://example.org/synthetic-test",
                source_snapshot="b" * 64,
                vintage="VERIFIED_RELEASE",
                vintage_reference="synthetic_fixture",
                **{
                    f: float(q * 100)
                    if f in ("revenue", "net_profit", "operating_cash_flow", "ebitda")
                    else 1000.0
                    for f in FIELDS
                },
            )
        )
    return validate_statements(pd.DataFrame(rows))


def test_macro_release_not_observation_time():
    f = pd.DataFrame([observation()])
    assert asof_observations(f, "2024-02-01T00:00:00Z").empty
    assert len(asof_observations(f, "2024-02-05T07:00:00Z")) == 1


def test_macro_future_revision_never_replaces_original():
    f = pd.DataFrame(
        [
            observation(),
            observation(
                value=55, published_at="2024-03-01T00:00:00Z", available_at="2024-03-01T00:00:00Z"
            ),
        ]
    )
    assert asof_observations(f, "2024-02-20T00:00:00Z").iloc[0].value == 50
    assert asof_observations(f, "2024-03-02T00:00:00Z").iloc[0].value == 55
    with pytest.raises(ValueError, match="revision"):
        regime_history(f, pd.date_range("2024-02-01", periods=4))


def test_unknown_publication_requires_explicit_exploratory_optin():
    f = pd.DataFrame(
        [
            observation(
                published_at=None,
                available_at=None,
                vintage="CURRENT_SNAPSHOT",
                assumed_available_at="2024-02-29T23:59:59Z",
            )
        ]
    )
    assert asof_observations(f, "2024-03-01T00:00:00Z").empty
    assert len(asof_observations(f, "2024-03-01T00:00:00Z", exploratory=True)) == 1


@pytest.mark.parametrize(
    "changes",
    [
        dict(value=float("nan")),
        dict(value=float("inf")),
        dict(published_at=None),
        dict(available_at="2024-01-01T00:00:00Z"),
        dict(retrieved_at="2023-01-01T00:00:00Z"),
        dict(vintage_reference=None),
        dict(retrieved_at="2025-01-01"),
        dict(source_url="file:///secret"),
    ],
)
def test_macro_invalid_metadata_rejected(changes):
    with pytest.raises(ValueError):
        observation(**changes)


def test_offline_macro_import_and_duplicate_guard(tmp_path):
    path = tmp_path / "synthetic.parquet"
    pd.DataFrame([observation()]).to_parquet(path)
    assert len(import_observations(path)) == 1
    pd.DataFrame([observation(), observation()]).to_parquet(path)
    with pytest.raises(ValueError, match="duplicate"):
        import_observations(path)


def test_regime_unknown_is_not_stable_and_stale_data_expires():
    f = pd.DataFrame([observation(series_id="USDTRY", value=10, observation_period="2024-02-05")])
    result = regime_history(
        f, pd.date_range("2024-02-05", periods=20), config=RegimeConfig(fx_sessions=1)
    )
    assert result.iloc[0].domestic_policy == "UNKNOWN"
    assert result.iloc[-1].USDTRY_regime == "UNKNOWN"
    assert result.iloc[1].USDTRY_regime == "STABLE"
    assert result.iloc[-1].inflation_level == "UNKNOWN"


def test_sign_classification_and_dst_date_end():
    assert classify_change(pd.Series([np.nan, 0.03, -0.03, 0]), 0.02, "UP", "DOWN").tolist() == [
        "UNKNOWN",
        "UP",
        "DOWN",
        "STABLE",
    ]
    assert date_end("2024-03-31", "Europe/Berlin") == "2024-03-31T23:59:59+02:00"
    with pytest.raises(ValueError):
        RegimeConfig(fx_sessions=0)


def test_domestic_and_global_are_independent():
    f = pd.DataFrame(
        [
            observation(
                series_id=series,
                observation_period=day,
                published_at=day + "T00:00:00Z",
                available_at=day + "T00:00:00Z",
                value=value,
            )
            for series, values in [("TCMB_POLICY", [10, 15]), ("FED_UPPER", [5, 4])]
            for day, value in zip(["2024-01-01", "2024-04-01"], values)
        ]
    )
    r = regime_history(f, pd.date_range("2024-01-01", "2024-04-02"))
    assert r.iloc[-1].domestic_policy == "TIGHTENING"
    assert r.iloc[-1].global_policy == "EASING"


def test_ytd_subtraction_and_missing_predecessor():
    f = statements()
    q = quarterly_values(f)
    assert q.revenue.tolist() == [100] * 4
    q = quarterly_values(f[f.period.ne("2024Q2")])
    assert pd.isna(q.loc[q.period.eq("2024Q3"), "revenue"]).all()


def test_accounting_basis_mismatch_blocks_subtraction_and_comparison():
    f = statements()
    f.loc[f.period.eq("2024Q2"), "accounting_basis"] = "OTHER"
    assert pd.isna(quarterly_values(f).iloc[1].revenue)
    assert (
        calculate_fundamental_change(
            "TEST", ["2024Q1", "2024Q2"], statements=f, decision_at="2025-02-01T00:00:00Z"
        )["status"]
        == "INCOMPATIBLE_BASIS"
    )


def test_fundamental_future_release_and_revision_filter():
    f = statements()
    assert visible_statements(f, "TEST", "2024-04-01T00:00:00Z").empty
    revision = f.iloc[0].copy()
    revision["revenue"] = 999
    revision["published_at"] = revision["available_at"] = "2025-06-01T00:00:00Z"
    f = pd.concat([f, pd.DataFrame([revision])])
    assert visible_statements(f, "TEST", "2025-02-01T00:00:00Z").iloc[0].revenue == 100


@pytest.mark.parametrize(
    "field,value",
    [
        ("period_end", "2024-04-01"),
        ("period_start", "2024-02-01"),
        ("published_at", "2023-01-01T00:00:00Z"),
        ("available_at", "2027-01-01T00:00:00Z"),
        ("flow_basis", "UNKNOWN"),
        ("scale", 0),
    ],
)
def test_invalid_financial_metadata(field, value):
    f = statements()
    f.loc[0, field] = value
    with pytest.raises(ValueError):
        validate_statements(f)


@pytest.mark.parametrize(
    "numerator,denominator,status",
    [
        (1, 0, "NONPOSITIVE_DENOMINATOR"),
        (1, -1, "NONPOSITIVE_DENOMINATOR"),
        (np.nan, 2, "UNAVAILABLE"),
        (-1, 2, "AVAILABLE"),
    ],
)
def test_ratios(numerator, denominator, status):
    assert ratio(numerator, denominator)["status"] == status


def test_bank_metrics_and_missing_valuation():
    f = statements()
    f["sector"] = "Banking"
    f["market_cap"] = np.nan
    result = get_fundamental_metrics(
        "TEST", "2024Q4", statements=f, decision_at="2025-03-01T00:00:00Z"
    )
    assert result["metrics"]["current_ratio"]["status"] == "NOT_APPLICABLE_BANK"
    assert result["metrics"]["pe"]["status"] == "UNAVAILABLE"
    assert result["metrics"]["roe"]["status"] == "UNAVAILABLE"  # missing opening equity


def test_negative_base_growth_and_absolute_change():
    f = statements()
    f.loc[0, "net_profit"] = -10
    result = calculate_fundamental_change(
        "TEST", ["2024Q1", "2024Q2"], statements=f, decision_at="2025-03-01T00:00:00Z"
    )
    assert result["changes"]["net_profit"]["value"] is None
    assert result["changes"]["net_profit"]["absolute"] == 220


@pytest.mark.parametrize("suffix", ["csv", "parquet"])
def test_financial_import_portable(tmp_path, suffix):
    path = tmp_path / f"synthetic.{suffix}"
    f = statements()
    f.to_csv(path, index=False) if suffix == "csv" else f.to_parquet(path)
    assert len(import_statements(path)) == 4


def test_disclosure_next_session_and_relative_outcomes():
    f = statements().iloc[:1].copy()
    f["published_at"] = f["available_at"] = "2024-04-05T23:59:59+03:00"
    index = pd.bdate_range("2024-04-04", periods=12)
    features = pd.DataFrame({"close": np.arange(100.0, 112.0), "rsi": 40}, index=index)
    benchmark = pd.Series(100.0, index=index)
    r = disclosure_reactions(f, features, benchmark, ticker="TEST")
    assert r.iloc[0].first_eligible_session == "2024-04-08"
    assert r.iloc[0].technical_asof == "2024-04-05"
    assert r.iloc[0].forward_return == pytest.approx(103 / 102 - 1)
    assert r.iloc[0].relative_return == r.iloc[0].forward_return
    assert r.iloc[-1].outcome_status == "RIGHT_CENSORED"


def test_missing_release_no_disclosure_event():
    f = statements().iloc[:1].copy()
    f["available_at"] = None
    idx = pd.bdate_range("2024-04-01", periods=3)
    features = pd.DataFrame({"close": [1.0, 2.0, 3.0]}, index=idx)
    assert disclosure_reactions(f, features, features.close, ticker="TEST").empty


def test_event_fundamental_join_cannot_use_future_release():
    events = pd.DataFrame(
        {
            "event_id": ["1", "2"],
            "ticker": ["TEST"] * 2,
            "event_date": ["2024-04-01", "2024-05-01"],
            "family": ["sector"] * 2,
            "decision_not_before": ["2024-04-01T23:59:59Z", "2024-05-01T23:59:59Z"],
        }
    )
    result = attach_fundamentals(events, statements())
    assert result.iloc[0].fundamental_status == "UNAVAILABLE_OR_STALE"
    assert result.iloc[1].fundamental_period == "2024Q1"


def news():
    return dict(
        id="synthetic",
        headline="Synthetic test news",
        source_url="https://example.org/test",
        publisher="TEST",
        published_at="2024-01-01T12:00:00Z",
        available_at="2024-01-02T12:00:00Z",
        retrieved_at="2024-01-03T12:00:00Z",
        source_snapshot="c" * 64,
        category="interest_rates",
        kind="claim",
        verification_status="UNVERIFIED",
    )


def test_news_asof_duplicate_provenance():
    kwargs = dict(ticker_or_topic=None, date_range=["2024-01-01T00:00:00Z", "2024-01-04T00:00:00Z"])
    assert not get_news_events(**kwargs, records=[news()], decision_at="2024-01-01T18:00:00Z")
    with pytest.raises(ValueError, match="duplicate"):
        get_news_events(**kwargs, records=[news(), news()], decision_at="2024-01-04T00:00:00Z")
    with pytest.raises(ValueError):
        NewsEvent(**(news() | {"verification_status": "SOURCE_VERIFIED"}))


def transcript():
    return dict(
        source_id="synthetic",
        source_url="https://example.org/test",
        speaker_or_channel="Test speaker",
        published_at="2024-01-01T00:00:00Z",
        available_at="2024-01-02T00:00:00Z",
        retrieved_at="2024-01-03T00:00:00Z",
        method="IMPORTED_TRANSCRIPT",
        segments=[dict(start_seconds=0, end_seconds=1, text="Synthetic test opinion")],
    )


def test_speech_approval_and_import_not_recognition(tmp_path):
    path = tmp_path / "synthetic.json"
    path.write_text(json.dumps(transcript()))
    with pytest.raises(ValueError, match="approval"):
        import_transcript(path, {})
    registry = {
        "synthetic": {
            "instructor_approved": True,
            "usage_authorized": True,
            "approval_reference": "SYNTHETIC_TEST_ONLY",
            "source_url": "https://example.org/test",
        }
    }
    result = import_transcript(path, registry)
    assert result["method"] == "IMPORTED_TRANSCRIPT"
    assert not get_speech_features(
        "synthetic", transcripts=[result], registry=registry, decision_at="2024-01-01T12:00:00Z"
    )
    path.write_text(json.dumps(transcript() | {"method": "LOCAL_WHISPER"}))
    with pytest.raises(ValueError, match="cannot claim"):
        import_transcript(path, registry)
    with pytest.raises(ValueError, match="approval"):
        transcribe_finance_video_segment(
            tmp_path / "absent.wav", tmp_path / "absent.pt", transcript(), {}
        )


def test_speech_segments_and_unverified_claims():
    with pytest.raises(ValueError):
        Segment(start_seconds=2, end_seconds=1, text="test")
    with pytest.raises(ValueError):
        Segment(
            start_seconds=0,
            end_seconds=1,
            text="test",
            claims=[{"verification_status": "VERIFIED"}],
        )
    data = transcript()
    data["segments"] *= 2
    with pytest.raises(ValueError, match="overlapping"):
        Transcript(**data)


def test_evidence_does_not_erase_inherited_block_or_commit_opinion():
    row = dict(
        id="1",
        available_at="2024-01-01T00:00:00Z",
        verified=True,
        strict_eligible=True,
        tool_output_hash="a" * 64,
        source_snapshot="b" * 64,
        kind="fact",
    )
    assert len(evidence_bundle([row], ["1"], "2024-02-01T00:00:00Z")["committed_evidence"]) == 1
    assert not evidence_bundle([row], ["1"], "2024-02-01T00:00:00Z", ["CCOLA_block"])[
        "committed_evidence"
    ]
    assert (
        evidence_bundle([row | {"kind": "opinion"}], ["1"], "2024-02-01T00:00:00Z")["gate"]
        == "HARD_BLOCK"
    )
    assert evidence_bundle([], ["missing"], "2024-02-01T00:00:00Z")["gate"] == "HARD_BLOCK"


def test_artifact_hashes_portable_and_tamper_detection(tmp_path):
    identity = {"input_hashes": {}}
    (tmp_path / "test.json").write_bytes(b"{}")
    manifest = {
        "run_id": digest(canonical(identity)),
        "identity": identity,
        "files": {"test.json": digest(b"{}")},
    }
    (tmp_path / "run_manifest.json").write_bytes(canonical(manifest))
    assert verify_context(tmp_path) == 1
    (tmp_path / "test.json").write_bytes(b"changed")
    with pytest.raises(ValueError, match="mismatch"):
        verify_context(tmp_path)


def test_small_sample_and_missing_outcomes_not_counted_as_failures():
    frame = pd.DataFrame(
        {"horizon": [1, 1], "relative_return": [0.1, np.nan], "forward_return": [0.2, np.nan]}
    )
    result = describe(frame, ["horizon"]).iloc[0]
    assert result.valid_n == 1 and result.positive_relative_fraction == 1
    assert result.finding == "INCONCLUSIVE_SMALL_SAMPLE"


def test_numerical_claim_requires_matching_tool_value():
    from macroswing.evidence.context import verify_numeric_claim

    output = {"revenue": 123.0, "source_snapshot": "a" * 64}
    assert (
        verify_numeric_claim(123, tool_output=output, field="revenue")["verification_status"]
        == "VERIFIED"
    )
    assert (
        verify_numeric_claim(124, tool_output=output, field="revenue")["verification_status"]
        == "REJECTED"
    )
    assert (
        verify_numeric_claim(123, tool_output=output, field="absent")["verification_status"]
        == "UNVERIFIED"
    )


def test_announced_future_policy_not_effective_early():
    f = pd.DataFrame([observation(series_id="TCMB_POLICY", value=10, effective_date="2024-02-10")])
    r = regime_history(f, pd.date_range("2024-02-05", "2024-02-11"))
    assert pd.isna(r.iloc[0].TCMB_POLICY)
    assert r.iloc[-1].TCMB_POLICY == 10
    f["published_at"] = f["available_at"] = None
    r = regime_history(f, pd.date_range("2024-02-05", "2024-02-11"))
    assert r.TCMB_POLICY.isna().all()
