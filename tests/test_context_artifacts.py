"""Integration checks on actual cached research; no synthetic research artifacts."""

import json
from pathlib import Path

import pandas as pd
import pytest

from macroswing.evidence.research import verify_context
from macroswing.fundamentals.context import get_fundamental_metrics
from macroswing.macro.context import regime_history
from macroswing.news.context import NewsEvent

ROOT = Path(__file__).resolve().parents[1]
LATEST = ROOT / "reports/context04/latest.json"
pytestmark = pytest.mark.skipif(not LATEST.exists(), reason="genuine local context run unavailable")


@pytest.fixture(scope="module")
def run():
    return ROOT / json.loads(LATEST.read_text())["path"]


def test_real_context_integrity_and_no_fabricated_rows(run):
    assert verify_context(run, ROOT) == 22
    summary = json.loads((run / "summary.json").read_text())
    assert summary["macro_series"] == 7
    assert summary["fundamental_companies"] == 1
    assert summary["synthetic_research_rows"] == 0
    assert summary["disclosure_events"] == 10
    assert summary["valid_disclosure_outcomes"] == 38


def test_genuine_macro_strict_use_blocked_and_cpi_not_monthend_available(run):
    macro = pd.read_parquet(run / "macro_observations.parquet")
    assert macro.available_at.isna().all()
    cpi = macro[macro.series_id.eq("TR_CPI_YOY")]
    assert (
        pd.to_datetime(cpi.assumed_available_at, utc=True).dt.date
        > pd.to_datetime(cpi.observation_period).dt.date
    ).all()
    strict = regime_history(macro, pd.date_range("2024-01-01", periods=3))
    assert strict.domestic_policy.eq("UNKNOWN").all()


def test_genuine_quarter_calculation_and_original_current_columns(run):
    f = pd.read_parquet(run / "fundamentals.parquet")
    metrics = get_fundamental_metrics(
        "THYAO", "2024Q2", statements=f, decision_at="2024-08-05T23:59:59+03:00", exploratory=True
    )
    # Verified against the rendered issuer statement: 10,430 YTD less 4,769 Q1.
    assert metrics["quarterly"]["revenue"] == 5661
    assert metrics["quarterly"]["net_profit"] == 943
    assert metrics["metrics"]["ebitda_margin"]["status"] == "UNAVAILABLE"
    assert (
        get_fundamental_metrics(
            "THYAO", "2024Q2", statements=f, decision_at="2024-08-05T23:59:59+03:00"
        )["status"]
        == "UNAVAILABLE"
    )


def test_genuine_event_time_alignment_and_missing_windows(run):
    events = pd.read_parquet(run / "disclosure_reactions.parquet")
    assert (
        pd.to_datetime(events.first_eligible_session).dt.date
        > pd.to_datetime(events.available_at, utc=True).dt.tz_convert("Europe/Istanbul").dt.date
    ).all()
    assert set(events.horizon) == {1, 5, 20, 60, 120}
    assert len(events) == 50
    assert not events.historically_actionable.any()
    assert events.finding.eq("INCONCLUSIVE_SMALL_SAMPLE").all()
    valid = events[events.outcome_status.eq("AVAILABLE")]
    assert (
        abs(valid.relative_return - (valid.forward_return - valid.benchmark_return)) < 1e-12
    ).all()


def test_real_news_speech_and_commitment(run):
    news = json.loads((run / "news_events.json").read_text())
    assert len(news) == 3
    for item in news:
        assert NewsEvent.model_validate(item).publisher == "Federal Reserve Board"
    speech = json.loads((run / "speech_coverage.json").read_text())
    assert speech["status"] == "BLOCKED" and speech["transcriptions_executed"] == 0
    evidence = json.loads((run / "evidence_safe_failure.json").read_text())
    assert evidence["observed_context"] and not evidence["committed_evidence"]
    assert evidence["gate"] == "HARD_BLOCK"


def test_real_context_join_causal_and_all_mr03_events_retained(run):
    f = pd.read_parquet(run / "event_context.parquet")
    assert len(f) == 317743 and f.event_id.is_unique
    available = f[f.fundamental_status.eq("EXPLORATORY_AVAILABLE")]
    assert available.ticker.eq("THYAO").all()
    assert (available.fundamental_available_at <= available.decision_at).all()
    assert not f.ticker.eq("CCOLA").any()
