# Academic deliverables index

Student: Yağız Ömür Arık

Student ID: 20190808027

University: Akdeniz University

Department: Computer Engineering

Course: CSE-481 Engineering Economics

Instructor: Dr. Alper Özcan

Semester: Fall 2026

Submission Date: November 30, 2026

CSE-481 assignment, section 36 (physical page 14). Paths below are relative to the extracted `BIST_Intelligence` folder. COMPLETE describes the stated deliverable, not universal empirical completeness. Source datasets are excluded under `DATA_ACCESS_AND_RIGHTS.md`; tests are documented in `docs/testing_reproducibility.md`.

| # | Deliverable | Actual submission paths | Status | Scope and limitations |
|---|---|---|---|---|
| 1 | Python source/environment | src/macroswing; tests; pyproject.toml; requirements-ui-lock.txt; SETUP_WINDOWS.bat; START_WINDOWS.bat; README.md | COMPLETE | Windows source installation; full research requires authorized cache. |
| 2 | Fixed universe and sectors | configs/universe.yaml; reports/source_provenance.json; Final_Technical_Report.md §2 | COMPLETE | All 30 mandatory stocks mapped; historical membership remains unverified; CCOLA blocked. |
| 3 | Data dictionary | docs/data_dictionary.md; docs/context_dictionary.md; docs/backtest_dictionary.md; docs/agent_mcp_tools.md | COMPLETE | Implemented fields, units, calculations and unavailable evidence documented. |
| 4 | Technical reversal events | reports/technical_reversal_report.md; reports/historical_pattern_report.md; docs/mr03_methodology.md | COMPLETE | Eight required families; retrospective findings, zero supported patterns. |
| 5 | Sector laggard/catch-up | reports/sector_catchup_report.md; reports/variant_comparison_report.md | PARTIAL | Banking evidence only; insufficient peers elsewhere; structural classification incomplete. |
| 6 | Weekday/multi-day patterns | reports/weekday_pattern_report.md; reports/historical_pattern_report.md | PARTIAL | Conditional event studies and stability diagnostics; full ablation/new unseen validation incomplete. |
| 7 | Fundamentals/disclosure reaction | reports/contextual_research_report.md; docs/context_dictionary.md | PARTIAL | Ten THYAO reports and 38 paired windows; other companies, EBITDA and valuation inputs missing. |
| 8 | Macro/context integration | reports/contextual_research_report.md; docs/context_dictionary.md; src/macroswing/speech/context.py | PARTIAL | Seven macro series and three releases. Speech BLOCKED: no approved media or actual STT. |
| 9 | MCP/stateful harness | src/macroswing/mcp_server; src/macroswing/harness; docs/agent_mcp_tools.md; docs/agent_harness_architecture.md; reports/figures/workflow.png | COMPLETE | 17 actual tools, six roles and 17 states; bounded contracts; remote inference unverified. |
| 10 | Decision-log/replay demonstration | reports/decision_case.json; docs/decision_replay.md; src/macroswing/memory/store.py | PARTIAL | Genuine redacted case and verified local replay; original data/private database excluded; actual human review pending. |
| 11 | Backtests/benchmarks | reports/strategy_performance_report.md; reports/benchmark_comparison_report.md; reports/transaction_cost_report.md; reports/ASELS_example_metrics.json; reports/ASELS_derived_trade_returns.csv; reports/figures | PARTIAL | 324 executions, actual curves/derived trade returns; full source-price trade logs excluded; C–E context variants blocked; zero candidates. |
| 12 | Agent-harness A–E comparison | reports/harness_experiment_report.md; reports/experiment_metrics.json; Final_Technical_Report.md §12 | COMPLETE | Ten genuine local-model cells; numerical hallucination rate unavailable, not zero; no superiority inference. |
| 13 | Final report/classroom demonstration | Final_Technical_Report.md; Yagiz_Omur_Arik_20190808027_CSE481_Report.pdf; CLASSROOM_DEMO_GUIDE.md | PARTIAL | Report and planned demo supplied; the future live presentation remains; student identification is supplied. |

AI-use disclosure: see AI_USE_APPENDIX.md, Appendix A of the report and reports/ai_use_records.json.
