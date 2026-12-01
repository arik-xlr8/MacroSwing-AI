"""Actual Streamlit widget tests; review mutations use isolated synthetic test cases only."""

import copy
import json
from uuid import uuid4

import pytest
from streamlit.testing.v1 import AppTest

from macroswing.agents.provider import Provider, ProviderSettings
from macroswing.agents.roles import GroundedChoice
from macroswing.harness.application import ROOT, ResearchApplication
from macroswing.memory.store import DecisionStore
from macroswing.presentation.app import PAGES
from macroswing.presentation.services import Repository


def app(page="Dashboard", ticker="ASELS"):
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60).run()
    at.sidebar.selectbox[0].set_value(ticker)
    at.sidebar.radio[0].set_value(page).run()
    return at


def button(at, label):
    return next(b for b in at.button if b.label == label)


def select(at, label):
    return next(s for s in at.selectbox if s.label == label)


def assert_clean(at):
    assert not at.exception, [x.message for x in at.exception]
    assert not at.error, [x.value for x in at.error]


@pytest.mark.parametrize("page", PAGES)
def test_every_page_executes_widgets_against_genuine_artifacts(page):
    at = app(page, "THYAO" if page == "Fundamentals" else "ASELS")
    assert_clean(at)


def test_dashboard_reads_real_statistics_and_verified_demo_buttons():
    at = app()
    expected = Repository(ROOT).summaries()
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Historical events"] == f"{expected['patterns']['events']:,}"
    at.button(key="demo_2").click().run()
    assert_clean(at)
    assert at.session_state["demo_case"]["action"] == "REJECT_SIGNAL"
    assert any("RECORDED REPLAY" in x.value for x in at.info)
    at.button(key="new_demo_4").click().run()
    assert at.sidebar.radio[0].value == "AI Research Assistant"
    assert at.sidebar.selectbox[0].value == "THYAO"


def test_stock_selection_date_range_and_plotly_charts():
    at = app("Stock Explorer", "THYAO")
    assert len(at.get("plotly_chart")) == 3
    at.date_input(key="stock_start").set_value("2025-01-01").run()
    assert_clean(at)
    at.sidebar.selectbox[0].set_value("CCOLA").run()
    assert any("HARD_BLOCK" in x.value for x in at.error)
    assert not at.get("plotly_chart")


def test_pattern_family_horizon_and_individual_outcome_filters():
    at = app("Pattern Discovery")
    select(at, "Pattern family").set_value("reversal")
    at.selectbox(key="pattern_horizon").set_value(5).run()
    select(at, "Inspect pattern").set_value("bb_lower_touch").run()
    assert_clean(at)
    assert any("bb_lower_touch" in str(d.value) for d in at.dataframe)
    select(at, "Outcome period").set_value("validation").run()
    assert_clean(at)


def test_technical_indicator_and_sector_insufficient_peer_controls():
    at = app("Technical Analysis")
    select(at, "Momentum / volatility").set_value("atr").run()
    at.multiselect[0].set_value(["sma", "ema", "supertrend", "cloud_a", "cloud_b"]).run()
    assert_clean(at)
    at.sidebar.radio[0].set_value("Sector Analysis").run()
    assert len(at.dataframe) >= 2
    select(at, "Sector peer group").set_value("Technology / Defense").run()
    assert any("insufficient" in x.value for x in at.warning)


def test_fundamental_quarter_macro_series_and_missing_company():
    at = app("Fundamentals", "THYAO")
    select(at, "Financial quarter").set_value("2025Q4").run()
    assert_clean(at)
    assert len(at.get("plotly_chart")) == 1
    at.sidebar.selectbox[0].set_value("ASELS").run()
    assert any("No genuine" in x.value for x in at.warning)
    at.sidebar.radio[0].set_value("Macro & Context").run()
    for series in ["USDTRY", "EURTRY", "TCMB_POLICY", "FED_UPPER", "TR_CPI_YOY"]:
        select(at, "Macroeconomic series").set_value(series).run()
        assert_clean(at)


def test_cached_and_custom_cost_capital_backtest_submission():
    at = app("Strategy & Backtesting")
    assert_clean(at)
    assert len(at.get("plotly_chart")) == 2
    next(r for r in at.radio if r.label == "Simulation mode").set_value(
        "On-demand simulation"
    ).run()
    next(n for n in at.number_input if n.label == "Initial simulated capital (TRY)").set_value(
        200000.0
    )
    next(n for n in at.number_input if n.label == "Commission per side (bps)").set_value(15.0)
    button(at, "Run simulation").click().run()
    assert_clean(at)
    result = at.session_state["simulation_result"]
    assert result["spec"]["initial_capital"] == 200000
    assert result["spec"]["commission_bps"] == 15
    assert result["metrics"]["trades"] > 0
    assert set(result["benchmarks"]) == {"Buy-and-Hold", "XU100"}
    assert not result["evaluation"]["candidate_eligible"]
    original = result["metrics"]
    next(n for n in at.number_input if n.label == "Initial simulated capital (TRY)").set_value(
        300000.0
    ).run()
    assert at.session_state["simulation_result"]["metrics"] == original


def test_offline_ai_submission_calls_mcp_and_does_not_rerun_on_widget_change(tmp_path, monkeypatch):
    monkeypatch.setenv("MACROSWING_MEMORY_PATH", str(tmp_path / "isolated.sqlite3"))
    at = app("AI Research Assistant")
    select(at, "Research provider").set_value("offline").run()
    button(at, "Run research").click().run()
    assert_clean(at)
    case = at.session_state["analysis_case"]
    assert len(case["tool_calls"]) == 17
    assert case["explanation"]["mode"] == "DETERMINISTIC_GROUNDED_FALLBACK_NOT_LLM"
    assert case["review"]["status"] == "PENDING_REVIEW"
    assert case["committed_evidence"]
    assert all(c["transport"] == "MCP_STDIO" for c in case["tool_calls"])
    select(at, "Research horizon").set_value(20).run()
    assert at.session_state["analysis_case"]["analysis_id"] == case["analysis_id"]
    at.sidebar.radio[0].set_value("Decision History").run()
    button(at, "Verify and replay saved analysis").click().run()
    assert_clean(at)
    assert at.success


def test_unreachable_provider_ui_falls_back_without_false_live_label(tmp_path, monkeypatch):
    monkeypatch.setenv("MACROSWING_MEMORY_PATH", str(tmp_path / "failure.sqlite3"))
    monkeypatch.setenv("MACROSWING_PROVIDER", "ollama")
    monkeypatch.setenv("MACROSWING_MODEL", "unavailable-test-model")
    monkeypatch.setenv("MACROSWING_OLLAMA_URL", "http://127.0.0.1:9")
    monkeypatch.setenv("MACROSWING_PROVIDER_TIMEOUT", "0.1")
    monkeypatch.setenv("MACROSWING_PROVIDER_RETRIES", "0")
    at = app("AI Research Assistant")
    button(at, "Run research").click().run()
    assert_clean(at)
    case = at.session_state["analysis_case"]
    assert case["explanation"]["mode"] == "DETERMINISTIC_GROUNDED_FALLBACK_NOT_LLM"
    assert any(a["status"] == "ERROR" for a in case["provider_audit"])


@pytest.mark.parametrize("decision", ["ACCEPT", "MODIFY", "REJECT"])
def test_real_review_widgets_write_only_to_isolated_fixture_memory(tmp_path, monkeypatch, decision):
    path = tmp_path / "synthetic-review-fixture.sqlite3"
    monkeypatch.setenv("MACROSWING_MEMORY_PATH", str(path))
    case = copy.deepcopy(Repository(ROOT).recorded_demo(2))
    case.update(
        analysis_id=str(uuid4()),
        question="SYNTHETIC UI REVIEW FIXTURE - copied evidence, no real reviewer",
    )
    store = DecisionStore(path)
    store.save(case)
    at = app("Decision History")
    next(x for x in at.text_input if x.label == "Reviewer name").set_value(
        "SYNTHETIC TEST REVIEWER"
    )
    next(x for x in at.text_area if x.label == "Review reasoning").set_value(
        "Synthetic UI integration test only"
    )
    select(at, "Review decision").set_value(decision)
    button(at, "Save human review").click().run()
    assert_clean(at)
    reviewed = store.get(case["analysis_id"])
    assert reviewed["review"]["status"] == decision
    assert reviewed["state"] == "LOG_AND_CLOSE"
    assert not reviewed["candidate_eligible"]


def test_quality_verification_button_and_grounding_index_bounds(tmp_path):
    at = app("Data Quality")
    button(at, "Verify all preserved research snapshots").click().run()
    assert_clean(at)
    assert at.success
    assert GroundedChoice.model_validate(
        {"evidence_ids": ["actual"], "fact_indices": [0], "interpretations": ["EXPLORATORY_ONLY"]}
    )
    with pytest.raises(ValueError):
        GroundedChoice.model_validate(
            {"evidence_ids": [], "fact_indices": [], "interpretations": []}
        )


def test_ccola_review_cannot_remove_hard_block(tmp_path):
    case = copy.deepcopy(Repository(ROOT).recorded_demo(5))
    case["analysis_id"] = str(uuid4())
    store = DecisionStore(tmp_path / "synthetic-block.sqlite3")
    store.save(case)
    service = ResearchApplication(ROOT, provider=Provider(ProviderSettings()), store=store)
    with pytest.raises(ValueError, match="cannot remove"):
        service.review(case["analysis_id"], "MODIFY", "SYNTHETIC", "test", "INVESTIGATE")


def test_saved_live_grounding_evidence_is_exact_if_present():
    path = ROOT / "reports/ui07/live_grounding_case.json"
    assert path.exists()
    case = json.loads(path.read_text())
    assert case["explanation"]["mode"] == "LIVE_LLM_EVIDENCE_VALIDATED"
    from macroswing.harness.workflow import resolve

    evidence = {e["evidence_id"]: e for e in case["committed_evidence"]}
    for fact in case["explanation"]["facts"]:
        assert resolve(evidence[fact["evidence_id"]], fact["field"]) == fact["value"]
