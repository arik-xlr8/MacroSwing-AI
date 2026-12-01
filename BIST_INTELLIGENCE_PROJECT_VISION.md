# BIST Intelligence — Project Vision & Delivery Requirements

**Course:** CSE-481 Engineering Economics, Akdeniz University  
**Development platform:** Windows  
**Presentation platform:** macOS, Apple Silicon (MacBook Air M1)  
**Status:** Approved product direction; implementation proceeds phase by phase.

## 1. Authority and scope

Read the instructor's complete 16-page assignment PDF before implementing each relevant phase. The PDF is authoritative; this document supplements it with our product vision and delivery requirements. Preserve existing working code, contracts, tests and traceability. Verify the actual repository state rather than relying on earlier progress reports.

The submission deadline is November 30, 2026, 23:59 Türkiye time. Prioritize a working, reproducible demonstration and mandatory academic requirements. Avoid unnecessary refactoring, infrastructure, and optional ML training.

## 2. Research vision

Build an AI-powered historical financial pattern discovery and educational investment research system for BIST 100. Discover recurring conditions across years of history, test them in unseen chronological periods, and identify when their apparent effectiveness persists or deteriorates. The system is not a price oracle or a real-money trading service.

- Preserve the instructor's 30-stock universe and documented sector mapping; recheck index membership and disclose survivorship bias.
- Cover all four mandatory scenarios: sector laggard/catch-up; weekday and multi-day patterns; technical reversal events; quarterly fundamentals and post-disclosure price reactions.
- Explore combined technical, sector, fundamental and macro conditions, including regime-dependent behavior.
- Keep required scenario-specific horizons: 1/3/5/10 days for technical events, 5/10/20 for sector catch-up, and 1/5/20 for fundamentals. Add 60/120 trading-day horizons for longer-horizon educational research, where data permits.
- Distinguish event-study forward returns from executable simulated strategies. Test against buy-and-hold, XU100 and available valid sector benchmarks; include costs, slippage, sample sizes, drawdowns, Sharpe, win rates and benchmark differences.
- Use chronological discovery/validation/test or walk-forward splits, purge overlapping forward-label windows as appropriate, control multiple-testing risk, avoid look-ahead bias, and report failed patterns as well as successful ones.
- Use genuine, validated data only in actual research. Missing or unreliable data must cause explicit warnings, exclusions or blocks. Synthetic data is reserved for clearly separated tests.
- Respect source permissions, access restrictions and redistribution rights. Retain provenance, source dates and adjustment metadata; never invent publication timestamps or financial facts.

## 3. Core architecture

Python deterministic analytics and data services -> pattern discovery and event research -> historical verification -> MCP tools -> controlled AI-agent harness -> human review and replay -> local web UI.

Python calculates; LLM reasons and explains; the harness controls; backtests verify; a human makes the final educational decision.

Implement all applicable PDF tool contracts and mandatory workflow states. Use a finite allowed action space, tool permissions per state, observed versus committed evidence, risk/data-quality gates, temporal/episodic/procedural memory, explicit human review, and reproducible decision logging and replay. Explanations may cite only actual tool evidence. Never bypass a risk gate. Never connect to a broker or execute real trades.

Use the existing repository architecture. Prefer Streamlit for the local UI, Plotly for charts, existing Pandas/NumPy analytics and current storage (SQLite/Parquet/CSV as appropriate). Avoid a separate Angular/.NET frontend/backend for this deadline. Use a real configured LLM via a supported API or local Ollama; report unavailable models honestly. Do not label deterministic fallback text as an AI response.

## 4. Local web application and classroom demo

Product name: **BIST Intelligence — Agentic Financial Research Terminal** (working title).

A user should be able to open the application, select a stock and historical date range, run research, inspect real numerical findings, ask natural-language questions, compare strategies and review an evidence-backed conclusion.

Planned modules (tabs or pages may be consolidated to save time):

| Module | Expected function |
|---|---|
| Dashboard | Universe overview, dataset coverage, current research status |
| Stock Explorer | Stock and date selection, price history, indicators and stock-specific findings |
| Pattern Discovery | Candidate patterns, event counts, conditional returns, horizons, regime and out-of-sample stability, false positives |
| Sector Analysis | Peer rankings, lag/leader states, catch-up evidence |
| Technical Analysis | Required indicator families, reversal events and support/resistance |
| Fundamental Analysis | Quarterly changes, disclosure alignment, post-disclosure price responses |
| Macro & Context | FX, domestic/global rates, inflation, legally accessible news and approved speech evidence |
| Strategy & Backtesting | Preview variants A–E, return curves, benchmarks, costs and risk metrics |
| AI Research Agent | Natural-language research, actual MCP tool calls, evidence IDs, explanations and gate state |
| Decision History | Human accept/modify/reject with reasons, saved decisions and replay |
| Experiments | Harness versions A–E, safety and reproducibility metrics |
| Data Quality | Coverage, provenance, missing data, quarantine and stale/leakage warnings |

Example demo questions:

- Analyze ASELS across the available historical years and identify recurring patterns that preceded significant price appreciation. Verify their out-of-sample stability.
- Find stocks lagging strong sectors and assess historical catch-up behavior over 20 and 60 trading days.

Display genuine values only. Never substitute hard-coded example results for implemented research. Clearly distinguish unavailable modules and insufficient evidence. Prefer a simple functional interface over visual polish. The dashboard is our product decision, not an explicit instructor requirement.

## 5. Cross-platform development and deployment — mandatory for our demo

**Develop on Windows; present on an Apple Silicon Mac.** The project must not depend on Windows-specific paths, binaries, shell syntax, or a Windows-only Python environment.

- Use `pathlib`, repository-relative paths, portable UTF-8 files, and platform-neutral configuration. No hardcoded drive letters, usernames or absolute local paths.
- Select a Python version supported by the project's actual dependencies on Windows x64 and macOS arm64; document the verified version. Pin compatible dependencies and validate native wheels where relevant (especially numerical libraries, Parquet and speech-to-text). Avoid changing the current environment unnecessarily during core phases.
- Do not copy the Windows virtual environment to macOS. Create a fresh native macOS virtual environment and install dependencies there.
- Provide `START_WINDOWS.bat` and `START_MAC.command` (or a documented equivalent portable shell script). Both should resolve the repository directory independently of the caller's working directory, use the local virtual environment, start Streamlit, and show actionable errors if setup is missing. Document macOS executable permissions (`chmod +x START_MAC.command`) and terminal fallback. Launch should be one click after initial setup.
- Keep initial setup separate from ordinary launch. Normal launch must not reinstall dependencies or fetch all market data again.
- Use localhost, a configurable port and documented startup commands. Keep `.env.example` without secrets; API keys and credentials must never enter the submission or git.
- Preserve portable validated snapshots and derived research results where redistribution is permitted; otherwise document an authorized import procedure. Design the cached-data demonstration to operate without a fresh market-data download. Label data freshness accurately.
- If using Ollama, provide native macOS installation/model instructions and test the selected model on actual Mac hardware. Do not assume Windows GPU acceleration exists on macOS. If using an API, document internet and credential requirements. An offline deterministic analytics mode may remain available but must not pretend to run the LLM.
- Any STT dependency must support macOS arm64, use approved audio and permitted transcripts, and have a documented setup. Precomputed verified contextual evidence may support the demo without rerunning transcription.
- Before submission, transfer the intended package to the actual Mac, install into a clean native environment, launch the UI and run a representative end-to-end stock analysis, actual AI tool workflow, human review and replay. Check paths, charts, cache, missing-data behavior and restart. Record what passed and what was not tested. Windows success alone is not proof of Mac compatibility.

## 6. Required submission deliverables

Assignment PDF, section 36, page 14:

- [ ] Python source code/notebooks and environment instructions
- [ ] Fixed BIST 100 study universe and sector map
- [ ] Data dictionary for structured and unstructured features
- [ ] Technical reversal-event report
- [ ] Sector laggard/catch-up research report
- [ ] Weekday and multi-day pattern research report
- [ ] Quarterly fundamentals and post-disclosure price-reaction report
- [ ] Macro and contextual evidence integration report
- [ ] MCP tool definitions and stateful harness implementation
- [ ] Decision-log and replay demonstration
- [ ] Backtesting results and benchmark comparisons
- [ ] Agent-harness experiment comparison
- [ ] Final technical report and classroom demonstration

Proposed packaging, not required by the PDF: source ZIP with README, environment/dependency files, Windows/macOS launchers, permitted data or import instructions, source, tests, and research reports; separate final technical report PDF; optional short demo recording if time permits. Never include secrets, virtual environments, unnecessary caches or unlicensed data. Keep known limitations prominent. Actual instructor instructions supersede packaging preferences.

## 7. Execution order

Reuse the existing phase plan and adjust to actual time and repository progress. Phase 02 market-data recovery is followed by technical/pattern research (03), fundamental/macro/news/STT (04), backtesting (05), AI/MCP harness (06), UI and launchers (07), experiments and verification (08), and report/submission (09). Keep compatibility in mind from every phase; do not postpone Mac testing until the last minute. Phase completion requires actual execution and honest results. Do not mark missing data or unimplemented functionality complete.

At each checkpoint report changes, requirements covered, actual test results, real data coverage, known blockers, reproducible commands, and next recommended scope. Do not commit or push without approval. This document does not authorize beginning subsequent phases automatically.
