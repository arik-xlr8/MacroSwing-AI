"""QA tests: Streamlit pages in a fresh clone without the private data cache.

No synthetic financial data is created. The decision memory is redirected to tmp_path
through MACROSWING_MEMORY_PATH, so the repository's data/memory is never opened by
these tests. The source-edition test points BIST_ROOT at a tmp directory that contains
only a marker file and a copy of DATA_ACCESS_AND_RIGHTS.md.
"""

import shutil
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from macroswing.presentation.app import PAGES

REPO = Path(__file__).resolve().parents[1]
APP = str(REPO / "streamlit_app.py")
DATA_PAGES = {
    "Dashboard",
    "Stock Explorer",
    "Pattern Discovery",
    "Technical Analysis",
    "Sector Analysis",
    "Fundamentals",
    "Macro & Context",
    "Strategy & Backtesting",
    "Experiments",
    "Data Quality",
}
CACHE_PRESENT = (REPO / "reports/mr03/summary.json").exists()


@pytest.fixture(autouse=True)
def isolated_memory(tmp_path, monkeypatch):
    monkeypatch.setenv("MACROSWING_MEMORY_PATH", str(tmp_path / "qa_ui_memory.sqlite3"))
    monkeypatch.delenv("BIST_ROOT", raising=False)
    monkeypatch.setenv("MACROSWING_PROVIDER", "offline")


def open_page(page, ticker="ASELS"):
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception, [e.message for e in at.exception]
    at.sidebar.selectbox[0].set_value(ticker)
    at.sidebar.radio[0].set_value(page).run()
    return at


def test_twelve_pages_declared():
    assert len(PAGES) == 12


@pytest.mark.parametrize("page", PAGES)
def test_page_renders_without_uncaught_exception(page):
    at = open_page(page, "THYAO" if page == "Fundamentals" else "ASELS")
    assert not at.exception, [e.message for e in at.exception]
    assert at.sidebar.radio[0].value == page
    if CACHE_PRESENT:
        return
    errors = [e.value for e in at.error]
    if page in DATA_PAGES:
        # graceful degradation: one caught error + an explanatory st.info
        assert len(errors) == 1 and errors[0].startswith("FileNotFoundError")
        assert any("no missing research values are synthesized" in i.value for i in at.info)
    else:
        assert errors == []


@pytest.mark.skipif(CACHE_PRESENT, reason="only meaningful without the private cache")
def test_offline_ai_submission_without_cache_is_handled(tmp_path):
    at = open_page("AI Research Assistant")
    at.button[0].click().run(timeout=120)
    assert not at.exception, [e.message for e in at.exception]
    case = at.session_state["analysis_case"]
    # fails safe: MCP server cannot start -> hard block, never a candidate
    assert case["state"] == "LOG_AND_CLOSE" and case["status"] == "HARD_BLOCK"
    assert case["action"] == "ANALYSIS_UNSAFE" and case["candidate_eligible"] is False
    assert case["tool_calls"] == [] and len(case["skipped_states"]) == 15
    # F-17: the only recorded reason is opaque
    assert case["warnings"] == ["workflow_failed:ExceptionGroup"]


def test_decision_history_with_empty_isolated_memory():
    at = open_page("Decision History")
    assert not at.exception and not at.error


def test_source_edition_shows_data_access_screen(tmp_path, monkeypatch):
    root = tmp_path / "source edition Ç"
    root.mkdir()
    (root / "SOURCE_EDITION.txt").write_text("QA marker", encoding="utf-8")
    shutil.copy(REPO / "DATA_ACCESS_AND_RIGHTS.md", root / "DATA_ACCESS_AND_RIGHTS.md")
    monkeypatch.setenv("BIST_ROOT", str(root))
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception and not at.error
    assert "academic source edition" in at.title[0].value
    assert any("redistribution permission" in w.value for w in at.warning)
    assert not at.sidebar.radio  # no research workspace is offered


@pytest.mark.xfail(
    strict=True,
    reason="F-16: app.py:913 shows str(exc), so the UI displays absolute local paths "
    "(including the OS username) in FileNotFoundError messages.",
)
@pytest.mark.skipif(CACHE_PRESENT, reason="only meaningful without the private cache")
def test_ui_error_does_not_expose_absolute_paths():
    at = open_page("Dashboard")
    assert str(REPO) not in at.error[0].value.replace("\\\\", "\\")
