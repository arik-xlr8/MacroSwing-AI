# Submission identification

Student: Yağız Ömür Arık

Student ID: 20190808027

University: Akdeniz University

Department: Computer Engineering

Course: CSE-481 Engineering Economics

Instructor: Dr. Alper Özcan

Semester: Fall 2026

Submission Date: November 30, 2026

---

# Final delivery — BIST Intelligence

Start with [FINAL_ACCEPTANCE.md](FINAL_ACCEPTANCE.md), [the report](Final_Technical_Report.pdf), [deliverables index](FINAL_DELIVERABLES_INDEX.md) and [classroom guide](CLASSROOM_DEMO_GUIDE.md). Final workspace verification:291 tests passed. Native Mac and genuine human review remain pending.

The academic source ZIP excludes third-party datasets with unresolved redistribution rights. Its launcher presents explicit data-access instructions until authorized caches are supplied; it is not a full offline research bundle. The separate personal Mac presentation ZIP contains the existing private cache and must not be uploaded to Teams. Read [data rights/reproduction](DATA_ACCESS_AND_RIGHTS.md) and [Mac setup](MAC_SETUP_GUIDE.md). Normal app startup does not download market data or models.

The earlier checkpoint documentation follows as history.

# MacroSwing AI

**Current product: BIST Intelligence — usable local Streamlit application (Phase 07, 30 November 2026).** Run `SETUP_WINDOWS.bat` once, then `START_WINDOWS.bat`. Mac instructions: [setup and transfer](docs/ui_setup.md). Twelve pages expose genuine research, simulations, AI, human review and replay. **288 tests pass.** A genuine Ollama query submitted through the UI produced an evidence-validated explanation; prior fallback records remain preserved. Native Mac execution and visual browser QA remain pending. See [18-part acceptance](docs/ui_acceptance.md) and [verification](reports/ui07/verification.json). No verified investment candidates; CCOLA stays blocked. Final academic report and submission packaging are not started. Earlier checkpoints below are historical.

**Latest: agent/MCP integration verified (30 November 2026); model grounding partial.** Implemented 17 real MCP tools, six roles, 17 guarded states, three memory categories, human review and exact replay. Genuine local Ollama inference was exercised; final classroom explanations used explicit grounded fallback after model validation failed. **262 tests pass.** Start with the [21-part acceptance](docs/agent_acceptance.md), [provider setup](docs/agent_provider_setup.md), [UI service interface](docs/agent_harness_architecture.md) and [classroom outputs](reports/agent06/latest.json). Zero verified candidates; CCOLA blocked. UI/launchers and native Mac testing remain pending. Earlier checkpoint statements below are superseded by this paragraph.

**Latest workstream: execution-aware historical strategy research (30 November 2026).** See the [20-part acceptance report](docs/backtest_acceptance.md), [execution dictionary](docs/backtest_dictionary.md) and [accepted run pointer](reports/backtest05/latest.json). Fifty frozen definitions produced 324 genuine-data simulations and 126 explicit blocks across 450 attempts. All 222 tests pass. No strategy is a verified investment candidate; strict historical validation remains partial. `python -m macroswing.backtesting.research` verifies/reuses the pinned offline run; use `--output` with a new directory for full recomputation. Earlier summaries below are historical checkpoints. No AI harness, MCP transport or UI has been implemented.

A CSE-481 Engineering Economics research project at Akdeniz University. MacroSwing AI investigates recurring historical BIST price behavior, sector catch-up, weekday and multi-day sequences, combined technical conditions, disclosed fundamental improvements, and macro-dependent pattern persistence. Python calculates; historical experiments test unseen periods; AI will orchestrate and explain verified evidence. All conclusions are for educational human review only.

**MR03 market research: COMPLETE within its authorized exploratory scope (30 November 2026).** The technical/event/pattern/sector engine analyzed 29 mandatory stocks plus three banking peers and generated 317,743 real-data event records and 8,208 ticker/rule/horizon results. No pattern met the frozen statistical support criteria. All 126 tests pass; 44 research artifacts reproduce byte-for-byte offline. Start with the [acceptance report](docs/mr03_acceptance.md), [methodology](docs/mr03_methodology.md) and [research summary](reports/mr03/summary.json). This is user execution “Phase 03”; the original roadmap Phase 03 remains the unimplemented Macro Regime Engine.

**Phase 02 data recovery remains PARTIAL.** All 30 required histories were acquired, but CCOLA stays blocked; sector coverage, gaps and historical-vintage verification remain unresolved. See [Phase 02 acceptance](docs/phase02_recovery.md) and [pinned source coverage](reports/phase02_coverage.json). Research results are retrospective event studies, not executable strategy backtests or verified actionable evidence. No UI, MCP server or AI agent is implemented yet.

## Run locally

From the repository root, use Python 3.11 or newer. Recovery was verified on Windows with Python 3.12.3. PowerShell commands:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-market-lock.txt
.\.venv\Scripts\python.exe -m pip install -e '.[dev,market]'
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m macroswing.market.cli verify --report reports/phase02_coverage.json
.\.venv\Scripts\python.exe -m macroswing.patterns.research --output reports/mr03 --verify
# New runs require a new/empty output directory and use cached data only:
.\.venv\Scripts\python.exe -m macroswing.patterns.research --output reports/mr03_reproduced
```

The loader takes an explicit configuration directory. Pass an absolute path when running outside the checkout. Installation requires access to dependencies or a local package cache. Configuration, normalization, verification and tests run offline. Data remains locally in ignored `data/` directories; a fresh checkout must acquire or legally import it using the [reproduction commands](docs/phase02_recovery.md). Do not redistribute provider data without appropriate rights.

For macOS, create a native environment with `python3 -m venv .venv`, activate using `source .venv/bin/activate`, install the same requirements/project and run the equivalent `python -m ...` commands. Transfer the permitted cached snapshots; never copy the Windows `.venv`. Native macOS execution remains untested. The four generated reports cover [technical reversals](reports/mr03/technical_reversal_report.md), [weekdays/sequences](reports/mr03/weekday_pattern_report.md), [historical patterns](reports/mr03/historical_pattern_report.md) and [sector catch-up](reports/mr03/sector_catchup_report.md).

## Project guide

Start with the [instructor assignment](docs/assignment.pdf), [requirements and phase matrix](docs/requirements.md), [roadmap](docs/roadmap.md) and [phase status](docs/progress.md). The [architecture](docs/architecture.md), [data dictionary](docs/data_dictionary.md), [research methodology](docs/research_methodology.md) and [technical decisions](docs/technical_decisions.md) describe the foundation and future work. Read [AGENTS.md](AGENTS.md) before development.


## Fundamental, macro and contextual research

The separately authorized roadmap 03/08/09 extension is implemented as a documented partial research foundation. Read [acceptance and reproduction](docs/context_acceptance.md), [field dictionary](docs/context_dictionary.md), and [speech completion steps](docs/speech_workflow.md). [Latest immutable run](reports/context04/latest.json) contains genuine macro, ten-quarter THYAO, disclosure-event and three-release news evidence; actual speech remains blocked. Strict historical use is blocked by publication/vintage gaps. No UI, MCP transport or profitable strategy is claimed.

With the preserved local source cache and installed context dependencies, run `python -m macroswing.evidence.research`. It performs no network calls. All research services remain independent of an LLM and frontend; actual Mac M1 execution remains to be tested.
