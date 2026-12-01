# MacroSwing AI — QA Test Report

Branch: `testing/full-test-suite` (from `main` @ `feb9ff1`). Read-only QA: no tracked file was modified. New files only: `TEST_REPORT.md`, `qa_tests/`.

## FINAL SUMMARY

_(filled in at step 14)_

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

