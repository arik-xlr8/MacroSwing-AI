"""Final acceptance regression tests; synthetic cases are labelled test-only."""

import asyncio
from copy import deepcopy

from macroswing.agents.provider import Provider, ProviderSettings
from macroswing.harness.application import ROOT, ResearchApplication
from macroswing.memory.store import DecisionStore
from macroswing.presentation.audit import committed_tables, execution_status, horizon_warnings
from macroswing.presentation.services import Repository, application


def test_horizon_transparency():
    assert horizon_warnings("Use 60-trading-day returns", 5)
    assert horizon_warnings("medium-term research", 5)
    assert not horizon_warnings("60 trading sessions", 60)
    assert not horizon_warnings("2015 to 2026 history", 60)


def test_source_edition_launcher_does_not_claim_research_files(tmp_path, monkeypatch, capsys):
    from macroswing.presentation.launch import main

    (tmp_path / "SOURCE_EDITION.txt").write_text("Synthetic source-edition fixture")
    monkeypatch.setenv("BIST_ROOT", str(tmp_path))
    monkeypatch.setattr("sys.argv", ["launcher", "--check"])
    main()
    output = capsys.readouterr().out
    assert "full research requires authorized cache" in output
    assert "required research files found" not in output
    assert "edition-specific startup checks passed" in output


def test_application_about_identification(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    (tmp_path / "SOURCE_EDITION.txt").write_text("Synthetic source-edition fixture")
    (tmp_path / "DATA_ACCESS_AND_RIGHTS.md").write_text("Synthetic data-access notice")
    monkeypatch.setenv("BIST_ROOT", str(tmp_path))
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    assert not at.exception
    about = next(m.value for m in at.sidebar.markdown if "20190808027" in m.value)
    for value in (
        "Yağız Ömür Arık",
        "Akdeniz University",
        "Computer Engineering",
        "CSE-481 Engineering Economics",
        "Dr. Alper Özcan",
        "Fall 2026",
        "November 30, 2026",
    ):
        assert value in about


def test_historical_audit_is_read_only():
    case = application().get_analysis("c8adb117-ed7b-40de-b032-36d6147e1d68")
    before = deepcopy(case)
    status = execution_status(case)
    assert status["live_inference_succeeded"] and status["final_explanation_evidence_validated"]
    assert status["mcp_successes"] == 17 and status["mcp_failures"] == 0
    assert status["deterministic_role_fallbacks"] == 7
    assert case == before


def test_explicit_sixty_session_backtest(tmp_path):
    app = ResearchApplication(
        ROOT, provider=Provider(ProviderSettings()), store=DecisionStore(tmp_path / "test.sqlite3")
    )
    case = asyncio.run(
        app.analyze_query(
            "SYNTHETIC TEST REQUEST: ASELS Bollinger benchmark over 60 trading days",
            ticker="ASELS",
            horizon=60,
        )
    )
    assert case["state"] == "HUMAN_REVIEW"
    back = next(c for c in case["tool_calls"] if c["tool"] == "run_backtest")
    assert back["arguments"]["horizon"] == 60
    assert back["result"]["data"]["result"]["spec"]["holding_sessions"] == 60
    pats, metrics = committed_tables(case)
    assert pats and all(r["horizon"] == 60 for r in pats)
    assert metrics[0]["holding_sessions"] == 60
    assert all("median_return" in p and "hit_rate" in p for p in pats)
    registry = Repository().artifact_json("reports/mr03", "pattern_registry.json")
    for p in pats:
        actual = next(r for r in registry if r["registry_id"] == p["registry_id"])["test"]
        assert p["median_return"] == actual["returns"]["median"]
        assert p["hit_rate"] == actual["hit_rate"]
    assert app.replay(case["analysis_id"])["case"] == case
