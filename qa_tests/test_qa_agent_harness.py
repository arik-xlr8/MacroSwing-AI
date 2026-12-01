"""QA tests: agent harness offline. SYNTHETIC FIXTURES ONLY, no research data, no network.

Covers the state machine (17 states), the 6 role definitions, tool authorization guards,
provider configuration with no key and with a bad key (HTTP is mocked, so no real request
is made), and the SQLite decision memory using pytest tmp_path only.
"""

import os
import sqlite3
from uuid import uuid4

import httpx
import pytest
from pydantic import ValidationError

from macroswing.agents import provider as provider_module
from macroswing.agents.provider import Provider, ProviderError, ProviderSettings
from macroswing.agents.roles import ROLES, Selection
from macroswing.core.contracts import HarnessState
from macroswing.harness.application import ResearchApplication
from macroswing.harness.workflow import (
    STATE_ROLE,
    STATE_TOOLS,
    STATES,
    authorize,
    hard_stop,
    transition,
    validate_explanation,
)
from macroswing.mcp_server.catalog import TOOLS
from macroswing.memory.store import DecisionStore

EXPECTED_STATES = [
    "START",
    "SELECT_UNIVERSE",
    "LOAD_MARKET_DATA",
    "CHECK_DATA_QUALITY",
    "CALCULATE_TECHNICALS",
    "RUN_SECTOR_RELATIVE_ANALYSIS",
    "RUN_PATTERN_AND_REVERSAL_ANALYSIS",
    "LOAD_FUNDAMENTALS",
    "LOAD_MACRO_CONTEXT",
    "LOAD_NEWS_AND_SPEECH_CONTEXT",
    "BUILD_EVIDENCE",
    "PREVIEW_STRATEGIES",
    "RUN_BACKTEST",
    "RISK_GATE",
    "GENERATE_EXPLANATION",
    "HUMAN_REVIEW",
    "LOG_AND_CLOSE",
]


def synthetic_case(**kwargs):
    """SYNTHETIC QA fixture: not an analysis, never persisted outside tmp_path."""
    case = {
        "analysis_id": str(uuid4()),
        "question": "QA SYNTHETIC fixture",
        "state": "START",
        "status": "RUNNING",
        "review": {"status": "PENDING_REVIEW"},
        "action": "REJECT_SIGNAL",
        "tool_calls": [],
        "transitions": [],
        "warnings": [],
        "candidate_eligible": False,
    }
    return case | kwargs


def succeed_state_tools(case, state):
    for tool in STATE_TOOLS.get(state, []):
        case["tool_calls"].append(
            {"state": state, "tool": tool, "status": "SUCCESS", "result": {"status": "OK"}}
        )


# ---------------------------------------------------------------- state machine


def test_seventeen_states_in_documented_order():
    assert STATES == EXPECTED_STATES
    assert len(HarnessState) == 17


def test_full_happy_path_requires_every_guard():
    case = synthetic_case()
    for target in STATES[1:-1]:
        succeed_state_tools(case, case["state"])
        if case["state"] == "RISK_GATE":
            case["gate"] = {"status": "INVESTIGATE"}
        if case["state"] == "GENERATE_EXPLANATION":
            case["explanation"] = {"action": "REJECT_SIGNAL"}
        transition(case, target)
    assert case["state"] == "HUMAN_REVIEW"
    assert len(case["transitions"]) == 15
    with pytest.raises(ValueError, match="real human review"):
        transition(case, "LOG_AND_CLOSE")
    case["review"] = {"status": "REJECT"}
    transition(case, "LOG_AND_CLOSE")
    assert case["state"] == "LOG_AND_CLOSE"


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("START", "LOAD_MARKET_DATA"),  # skip
        ("LOAD_MARKET_DATA", "SELECT_UNIVERSE"),  # backwards
        ("RISK_GATE", "RISK_GATE"),  # self loop
        ("START", "LOG_AND_CLOSE"),  # jump to end without hard_stop
    ],
)
def test_illegal_transitions(current, target):
    case = synthetic_case(state=current, gate={}, explanation={})
    with pytest.raises(ValueError, match="illegal state transition"):
        transition(case, target)
    assert case["state"] == current and case["transitions"] == []


def test_unknown_target_state_rejected():
    with pytest.raises(ValueError):
        transition(synthetic_case(), "BUY_NOW")


def test_partial_failed_or_misattributed_tools_do_not_satisfy_guard():
    case = synthetic_case(state="LOAD_MARKET_DATA")
    case["tool_calls"] = [
        {"state": "LOAD_MARKET_DATA", "tool": "get_stock_history", "status": "SUCCESS"},
        {"state": "LOAD_MARKET_DATA", "tool": "get_index_history", "status": "ERROR"},
    ]
    with pytest.raises(ValueError, match="required state tools"):
        transition(case, "CHECK_DATA_QUALITY")
    # success recorded under a different state must not count
    case["tool_calls"][1] = {"state": "START", "tool": "get_index_history", "status": "SUCCESS"}
    with pytest.raises(ValueError, match="required state tools"):
        transition(case, "CHECK_DATA_QUALITY")


def test_quality_block_forbids_normal_progress():
    case = synthetic_case(state="CHECK_DATA_QUALITY")
    case["tool_calls"] = [
        {
            "state": "CHECK_DATA_QUALITY",
            "tool": "check_data_quality",
            "status": "SUCCESS",
            "result": {"status": "BLOCKED_DATA_QUALITY"},
        }
    ]
    with pytest.raises(ValueError, match="hard quality block"):
        transition(case, "CALCULATE_TECHNICALS")


@pytest.mark.parametrize(
    ("state", "missing"), [("RISK_GATE", "gate"), ("GENERATE_EXPLANATION", "explanation")]
)
def test_gate_and_explanation_guards(state, missing):
    case = synthetic_case(state=state)
    with pytest.raises(ValueError):
        transition(case, STATES[STATES.index(state) + 1])


def test_hard_stop_from_every_state_lists_exact_skipped_states():
    for i, state in enumerate(STATES[:-1]):
        case = synthetic_case(state=state)
        hard_stop(case, "QA synthetic block")
        assert case["state"] == "LOG_AND_CLOSE"
        assert case["action"] == "ANALYSIS_UNSAFE" and case["candidate_eligible"] is False
        assert [s["state"] for s in case["skipped_states"]] == STATES[i + 1 : -1]
        assert case["transitions"][-1]["kind"] == "SAFE_TERMINATION"


# ---------------------------------------------------------------- roles and guards


def test_six_roles_cover_exactly_the_17_tools():
    assert len(ROLES) == 6
    union = {t for r in ROLES.values() for t in r["tools"]}
    assert union == set(TOOLS)
    assert {t for tools in STATE_TOOLS.values() for t in tools} == set(TOOLS)


def test_every_state_role_can_run_its_state_tools():
    for state, tools in STATE_TOOLS.items():
        role = STATE_ROLE[state]
        for tool in tools:
            authorize(state, tool, role, ROLES)  # must not raise


@pytest.mark.parametrize(
    ("state", "tool", "role"),
    [
        ("RUN_BACKTEST", "run_backtest", "risk"),  # wrong role
        ("CHECK_DATA_QUALITY", "run_backtest", "strategy"),  # wrong state
        ("START", "get_stock_history", "market"),  # state without tools
        ("LOAD_MARKET_DATA", "shell_exec", "market"),  # unknown tool
        ("RISK_GATE", "check_data_quality", "risk"),  # risk gate is deterministic
    ],
)
def test_authorize_rejects(state, tool, role):
    with pytest.raises(ValueError, match="forbidden"):
        authorize(state, tool, role, ROLES)


def test_selection_schema_caps_tool_and_evidence_lists():
    with pytest.raises(ValidationError):
        Selection(tools=["a"] * 6, evidence_ids=[])
    with pytest.raises(ValidationError):
        Selection(tools=[], evidence_ids=["e"] * 21)


def _explanation(value):
    return {
        "action": "REJECT_SIGNAL",
        "evidence_ids": ["E1"],
        "claims": [{"evidence_id": "E1", "path": "data.flag", "value": value}],
        "interpretations": [],
    }


def test_int_claim_for_bool_field_rejected():
    observed_bool = {"E1": {"data": {"flag": True}}}
    with pytest.raises(ValueError):
        validate_explanation(_explanation(1), observed_bool, "REJECT_SIGNAL", [])


@pytest.mark.xfail(
    strict=True,
    reason="BUG F-13: workflow.py:126 only checks `type(actual) is bool`; a bool claim "
    "True is accepted for an integer field whose value is 1 (True == 1).",
)
def test_bool_claim_for_int_field_rejected():
    observed_int = {"E1": {"data": {"flag": 1}}}
    with pytest.raises(ValueError):
        validate_explanation(_explanation(True), observed_int, "REJECT_SIGNAL", [])


def test_claim_path_cannot_escape_evidence():
    observed = {"E1": {"data": {"items": [10, 20]}}}
    for path in ("data.items.5", "data.__class__", "data", "../data.items.0", "data.items.x"):
        bad = _explanation(10) | {"claims": [{"evidence_id": "E1", "path": path, "value": 10}]}
        with pytest.raises(ValueError):
            validate_explanation(bad, observed, "REJECT_SIGNAL", [])
    ok = _explanation(20) | {
        "claims": [{"evidence_id": "E1", "path": "data.items.-1", "value": 20}]
    }
    assert validate_explanation(ok, observed, "REJECT_SIGNAL", [])  # negative index resolves


# ---------------------------------------------------------------- provider configuration


@pytest.fixture
def no_network(monkeypatch):
    class Forbidden:
        def __init__(self, *a, **k):
            raise AssertionError("network client must not be created")

    monkeypatch.setattr(provider_module.httpx, "AsyncClient", Forbidden)


def run(coro):
    import asyncio

    return asyncio.run(coro)


@pytest.mark.parametrize(
    ("settings", "status"),
    [
        ({}, "OFFLINE_FALLBACK"),
        ({"provider": "openai"}, "MISSING_MODEL"),
        ({"provider": "openai", "model": "qa-model"}, "MISSING_CREDENTIALS"),
        (
            {"provider": "openai", "model": "qa-model", "api_key": "sk-QA-FAKE"},
            "PAID_INFERENCE_NOT_AUTHORIZED",
        ),
        ({"provider": "ollama"}, "MISSING_MODEL"),
        ({"provider": "ollama", "model": "qa-model"}, "CONFIGURED_NOT_YET_VERIFIED"),
    ],
)
def test_provider_availability_matrix(settings, status):
    assert Provider(ProviderSettings(**settings)).availability()["status"] == status


@pytest.mark.parametrize(
    "settings",
    [
        {},
        {"provider": "openai", "model": "qa-model"},
        {"provider": "openai", "model": "qa-model", "api_key": "sk-QA-FAKE"},
    ],
)
def test_unconfigured_provider_never_opens_network(no_network, settings):
    p = Provider(ProviderSettings(**settings))
    with pytest.raises(ProviderError):
        run(p.generate(Selection, {"q": 1}, "QA"))


def test_bad_key_is_retried_then_fails_closed_without_leaking(monkeypatch):
    """HTTP is mocked: a 401 for a fake key. No real request leaves the process."""
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(401, json={"error": "invalid_api_key"})

    real = httpx.AsyncClient

    def mocked(*a, **k):
        k["transport"] = httpx.MockTransport(handler)
        return real(*a, **k)

    monkeypatch.setattr(provider_module.httpx, "AsyncClient", mocked)
    settings = ProviderSettings(
        provider="openai",
        model="qa-model",
        api_key="sk-QA-FAKE-KEY-123",
        allow_paid=True,
        retries=2,
        base_url="https://qa.invalid/v1",
    )
    p = Provider(settings)
    with pytest.raises(ProviderError, match="PROVIDER_FAILED_OR_INVALID_RESPONSE"):
        run(p.generate(Selection, {"q": 1}, "QA"))
    assert len(seen) == 3  # retries + 1
    assert seen[0].headers["authorization"] == "Bearer sk-QA-FAKE-KEY-123"
    assert [a["status"] for a in p.audit] == ["ERROR"] * 3
    assert all(a["error_type"] == "HTTPStatusError" for a in p.audit)
    blob = repr(p.audit) + repr(settings) + settings.model_dump_json() + str(settings.model_dump())
    assert "sk-QA-FAKE-KEY-123" not in blob


def test_malformed_model_json_fails_closed(monkeypatch):
    def handler(request):
        return httpx.Response(200, json={"message": {"content": '{"tools": "not-a-list"}'}})

    real = httpx.AsyncClient
    monkeypatch.setattr(
        provider_module.httpx,
        "AsyncClient",
        lambda *a, **k: real(*a, **(k | {"transport": httpx.MockTransport(handler)})),
    )
    p = Provider(ProviderSettings(provider="ollama", model="qa", retries=0))
    with pytest.raises(ProviderError):
        run(p.generate(Selection, {}, "QA"))
    assert p.audit[0]["error_type"] == "ValidationError"


@pytest.mark.parametrize(
    "bad",
    [
        {"provider": "anthropic"},
        {"timeout": 0},
        {"timeout": 61},
        {"retries": 3},
        {"max_tokens": 127},
        {"unexpected": 1},
    ],
)
def test_provider_settings_bounds(bad):
    with pytest.raises(ValidationError):
        ProviderSettings(**bad)


def test_environment_loader_reads_dotenv_and_mutates_process_env(tmp_path):
    """Documents F-14: ProviderSettings.environment() uses load_dotenv(), which copies
    the .env secrets into os.environ for the rest of the process (inherited by the MCP
    and Streamlit subprocesses)."""
    keys = [k for k in os.environ if k.startswith("MACROSWING_")]
    saved = {k: os.environ.pop(k) for k in keys}
    (tmp_path / ".env").write_text(
        "MACROSWING_PROVIDER=openai\nMACROSWING_MODEL=qa\nMACROSWING_API_KEY=sk-QA-DOTENV\n",
        encoding="utf-8",
    )
    try:
        s = ProviderSettings.environment(tmp_path)
        assert s.provider == "openai" and s.api_key == "sk-QA-DOTENV"
        assert Provider(s).availability()["status"] == "PAID_INFERENCE_NOT_AUTHORIZED"
        assert os.environ.get("MACROSWING_API_KEY") == "sk-QA-DOTENV"  # leaked into env
    finally:
        for k in [k for k in os.environ if k.startswith("MACROSWING_")]:
            del os.environ[k]
        os.environ.update(saved)


def test_environment_without_dotenv_is_offline(tmp_path, monkeypatch):
    for k in [k for k in os.environ if k.startswith("MACROSWING_") or k == "OPENAI_API_KEY"]:
        monkeypatch.delenv(k)
    s = ProviderSettings.environment(tmp_path)
    assert s.provider == "offline" and s.api_key == ""


# ---------------------------------------------------------------- memory store (tmp only)


@pytest.fixture
def store(tmp_path):
    return DecisionStore(tmp_path / "qa_memory.sqlite3")


def test_store_roundtrip_and_revision_chain(store):
    case = synthetic_case()
    h1 = store.save(case)
    h2 = store.save(case | {"status": "UPDATED"})
    assert h1 != h2
    assert store.get(case["analysis_id"])["status"] == "UPDATED"
    with sqlite3.connect(store.path) as db:
        rows = db.execute(
            "SELECT revision, previous_hash FROM revisions ORDER BY revision"
        ).fetchall()
    assert rows == [(1, ""), (2, h1)]
    assert store.list_cases()[0]["status"] == "UPDATED"


@pytest.mark.parametrize("bad_id", ["not-a-uuid", "", "1; DROP TABLE revisions"])
def test_store_rejects_non_uuid_ids(store, bad_id):
    with pytest.raises(ValueError):
        store.save(synthetic_case(analysis_id=bad_id))
    with pytest.raises(ValueError):
        store.get(bad_id)


def test_unknown_case_raises_keyerror(store):
    with pytest.raises(KeyError):
        store.get(str(uuid4()))


def test_tampered_payload_and_deleted_middle_revision_detected(store):
    case = synthetic_case()
    for i in range(3):
        store.save(case | {"status": f"R{i}"})
    with sqlite3.connect(store.path) as db:
        db.execute("UPDATE revisions SET payload=replace(payload,'R1','RX') WHERE revision=2")
    with pytest.raises(ValueError, match="integrity"):
        store.get(case["analysis_id"])
    with sqlite3.connect(store.path) as db:
        db.execute("DELETE FROM revisions WHERE revision=2")
    with pytest.raises(ValueError, match="integrity"):
        store.get(case["analysis_id"])


@pytest.mark.xfail(
    strict=True,
    reason="F-15: hash chain has no head anchor (memory/store.py:44-60); deleting the "
    "newest revision silently rolls a reviewed case back to PENDING_REVIEW.",
)
def test_truncating_latest_revision_is_detected(store):
    case = synthetic_case(state="HUMAN_REVIEW", explanation={"action": "REJECT_SIGNAL"})
    store.save(case)
    app = ResearchApplication(store.path.parent, store=store, provider=Provider(ProviderSettings()))
    app.review(case["analysis_id"], "REJECT", "QA SYNTHETIC REVIEWER", "QA synthetic reason")
    assert store.get(case["analysis_id"])["review"]["status"] == "REJECT"
    with sqlite3.connect(store.path) as db:
        db.execute("DELETE FROM revisions WHERE revision=(SELECT MAX(revision) FROM revisions)")
    with pytest.raises(ValueError):
        store.get(case["analysis_id"])


def test_replay_rejects_path_escape_and_changed_artifact(store, tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "a.json").write_text("{}", encoding="utf-8")
    case = synthetic_case()
    case["tool_calls"] = [{"result": {"artifacts": [{"path": "../outside.json", "sha256": "0"}]}}]
    store.save(case)
    with pytest.raises(ValueError):
        store.replay(case["analysis_id"], root)
    case2 = synthetic_case()
    case2["tool_calls"] = [{"result": {"artifacts": [{"path": "a.json", "sha256": "0" * 64}]}}]
    store.save(case2)
    with pytest.raises(ValueError, match="replay artifact changed"):
        store.replay(case2["analysis_id"], root)


# ---------------------------------------------------------------- review guards


@pytest.fixture
def app_and_case(store, tmp_path):
    case = synthetic_case(state="HUMAN_REVIEW", explanation={"action": "REJECT_SIGNAL"})
    store.save(case)
    return ResearchApplication(tmp_path, store=store, provider=Provider(ProviderSettings())), case


@pytest.mark.parametrize(
    ("status", "reviewer", "reason", "modified"),
    [
        ("APPROVE", "r", "x", None),  # not a valid status
        ("ACCEPT", "   ", "x", None),  # blank reviewer
        ("ACCEPT", "r", "\t\n", None),  # blank reason
        ("ACCEPT", "r", "x", "INVESTIGATE"),  # modification without MODIFY
        ("MODIFY", "r", "x", "TECHNICAL_REVERSAL_CANDIDATE"),  # candidate action forbidden
        ("MODIFY", "r", "x", "BUY"),  # not an educational action
    ],
)
def test_review_rejections_do_not_persist(app_and_case, status, reviewer, reason, modified):
    app, case = app_and_case
    with pytest.raises(ValueError):
        app.review(case["analysis_id"], status, reviewer, reason, modified)
    assert app.get_analysis(case["analysis_id"])["review"]["status"] == "PENDING_REVIEW"


def test_modify_without_modified_action_is_accepted(app_and_case):
    """Observation: MODIFY with no modified action is stored as MODIFY with action unchanged."""
    app, case = app_and_case
    out = app.review(case["analysis_id"], "MODIFY", "QA SYNTHETIC", "QA reason")
    assert out["review"]["status"] == "MODIFY" and out["action"] == "REJECT_SIGNAL"
