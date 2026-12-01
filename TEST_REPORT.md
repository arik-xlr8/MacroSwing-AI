# MacroSwing AI — QA Test Report

Branch: `testing/full-test-suite` (from `main` @ `feb9ff1`). Read-only QA: no tracked file was modified. New files only: `TEST_REPORT.md`, `qa_tests/`.

## FINAL SUMMARY

**Tested:** `main` @ `feb9ff1`, fresh clone, Windows 11, CPython 3.12.10, all dependencies from the lock files. Every test was offline: no market-data downloads, no LLM calls, no build/package/finalize scripts or launchers run. **No tracked file was modified.** `git diff --stat main` shows only `TEST_REPORT.md` and `qa_tests/`.

### Headline numbers
| Item | Result |
|---|---|
| Existing suite (`tests/`, 293 tests) | **249 passed, 30 failed, 14 skipped**. All 30 failures and 14 skips come from gitignored research artifacts/caches missing in a public clone. No logic failures. |
| New QA suite (`qa_tests/`, 270 tests) | **262 passed, 8 xfailed**. Each xfail is a strict, documented bug. |
| Combined (563 tests) | 511 passed, 30 failed, 14 skipped, 8 xfailed |
| Line coverage, existing suite (`src/`) | **58%** (2562 / 4393 statements). Pure-logic kernels 85–100%. MCP adapters 25%, UI 44%. |
| `ruff check` | pass (src, tests, experiments, qa_tests) |
| `ruff format --check` | 85/85 `.py` files formatted. `ruff format --check .` **fails** on a snippet in `docs/mr03_acceptance.md` (F-05). |
| Determinism | 5 runs (natural ×2, reversed, 2 random seeds) plus 293 single-test processes: **0 outcome differences** |
| CLI `--help` | 11/11 exit 0 |
| MCP | 17 tools (matches docs); real server **cannot start without data** (F-02). Protocol works with a stub. |
| Agent harness | 17 states, 6 roles, guards OK; 2 bugs (F-13, F-15) |
| Streamlit | 12/12 pages render without exceptions; 10 show a caught `FileNotFoundError`; HTTP health 200 |
| Submission ZIP | `unzip -t` OK, 144 entries, manifest 143/143 hashes match, src/tests identical to repo; its data-independent subset reproduces **172 passed, 1 skipped** exactly |
| Secrets | none found; `.env` never tracked |

### Every finding (most severe first)
No High/Critical issues: no wrong financial arithmetic, no look-ahead in any production code path tested, no secrets. Hand-calculated backtest, performance, buy-and-hold, BH/BY, embargo and indicator values all matched.

| ID | Severity | Where (file:line) | What | Repro |
|---|---|---|---|---|
| F-20 | **Medium** (look-ahead) | `src/macroswing/sector/relative.py:104` | `closes.loc[:as_of]` on an **unsorted** index with a Timestamp `as_of` slices positionally and silently uses future rows (in the demo the ranking inverts). Latent: current callers pass sorted data. | `qa_tests/test_qa_market_sector.py::test_rank_on_unsorted_index_does_not_use_future_rows` |
| F-19 | **Medium** (data correctness) | `src/macroswing/market/calendar.py:31-35` | `"9-12 July"` → only days 9 and 12; interior and cross-month range days are not marked closed. Depends on the official table's format (not verifiable offline). | `test_qa_market_sector.py::test_multi_day_hyphen_range_includes_interior_days`, `::test_cross_month_range_includes_interior_days` |
| F-02 | **Medium** (robustness) | `src/macroswing/mcp_server/catalog.py:70` | MCP server crashes at startup if `reports/context04/latest.json` is missing; the client only sees `McpError: Connection closed`. This breaks the AI assistant on any fresh clone. | `python -m macroswing.mcp_server.server` (exit 1, 0 stdout bytes) |
| F-01 | **Medium** (test hygiene) | `tests/test_agent_harness.py`, `tests/test_final_delivery.py`, `tests/test_presentation.py` | 30 data-dependent tests have no skip guard, so `pytest` exits 1 on a public clone | `pytest` in a fresh clone |
| F-18 | **Medium** (delivery/docs) | README.md:24; untracked `SOURCE_EDITION.txt` | The documented "data-access instructions" screen only exists in the ZIP edition; the repo shows 10 error pages | `streamlit run streamlit_app.py` in a clone |
| F-23 | **Medium** (submission) | `Final_Technical_Report.pdf` (root, 21 pp) | Still has `[EDIT: full name]` / `[EDIT: student number]` placeholders, and README links it as "the report". The identified 23-page PDF is only in `FINAL_SUBMISSION/`. | `pypdf` page 1 text, `/Author` metadata |
| F-13 | Low (BUG) | `src/macroswing/harness/workflow.py:126` | A boolean claim `True` passes grounding against an observed integer `1` | `test_qa_agent_harness.py::test_bool_claim_for_int_field_rejected` |
| F-15 | Low (BUG) | `src/macroswing/memory/store.py:44-60` | The hash chain has no head anchor; deleting the latest revision(s) still verifies, so a review can be rolled back undetected | `test_qa_agent_harness.py::test_truncating_latest_revision_is_detected` |
| F-12 | Low (disclosure) | `src/macroswing/mcp_server/server.py:38-43` | Error text sent to the MCP client/LLM includes absolute local paths with the OS username, contradicting the code comment at :39 | `test_qa_mcp_offline.py::test_error_text_does_not_leak_absolute_local_path` |
| F-16 | Low (privacy/UX) | `src/macroswing/presentation/app.py:913` | The UI shows `str(exc)`, including absolute paths | `test_qa_streamlit_pages.py::test_ui_error_does_not_expose_absolute_paths` |
| F-21 | Low (validation) | `src/macroswing/sector/relative.py` / `technical/engine.py:62` | Zero/negative peer closes yield ±inf returns counted as valid peers | `test_qa_market_sector.py::test_zero_peer_price_is_rejected_or_excluded` |
| F-14 | Low (secrets hygiene) | `src/macroswing/agents/provider.py:32,39` | `load_dotenv` puts the API key into `os.environ`, so it is inherited by the MCP and Streamlit child processes | `test_qa_agent_harness.py::test_environment_loader_reads_dotenv_and_mutates_process_env` |
| F-04 | Low (side effect) | `tests/test_final_delivery.py:55`, `tests/test_presentation.py:18`, `presentation/services.py:273-275` | The suite creates/opens `data/memory/analyses.sqlite3` **inside the repo**. In the author's workspace that is the real decision DB. | `pytest` → `ls data/memory` |
| F-05 | Low (tooling) | `docs/mr03_acceptance.md:149-157` | `ruff format --check .` exits 1 | `ruff format --check .` |
| F-06 | Low (code quality) | `src/macroswing/presentation/services.py:27-45` | `lru_cache` on methods returns shared mutable dicts | code reading |
| F-08 | Low (UX) | research/verify CLIs | Raw tracebacks when the cache is missing | `python -m macroswing.patterns.research --verify` |
| F-09 | Low (safe defaults) | `src/macroswing/patterns/research.py:540` | With no arguments it writes into `reports/mr03`; other research CLIs default to `None` output (not executed) | code reading |
| F-10 | Low (portability) | 14 `read_text()` calls without `encoding=`, e.g. `backtesting/research.py:90` | Decoded with cp1254 on this Windows host vs UTF-8 on Mac | code reading |
| F-17 | Low (diagnostics) | `src/macroswing/harness/application.py:402` | Failure is recorded only as `workflow_failed:ExceptionGroup` | AI Assistant page without cache |
| F-03 / F-24 | Low (docs) | README.md:22,28,30; FINAL_ACCEPTANCE §8,§9,§12,§22; docs/progress.md | Stale/contradictory counts (288/291/292/262 tests; 52 vs 172; 80/83 vs 85 files; 21 vs 23 pages), a ZIP name that doesn't exist (`BIST_Intelligence_Source.zip`), files that exist only in the ZIP. Full list: **Step 12, M1–M14**. | see Step 12 |
| F-07, F-11, F-22, F-25 | Info | — | 42% of code unexercised without the cache; an empty directory is left by `harness.demonstration`; the `test_weekday_pattern` name gets collected by pytest; the ZIP contains a derived per-trade return CSV (the author should judge it against the data-rights statement) | Steps 5, 6, 10, 11 |

### NOT TESTED (and why)
- **Everything that needs the private, gitignored data** (`data/`, `reports/mr03`, `context04`, `backtest05`, `agent06`, `ui07`, `final`): the 30 failing and 14 skipped existing tests, all 17 MCP tool adapters against real artifacts, the 10 data-driven UI pages and their widgets, the `--verify` hash checks of 35 snapshots / 44 / 22 / 20 artifacts, and the claims in FINAL_ACCEPTANCE §13–14 (13 schema-valid responses, 313 revisions, etc.). Fabricating data was not allowed.
- **Live LLM inference** (Ollama/OpenAI) and the end-to-end `analyze_query` workflow with a real model: forbidden, and no model available.
- **Network downloads** (`data_sources.yahoo`, `data_sources.references`, `market.cli` import/normalize on real data): forbidden.
- **Build/package/finalize/personalize scripts, `SETUP_*`/`START_*` launchers, `.bat`/`.command` files**: forbidden. So the ZIP's clean-install claims and the Mac setup were not reproduced.
- **macOS/Linux** lock-file installs and behavior: only a Windows host was available.
- **Visual/browser rendering** of the Streamlit UI and charts: AppTest and HTTP only.
- **Report PDF content accuracy**: only page counts, metadata and identity text were checked.

### Housekeeping notes
- The existing suite created `data/memory/analyses.sqlite3` (empty, gitignored) in the clone (F-04). It was left in place.
- Earlier, an MSYS path-translation slip during the coverage step created **empty** folders at `C:\c\Users\…` (outside the repo, no files). Please delete `C:\c` manually.
- The venv, coverage files, JUnit XMLs and the extracted ZIP live in the session scratch directory, outside the repo.

---

## Step 1 — Environment

- **Date/time:** 2026-12-01 09:13 (UTC−05:00)
- **OS:** Windows 11 Home 10.0.26300 (build 26300.9974), AMD64
- **Python:** 3.12.10 (`py -3.12`), pip 26.3; git 2.52.0.windows.1
- **Venv location:** outside the repository (session scratch directory), so no untracked/ignored venv appears in the checkout.

### Repository state before any action

```
git clone https://github.com/arik-xlr8/MacroSwing-AI.git .
git checkout main && git pull        -> Already up to date. (HEAD feb9ff1)
git status                           -> nothing to commit, working tree clean
git checkout -b testing/full-test-suite
```

The working directory was empty, so the repo was freshly cloned. **No pre-existing modified files** (no CRLF/.gitattributes noise) were observed. 159 tracked files.

### Installs

| Command | Result |
|---|---|
| `python -m venv venv` (3.12.10) | OK |
| `pip install -r requirements-ui-lock.txt` (chains agents → context → market locks) | **OK on Windows**. Includes `pywin32==312; sys_platform == "win32"`, so the marker works on Windows. Not testable on macOS/Linux from this host. |
| `pip install -e '.[dev,market,context,agents,ui]'` | OK (`Successfully installed macroswing-0.1.0`) |
| `pip install pytest-cov pytest-randomly` (venv only, not in pyproject) | OK (coverage 7.18.0, pytest-cov 7.1.0, pytest-randomly 5.1.0) |
| `pip check` | `No broken requirements found.` |
| `requirements-report-lock.txt` | Not installed (only needed by `experiments/build_final_report.py`, which is forbidden to run). |

Key versions (from `pip freeze`, 71 packages): pandas 3.1.1, numpy 2.5.5, pyarrow 26.0.1, pydantic 2.14.4, streamlit 1.67.0, plotly 6.9.0, mcp 1.30.0, pytest 9.2.0, ruff 0.17.6, yfinance 1.8.0. Every non-QA package in the freeze matches a pin in the lock files; the only extras are the three QA plugins above.

**Note:** `pytest-randomly` auto-activates and shuffles test order. All runs except Step 13 use `-p no:randomly` so they run in the project's natural order.

`pip install -e` creates `src/macroswing.egg-info/`, which is ignored by `.gitignore` (`*.egg-info/`) and does not appear in `git status --porcelain`.

### Findings
- None blocking. Lock files resolve cleanly on Windows/CPython 3.12.10 (the project claims 3.12.3).

## Step 2 — Full existing suite

- **Date/time:** 2026-12-01 09:15
- **Command:** `python -m pytest -v -rs -p no:randomly -p no:cacheprovider` (`-p no:cacheprovider` keeps `.pytest_cache` out of the checkout. It is gitignored anyway.)
- **Result:** **293 collected: 249 passed, 30 failed, 14 skipped** in 20.89 s (exit 1)

### Comparison with documented claims
| Source | Claim | Observed (fresh clone, no data cache) |
|---|---|---|
| FINAL_ACCEPTANCE.md §12 / README.md line 22 | 291 passed, zero skips | 293 collected, 249 passed |
| docs/progress.md ("clean Windows academic submission") | 292 passed, no skips | — |
| README.md line 28 (Phase 07 paragraph) | 288 tests pass | — |

The collected count (293) is larger than every documented number, so the docs are stale against the code (see Step 12). The documented pass counts require the private, gitignored `data/` + `reports/*/` caches. **The repository as cloned cannot reproduce them.**

### Per-file results
| File | Pass | Fail | Skip |
|---|---|---|---|
| test_agent_harness.py | 36 | 4 | 0 |
| test_backtesting.py | 46 | 0 | 1 |
| test_config.py | 26 | 0 | 0 |
| test_context.py | 43 | 0 | 0 |
| test_context_artifacts.py | 0 | 0 | 6 |
| test_contracts.py | 24 | 0 | 0 |
| test_final_delivery.py | 3 | 2 | 0 |
| test_market.py | 31 | 0 | 0 |
| test_market_research.py | 36 | 0 | 0 |
| test_package.py | 2 | 0 | 0 |
| test_presentation.py | 2 | 24 | 0 |
| test_research_artifacts.py | 0 | 0 | 7 |
| **Total** | **249** | **30** | **14** |

### Every skip and its reason (all legitimate: gitignored data absent)
- `tests/test_backtesting.py:381`: "genuine run pointer has not yet been published" (`reports/backtest05/latest.json` missing)
- `tests/test_context_artifacts.py:24,34,46,63,79,91` (6): "genuine local context run unavailable" (module-level `skipif`, `reports/context04/latest.json`)
- `tests/test_research_artifacts.py:35,46,68,81,99,131,153` (7): "genuine local MR03 run not present" (`reports/mr03/run_manifest.json`)

### Every failure, with its root cause
All 30 failures come from the same cause: **gitignored research artifacts are missing**. These tests have no `skipif` guard, so they FAIL instead of SKIP.

| Test(s) | Exact error | Root cause |
|---|---|---|
| test_agent_harness.py::test_real_mcp_initialization_discovery_calls_and_error_propagation | `mcp.shared.exceptions.McpError: Connection closed`. Server stderr: `FileNotFoundError: ...reports\context04\latest.json` at `src/macroswing/mcp_server/catalog.py:70` | The MCP server's `ResearchTools.__init__` reads the context04/backtest05/mr03 pointers unconditionally, so the server process dies during initialization. |
| test_agent_harness.py::test_real_harness_pending_review_and_safe_block | `assert ('HARD_BLOCK' == 'PENDING_REVIEW'` (line 356) | Same: the MCP server can't start, so the harness hard-blocks. |
| test_agent_harness.py::test_tool_budget_is_persisted_safe_failure, ::test_malicious_mock_model_cannot_bypass_harness_or_invent_claims | `assert 0 == 17` / `StopIteration` | Same: there are no tool calls, so the assertions over the call list fail. |
| test_final_delivery.py::test_historical_audit_is_read_only | `KeyError: 'analysis not found'` (`src/macroswing/memory/store.py:49` via `harness/application.py:596`) | Needs a recorded case in the gitignored SQLite `data/memory/`. |
| test_final_delivery.py::test_explicit_sixty_session_backtest | `assert 'LOG_AND_CLOSE' == 'HUMAN_REVIEW'` (line 75) | MCP server can't start (as above), so the workflow closes early. |
| test_presentation.py::test_every_page_executes_widgets_against_genuine_artifacts[10 of 12 pages] | `assert not ElementList(_list=[Error()])` | Pages render `st.error` because `reports/mr03/summary.json`, `reports/context04/latest.json`, `reports/backtest05/latest.json`, `reports/agent06/...` or `data/processed/market/...` are missing. Only `[AI Research Assistant]` and `[Decision History]` pass. |
| test_presentation.py (14 other tests) | `FileNotFoundError ...reports\agent06\latest.json`, `...reports\mr03\summary.json`, `StopIteration`, etc. | Same missing artifacts. |

### Findings
- **F-01 (Medium, test hygiene):** 30 data-dependent tests in `tests/test_agent_harness.py`, `tests/test_final_delivery.py` and `tests/test_presentation.py` have no skip guard, unlike `test_research_artifacts.py`/`test_context_artifacts.py`, which do. On a fresh clone `pytest` exits 1. Repro: fresh clone, then `pytest`. Likely cause: the suite was only ever run in the author's workspace with the private cache present.
- **F-02 (Medium, robustness):** `src/macroswing/mcp_server/catalog.py:70` has the MCP server crash on startup (`FileNotFoundError`) when `reports/context04/latest.json` is absent. There is no degraded/offline mode, and the client only sees the opaque `McpError: Connection closed`. Repro: `python -m macroswing.mcp_server.server` in a fresh clone (see Step 7).
- **F-03 (Low, docs):** The documented test counts (288/291/292) don't match the 293 tests collected now.

## Step 3 — Per-module runs and isolation

- **Date/time:** 2026-12-01 09:17 (per-file), 09:18–09:35 (per-test isolation)
- **Commands:**
  - `for f in tests/test_*.py; do python -m pytest -q -p no:randomly -p no:cacheprovider $f; done`
  - Per-test isolation: `pytest --collect-only -q` → 293 node IDs, then **each node ID in its own fresh `python -m pytest` process**.

| File (run alone) | Result |
|---|---|
| test_agent_harness.py | 4 failed, 36 passed in 6.51s |
| test_backtesting.py | 46 passed, 1 skipped in 0.88s |
| test_config.py | 26 passed in 0.60s |
| test_context.py | 43 passed in 1.21s |
| test_context_artifacts.py | 6 skipped in 0.75s |
| test_contracts.py | 24 passed in 0.09s |
| test_final_delivery.py | 2 failed, 3 passed in 3.15s |
| test_market.py | 31 passed in 1.22s |
| test_market_research.py | 36 passed in 0.94s |
| test_package.py | 2 passed in 2.04s |
| test_presentation.py | 24 failed, 2 passed in 7.92s |
| test_research_artifacts.py | 7 skipped in 0.51s |

**Per-test isolation (293 separate processes): 249 passed, 30 failed, 14 skipped.** The set of failing node IDs and the set of skipped node IDs are **identical** (`diff` empty) to the full-suite run in Step 2.

### Findings
- **No inter-test or run-order dependence detected.** Every test gives the same outcome alone, per file, and in the full suite.
- **F-04 (Low, test isolation / side effect):** Running the suite **creates `data/memory/analyses.sqlite3` inside the repository** (an empty `revisions` table, created at 09:15 during Step 2). It is gitignored, so `git status` is clean. Cause: `tests/test_final_delivery.py:55` calls `presentation.services.application()` without `MACROSWING_MEMORY_PATH`, and the AppTest page tests (`tests/test_presentation.py:18 app()`) do the same. `application()` defaults to `ROOT/data/memory/analyses.sqlite3` (`src/macroswing/presentation/services.py:273-275`), and `DecisionStore.__init__` (`src/macroswing/memory/store.py:15-19`) runs `mkdir` + `CREATE TABLE`. In the author's workspace these tests open the **genuine decision-history database**. That one is only read here, but the tests aren't hermetic. Repro: fresh clone → `pytest` → `ls data/memory`.

## Step 4 — Lint and format (read-only)

- **Date/time:** 2026-12-01 09:18
- **Commands:** `ruff check --no-cache .` · `ruff format --check --no-cache .` · `ruff format --check --no-cache $(git ls-files '*.py')` · informational: `ruff check --no-cache --select B,BLE,DTZ,S,PLW,ASYNC,PERF --ignore S101 src streamlit_app.py`
- ruff 0.17.6 (lock-file pin). No `--fix`; no `ruff format` in write mode.

| Check | Result |
|---|---|
| `ruff check .` (project config: E4,E7,E9,F,I) | **All checks passed!** |
| `ruff format --check` on the 85 tracked `.py` files | **85 files already formatted** |
| `ruff format --check .` (whole tree) | **FAIL: 1 file would be reformatted, 120 already formatted.** The file is `docs/mr03_acceptance.md:151`. |

ruff 0.17 also format-checks Python code blocks inside Markdown. The ```` ```python ```` block at `docs/mr03_acceptance.md:149-157` uses single quotes and hanging indents, which the formatter would rewrite. The project's documented "format checks pass" claim was apparently based on `.py` files only. (Passing `--exclude '*.md'` on Windows did not exclude it; `--exclude` replaces the default exclude list.)

Informational extended lint on `src/` (NOT part of the project config, so not failures; 37 hits). Manually reviewed:
- `S506` at `core/config.py:171` is a false positive: `_UniqueKeyLoader` subclasses `yaml.SafeLoader`.
- `B023` at `fundamentals/context.py:69` is a false positive: the closure is called within the same iteration.
- `B019` at `presentation/services.py:27,37,44,74,83`: `lru_cache` on `Repository` methods. The cached `json()`/`artifact_json()` return the **same mutable dict** to every caller, so a caller that mutates a result corrupts the cache for the rest of the process. Low.
- `BLE001` blind `except Exception` at `harness/application.py:402`, `harness/demonstration.py:39`, `presentation/app.py:708,912`, `data_sources/yahoo.py:103`. These are intentional fallback paths; noted only.
- `B905` zip without `strict=` at 6 sites, including `market/partitions.py:31` and `strategies/specification.py:68`. Harmless there (same tuple sliced).

### Findings
- **F-05 (Low, tooling/docs):** `ruff format --check .` exits 1 because of the Python snippet in `docs/mr03_acceptance.md:149-157`. Repro: `ruff format --check .` with ruff 0.17.6.
- **F-06 (Low, code quality):** `lru_cache` on instance methods returns shared mutable dicts (`src/macroswing/presentation/services.py:27-45`).

## Step 5 — Coverage

- **Date/time:** 2026-12-01 09:19
- **Command:** `COVERAGE_FILE=<tempdir>/.coverage python -m pytest -q -p no:randomly -p no:cacheprovider --cov=macroswing --cov-report=term-missing --cov-report=json:<tempdir>/cov.json` (pytest-cov 7.1.0 / coverage 7.18.0, venv only, not added to pyproject)
- Suite outcome under coverage: 249 passed, 30 failed, 14 skipped (same as Step 2), 29.56 s.
- **TOTAL statement coverage: 58% (2,562 / 4,393 statements)** with no data cache. Subprocess code (the MCP server child process) is not measured.

### By subpackage (lowest first)
| Subpackage | Covered/Statements | % | Missed |
|---|---|---|---|
| mcp_server | 65/261 | 24.9% | 196 |
| data_sources | 43/120 | 35.8% | 77 |
| harness | 199/503 | 39.6% | 304 |
| presentation | 280/639 | 43.8% | 359 |
| patterns | 230/493 | 46.7% | 263 |
| evidence | 156/313 | 49.8% | 157 |
| backtesting | 236/424 | 55.7% | 188 |
| macro | 74/123 | 60.2% | 49 |
| news | 49/71 | 69.0% | 22 |
| market | 278/396 | 70.2% | 118 |
| fundamentals | 132/184 | 71.7% | 52 |
| speech | 67/81 | 82.7% | 14 |
| sector | 39/45 | 86.7% | 6 |
| risk | 28/32 | 87.5% | 4 |
| technical | 234/248 | 94.4% | 14 |
| strategies | 95/99 | 96.0% | 4 |
| agents | 91/94 | 96.8% | 3 |
| memory | 50/51 | 98.0% | 1 |
| core | 216/216 | 100.0% | 0 |

### Biggest untested areas (statements missed)
| File | Cover | Missing lines | Why |
|---|---|---|---|
| presentation/app.py | 38% (163/433) | 126-187, 224-272, 284-338, 376-420, 439-521, … | Page bodies only render with the data cache. |
| patterns/research.py | 16% (46/286) | 192-264, 268-526 | Full MR03 pipeline `run_research` needs `data/processed/market`. |
| backtesting/research.py | 16% (29/186) | 104-408, 412-446 | Full backtest research run needs the cache. |
| mcp_server/catalog.py | 24% (47/199) | 67-85, 144-430, 433-515 | Every tool adapter is untested without artifacts; the server dies in `__init__`. |
| evidence/research.py | 29% (60/210) | 164-446, 450-503 | Context research pipeline needs `data/raw/context_*`. |
| harness/application.py | 41% (100/244) | 198-401, 414-559 | The MCP-backed workflow path can't run without the server. |
| market/cli.py, harness/cli.py, mcp_server/server.py, data_sources/references.py | 0% | all | No CLI tests exist (the server's 0% is partly a subprocess-measurement artifact). |
| harness/experiments.py, harness/demonstration.py | 30% / 23% | 60-247 / 22-87 | Need agent06 artifacts. |

Well-covered pure-logic kernels: core (100%), technical (94%), strategies (96%), memory (98%), agents (97%), risk (88%), sector (87%), backtesting/engine.py (85%), performance.py (92%).

### Findings
- **F-07 (Info):** Without the private cache, about 42% of statements, including all 17 MCP tool adapters and every UI page body, are unexercised on a fresh clone. The documented UI/MCP verification can't be reproduced from the public repository.

## Step 6 — CLI smoke tests

- **Date/time:** 2026-12-01 09:25–09:30
- All outputs went to a temp directory **outside the repo** (`<scratch>/cli/...`). No CLI ran with its default output path. `git status --porcelain` stayed clean.

### `--help` (all exit 0)
`python -m macroswing.<module> --help` for: `market.cli` (subcommands normalize-yahoo/import/verify), `harness.cli` (analyze/history/provider/replay/review), `patterns.research`, `backtesting.research`, `evidence.research`, `mcp_server.server`, `presentation.launch`, `harness.demonstration`, `harness.experiments`, `data_sources.yahoo`, `data_sources.references`. **11/11 exit 0.** `--help` on the two acquisition modules makes no network call (argparse exits before `acquire()`).

### Offline functional commands (no data cache)
| Command | Exit | Result |
|---|---|---|
| `market.cli verify --report reports/phase02_coverage.json` | 1 | `FileNotFoundError: data\processed\market\ASELS\15b814…\manifest.json` (expected, no cache). The snapshot paths are relative to the current directory, so this only works from the repo root. |
| `patterns.research --output <tmp>/empty_out --verify` | 1 | `FileNotFoundError …\empty_out\run_manifest.json`. Expected, but a raw traceback instead of a message. |
| `patterns.research --root <tmp>/empty_root --output <tmp>/pat_out` | 1 | `ValueError: research output must be a subdirectory of the repository` (`patterns/research.py:270`). This guard works. |
| `patterns.research --root <tmp>/empty_root --output <tmp>/empty_root/out` | 1 | `FileNotFoundError …\empty_root\configs\market_research.yaml`. Expected. |
| `backtesting.research --verify <tmp>/empty_out` | 1 | `FileNotFoundError …run_manifest.json` |
| `backtesting.research --root <tmp>/empty_root --output <tmp>/bt_out` | 1 | `FileNotFoundError …\reports\mr03\run_manifest.json` |
| `evidence.research --verify <tmp>/empty_out` / `--root <tmp>/empty_root --output …` | 1 / 1 | `FileNotFoundError …run_manifest.json` / `…reports\mr03\run_manifest.json` |
| `presentation.launch --check` | 1 | Clean message: `Startup failed: Missing local research/application file: reports/mr03/summary.json. See docs/ui_setup.md …`. Good UX. |
| `harness.cli --root <tmp>/empty_root provider` | 0 | `{"status": "OFFLINE_FALLBACK", "live_inference": false}` |
| `harness.cli --root <tmp>/empty_root history` | 0 | `[]`. It creates `<tmp>/empty_root/data/memory/analyses.sqlite3`. |
| `harness.cli provider` (default root, no `.env`) | 0 | `OFFLINE_FALLBACK`, `live_inference: false`. No network. |
| `harness.demonstration --output <tmp>/demo_out` | 1 | `McpError: Connection closed` (MCP server dies, see F-02). It still **created an empty `demo_out/` directory** before failing. |
| `harness.experiments --output <tmp>/exp_out` | 0 | Wrote a 5.3 KB JSON: `status: PARTIAL_LIVE_LLM_UNAVAILABLE`, every A–E row `NOT_RUN_NO_LIVE_PROVIDER` with null metrics. No LLM call was made. The repo's `data/memory` still has 0 rows afterwards. |

Not run (forbidden or network): `data_sources.yahoo`, `data_sources.references` (downloads), `market.cli normalize-yahoo/import` against real data, and any research command with its default output (`reports/mr03` etc.).

### Findings
- **F-08 (Low, UX):** The research/verify CLIs (`patterns.research`, `backtesting.research`, `evidence.research`, `market.cli verify`) show raw Python tracebacks for a missing manifest/cache instead of a one-line explanation like the one `presentation.launch --check` gives.
- **F-09 (Low, safety-by-default):** `python -m macroswing.patterns.research` with **no arguments** defaults to `--output reports/mr03` and runs full research into the tracked-adjacent `reports/` tree (`patterns/research.py:540`). `backtesting.research`/`evidence.research` without `--output` call `run(root, None)`. A user who leaves off `--verify` can regenerate research outputs. Not executed. Found by code reading.
- **F-10 (Low, portability):** 14 `Path.read_text()` calls in `src/` have no `encoding=` (e.g. `backtesting/research.py:90,106,109,113,116`, `evidence/research.py:150,166,170,184,187`, `presentation/services.py:255`). This host's locale encoding is **cp1254**. Today the files read this way are pure ASCII, so nothing breaks, but any non-ASCII text later added to a manifest or `sources.json` (e.g. Turkish names) would be decoded as cp1254 on Windows and UTF-8 on Mac.
- **F-11 (Info):** `harness.demonstration` creates its output directory before the MCP connection fails, which leaves an empty directory behind.

## Step 7 — MCP server (offline)

- **Date/time:** 2026-12-01 09:27–09:30
- **Commands:**
  - `python -m macroswing.mcp_server.server < /dev/null` (real server, repo root, no data cache)
  - `python -c "from macroswing.mcp_server.catalog import TOOLS; print(len(TOOLS))"`
  - `python -m pytest qa_tests/test_qa_mcp_offline.py -q -p no:randomly -p no:cacheprovider`. New tests: **27 passed in 3.59 s**.

### Real server, offline
`exit=1` after 1.24 s, with **0 bytes on stdout** (the JSON-RPC channel isn't polluted). stderr ends with
`FileNotFoundError: [Errno 2] No such file or directory: '…\reports\context04\latest.json'` (raised at `src/macroswing/mcp_server/catalog.py:70` in `ResearchTools.__init__`, called from `server.py:16` **before** the `Server` object and handlers exist). The real server therefore **can't list tools or serve any call without the private artifacts**. There is no offline/degraded mode (F-02).

### Tool count vs docs
`TOOLS` in `catalog.py:44-62` has **17 entries**. The names are identical to the 17 rows of `docs/agent_mcp_tools.md` (T01–T15 + `query_patterns`, `preview_strategies`). **Claim confirmed (static).**

### Protocol surface via real stdio (synthetic stub, clearly labeled)
`qa_tests/_mcp_stub_server.py` runs the project's real `server.serve()` over real MCP stdio. Only `ResearchTools.__init__` is replaced, with an empty design (`{"ASELS": "QA_SYNTHETIC_STUB"}`) and pytest `tmp_path` as root. Results:
| Check | Result |
|---|---|
| `initialize` | protocolVersion **2025-11-25** (matches the docs), serverInfo `macroswing-research` |
| `tools/list` | **17 tools**, names = docs. Every `inputSchema` has `additionalProperties: false`. |
| `build_evidence_bundle {}` | OK: `status RETROSPECTIVE_ONLY`, `historically_actionable false`, `evidence_id E_<24 hex>`, `strict_historical_committed []`. structuredContent == text JSON. |
| Re-commit that evidence ID in the same session | committed list = `[that id]` |
| Invented evidence ID | `isError`, `ValueError: invented or out-of-session evidence reference` |
| Unknown tool | `isError`, `ValueError: unknown tool` |
| `end=2027-01-01`, `limit=31`, lowercase ticker, extra key `path`, reversed dates | `isError` (pydantic `ValidationError`), no traceback |
| `strategy_id="../../etc/passwd"` | `isError`, rejected by the SDK schema check: `does not match '^[A-Za-z0-9_]{1,100}$'` |
| `ticker=THYAO` (not in stub design) | `isError`, `ValueError: ticker not in pinned universe` |
| `ticker=CCOLA` | `isError`, **`FileNotFoundError: [Errno 2] No such file or directory: 'C:\Users\<user>\AppData\Local\Temp\…\summary.json'`** |
| 12 direct `ToolArgs` boundary cases + exact-bound acceptance | all as expected |

No real tool could be called with data. **NOT TESTED: all 17 tool adapters against genuine artifacts** (they need `reports/mr03`, `context04`, `backtest05`, `data/processed/market`).

### Findings
- **F-02 (confirmed, Medium):** see Step 2. The MCP server can't start from a fresh clone.
- **F-12 (Low, information disclosure):** `server.py:38-43` returns `f"{type(exc).__name__}: {str(exc)[:300]}"` for `FileNotFoundError`. That message contains the **absolute local filesystem path, including the OS username**, and it goes to the MCP client and therefore to the LLM. This contradicts the comment at `server.py:39` ("No credential-bearing network exceptions or arbitrary paths are returned"). Repro: `qa_tests/test_qa_mcp_offline.py::test_error_text_does_not_leak_absolute_local_path` (strict `xfail`; CCOLA call with a missing `summary.json`). With the real cache, any missing per-ticker artifact (e.g. a features parquet) would leak the same way.

## Step 8 — Agent harness, offline

- **Date/time:** 2026-12-01 09:30–09:34
- **Command:** `python -m pytest qa_tests/test_qa_agent_harness.py -q -p no:randomly -p no:cacheprovider`. **55 passed, 2 xfailed (known bugs, strict)** in about 1.7 s. Whole `qa_tests/` at this point: 82 passed, 3 xfailed.
- All fixtures are labeled SYNTHETIC. SQLite files live only in pytest `tmp_path`. HTTP is replaced with `httpx.MockTransport` or a client that raises if constructed, so **no network request was made** and Ollama/OpenAI were never contacted.
- Convention: a confirmed bug is written as a test of the **correct** behavior, marked `@pytest.mark.xfail(strict=True, reason="BUG F-xx …")`, so it shows up as `xfailed` and turns red once fixed.

| Area | Verified |
|---|---|
| State machine | `STATES` = the 17 documented states in order (`HarnessState` has 17 members). A full START→HUMAN_REVIEW walk needs every state's tools to succeed **in that state**, `gate` before RISK_GATE exits and `explanation` before GENERATE_EXPLANATION exits. LOG_AND_CLOSE is refused while review is `PENDING_REVIEW`. |
| Invalid transitions | skip, backwards, self-loop, START→LOG_AND_CLOSE and an unknown state all raise `ValueError` and leave state/transitions untouched. A failed (`ERROR`) or wrong-state tool success does not satisfy the guard. A `BLOCKED_DATA_QUALITY` result blocks normal progress. |
| `hard_stop` | From each of the 16 non-terminal states: LOG_AND_CLOSE, `ANALYSIS_UNSAFE`, `candidate_eligible False`, and exactly the intermediate states listed as skipped. |
| Roles | **6 roles**. The union of role tools == the 17 MCP tools == the union of `STATE_TOOLS`. Every state's assigned role (`STATE_ROLE`) is authorized for all of that state's tools. Wrong role, wrong state, tool-less state, unknown tool and the RISK_GATE tool are all rejected. |
| Explanation validator | path escapes (`data.__class__`, out-of-range index, `../`, non-int index) rejected. A negative index (`data.items.-1`) resolves. An int claim for a bool field is rejected. **A bool claim for an int field is accepted (F-13, xfail).** |
| Provider, no key | offline→`OFFLINE_FALLBACK`; openai w/o model→`MISSING_MODEL`; w/o key→`MISSING_CREDENTIALS`; key but `allow_paid=false`→`PAID_INFERENCE_NOT_AUTHORIZED`; ollama+model→`CONFIGURED_NOT_YET_VERIFIED`. `generate()` raises `ProviderError` **without constructing an HTTP client** in the first three cases. |
| Provider, bad key (mocked 401) | `retries=2` gives exactly 3 attempts, then `ProviderError("PROVIDER_FAILED_OR_INVALID_RESPONSE")`. The audit holds 3×`ERROR/HTTPStatusError`. The fake key is **absent** from the audit, `repr`, `model_dump()` and `model_dump_json()`. Malformed model JSON fails closed (`ValidationError`). Settings bounds (provider enum, timeout 0/61, retries 3, max_tokens 127, extra field) are rejected. |
| `.env` loading | `ProviderSettings.environment(tmp)` reads a tmp `.env`. With no `.env`/env vars the result is offline. |
| Memory store (tmp SQLite) | round trip, `revision`/`previous_hash` chain, latest revision returned by `list_cases`. Non-UUID IDs (including `"1; DROP TABLE revisions"`) are rejected and unknown IDs raise `KeyError`. A tampered payload and a deleted middle revision are both detected ("integrity failure"). Replay rejects `../` artifact paths and changed hashes. **Deleting the latest revision is NOT detected (F-15, xfail).** |
| Review guards | invalid status, blank (whitespace) reviewer or reason, a modification without MODIFY, a candidate action and a non-enum action are all rejected **and nothing is persisted**. |

NOT TESTED: the real `analyze_query` workflow end-to-end (needs the MCP server, so needs the cache, F-02) and live Ollama/OpenAI inference (forbidden by the rules, and no model is installed for this test).

### Findings
- **F-13 (Low, validation, BUG):** `src/macroswing/harness/workflow.py:126`, `if actual != claim.value or type(actual) is bool and type(claim.value) is not bool`, only guards a bool **observed** value. A model claim of `True` for an observed integer `1` (or `False` for `0`) passes because `True == 1`. Repro: `qa_tests/test_qa_agent_harness.py::test_bool_claim_for_int_field_rejected`. Likely fix: compare `type(actual) is bool` **xor** `type(claim.value) is bool`.
- **F-14 (Low, secrets hygiene, design):** `ProviderSettings.environment()` (`agents/provider.py:32`) calls `load_dotenv(..., override=False)`, which copies `MACROSWING_API_KEY` from `.env` into `os.environ` for the rest of the process. Every child process (the MCP server spawned by `mcp_server/client.py:36-41`, the Streamlit launcher's `subprocess.run`) then inherits the API key, although they don't need it. `OPENAI_API_KEY` from the ambient environment is also picked up silently (`provider.py:39`). Verified by `test_environment_loader_reads_dotenv_and_mutates_process_env`.
- **F-15 (Low, integrity, BUG relative to the "append-only hashed revisions" claim):** `memory/store.py:44-60` verifies each link back to `""` but has no anchored head or count. Deleting the newest row(s) yields a shorter chain that still validates, so a recorded REJECT/ACCEPT review can be silently rolled back to `PENDING_REVIEW`. Repro: `qa_tests/test_qa_agent_harness.py::test_truncating_latest_revision_is_detected` (xfail).
- **Observation:** `review(..., "MODIFY")` with no `modified_action` is accepted and leaves the action unchanged (`harness/application.py:571-578`).

## Step 9 — Streamlit app

- **Date/time:** 2026-12-01 09:32–09:34
- **Commands:**
  - `python -m pytest qa_tests/test_qa_streamlit_pages.py -q -p no:randomly -p no:cacheprovider`. **16 passed, 1 xfailed** in 5.6 s.
  - `streamlit run streamlit_app.py --server.headless true --server.address 127.0.0.1 --server.port 56475 --browser.gatherUsageStats false` (free port chosen by the OS), then `curl /_stcore/health` and `curl /`, then the process was killed.
- `MACROSWING_MEMORY_PATH` pointed to a temp file for all UI runs, so the repo's `data/memory` was not touched by these tests.

### AppTest per page (fresh clone, no cache): **12 pages declared (`PAGES`), 12/12 render with no uncaught exception**
| Page | Render | What the user sees |
|---|---|---|
| Dashboard | OK | caught `FileNotFoundError …reports\mr03\summary.json` + "no missing research values are synthesized" info |
| Stock Explorer | OK | caught `FileNotFoundError …data\processed\market\ASELS\15b814…` |
| Pattern Discovery | OK | caught `FileNotFoundError …reports\mr03\pattern_registry.json` |
| Technical Analysis | OK | caught `FileNotFoundError …data\processed\market\ASELS\…` |
| Sector Analysis | OK | caught `FileNotFoundError …reports\mr03\summary.json` |
| Fundamentals (THYAO) | OK | caught `FileNotFoundError …reports\context04\latest.json` |
| Macro & Context | OK | caught `FileNotFoundError …reports\context04\latest.json` |
| Strategy & Backtesting | OK | caught `FileNotFoundError …reports\backtest05\latest.json` |
| AI Research Assistant | **OK, clean** | form renders (1 submit button), no error |
| Decision History | **OK, clean** | "No saved analyses…" info (empty temp DB) |
| Experiments | OK | caught `FileNotFoundError …reports\agent06\experiment_metrics_corrected.json` |
| Data Quality | OK | caught `FileNotFoundError …reports\mr03\summary.json` |

Navigation timings were 0.12–0.37 s per page. Sidebar, universe selector (30 tickers) and the "About" panel load, because `configs/universe.yaml` and `reports/phase02_coverage.json` are tracked.

- **Data-access screen:** this screen is **not shown in a git clone**. It only appears when `SOURCE_EDITION.txt` exists (`presentation/app.py:874`), and that file is only in the packaged ZIP. A git-clone user instead gets 10 pages of raw `FileNotFoundError` messages. With `BIST_ROOT` pointing to a tmp dir (path containing a space and `Ç`) holding only `SOURCE_EDITION.txt` + a copy of `DATA_ACCESS_AND_RIGHTS.md`, the source-edition screen renders correctly: title "academic source edition", redistribution warning, no research navigation, no errors.
- **Offline AI submission (no cache):** clicking "Run research" doesn't crash. The case is recorded (in the temp DB) as `LOG_AND_CLOSE / HARD_BLOCK / ANALYSIS_UNSAFE`, `candidate_eligible False`, 0 tool calls, 15 skipped states. It **fails safe**, but the only stated reason is `workflow_failed:ExceptionGroup`.
- **HTTP:** server ready in about 1 s. `/_stcore/health` → **200 `ok`**; `/` → **200** (7,863 bytes). After the kill the port refuses connections (curl `000`).
- NOT TESTED: visual/browser rendering and chart contents (need the cache plus a browser), and every widget interaction on the 10 data pages.

### Findings
- **F-16 (Low, privacy/UX):** `presentation/app.py:913` renders `f"{type(exc).__name__}: {exc}"`, so the UI shows absolute local paths including the OS username (`C:\Users\<user>\MacroSwing-AI\…`). Repro: `qa_tests/test_qa_streamlit_pages.py::test_ui_error_does_not_expose_absolute_paths` (xfail).
- **F-17 (Low, UX/diagnostics):** a missing cache in the AI assistant is recorded only as `workflow_failed:ExceptionGroup` (the anyio `ExceptionGroup` that wraps `McpError: Connection closed`). Users and reviewers can't tell that the cause is missing artifacts. `harness/application.py:402` catches a blind `Exception`.
- **F-18 (Medium, delivery/docs):** the README tells users to run the app from the repository, but the git repository has **no data-access screen**: it shows 10 error pages. The explicit "data-access instructions" screen documented in README.md line 24 / FINAL_ACCEPTANCE §9 exists only in the ZIP edition (`SOURCE_EDITION.txt` isn't tracked).

## Step 10 — New edge-case tests (`qa_tests/`)

- **Date/time:** 2026-12-01 09:34–09:40
- **Command:** `python -m pytest qa_tests -q -p no:randomly -p no:cacheprovider -rxX`. **262 passed, 8 xfailed (known bugs, `strict=True`) in 10.90 s.** Each file run alone gives the same counts. `ruff check qa_tests` and `ruff format --check qa_tests` both pass. Formatting fixes were made by hand; `ruff format` in write mode was never run.
- Every fixture is labeled SYNTHETIC in its module docstring and lives in the test file or pytest `tmp_path`. Nothing was written to `data/`.

| File | Tests | Scope |
|---|---|---|
| `test_qa_config_contracts.py` | 29 | Tracked configs load (30 stocks, 17 states, 8 actions, 5 gate statuses). In a tmp copy: duplicate key, missing file, empty file, unknown key, one-word sector change (roster checksum), swapped state order and a `!!python/object/apply` tag are all rejected. UTC normalization, naive datetime rejected, inclusive availability bounds, `value_as_of` one µs early raises, the vintage-evidence requirement, NaN/inf values, MISSING without a reason, Yahoo symbol rules, frozen models. |
| `test_qa_technical.py` | 28 | Empty input, single row (PARTIAL_WARMUP), all-NaN, unsorted, duplicate date, zero/negative/inf price, negative/inf volume, high<close, missing column. A NaN price row restarts warm-up. Hand values: SMA, trailing return 0.21, the `smooth` seed/recursion/reset (1.5, 2.25, 3.125; 4.5), RSI=100 on a rising series and 50 on a flat one, BB width 0, ATR=2, z-score NaN (not inf). **Look-ahead: all 67 numeric indicator columns are prefix-invariant** (at every 9th session of a 300-row walk). A 3× future price shock leaves the past unchanged. Support/resistance never backdates pivots. Config bounds. |
| `test_qa_patterns.py` | 18 | BH by hand ([.01,.04,.03,.20] → [.04,.0533,.0533,.20]); BY = BH × H₄ capped at 1; empty, single, tied and invalid p-values. Repo partitions are ordered with purge ≥ 120; 5 violations rejected. `label_fits_partition` boundaries. Hand-computed embargo in `partition_mask` (discovery 0..6, test 0..7). `summarize`: zero events give nulls, NaN outcomes are excluded, the bootstrap is seeded and deterministic. `freeze_selection` **is unchanged when test-partition stats are tampered with**, and q == α counts as supported. **Rule masks/eligibility are prefix-invariant** (no look-ahead). Weekday period filter. |
| `test_qa_backtesting.py` | 38 | **Hand-calculated round trip with costs**: qty 9.0772886, fees 0.999001 / 1.088730, pnl **87.641267**, return 8.7641%, matching the engine to 1e-6. Zero-cost return = 130/120−1. Last-session signals are purged. Zero/negative/NaN/inf entry opens cancel the entry. A zero close gives a stale mark at the last price. A future shock doesn't change the past curve or the order size. Bad kernel inputs (unsorted, non-bool, NaN signal, universe mismatch, misaligned bars) are rejected. Empty period, unknown stage, single session. Discovery purge = max(purge, hold). CCOLA, unknown quality and STRICT vintage all give HARD_BLOCK. **Performance by hand**: cum 0.21, MDD −10%, Sharpe 7.22877, vol 2.58228, win rate 1/3, PF 2.0, costs 4.5, downside RMS √(0.01/3). Drawdown measured from initial capital. Single-row and flat-equity metrics are null, not NaN. Invalid equity/capital rejected. Monthly compounding −0.01. **Buy-and-hold by hand** (1020/1100/1200; with costs 19.6405%). Bad endpoint opens give NOT_EVALUABLE. |
| `test_qa_risk_strategy.py` | 41 | A quality block beats perfect metrics (HARD_BLOCK). **`candidate_eligible` is False even with ideal inputs.** Exact boundaries: trades 19/20, drawdown −0.30/−0.3001, cost drag 0.05/0.0501, benchmark 0/−1e-9, chronological [0,.1] vs [−.01,.1]. 21 invalid StrategySpecs. Variants are cumulative (1,2,3,4,6 layers). Context available one day after the decision cutoff gives `ValueError("future contextual evidence")`. Missing context columns are reported and produce no signal. |
| `test_qa_market_sector.py` | 14 (4 xfail) | Calendar: a 2-day range, a half day that stays a session, the Feb 2023 closure, a missing study year, an unrecognized year. **3- and 4-day ranges (F-19, xfail).** Sector: peer features by hand (A 2%, median 4%, lag −2%); too few peers; **ranking unchanged by future-only shocks with a sorted index**; as_of before the data; a single row. **Unsorted index look-ahead (F-20, xfail).** Zero peer price (F-21, xfail). Forward outcome censored by a missing future peer bar. |
| `test_qa_agent_harness.py`, `test_qa_mcp_offline.py`, `test_qa_streamlit_pages.py` | 57 / 28 / 17 | See Steps 7–9. |

### New bugs found in this step
- **F-19 (Medium, data correctness, BUG):** `src/macroswing/market/calendar.py:31-35`. The regex captures `"9-12"` and `days.split("-")` gives `{9, 12}`. Multi-day ranges are treated as **separate endpoints, not ranges**, so interior holidays (10, 11 July) are missed. Cross-month ranges (`30 June - 3 July`) lose 1–2 July too. The project's only fixture (`tests/test_market.py:270`, `30-31 March, 1 April`) uses a 2-day range plus an explicit list, where the bug can't show. **Impact if the official table uses ranges:** missed holidays become "expected sessions" and get reported as missing bars in the coverage/gap reports, and calendar-based features such as `completed_week_returns` would wait for a non-existent session. NOT VERIFIED against the real `holidays.html` (gitignored, absent). Repro: `qa_tests/test_qa_market_sector.py::test_multi_day_hyphen_range_includes_interior_days`.
- **F-20 (Medium, look-ahead, BUG):** `src/macroswing/sector/relative.py:104` (`closes.loc[:as_of]`) and `technical/engine.py:62` (`trailing_return`) don't validate a monotonic index. With an unsorted index and a `pd.Timestamp` `as_of`, pandas slices **positionally**, includes rows dated after `as_of`, and reports `as_of=2024-02-09`. In the demo the ranking **inverts** (D, the fastest riser: lag +0.0196 sorted vs −0.0033 unsorted). With a string `as_of` it instead raises a raw pandas `KeyError`. The MCP T06 adapter feeds this function. Its inputs come from sorted snapshots, so it's latent, but there is no guard. Repro: `test_rank_on_unsorted_index_does_not_use_future_rows`.
- **F-21 (Low, validation):** `peer_features`/`trailing_return` accept zero/negative closes and produce ±inf returns that count as valid peers. `calculate_indicators` rejects the same prices (`engine.py:265`). Repro: `test_zero_peer_price_is_rejected_or_excluded`.
- **F-22 (Info, test hygiene trap):** `macroswing.patterns.rules.test_weekday_pattern` (an instructor contract name) starts with `test_`, so pytest collects it (and errors with "fixture 'series' not found") in any test module that does `from macroswing.patterns.rules import test_weekday_pattern`. Import the module instead.

No bugs were found in: the backtest accounting kernel, the performance math, buy-and-hold, the risk-gate thresholds, the strategy spec validation, BH/BY, the partition embargo, frozen selection, or indicator causality. All hand calculations matched.

## Step 11 — Submission integrity (read-only)

- **Date/time:** 2026-12-01 09:40–09:44
- **Commands:** `unzip -t FINAL_SUBMISSION/Yagiz_Omur_Arik_20190808027_CSE481_Source.zip`; `unzip -q … -d <scratch>/zip_extract` (a new empty temp dir **outside the repo**); `sha256sum`; `pypdf.PdfReader(...).pages`; `git grep`/`grep -r` scans; `git ls-files --error-unmatch .env`; `git check-ignore -v .env`.

### Archive
| Check | Result |
|---|---|
| `unzip -t` | **No errors detected in compressed data** (all 144 entries OK) |
| Size / entries | **1,043,489 bytes / 144 entries** = docs/progress.md claim ✔ |
| SHA-256 | `1092bf72cbf565a3df9464d34ed885247c95ccdb61031d0e4540ce4531ef17cd` |
| Internal `SUBMISSION_MANIFEST.json` | 143 file hashes (all but the manifest itself), **0 mismatches** ✔ |
| `src/`, `tests/`, configs, locks in the ZIP vs repo HEAD | **byte-identical** (CRLF-normalized) |
| Files in both but different | 11 docs: `README.md`, `CLASSROOM_DEMO_GUIDE.md`, `DATA_ACCESS_AND_RIGHTS.md`, `FINAL_DELIVERABLES_INDEX.md`, `Final_Technical_Report.md`, `docs/{agent_harness_architecture, backtest_dictionary, context_dictionary, data_dictionary, mr03_methodology, ui_setup}.md`. The ZIP has curated "academic" versions. |
| ZIP-only files (not in the git repo) | `AI_USE_APPENDIX.md`, `SOURCE_EDITION.txt`, `SUBMISSION_MANIFEST.json`, `scripts/render_report.py`, `docs/{decision_replay, provider_setup, testing_reproducibility}.md`, 24 files under `reports/` (incl. `figures/*.png`, `ai_use_records.json`, `ASELS_derived_trade_returns.csv`), and the report PDF |
| `docs/assignment.pdf` SHA-256 | `492fcdb9…2ba0bfa` = claimed hash ✔, 16 pages ✔ |

### PDFs
| File | Pages | Bytes | Notes |
|---|---|---|---|
| `FINAL_SUBMISSION/Yagiz_Omur_Arik_20190808027_CSE481_Report.pdf` | **23** | 505,921 | Identified cover/metadata. Byte-identical to the copy in the ZIP (`412dfa78…`). Matches docs/progress.md ("23 pages, 505,921 bytes") ✔ |
| `Final_Technical_Report.pdf` (repo root) | **21** | 311,411 | **Still a placeholder version:** page 1 shows `Student: [EDIT: full name] · Student number: [EDIT: student number]`; PDF `/Author` = `[Student details to be completed]`. |

### Secrets / personal paths / .env
- `.env` is **not tracked** (`git ls-files --error-unmatch .env` → no match), it is ignored by `.gitignore:11`, it has **0 commits in history** (`git log --all -- .env`), and no `.env` exists in the clone. Only `.env.example` is tracked, with empty credential values.
- Secret patterns (`sk-…`, `sk-proj-`, `ghp_`, `github_pat_`, `AKIA…`, `xox?-`, private-key headers, `AIza…`, `Bearer <long>`): **0 hits** in tracked files and in the extracted ZIP.
- Literal key/password assignments: only synthetic test values (`api_key="synthetic"`, `"SYNTHETIC_SECRET"` in `tests/test_agent_harness.py:207,236,279`).
- Personal/local paths (`C:\Users\…`, `/Users/`, `/home/`, OS username, OneDrive): **0 hits** in tracked files, the ZIP, or either PDF's text. Only generic `$HOME/Downloads` / `~/Downloads` instructions (`MAC_SETUP_GUIDE.md:8`, `FINAL_ACCEPTANCE.md:22`, `docs/progress.md:127`) and a test fixture string `C:/Users/name/data`.
- No tracked `.sqlite`, `.db`, `.parquet`, `.pem` or `.key` files.

### Findings
- **F-23 (Medium, submission consistency):** the root `Final_Technical_Report.pdf` (21 pp) still has student-identity placeholders, but README.md line 22 ("Start with … [the report](Final_Technical_Report.pdf)") and FINAL_ACCEPTANCE §8 point to it. The identified 23-page report exists only as `FINAL_SUBMISSION/Yagiz_Omur_Arik_…_Report.pdf`. docs/progress.md says "No student-identification placeholders remain in the final source ZIP or PDF". That is true for FINAL_SUBMISSION but not for the root PDF a reader opens first.
- **F-24 (Low, docs):** docs/progress.md cites a "standalone `AI_USE_APPENDIX.md` and `reports/ai_use_records.json`", but neither is in the git repository. They exist only inside the ZIP.
- **F-25 (Info, rights, for the author to judge):** the ZIP includes `reports/ASELS_derived_trade_returns.csv` (20 per-trade net returns with dates, derived from Yahoo prices). DATA_ACCESS_AND_RIGHTS / FINAL_ACCEPTANCE §17 say data-bearing derived tables are excluded from the academic archive. This file has no raw prices, but it is a derived per-trade series.

## Step 12 — Docs vs reality

- **Date/time:** 2026-12-01 09:42–09:46
- **Method:** each numeric claim in README.md, FINAL_ACCEPTANCE.md, FINAL_DELIVERABLES_INDEX.md and docs/progress.md (plus ui_acceptance/agent_mcp_tools/testing_reproducibility) was compared with the code, the test runs above, and a run of the **extracted ZIP's own suite** (temp dir outside the repo, with the ZIP's `src` first on `PYTHONPATH`).
- Extra commands: `cd <tmp>/BIST_Intelligence && python -m pytest tests/test_config.py tests/test_contracts.py tests/test_package.py tests/test_market.py tests/test_context.py tests/test_backtesting.py -q` → **172 passed, 1 skipped in 4.29 s**. Full ZIP suite → 247 passed, 32 failed, 14 skipped.

### Confirmed claims ✔
| Claim (source) | Reality |
|---|---|
| 17 MCP tools (README, agent_mcp_tools.md, FINAL_ACCEPTANCE §13) | 17 in `catalog.TOOLS`, names identical, 17 over real stdio (stub) |
| 17 guarded states (README) | `HarnessState`/`STATES` = 17, guards verified (Step 8) |
| 6 roles (README) | `ROLES` = 6, covering exactly the 17 tools |
| 12 pages (README, ui_acceptance §2) | `PAGES` = 12, all render (Step 9) |
| 30-stock fixed universe | 30, roster checksum enforced |
| ToolArgs bounds: dates 2015-01-01..2026-11-23, horizons 1/3/5/10/20/60/120, rows ≤ 30, default 5 (agent_mcp_tools.md) | exact (Step 7) |
| MCP protocol 2025-11-25 (agent_mcp_tools.md) | 2025-11-25 |
| 35 market snapshots (all docs) | tracked `reports/phase02_coverage.json` lists 50 instruments, **35 with a snapshot** (15 sector indices without data). The snapshots themselves can't be verified (no cache). |
| ZIP 1,043,489 bytes / 144 entries; PDF 23 pp / 505,921 bytes (progress.md) | exact |
| Assignment PDF SHA-256 `492fcdb9…`, 16 pages | exact |
| 13 deliverables: 6 COMPLETE / 7 PARTIAL (progress.md; FINAL_ACCEPTANCE §7) | FINAL_DELIVERABLES_INDEX rows: COMPLETE = 1,2,3,4,9,12 (6); PARTIAL = 5,6,7,8,10,11,13 (7) |
| ZIP data-independent subset: "172 passed, one … skipped" (ZIP docs/testing_reproducibility.md; progress.md) | **172 passed, 1 skipped**, reproduced exactly |
| `.env` ignored/untracked; no secrets (FINAL_ACCEPTANCE §15) | confirmed (Step 11) |

### Mismatches ✘
| # | Claim (file:line) | Reality |
|---|---|---|
| M1 | "291 tests passed" (README.md:22; FINAL_ACCEPTANCE.md §12 "291 passed … zero skips") | 293 tests are collected now. A fresh clone gives **249 passed / 30 failed / 14 skipped**. |
| M2 | "292 tests passed … no skips" (docs/progress.md, "clean Windows academic submission"; ZIP testing_reproducibility.md) | 293 collected; not reproducible without the private cache |
| M3 | "**288 tests pass**" (README.md:28, labelled "Current product") and "262 tests pass" (README.md:30, "Latest:") | stale. README has three different "current/latest" test counts (291, 288, 262) |
| M4 | "Extracted source subset: **52 passed** in 3.39s" (FINAL_ACCEPTANCE §12) | the documented subset gives **172 passed, 1 skipped**. progress.md also says 172. FINAL_ACCEPTANCE contradicts it. |
| M5 | "all **80** code-file format checks" (FINAL_ACCEPTANCE §12); "**83**-file formatting" (progress.md) | **85** tracked `.py` files, all formatted. But `ruff format --check .` **fails** on `docs/mr03_acceptance.md:151` (F-05). |
| M6 | Academic ZIP is `FINAL_SUBMISSION/BIST_Intelligence_Source.zip` (FINAL_ACCEPTANCE.md:13, §9) and "Upload … BIST_Intelligence_Source.zip; Final_Technical_Report.pdf" (FINAL_ACCEPTANCE.md:26, §22) | Those files **don't exist**. FINAL_SUBMISSION has `Yagiz_Omur_Arik_20190808027_CSE481_Source.zip` and `…_Report.pdf`. |
| M7 | Report "21 pages" (FINAL_ACCEPTANCE §8) | the FINAL_SUBMISSION report is **23 pages**. The 21-page file is the root `Final_Technical_Report.pdf`, which **still has `[EDIT: full name]` placeholders** (F-23). |
| M8 | "No student-identification placeholders remain in the final source ZIP or PDF" (docs/progress.md:3) | true for FINAL_SUBMISSION and the ZIP. False for root `Final_Technical_Report.pdf`, which README.md:23 links as "the report". |
| M9 | Root `FINAL_DELIVERABLES_INDEX.md` and `CLASSROOM_DEMO_GUIDE.md` are "the" deliverables (README.md:23) | both **differ** from their `FINAL_SUBMISSION/` copies (and from the ZIP copies) |
| M10 | Standalone `AI_USE_APPENDIX.md`, `reports/ai_use_records.json` (docs/progress.md:7) | not in the git repo, only in the ZIP |
| M11 | Launcher works with "Python 3.11 or newer" (README.md:45; `pyproject.toml: requires-python >=3.11`) | `presentation/launch.py:14-15` **refuses anything but 3.12** ("Use a native Python 3.12 environment"), so `START_*` fails on 3.11/3.13 although the package installs |
| M12 | "Its launcher presents explicit data-access instructions until authorized caches are supplied" (README.md:24, FINAL_ACCEPTANCE §9) | only the ZIP edition (`SOURCE_EDITION.txt`). The git repo shows 10 `FileNotFoundError` pages (F-18). `presentation.launch --check` in the repo fails with a clear message. |
| M13 | Linked evidence files: README.md (9 links, e.g. `reports/ui07/verification.json`, `reports/mr03/*.md`), FINAL_ACCEPTANCE.md (4: `reports/final/{packages,pdf_verification,secrets_audit,package_smoke}.json`), FINAL_DELIVERABLES_INDEX.md (5), docs/progress.md (18), docs/ui_acceptance.md (14) | **all missing in a clone** (gitignored `reports/*/`). Deliverables 4–6 point to `reports/mr03/*_report.md`, which exist only flattened inside the ZIP (`reports/*.md`). |
| M14 | Remaining counts in FINAL_ACCEPTANCE §13–14 (13 schema-valid responses, 17 MCP calls, 28.17 s, 44 MR03 / 22 context / 20 backtest artifacts, 313 SQLite revisions, 26 stored cases) | **NOT VERIFIABLE**: they depend on the gitignored cache/database |

## Step 13 — Determinism and order independence

- **Date/time:** 2026-12-01 09:44–09:52
- **Commands** (all on `tests` + `qa_tests` together, with `--junitxml=<scratch>/<run>.xml` written outside the repo):
  - `python -m pytest tests qa_tests -q -p no:randomly -p no:cacheprovider` ×2 (natural order)
  - `PYTHONPATH=<scratch>/plug python -m pytest tests qa_tests -q -p no:randomly -p no:cacheprovider -p reverse_order`. `reverse_order` is a 2-line conftest-free plugin kept in the scratch dir (`items.reverse()`), not in the repo.
  - `python -m pytest tests qa_tests -q -p randomly -p no:cacheprovider --randomly-seed=12345` and `--randomly-seed=987` (pytest-randomly shuffles modules, classes and tests, and reseeds `random`/`numpy` per test)
- The JUnit XMLs were compared per test id with a small ElementTree script.

| Run | Totals | Per-test outcome differences vs natural #1 | Order |
|---|---|---|---|
| natural #1 | 511 passed, 30 failed, 14 skipped, 8 xfailed (563) | — | — |
| natural #2 | identical | **0** | same |
| reversed | identical | **0** | exact reverse ✔ |
| random seed 12345 | identical | **0** | shuffled ✔ |
| random seed 987 | identical | **0** | shuffled ✔ |

- **Result: the suite is deterministic and order-independent.** No flaky tests, and no test depends on state another test leaves behind. Step 3 (293 single-test processes) already gave the same result for `tests/`.
- The 30 failures are the same 30 missing-artifact tests from Step 2 in every run. The 8 xfails are the documented bugs F-12, F-13, F-15, F-16, F-19 (×2), F-20, F-21.
- Wall time was stable (25.9–26.1 s).
- Side effect seen again: the existing suite (re)uses `data/memory/analyses.sqlite3` in the repo (F-04; gitignored, so `git status` stays clean). The QA tests always use `tmp_path` or `MACROSWING_MEMORY_PATH`.

