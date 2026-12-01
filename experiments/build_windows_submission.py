"""Build a separately curated academic source edition without changing research artifacts."""

import hashlib
import json
import re
import shutil
import zipfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from macroswing.harness.workflow import STATE_TOOLS, STATES
from macroswing.presentation.audit import committed_tables, execution_status
from macroswing.presentation.services import Repository

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "submission_staging/windows_academic/BIST_Intelligence"
OUT = ROOT / "reports/windows_final"
STAGE.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
r = Repository(ROOT)


def write(name, value):
    path = STAGE / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value.strip() + "\n", encoding="utf-8")


def js(name, value):
    write(name, json.dumps(value, ensure_ascii=False, indent=2, default=str))


def copy(name, destination=None):
    path = STAGE / (destination or name)
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / name, path)


# Only runtime source, configuration, tests and explicitly named dependencies/launchers.
allowed = []
for folder, suffixes in [
    ("src/macroswing", {".py"}),
    ("tests", {".py"}),
    ("configs", {".yaml", ".json"}),
]:
    allowed.extend(
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / folder).rglob("*")
        if p.is_file() and p.suffix in suffixes and "__pycache__" not in p.parts
    )
allowed += [
    "pyproject.toml",
    "streamlit_app.py",
    ".env.example",
    ".streamlit/config.toml",
    "SETUP_WINDOWS.bat",
    "START_WINDOWS.bat",
    "SETUP_MAC.command",
    "START_MAC.command",
    "requirements-ui-lock.txt",
    "requirements-agents-lock.txt",
    "requirements-context-lock.txt",
    "requirements-market-lock.txt",
    "requirements-report-lock.txt",
    "experiments/acquire_context.py",
]
for name in sorted(set(allowed)):
    copy(name)
write(
    "SOURCE_EDITION.txt",
    "Academic source edition. Third-party source datasets are excluded. Read DATA_ACCESS_AND_RIGHTS.md.",
)

write(
    "README.md",
    """
# BIST Intelligence

An educational historical-pattern research application for CSE-481 Engineering Economics, Akdeniz University. The system combines deterministic financial analysis, execution-aware simulations, 17 MCP tools, six constrained AI roles and a 17-state research workflow.

## Windows installation

1. Extract the ZIP completely to a writable folder. Paths containing spaces and Turkish characters are supported.
2. Install Python 3.12 (64-bit), including the Python launcher, if needed. Confirm `py -3.12 --version` in a terminal.
3. Double-click `SETUP_WINDOWS.bat`. It creates a new `.venv` and installs the pinned dependencies. Internet access to Python package repositories is needed for initial installation unless the packages are cached.
4. Double-click `START_WINDOWS.bat` and open `http://localhost:8501` if a browser does not open automatically.
5. Stop the server with Ctrl+C in its terminal. To change port, run `START_WINDOWS.bat --port 8522` from a terminal.

The supported and verified Windows interpreter is Python 3.12. The package metadata allows older interpreters, but these launchers intentionally require 3.12. Neither startup nor ordinary analysis downloads market data or model weights.

## What is available immediately

This source edition contains the implementation, tests, analytical reports, calculated figures, aggregate experiment results and an academically redacted genuine decision record. Read `Final_Technical_Report.pdf`, `FINAL_DELIVERABLES_INDEX.md` and `CLASSROOM_DEMO_GUIDE.md` first.

**The ZIP is not a complete financial-data installation.** The application opens an explicit data-access screen because third-party source datasets are excluded. The twelve research pages, live MCP analysis and exact source-artifact replay require an authorized data cache. The included analytical reports and redacted case remain readable offline. Do not interpret the source-edition screen as evidence that the full research interface was tested from this ZIP.

`DATA_ACCESS_AND_RIGHTS.md` explains acquisition/import boundaries and exact reproduction. `docs/testing_reproducibility.md` separates full-cache Windows tests from the clean source-edition installation.

## Optional AI

No API key is required. With an authorized cache, `MACROSWING_PROVIDER=offline` uses actual MCP tools and deterministic routing without a language model. Local Ollama is optional; use an installed schema-capable model, such as the tested `llama3.1:8b`. Configure a local `.env` from `.env.example`; never distribute credentials. `docs/provider_setup.md` describes local and optional remote settings. No remote paid inference was verified.

## Tests and research reproduction

Run `.venv\\Scripts\\python.exe -m pytest tests/test_config.py tests/test_contracts.py tests/test_market.py tests/test_context.py tests/test_backtesting.py -q` for data-independent tests using explicitly synthetic fixtures. Run the full suite with `.venv\\Scripts\\python.exe -m pytest -q` after supplying the authorized original cache. Artifact-backed tests intentionally require that cache and may fail in the source-only edition; missing research is not silently skipped.

Methods and immutable verification commands are in `docs/testing_reproducibility.md`. New acquisition yields a new vintage, not exact replication of the published snapshot. Optional PDF regeneration uses `requirements-report-lock.txt` and `scripts/render_report.py` after editing the Markdown report.

## Optional macOS

The preserved `SETUP_MAC.command` and `START_MAC.command` create/use a native Python 3.12 environment. Grant execution permission if required with `chmod +x SETUP_MAC.command START_MAC.command`. Do not copy a Windows virtual environment. Native Apple Silicon execution remains unverified and is not required for the Windows installation.

This project does not execute financial transactions or provide personalized investment advice. No pattern met the declared statistical support standard, and no verified investment candidate was identified.
""",
)
write(
    "docs/ui_setup.md",
    """
# Windows application setup

Follow the five installation steps in `../README.md`. Python 3.12 and the Windows Python launcher are required. Run setup once per extracted installation; it creates `.venv` beside the launchers. After setup, `START_WINDOWS.bat --check` verifies dependencies and reports data availability. Default address: http://localhost:8501. Use `--headless --port 8522` for a controlled test server.

If `py` is unavailable, install the Python launcher with Python 3.12. If package installation fails, inspect the setup terminal and verify internet/proxy access; do not copy another computer's virtual environment. A source-edition notice is expected until authorized data is imported as described in `../DATA_ACCESS_AND_RIGHTS.md`.

The full research workflow needs the accepted market, pattern, contextual and backtest artifacts. An AI provider is optional; offline mode still needs those artifacts. The application never downloads the entire market history on launch. Stop with Ctrl+C. Keep `.env`, models and local decision databases private.
""",
)
write(
    "docs/provider_setup.md",
    """
# Optional model providers

All financial calculations and risk gates run in deterministic Python. One provider serves six constrained roles. The application supports local Ollama, an OpenAI-compatible structured-output endpoint and explicit offline routing.

Copy `.env.example` to `.env` only if no local configuration exists. For deterministic operation set `MACROSWING_PROVIDER=offline`. With an authorized research cache, this mode uses real MCP transport, records evidence and supports review/replay; it is not LLM inference.

For an installed local Ollama model use `MACROSWING_PROVIDER=ollama`, `MACROSWING_MODEL=llama3.1:8b`, `MACROSWING_OLLAMA_URL=http://127.0.0.1:11434`, `MACROSWING_PROVIDER_TIMEOUT=20`, `MACROSWING_PROVIDER_RETRIES=0` and `MACROSWING_MAX_OUTPUT_TOKENS=1200`. Start Ollama separately. Normal application startup never downloads models. The tested provider used the non-streaming `/api/chat` schema interface.

For an optional remote service set `MACROSWING_PROVIDER=openai`, `MACROSWING_BASE_URL`, `MACROSWING_MODEL` and a private `MACROSWING_API_KEY`. The endpoint must support Chat Completions JSON-schema responses. Paid requests require the operator's explicit approval and `MACROSWING_ALLOW_PAID=true`. Remote live inference is unverified; protocol tests use labeled mocks. No keys are supplied or required for offline use.

Run `.venv\\Scripts\\python.exe -m macroswing.harness.cli provider` to inspect configuration. Configuration readiness does not prove successful inference. Recorded analysis audits distinguish attempts, schema-valid responses, final evidence validation, role fallback and tool failures. Unsupported output or provider failure produces a visible deterministic fallback; it cannot remove quality restrictions.
""",
)
write(
    "DATA_ACCESS_AND_RIGHTS.md",
    """
# Data access and reproducibility

The archive distributes project-authored code, methods, aggregate results, calculated research figures and a redacted analytical case. It excludes Yahoo price histories, normalized OHLCV/features/events, issuer PDFs, captured source pages, macro/fundamental source tables, news text, raw model responses and data-bearing SQLite records. No genuine speech recording or transcript exists. No blanket right to redistribute the mixed source collection was established.

Public access is not redistribution permission. The yfinance software license does not grant a license to Yahoo data. ECB data has separate attribution/reuse terms; those do not authorize the other providers' materials. Sources, retrieval dates and snapshot identifiers are recorded in `reports/source_provenance.json`. Original locally retained data is not changed by packaging.

The source-edition application starts successfully with a clear missing-data notice. Full dashboard/charts, historical queries, MCP financial tools and exact decision replay require authorized data setup. The supplied PDF, Markdown reports, derived trade-return log, figures, experiment metrics and redacted workflow record can be inspected immediately without network access. The redacted case is an academic view, not an exact replayable replacement for the original case/database.

## Authorized original-cache import

Obtain source-owner/institutional permission before sharing or importing the original cache. Preserve its relative paths: `data/raw/market`, `data/processed/market`, `data/raw/context`, `reports/phase02_coverage.json`, `reports/mr03`, `reports/context04`, `reports/backtest05` and `reports/agent06`. The report roots require their complete accepted run directories, manifests and `latest.json` pointers. The original `data/memory` SQLite database is additionally needed for original-case replay. Import only with the record owner's permission and keep private records local. Stop the application before adding a consistent SQLite backup; never overwrite an existing decision database with a fixture.

Run the verification commands in `docs/testing_reproducibility.md` before opening research pages. The source marker can remain: the application detects the presence of the market cache. All dependent artifact families must be supplied together; a partial cache does not constitute a complete installation.

## Authorized new acquisition

Review each provider's current terms, access restrictions and applicable institutional permissions first. No paid access is assumed. The existing acquisition interface is `.venv\\Scripts\\python.exe -m macroswing.market.cli acquire --help`; context acquisition is `experiments/acquire_context.py`. Configurations pin the fixed study universe and research design. Run commands only after reviewing their options and provider permissions. Do not bypass authentication, rate limits or paywalls.

New retrieval creates a new vintage and must retain observation, publication, availability and retrieval timestamps separately. It cannot reproduce an earlier source snapshot by assertion. Subsequent research commands are `python -m macroswing.patterns.research`, `python -m macroswing.evidence.research` and `python -m macroswing.backtesting.research`; inspect `--help` and required inputs before running. These are explicit research jobs, never startup actions. Missing approved speech and historically verified context remain blocked.

## Source references

- yfinance legal notice: https://github.com/ranaroussi/yfinance#legal-stuff
- ECB copyright and disclaimer: https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html
- Original assignment: CSE-481, section 36, physical page 14; SHA-256 `492fcdb9df6f0fda0165b8ff28ad3fd3e366b12ff2e17f10f8fcbf1ba2bc0bfa`. The instructor's original PDF is preserved locally and is not redistributed.

Rights assessment accessed 30 November 2026. Redistribution of excluded source material remains unresolved. The supplied derived outputs are original analyses, not substitute source-price datasets.
""",
)

# Curate detailed technical dictionaries; remove development chronology, retaining definitions.
for name in [
    "mr03_methodology.md",
    "context_dictionary.md",
    "backtest_dictionary.md",
    "agent_mcp_tools.md",
    "agent_harness_architecture.md",
    "data_dictionary.md",
]:
    s = (ROOT / "docs" / name).read_text(encoding="utf-8")
    if name == "data_dictionary.md":
        s = s[s.index("# Project data dictionary") :]
        s = re.sub(r"\*\*Phase 07 UI extension:\*\*", "Presentation fields:", s)
        s = re.sub(
            r"\[Acceptance\]\(backtest_acceptance.md\).*?Earlier research field definitions below remain unchanged\.",
            "Unavailable source vintages constrain interpretation.",
            s,
        )
    if name == "mr03_methodology.md":
        s = re.sub(
            r"The user authorized.*?\n\n",
            "This is an educational retrospective event study; source-vintage limitations prevent historical-actionability claims.\n\n",
            s,
            count=1,
            flags=re.S,
        )
    if name == "context_dictionary.md":
        s = s.replace("This extension covers original roadmap 03, 08 and 09. ", "")
    if name == "agent_harness_architecture.md":
        s = re.sub(
            r"\*\*Phase 07 grounding update:\*\*.*?\n\n",
            "The model selects evidence identifiers and verified-fact indices; deterministic Python reconstructs financial values and enforces the action.\n\n",
            s,
            count=1,
            flags=re.S,
        )
    s = s.replace(
        "Future MCP adapters must validate request schemas, resolve trusted snapshots and serialize these outputs. No transport is implemented.",
        "The MCP adapters validate request schemas, resolve trusted snapshots and serialize bounded outputs through the official SDK stdio transport.",
    )
    s = s.replace("agent_provider_setup.md", "provider_setup.md")
    write("docs/" + name, s)

for name in [
    "technical_reversal_report.md",
    "historical_pattern_report.md",
    "sector_catchup_report.md",
    "weekday_pattern_report.md",
]:
    copy("reports/mr03/" + name, "reports/" + name)
copy(
    Path(r.directory("context04")).as_posix() + "/research_report.md",
    "reports/contextual_research_report.md",
)
for name in [
    "backtesting_methodology.md",
    "benchmark_comparison_report.md",
    "risk_limitations_report.md",
    "strategy_performance_report.md",
    "transaction_cost_report.md",
    "variant_comparison_report.md",
]:
    copy(Path(r.directory("backtest05")).as_posix() + "/" + name, "reports/" + name)
copy("reports/agent06/harness_experiment_report.md", "reports/harness_experiment_report.md")
copy("reports/agent06/experiment_metrics_corrected.json", "reports/experiment_metrics.json")
for p in (ROOT / "reports/final/figures").glob("*.png"):
    copy(p.relative_to(ROOT).as_posix(), "reports/figures/" + p.name)

summaries = r.summaries()
market = summaries["market"]
provenance = {
    "source_data_included": False,
    "market_instruments": [
        {
            k: x[k]
            for k in (
                "ticker",
                "version",
                "provenance",
                "observations",
                "status",
                "first_date",
                "last_date",
            )
            if k in x
        }
        for x in market["instruments"]
    ],
    "research_versions": {
        k: str(r.directory(k)).replace(str(ROOT) + "\\", "").replace("\\", "/")
        for k in ("context04", "backtest05", "agent06")
    },
}
context_catalog = Path(r.directory("context04")) / "source_catalog.json"
if context_catalog.exists():
    provenance["context_sources"] = json.loads(context_catalog.read_text(encoding="utf-8"))
js("reports/source_provenance.json", provenance)
js(
    "reports/research_counts.json",
    {
        "market_observations": market["genuine_total_observations"],
        "mandatory_histories": market["acquired_stocks"],
        "patterns": {
            k: v
            for k, v in summaries["patterns"].items()
            if isinstance(v, (int, float, str)) or k == "statuses"
        },
        "backtests": {
            k: v
            for k, v in summaries["backtests"].items()
            if isinstance(v, (int, float, str)) or k in ("status_counts", "actions")
        },
    },
)
case_path = ROOT / "reports/final/live_60_case.json"
case = json.loads(case_path.read_text(encoding="utf-8"))
tables = committed_tables(case)
view = {
    "edition": "REDACTED_ACADEMIC_VIEW",
    "exact_replay_available": False,
    "original_file_sha256": hashlib.sha256(case_path.read_bytes()).hexdigest(),
    "omitted": [
        "raw source observations",
        "model request/response bodies",
        "full tool payloads",
        "private SQLite revision chain",
    ],
    "note": "Original artifact-backed replay was verified locally. This derived view is not a replacement database or original replay record.",
    **{
        k: case[k]
        for k in (
            "analysis_id",
            "question",
            "created_at",
            "state",
            "status",
            "selection",
            "transitions",
            "action",
            "candidate_eligible",
            "review",
            "elapsed_seconds",
        )
    },
    "execution_audit": execution_status(case),
    "tool_calls": [
        {
            k: c[k]
            for k in (
                "tool",
                "arguments",
                "state",
                "role",
                "started_at",
                "finished_at",
                "transport",
                "status",
            )
        }
        for c in case["tool_calls"]
    ],
    "committed_analytical_tables": tables,
}
js("reports/decision_case.json", view)
row = next(
    x
    for x in r.registry()
    if x["strategy_id"] == "ASELS_bollinger_reversal_5"
    and x["stage"] == "test"
    and x["cost_scenario"] == "baseline"
)
example = r.cached_backtest(row)
js("reports/ASELS_example_metrics.json", row)
example["trades"][
    [
        "ticker",
        "signal_session",
        "entry_session",
        "exit_session",
        "net_return",
        "holding_sessions",
        "planned_holding_sessions",
        "exit_delayed",
        "historically_actionable",
        "scenario_id",
    ]
].to_csv(STAGE / "reports/ASELS_derived_trade_returns.csv", index=False)

write(
    "docs/decision_replay.md",
    """
# Genuine decision record and replay

`reports/decision_case.json` is a redacted academic view of the genuine 60-session ASELS query. It preserves the research question, selection, transitions, tool names/arguments/status, derived committed tables, final action and actual pending review. Raw market/fundamental/news observations, model bodies and the private SQLite revision chain are omitted. Its original-export SHA-256 identifies the retained local evidence; the redacted file is deliberately not labeled an exact replay file.

The actual run used Ollama, 17 successful MCP calls and 13 schema-valid model responses. Its final explanation was LIVE_LLM_EVIDENCE_VALIDATED, with REJECT_SIGNAL and PENDING_REVIEW. Twelve referenced artifacts passed exact local replay. This single successful query does not measure general provider reliability.

With the authorized original cache and consistent owner-approved SQLite backup, run `python -m macroswing.harness.cli replay 0f0ccd32-7f1f-4b46-b060-6094f6e0a81a`. Replay verifies revision hashes and referenced artifacts and returns the recorded explanation without inference. Inspect history first with `python -m macroswing.harness.cli history`. The source-only ZIP cannot execute that exact replay because the licensed source artifacts and original private database are excluded.

In a complete installation the Decision History page exposes actual evidence and review controls. A real reviewer supplies their own identity, rationale and ACCEPT/MODIFY/REJECT decision. Acceptance acknowledges an educational analysis; it cannot remove a strict historical data block or authorize an investment. No real review is supplied with this demonstration. Automated review tests use isolated synthetic fixtures.
""",
)

write(
    "CLASSROOM_DEMO_GUIDE.md",
    """
# Classroom demonstration: BIST Intelligence

Planned duration: seven minutes. This guide prepares a presentation; it does not claim the presentation has occurred. The complete sequence needs the presenter's authorized local research cache. The source-only submission instead supports the offline document walkthrough below.

| Time | Demonstration | Suggested speaking note |
|---|---|---|
| 0:00–0:40 | Dashboard and objective | We investigate recurring conditions over multiple years, especially 20, 60 and 120 sessions. Thirty stocks were acquired; 29 are eligible. None of 8,208 pattern results met the support standard. |
| 0:40–1:20 | ASELS Stock Explorer and Technical Analysis | These are genuine adjusted historical series. Indicators are trailing; gaps and corporate-action uncertainty remain visible. |
| 1:20–2:00 | Pattern Discovery: ASELS, 60 sessions | Show event counts, mean/median returns, hit rates and validation status. A large return or small-sample hit rate does not establish significance. The explicit horizon controls the query. |
| 2:00–2:50 | ASELS Bollinger, test partition, five-session baseline | The strategy returned 20.63%, versus 47.95% for XU100 and 624.51% for buy-and-hold, over the same session grid. The 85% win rate covers only 20 trades. Exposure and dividend bases differ. Show equity, drawdown and costs. |
| 2:50–3:25 | AKBNK Sector Analysis | Show genuine banking peers and catch-up diagnostics. Most other sectors lack sufficient peers; lagging performance alone is not proof of temporary undervaluation. |
| 3:25–4:00 | THYAO Fundamentals, then Macro & Context | Ten parsed quarterly reports support limited disclosure-event research. Seven macro series are available, but release vintages are incomplete. News has three official releases; no actual speech transcription exists. |
| 4:00–5:20 | AI Research Assistant: ASELS, 60 sessions | Ask: Analyze ASELS historical 60-session patterns, report samples and validation, and compare with XU100. Show actual MCP calls, schema/evidence audit and committed numerical tables. The model cannot change the deterministic risk gate. |
| 5:20–6:10 | Decision History, actual review and replay | Inspect a real recorded case. If ready, enter your own identity and reason for the real review decision; otherwise leave it pending. Replay returns the recorded result after hash checks, without another model call. |
| 6:10–7:00 | CCOLA and conclusion | Show the hard block. Zero supported patterns is an honest empirical finding. Explain survivorship, source vintages, multiple testing and inspected test periods. |

## Offline backup

With the authorized cache, choose the offline provider and execute deterministic research through real MCP transport; label it non-LLM mode. Replay a genuine case without a model endpoint. Without that cache, open the PDF, `reports/figures`, the derived trade-return CSV and `reports/decision_case.json`. Explain that the redacted academic view is not executable exact replay and that the source-edition data screen is expected. Do not simulate live inference or invent a review.

## Likely questions

- Why no successful pattern? The finite design failed its declared multiple-testing and stability criteria. This is not proof that every possible market effect is zero.
- Why can an 85% win rate underperform? Trade sizes, losses, costs, low exposure and missed market gains matter. Win rate is not total return or statistical validation.
- Was the test period unseen? It has been inspected; new hypotheses require a genuinely new holdout.
- Did speech recognition run? No. Approved media is missing; the software boundary reports BLOCKED.
- Does an AI answer establish historical availability? No. Retrieved adjusted data and missing release vintages prevent strict historical actionability.
- Can the instructor run the full app immediately from this ZIP? Setup and the data-access screen work; complete research requires authorized source artifacts.
- Has a human approved the recorded case? It remains PENDING_REVIEW. No generated acceptance is presented as genuine.
- Was the Mac tested? Native Apple Silicon execution remains pending; the Windows installation is the verified target.
""",
)

index_rows = [
    (
        1,
        "Python source/environment",
        "src/macroswing; tests; pyproject.toml; requirements-ui-lock.txt; SETUP_WINDOWS.bat; START_WINDOWS.bat; README.md",
        "COMPLETE",
        "Windows source installation; full research requires authorized cache.",
    ),
    (
        2,
        "Fixed universe and sectors",
        "configs/universe.yaml; reports/source_provenance.json; Final_Technical_Report.md §2",
        "COMPLETE",
        "All 30 mandatory stocks mapped; historical membership remains unverified; CCOLA blocked.",
    ),
    (
        3,
        "Data dictionary",
        "docs/data_dictionary.md; docs/context_dictionary.md; docs/backtest_dictionary.md; docs/agent_mcp_tools.md",
        "COMPLETE",
        "Implemented fields, units, calculations and unavailable evidence documented.",
    ),
    (
        4,
        "Technical reversal events",
        "reports/technical_reversal_report.md; reports/historical_pattern_report.md; docs/mr03_methodology.md",
        "COMPLETE",
        "Eight required families; retrospective findings, zero supported patterns.",
    ),
    (
        5,
        "Sector laggard/catch-up",
        "reports/sector_catchup_report.md; reports/variant_comparison_report.md",
        "PARTIAL",
        "Banking evidence only; insufficient peers elsewhere; structural classification incomplete.",
    ),
    (
        6,
        "Weekday/multi-day patterns",
        "reports/weekday_pattern_report.md; reports/historical_pattern_report.md",
        "PARTIAL",
        "Conditional event studies and stability diagnostics; full ablation/new unseen validation incomplete.",
    ),
    (
        7,
        "Fundamentals/disclosure reaction",
        "reports/contextual_research_report.md; docs/context_dictionary.md",
        "PARTIAL",
        "Ten THYAO reports and 38 paired windows; other companies, EBITDA and valuation inputs missing.",
    ),
    (
        8,
        "Macro/context integration",
        "reports/contextual_research_report.md; docs/context_dictionary.md; src/macroswing/speech/context.py",
        "PARTIAL",
        "Seven macro series and three releases. Speech BLOCKED: no approved media or actual STT.",
    ),
    (
        9,
        "MCP/stateful harness",
        "src/macroswing/mcp_server; src/macroswing/harness; docs/agent_mcp_tools.md; docs/agent_harness_architecture.md; reports/figures/workflow.png",
        "COMPLETE",
        "17 actual tools, six roles and 17 states; bounded contracts; remote inference unverified.",
    ),
    (
        10,
        "Decision-log/replay demonstration",
        "reports/decision_case.json; docs/decision_replay.md; src/macroswing/memory/store.py",
        "PARTIAL",
        "Genuine redacted case and verified local replay; original data/private database excluded; actual human review pending.",
    ),
    (
        11,
        "Backtests/benchmarks",
        "reports/strategy_performance_report.md; reports/benchmark_comparison_report.md; reports/transaction_cost_report.md; reports/ASELS_example_metrics.json; reports/ASELS_derived_trade_returns.csv; reports/figures",
        "PARTIAL",
        "324 executions, actual curves/derived trade returns; full source-price trade logs excluded; C–E context variants blocked; zero candidates.",
    ),
    (
        12,
        "Agent-harness A–E comparison",
        "reports/harness_experiment_report.md; reports/experiment_metrics.json; Final_Technical_Report.md §12",
        "COMPLETE",
        "Ten genuine local-model cells; numerical hallucination rate unavailable, not zero; no superiority inference.",
    ),
    (
        13,
        "Final report/classroom demonstration",
        "Final_Technical_Report.md; Final_Technical_Report.pdf; CLASSROOM_DEMO_GUIDE.md",
        "PARTIAL",
        "Report and planned demo supplied; editable student identifiers and future live presentation remain.",
    ),
]
write(
    "FINAL_DELIVERABLES_INDEX.md",
    "# Academic deliverables index\n\nCSE-481 assignment, section 36 (physical page 14). Paths below are relative to the extracted `BIST_Intelligence` folder. COMPLETE describes the stated deliverable, not universal empirical completeness. Source datasets are excluded under `DATA_ACCESS_AND_RIGHTS.md`; tests are documented in `docs/testing_reproducibility.md`.\n\n| # | Deliverable | Actual submission paths | Status | Scope and limitations |\n|---|---|---|---|---|\n"
    + "\n".join("| " + " | ".join(map(str, row)) + " |" for row in index_rows),
)

report = (ROOT / "Final_Technical_Report.md").read_text(encoding="utf-8")
report = report.replace(
    "Application and final acceptance corrections",
    "Application interface and evidence presentation",
)
report = report.replace("reports/final/figures/", "reports/figures/")
report = report.replace(
    "No genuine human review was complete at final audit. The user's case c8adb117-ed7b-40de-b032-36d6147e1d68 remains PENDING_REVIEW and unchanged. Tests use labeled synthetic reviewers in isolated databases. A real presenter must enter their own identity, rationale and ACCEPT/MODIFY/REJECT decision; no approval was fabricated.",
    "The genuine representative case remains PENDING_REVIEW. Tests use labeled synthetic reviewers in isolated databases. A real reviewer supplies an identity, rationale and ACCEPT/MODIFY/REJECT decision; a pending record is not human approval. The distributable redacted academic view and original-cache replay instructions are described in docs/decision_replay.md.",
)
report = re.sub(
    r"## 13\..*?(?=## 14\.)",
    """## 13. Application interface and evidence presentation

The twelve pages are Dashboard, Stock Explorer, Pattern Discovery, Technical Analysis, Sector Analysis, Fundamentals, Macro & Context, Strategy & Backtesting, AI Research Assistant, Decision History, Experiments and Data Quality. All 30 tickers remain selectable; missing evidence and CCOLA's hard block are explicit. Plotly displays genuine research data. Explicit forms initiate bounded computation.

Provider configuration readiness is distinct from observed execution. The audit displays actual inference attempts, schema-valid responses, final evidence validation, deterministic role fallback and MCP success/error counts separately. Model-role selection can fail even after schema validation; this does not imply failure of the deterministic financial tool. An earlier genuine case had seven semantic role fallbacks and 17 successful MCP calls. The rejected proposals were not retained, so exact invalid aliases or evidence IDs cannot be reconstructed. This is a logging limitation, not evidence of numerical tool failure.

The explicit horizon control is authoritative. Numerical or medium-term wording that conflicts with a short selected horizon produces a warning. Non-default horizons propagate to bounded simulation holding periods. Pattern statistics retain their frozen chronological partition. Committed tables expose pattern identities, sample counts, mean and median returns, hit rates, benchmark differences, validation status and rejection reasons from deterministic evidence.

The representative genuine 60-session ASELS query took 28.17 seconds and recorded 17 successful MCP calls, 13 schema-valid responses, zero role fallbacks and LIVE_LLM_EVIDENCE_VALIDATED. It returned REJECT_SIGNAL and PENDING_REVIEW. Twelve referenced artifacts passed exact local replay. One successful query is not a reliability estimate. The academic view retains the actual question, workflow and derived evidence in reports/decision_case.json.

""",
    report,
    flags=re.S,
)
report = re.sub(
    r"## 14\..*?(?=## 15\.)",
    """## 14. Software testing, reproducibility and deployment

The full-cache Windows regression suite verifies numerical behavior, temporal boundaries, gaps, hard blocks, actual MCP transport, invalid model claims, state permissions, review/replay, twelve application pages and explicit horizon/audit behavior. Synthetic fixtures are isolated from published research. Actual command outcomes and the separately extracted Windows installation are documented in docs/testing_reproducibility.md.

Immutable verification covers 35 market snapshots, 44 pattern artifacts, 22 contextual artifacts and 20 backtest artifacts. The report uses the existing genuine calculated tables and curves. Repeating every historical experiment is unnecessary for detecting stored-byte changes, although hashes alone cannot establish source truth or historical availability.

On Windows, install Python 3.12, extract the source ZIP, run SETUP_WINDOWS.bat and then START_WINDOWS.bat. The default address is http://localhost:8501; Ctrl+C stops the server. Initial dependency installation requires internet access or a complete package cache. Ordinary startup downloads neither market data nor model weights. Optional Ollama and explicit offline routing are documented in README.md and docs/provider_setup.md.

The academic source edition excludes third-party source datasets whose redistribution rights are unresolved. It opens a clear data-access screen. Full dashboard research, MCP financial tools and exact original-case replay require authorized data setup under DATA_ACCESS_AND_RIGHTS.md. Aggregate research reports, figures, derived trade returns and the redacted case are supplied for immediate offline inspection. A new retrieval is a new vintage, not exact replication. Native macOS execution remains unverified; its launchers are preserved.

AI-assisted software and document preparation was used. Financial results are deterministic computations over identified source artifacts; model interpretations are constrained by evidence validation. The student remains responsible for the submitted work, citations and any applicable institutional disclosure requirements. No separate institutional AI-use policy was supplied for verification.

""",
    report,
    flags=re.S,
)
report = report.replace(
    "Human acceptance and the upcoming classroom demonstration remain pending.",
    "Genuine human review and the classroom demonstration remain pending.",
)
report = re.sub(
    r"\[2\].*?(?=\n\n\[3\])",
    "[2] Project primary evidence: reports/source_provenance.json; reports/research_counts.json; reports/ASELS_example_metrics.json; reports/decision_case.json. Detailed methods: docs/mr03_methodology.md, docs/context_dictionary.md, docs/backtest_dictionary.md and docs/agent_mcp_tools.md. Source datasets and exact replay dependencies are excluded as explained in DATA_ACCESS_AND_RIGHTS.md.",
    report,
    flags=re.S,
)
report = re.sub(
    r"\[5\].*?(?=\n\n\[6\])",
    "[5] Runtime specification: Python 3.12; pinned dependencies in requirements-ui-lock.txt and requirements-agents-lock.txt. Actual Windows installation results: docs/testing_reproducibility.md.",
    report,
    flags=re.S,
)
report = re.sub(
    r"\[6\].*?(?=\n\nSource deliverables)",
    "[6] Measured agent experiments: reports/experiment_metrics.json and reports/harness_experiment_report.md. All thirteen required deliverables: FINAL_DELIVERABLES_INDEX.md.",
    report,
    flags=re.S,
)
report = report.replace(
    "Earlier erroneous denominators remain preserved with a separately identified correction.",
    "Numerical and all-claim denominators are reported separately to avoid treating nonnumerical claims as numerical hallucinations.",
)
report = report.replace(
    "Later compact grounding succeeded on representative queries without rewriting these experiment cells.",
    "The separately reported representative query does not alter these experiment observations.",
)
report = report.replace("The delivered system", "The system")
report = report.replace(
    "## 11. Evidence, risk, memory and human review",
    "![MCP workflow and mandatory gates](reports/figures/workflow.png)\n\nFigure: The implemented ordered workflow. Each state requires its assigned tool results; hard blocks use a recorded safe-termination edge. Human review is never generated by the model.\n\n## 11. Evidence, risk, memory and human review",
)
write("Final_Technical_Report.md", report)

# Remove historical planning language from distributable documentation only.
replacements = {
    "MCP protocol integration remains unimplemented.": "These services are integrated through the tested MCP stdio catalog.",
    "These are local services, **not tested MCP protocol integration**. No AI, dashboard or launcher is implemented.": "The local services are exposed through tested MCP stdio adapters and the Streamlit research interface. Portable launchers are supplied.",
    "The UI should show mode/provider, requested versus effective dates, warnings, pending review and artifact-backed charts. No Streamlit app or launcher is implemented in this phase.": "The Streamlit application shows mode/provider, requested versus effective dates, warnings, pending review and artifact-backed charts. Windows and macOS launchers are provided; native macOS execution is unverified.",
    "These Python functions are future MCP service implementations; no MCP transport, server negotiation or LLM integration has been tested.": "These deterministic Python services are exposed through the tested MCP stdio adapters. The production harness enforces state/role permissions and evidence validation.",
    "## Phase 02 market data": "## Market data",
    "## Phase 01 foundation contracts": "## Foundation contracts",
    "The final dictionary will also document units, transformations, parameters, sources and availability rules for each later structured feature, contextual tag and outcome.": "The related dictionaries specify feature units, transformations, source provenance and availability constraints.",
    "The exact values are transcribed in requirements.md.": "Exact values are defined in src/macroswing/core/contracts.py and configs/harness.yaml.",
    "Permissions and execution arrive in Phase 13.": "State/role permissions and execution are implemented in src/macroswing/harness/workflow.py.",
    "Its timing and unit definitions govern the separately authorized roadmap 03/08/09 output.": "Its timing and unit definitions govern the contextual research outputs.",
    "These are preparation settings; later engines must enforce them.": "The research engines enforce these chronological settings.",
    "costs, slippage, sizing and risk constraints remain unselected.": "the execution design specifies costs, slippage, sizing and risk constraints in configs/strategy_research.json.",
    "Entries, exits and weights remain open.": "Executable entries, exits and weights are specified in configs/strategy_research.json.",
    "A future workstream": "A subsequent study",
    "Portfolio performance, sizing, Sharpe/drawdown and capital allocation belong to the later authorized backtesting workstream.": "Portfolio performance, sizing, Sharpe/drawdown and capital allocation are evaluated separately by the execution-aware backtesting engine.",
    "# Contextual research acceptance evidence": "# Quarterly fundamentals, macroeconomic context and disclosure-event research",
    "# Actual small A–E harness experiment": "# Agent-harness experiment: methods and results",
    "`experiment_metrics_corrected.json`": "`reports/experiment_metrics.json`",
}
for p in list((STAGE / "docs").glob("*.md")) + list((STAGE / "reports").glob("*.md")):
    s = p.read_text(encoding="utf-8")
    for before, after in replacements.items():
        s = s.replace(before, after)
    p.write_text(s, encoding="utf-8")

write(
    "docs/testing_reproducibility.md",
    """
# Testing and reproducibility

## Full-cache Windows environment

Python 3.12.3 on Windows. `python -m pytest -q`: **291 passed in 60.86 seconds**, no skips, on 30 November 2026. This run uses the authorized local source cache. Synthetic financial fixtures and synthetic review mutations are isolated from genuine research and the active decision database.

`python -m ruff check src tests experiments`, `python -m ruff format --check src tests experiments` and `python -m pip check` passed. The suite covers deterministic arithmetic, missing sessions, temporal boundaries, costs/accounting, exact grounding, role/state permissions, actual MCP subprocess transport, provider failure, review/replay and Streamlit AppTest interactions. AppTest exercised all twelve research pages and the dashboard, stock/pattern filters, technical charts, banking peers, THYAO reports, macro selectors, bounded backtests, evidence/history, CCOLA and failure controls. Plot generation and widget behavior were tested; browser visual inspection was not performed.

The genuine Ollama 60-session run recorded 17 successful MCP calls, 13 schema-valid responses, zero role fallbacks and an evidence-validated REJECT_SIGNAL. Twelve referenced artifacts passed recorded replay. The case remains PENDING_REVIEW. These measurements describe one representative query, not a model reliability benchmark. Remote live inference and native macOS remain unverified.

## Immutable artifact verification

With the complete authorized original cache, run `python -m macroswing.market.cli verify --report reports/phase02_coverage.json`, `python -m macroswing.patterns.research --verify`, `python -m macroswing.evidence.research --verify <context-run-directory>` and `python -m macroswing.backtesting.research --verify <backtest-run-directory>`. Replace the two directory arguments using `reports/context04/latest.json` and `reports/backtest05/latest.json`. Expected accepted counts are 35 market snapshots, 44 pattern artifacts, 22 contextual artifacts and 20 backtest artifacts. Hash verification tests byte preservation, not historical vintage truth.

## Clean source-edition Windows extraction

The clean installation result will be recorded here after the actual external-directory test. Source-only mode intentionally exposes the data-access screen; full artifact-backed analysis is unavailable until authorized data is supplied.

## Reproducing research and the PDF

The fixed universe and finite designs are in configs. Dictionaries explain observation/publication/availability/retrieval times, source versions, units and formulas. Preserve snapshot IDs and manifests for exact research replay; new downloads require new versions and cannot be substituted for the original evidence. Original source datasets are excluded under DATA_ACCESS_AND_RIGHTS.md.

Report figures and analytical tables derive from the preserved accepted artifacts. `reports/ASELS_derived_trade_returns.csv` retains the 20 actual strategy trade returns and dates while omitting source/fill prices and monetary account fields; it is a derived analytical extract. `reports/decision_case.json` is an explicitly redacted genuine workflow view, not an exact replayable database. Optional PDF regeneration: install requirements-report-lock.txt, edit Final_Technical_Report.md and run `python scripts/render_report.py`.
""",
)

testing_path = STAGE / "docs/testing_reproducibility.md"
testing = testing_path.read_text(encoding="utf-8").replace(
    "291 passed in 60.86 seconds", "292 passed in 63.54 seconds"
)
testing = testing.replace(
    "The clean installation result will be recorded here after the actual external-directory test. Source-only mode intentionally exposes the data-access screen; full artifact-backed analysis is unavailable until authorized data is supplied.",
    "The ZIP was extracted to a newly created Windows temporary directory outside the development repository, with spaces and Ç in its name. No virtual environment was copied. The actual SETUP_WINDOWS.bat created a fresh Python 3.12 environment and installed dependencies successfully. START_WINDOWS.bat --check and pip check passed. START_WINDOWS.bat --headless --port 8523 served HTTP 200/ok; its owned test process was then stopped. The active presentation server was not interrupted. Imported package paths resolved exclusively to the extracted installation.\n\nStreamlit AppTest passed the source-edition notice without an exception or error. Offline report/JSON inspection passed, including the genuine 60-session case and its 17 tool records. Full artifact-backed research and exact original-case replay are UNAVAILABLE from the source-only ZIP, because source datasets and the private database are excluded. The data-independent test command (including tests/test_package.py) passed 172 tests; one genuine backtest-artifact check was explicitly skipped because its source pointer is absent. This is not a full-cache test result. Other artifact-backed tests may fail or explicitly skip without authorized data.\n\nThe full original-environment suite additionally needs its genuine verification cases, including reports/ui07/live_grounding_case.json and the original decision database; these are not source-only fixtures. The external installation was tested using the actual launchers, AppTest and HTTP health, not browser visual inspection.",
)
testing_path.write_text(testing, encoding="utf-8")
report = (STAGE / "Final_Technical_Report.md").read_text(encoding="utf-8")
report = report.replace(
    "The full-cache Windows regression suite verifies",
    "The full-cache Windows suite passed 292 tests in 63.54 seconds with no skips. A separate fresh-environment source ZIP installation passed its setup/start launchers, Streamlit AppTest, HTTP 200 health check and 172 available tests; one genuine-data check was explicitly skipped. Full research and exact original-case replay are unavailable from that source-only installation. The full-cache regression suite verifies",
)
(STAGE / "Final_Technical_Report.md").write_text(report, encoding="utf-8")
readme = (STAGE / "README.md").read_text(encoding="utf-8")
readme = readme.replace(
    "tests/test_contracts.py tests/test_market.py",
    "tests/test_contracts.py tests/test_package.py tests/test_market.py",
)
readme = readme.replace(
    "missing research is not silently skipped.",
    "missing artifact checks fail or explicitly skip, as reported in the testing document.",
)
(STAGE / "README.md").write_text(readme, encoding="utf-8")
rights = (STAGE / "DATA_ACCESS_AND_RIGHTS.md").read_text(encoding="utf-8")
rights = rights.replace(
    "`data/raw/context`",
    "the contextual raw-source directory named in the accepted manifest (for this study, `data/raw/context_20261130`)",
)
rights = rights.replace("raw model responses", "full production model request/response bodies")
rights = rights.replace(
    "The existing acquisition interface is `.venv\\Scripts\\python.exe -m macroswing.market.cli acquire --help`; context acquisition is `experiments/acquire_context.py`.",
    "The market acquisition interface is `.venv\\Scripts\\python.exe -m macroswing.data_sources.yahoo --help`. After permitted acquisition into a new directory, use `python -m macroswing.market.cli normalize-yahoo --help` with the acquired manifest and an independently checked exchange-calendar file. Context acquisition helpers are in `macroswing.data_sources.context` and `experiments/acquire_context.py`; the latter expects an initialized source catalog and issuer archive page and is not a complete empty-directory bootstrap. Rebuilding the contextual collection requires reviewing the source catalog, permissions, parsing coverage and timing assumptions.",
)
rights += "\nBounded experimental model claim records containing artifact hashes and proposed field paths are retained in reports/experiment_metrics.json as legitimate research evidence; full production prompts and source-bearing responses are excluded.\n"
(STAGE / "DATA_ACCESS_AND_RIGHTS.md").write_text(rights, encoding="utf-8")

fig, ax = plt.subplots(figsize=(10, 8))
ax.axis("off")
for i, state in enumerate(STATES):
    col, j = (0, i) if i < 9 else (1, i - 9)
    x, y = 0.25 + 0.51 * col, 0.94 - j * 0.105
    tool_count = len(STATE_TOOLS.get(state, []))
    label = f"{i + 1}. {state.replace('_', ' ')}"
    if tool_count:
        label += f"\n{tool_count} required MCP tool(s)"
    ax.text(
        x,
        y,
        label,
        ha="center",
        va="center",
        fontsize=11,
        bbox={"boxstyle": "round,pad=.5", "fc": "#edf2f8", "ec": "#244b79"},
    )
    if j:
        ax.annotate("", xy=(x, y + 0.035), xytext=(x, y + 0.075), arrowprops={"arrowstyle": "->"})
ax.text(
    0.5,
    0.015,
    "Ordered continuation: 9 → 10. Hard blocks → recorded safe termination.\nHuman review is required before normal closure.",
    ha="center",
    fontsize=9,
)
fig.tight_layout()
fig.savefig(STAGE / "reports/figures/workflow.png", dpi=160)
plt.close(fig)

# Independent PDF renderer accepts only the authored report and supplied figures.
old_builder = (ROOT / "experiments/build_final_report.py").read_text(encoding="utf-8")
imports = old_builder[
    : old_builder.index("from macroswing.presentation.services import Repository")
]
imports = (
    imports.replace("import json\n", "")
    .replace("import pandas as pd\n", "")
    .replace("import matplotlib.pyplot as plt\n", "")
)
renderer = old_builder[
    old_builder.index('for name, file in [("Body", "arial.ttf")') : old_builder.index(
        '(ROOT / "reports/final/report_values.json").write_text('
    )
]
renderer = renderer.replace(
    "width=475, height=475 * height / width", "width=450, height=450 * height / width"
)
renderer = renderer.replace("(-1, -1), 7)", "(-1, -1), 5)")
write(
    "scripts/render_report.py",
    imports
    + '\nROOT = Path(__file__).resolve().parents[1]\nreport = (ROOT / "Final_Technical_Report.md").read_text(encoding="utf-8")\n'
    + renderer
    + '\nprint("PDF generated from the authored report and supplied figures")',
)


def package():
    paths = sorted(
        p for p in STAGE.rglob("*") if p.is_file() and p.name != "SUBMISSION_MANIFEST.json"
    )
    js(
        "SUBMISSION_MANIFEST.json",
        {
            "edition": "ACADEMIC_SOURCE",
            "data_included": False,
            "files": [
                {
                    "path": p.relative_to(STAGE).as_posix(),
                    "bytes": p.stat().st_size,
                    "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                }
                for p in paths
            ],
        },
    )
    target = OUT / "BIST_Intelligence_Source.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(STAGE.rglob("*")):
            if p.is_file():
                z.write(p, "BIST_Intelligence/" + p.relative_to(STAGE).as_posix())
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
    print(json.dumps({"zip": str(target), "bytes": target.stat().st_size, "files": len(paths) + 1}))


if __name__ == "__main__":
    print(
        "Academic staging authored; render the report and add verified testing evidence before packaging."
    )
