"""QA tests: MCP server offline behaviour. SYNTHETIC STUB ONLY, no research data.

* The real server is started exactly as documented and must fail clearly without artifacts.
* The protocol surface (initialize, tools/list, tools/call, error propagation) runs through
  real MCP stdio using ``qa_tests/_mcp_stub_server.py``. That stub replaces only the
  artifact-loading constructor. The root is pytest's ``tmp_path``, never the repository.
"""

import asyncio
import json
import subprocess
import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pydantic import ValidationError

from macroswing.mcp_server.catalog import TOOLS, ToolArgs

REPO = Path(__file__).resolve().parents[1]
STUB = Path(__file__).with_name("_mcp_stub_server.py")
DOCUMENTED_TOOLS = {  # docs/agent_mcp_tools.md table, T01-T15 + 2 extensions
    "get_stock_history",
    "get_index_history",
    "calculate_indicators",
    "detect_reversal_events",
    "find_support_resistance",
    "rank_sector_relative_strength",
    "test_weekday_pattern",
    "get_fundamental_metrics",
    "calculate_fundamental_change",
    "get_macro_context",
    "get_news_events",
    "get_speech_features",
    "run_backtest",
    "check_data_quality",
    "build_evidence_bundle",
    "query_patterns",
    "preview_strategies",
}


def test_catalog_has_17_documented_tools():
    assert len(TOOLS) == 17
    assert set(TOOLS) == DOCUMENTED_TOOLS


def test_real_server_without_artifacts_exits_with_clear_error(tmp_path):
    """Documents F-02: there is no degraded mode; the process dies during initialization."""
    proc = subprocess.run(
        [sys.executable, "-m", "macroswing.mcp_server.server", "--root", str(tmp_path)],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 1
    assert proc.stdout == ""  # stdout reserved for JSON-RPC; nothing leaked
    assert "FileNotFoundError" in proc.stderr and "latest.json" in proc.stderr


async def _session(root, calls):
    params = StdioServerParameters(
        command=sys.executable, args=[str(STUB), "--root", str(root)], cwd=str(root)
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            tools = await session.list_tools()
            results = []
            for name, args in calls:
                if callable(args):  # allow later calls to depend on earlier results
                    args = args(results)
                results.append(await session.call_tool(name, args))
            return init, tools, results


def run_session(root, calls):
    return asyncio.run(_session(root, calls))


@pytest.fixture(scope="module")
def session_results(tmp_path_factory):
    root = tmp_path_factory.mktemp("mcp_root")

    def committed(results):
        return {"evidence_ids": [results[0].structuredContent["evidence_id"]]}

    calls = [
        ("build_evidence_bundle", {}),  # 0 ok
        ("build_evidence_bundle", committed),  # 1 commits id from call 0
        ("build_evidence_bundle", {"evidence_ids": ["E_invented000000000000000"]}),  # 2
        ("not_a_tool", {}),  # 3
        ("get_stock_history", {"ticker": "lowercase"}),  # 4 invalid ticker pattern
        ("get_stock_history", {"end": "2027-01-01"}),  # 5 outside cached coverage
        ("get_stock_history", {"limit": 31}),  # 6 row cap
        ("run_backtest", {"strategy_id": "../../etc/passwd"}),  # 7 path-like id
        ("get_stock_history", {"path": "C:/Windows/win.ini"}),  # 8 extra field
        ("get_stock_history", {"ticker": "THYAO"}),  # 9 not in (stub) pinned universe
        ("get_stock_history", {"ticker": "CCOLA"}),  # 10 CCOLA block path needs artifact
        ("get_stock_history", {"start": "2020-01-02", "end": "2020-01-01"}),  # 11 reversed
    ]
    return run_session(root, calls)


def test_initialize_and_list_tools_over_real_stdio(session_results):
    init, tools, _ = session_results
    assert init.serverInfo.name == "macroswing-research"
    names = {t.name for t in tools.tools}
    assert names == DOCUMENTED_TOOLS
    for tool in tools.tools:
        assert tool.inputSchema["additionalProperties"] is False
        assert set(tool.inputSchema["properties"]) >= {"ticker", "start", "end", "limit"}


def test_documented_protocol_version(session_results):
    init, _, _ = session_results
    # docs/agent_mcp_tools.md: "negotiates 2025-11-25 in the verified run"
    assert init.protocolVersion == "2025-11-25"


def test_evidence_bundle_envelope_and_ledger(session_results):
    _, _, r = session_results
    first, second = r[0], r[1]
    assert not first.isError and not second.isError
    value = first.structuredContent
    assert value["evidence_id"].startswith("E_") and len(value["evidence_id"]) == 26
    assert value["historically_actionable"] is False
    assert value["status"] == "RETROSPECTIVE_ONLY"
    assert value["data"]["strict_historical_committed"] == []
    committed = second.structuredContent["data"]["committed_evidence"]
    assert [c["evidence_id"] for c in committed] == [value["evidence_id"]]
    # text content mirrors structured content
    assert json.loads(first.content[0].text) == value


def test_invented_evidence_and_unknown_tool_are_errors(session_results):
    _, _, r = session_results
    assert r[2].isError and "invented or out-of-session" in r[2].content[0].text
    assert r[3].isError


@pytest.mark.parametrize("position", [4, 5, 6, 7, 8, 11])
def test_invalid_arguments_rejected_as_mcp_errors(session_results, position):
    _, _, r = session_results
    assert r[position].isError
    assert "Traceback" not in r[position].content[0].text


def test_ticker_outside_pinned_universe_rejected(session_results):
    _, _, r = session_results
    assert r[9].isError and "pinned universe" in r[9].content[0].text


def test_ccola_without_artifact_is_error(session_results):
    _, _, r = session_results
    assert r[10].isError and r[10].content[0].text.startswith("FileNotFoundError")


@pytest.mark.xfail(
    strict=True,
    reason="BUG F-12: server.py:41 returns str(FileNotFoundError) including the absolute "
    "local path (and OS username) to the MCP client, contrary to the comment at line 39.",
)
def test_error_text_does_not_leak_absolute_local_path(session_results):
    _, _, r = session_results
    assert "QA_STUB_NO_ARTIFACTS" not in r[10].content[0].text


@pytest.mark.parametrize(
    "args",
    [
        {"ticker": "AS"},
        {"ticker": "ASELS.IS"},
        {"start": "2014-12-31"},
        {"horizon": 2},
        {"limit": 0},
        {"evidence_ids": ["x"] * 41},
        {"family": "f" * 61},
        {"period": "2025Q5"},
        {"strategy_id": "a b"},
        {"strategy_id": ""},
        {"mode": "live"},
        {"unknown": 1},
    ],
)
def test_tool_args_boundaries(args):
    with pytest.raises(ValidationError):
        ToolArgs.model_validate(args)


def test_tool_args_accepts_exact_bounds():
    a = ToolArgs.model_validate(
        {"start": "2015-01-01", "end": "2026-11-23", "limit": 30, "horizon": 120}
    )
    assert a.limit == 30 and a.horizon == 120
    assert ToolArgs.model_validate({"start": "2020-01-01", "end": "2020-01-01"})
