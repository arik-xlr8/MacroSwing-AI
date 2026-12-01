# MR03 acceptance — prioritized historical market research

**Status: COMPLETE for the authorized exploratory market-research workstream.** This does not complete the overall project or resolve Phase 02's PARTIAL data status. User execution “Phase 03” is recorded as MR03; the original roadmap Phase 03 remains Macro Regime Engine. No subsequent workstream, commit or push is authorized by this report.

## 1. Authority and phase status

Read the complete user assignment, the 16-page instructor PDF, approved `BIST_INTELLIGENCE_PROJECT_VISION.md`, AGENTS.md, requirements, roadmap, progress and Phase 02 evidence. The instructor PDF and `docs/assignment.pdf` remain identical at SHA-256 `492fcdb9df6f0fda0165b8ff28ad3fd3e366b12ff2e17f10f8fcbf1ba2bc0bfa`. Original user files and previous phase artifacts were preserved. MR03 implements only the authorized technical/pattern/sector event-study scope.

## 2. Actual repository changes

Added `configs/market_research.yaml`; `technical/engine.py`, `technical/events.py`; `patterns/rules.py`, `patterns/statistics.py`, `patterns/research.py`; `sector/relative.py`; and two research test modules. Added this acceptance report and [methodology](mr03_methodology.md). Updated README, architecture, data dictionary, requirement traceability, roadmap and progress. Existing acquisition/readers/quality checks/partitions are reused. No new dependency installation or historical-market download was required. Pre-existing Phase 02 changes remain present and uncommitted.

## 3. Technical indicators

Implemented configurable SMA, EMA, RSI, MACD/signal/histogram, Bollinger Bands, Wilder ATR, KAMA, Supertrend, Ichimoku and confirmed clustered support/resistance. Additional features include daily/five-session/completed-calendar-week returns, 5/10/20/60/120 rolling returns, volatility, volume z-score, moving-average/band/zone/cloud distances, slopes/directions, XU100 relative returns and price-derived market regimes. Source-price × volume is labeled an unverified turnover proxy. Gaps and warm-ups remain explicit; no interpolation is used.

## 4. Technical event families

All eight mandatory families are represented in 22 finite reversal rules: lower/middle/upper band touches and directional outcomes, confirmed RSI extrema, Supertrend flips, KAMA slope/crosses, Ichimoku breakout/rejection/return and Tenkan/Kijun crosses, and prior confirmed support/resistance touches. Observation and confirmation are separate; broken support/resistance touches are retained, including potential failures. Forward outcomes are in a separate table, never signal inputs. Required horizons 1/3/5/10 plus 20/60/120 are implemented.

## 5. Genuine data coverage

Analyzed **29 mandatory stocks**, containing **84,022 genuine accepted source bars**, plus the three external banking peers GARAN, ISCTR and YKBNK. XU100 and XBANK provide separately identified comparisons. The session grid contains 2,982 dates from 2015-01-02 through 2026-11-23. CCOLA remains a mandatory constituent with HARD_BLOCK; its unresolved discontinuity was not bypassed. Zero synthetic observations enter research. Thirty-five immutable source snapshots, including blocked CCOLA, still verify.

## 6. Actual event counts

| Family | Event records |
|---|---:|
| Reversal | 189,678 |
| Calendar / sequence | 59,695 |
| Combined technical | 31,951 |
| Medium / long | 34,885 |
| Sector catch-up | 1,534 |
| **Total** | **317,743** |

There are **2,026,657 event/horizon outcome rows**, of which **1,620,387** meet both availability and partition eligibility. Records are not independent observations: one date may satisfy several rules and horizons overlap. Raw availability statuses: 1,754,643 AVAILABLE; 180,274 missing benchmark span; 68,880 missing stock span; 21,599 right-censored; 1,018 holiday-week mismatches; 243 missing future peer spans. AVAILABLE does not itself imply partition eligibility.

## 7. Pattern hypotheses evaluated

The bounded search has **46 rule identifiers**: 22 reversal, 9 calendar, 7 combined, 6 medium/long and 2 sector hypotheses. It produces **8,208 ticker/rule/horizon registry entries**: 4,466 reversal, 1,479 calendar, 1,421 combined, 522 medium/long and 320 sector. Non-banking sector entries remain visible with insufficient samples. No unrestricted combination search, parameter optimization or model fitting was performed.

## 8. Supported, rejected and inconclusive counts

| Final status | Registry entries |
|---|---:|
| OUT_OF_SAMPLE_SUPPORTED | 0 |
| VALIDATION_SUPPORTED | 0 |
| DISCOVERY_CANDIDATE | 0 |
| REJECTED_PATTERN | 2,806 |
| UNSTABLE_PATTERN | 859 |
| INSUFFICIENT_SAMPLE | 4,543 |

Zero rules were selected for protected out-of-sample confirmation. This is a valid negative/inconclusive research result, not evidence that every true effect equals zero. Dependence, limited effective samples, 499 bootstrap replicates and correction across 8,208 comparisons substantially limit power. Definitions and thresholds were not loosened to manufacture discoveries.

## 9. Representative computed findings

Examples were fixed by ticker/rule identifiers, not chosen for highest return. Values below describe the 2024–2026-11-23 test partition; its diagnostics are exploratory for rules not selected before test.

| Family / example | Eligible events | Successes | Mean stock return | Mean benchmark-relative return | Interpretation |
|---|---:|---:|---:|---:|---|
| ASELS lower Bollinger touch, 5 sessions | 46 | 32 | +2.27% | +1.72pp vs XU100 | REJECTED_PATTERN; 17 event blocks; BY q=1.00. |
| THYAO weak Monday to Friday, 4 sessions | 62 | 34 | +0.35% | +0.32pp vs XU100 | UNSTABLE_PATTERN; discovery-to-validation effect changed sign; BY q=1.00. |
| ASELS lower band + low RSI, 20 sessions | 9 | 8 | +4.67% | +4.35pp vs XU100 | INSUFFICIENT_SAMPLE; only 4 event blocks, no interval. |
| ASELS momentum persistence, 60 sessions | 265 | 219 | +23.09% | +20.10pp vs XU100 | REJECTED_PATTERN; only 8 nonoverlapping events; relative effect above unconditional only +1.48pp, CI includes zero. |
| AKBNK simple sector laggard, 20 sessions | 48 | 26 | +3.07% | +0.81pp vs other-bank median | REJECTED_PATTERN; 9 event blocks; 22 failures; BY q=1.00. |

For AKBNK, the stabilized 20-session rule has 20 test events, 9 peer-relative successes, mean stock return +0.44% and mean peer-relative return−0.42pp. Its seven event blocks fail the eight-block diagnostic requirement. Stabilization did not produce a verified improvement. Full reports include discovery/validation/test counts, medians, unconditional baselines, intervals and yearly/regime breakdowns. Regime UNKNOWN remains visible where XU100 gaps reset warm-up.

## 10. Sector coverage

Banking has AKBNK plus three acquired external peers, leave-subject-out medians and explicit XBANK comparisons. Peer eligibility is determined by trailing observations; missing future peers censor outcomes instead of selecting survivors. Other 23 sector labels are insufficient: six have only one other internal stock; seventeen have no usable independent peer group, including blocked CCOLA's sector. The fixed roster is unchanged. Structural versus temporary laggard classification remains PENDING_FUNDAMENTAL_AND_MACRO_VERIFICATION. Historical peer membership is UNVERIFIED.

## 11. Chronological validation

Reused discovery 2015–2020, validation 2021–2023 and test 2024–2026-11-23. Labels cannot cross a partition boundary. The final 120 sessions of discovery and validation are purged conservatively for every horizon. The full design is persisted before outcome evaluation; selection and display rank are persisted after discovery/validation and before test. Only sufficient, positive-effect, BY q≤0.10 discovery **and** validation evidence can select a rule. Test cannot change selection, rank or parameters.

Verification included preliminary full runs before the support-touch eligibility defect was corrected to retain broken zones. That correction followed the rule's stated semantics, not return optimization; the hypothesis thresholds and selection criteria were unchanged. The test partition was consequently replayed after a correctness fix and is not claimed as a sealed, never-inspected research trial. Preliminary runs remain preserved. No supported-pattern claim emerged before or after correction.

## 12. Leakage and multiple-testing safeguards

Trailing indicators and gap resets; positive displacement for the displayed Ichimoku cloud; delayed pivot/RSI confirmation; exact session horizons; holiday-week checks; subject-excluded peers frozen at the signal date; separate outcome tables; partition isolation; deterministic block resampling; BH and conservative BY corrections over the complete declared family. Minimum 20 events and 8 event-containing blocks are required for intervals/tail diagnostics. Signals are never selected by successful future outcomes. Reported failure fraction is explicitly a proxy, not a fabricated classical false-positive rate.

The source snapshots are recent adjusted vintages. All events explicitly say `historically_actionable=false`; modeled session-date timestamps are not verified publication timestamps. Strict as-of access remains blocked before retrieval. Official/emergency closure calendars are retrospective inputs without a complete publication-time history, so calendar completion also cannot establish strict historical actionability. No future-price arithmetic enters the technical signal calculations.

## 13. Reports and machine-readable artifacts

Generated 44 checksummed files under `reports/mr03/` (approximately 328.76MB), plus `run_manifest.json`:

- [Technical/reversal report](../reports/mr03/technical_reversal_report.md).
- [Weekday/multi-day report](../reports/mr03/weekday_pattern_report.md).
- [Historical pattern/combined/medium-long report](../reports/mr03/historical_pattern_report.md).
- [Sector catch-up report](../reports/mr03/sector_catchup_report.md).
- [Actual summary](../reports/mr03/summary.json), [pattern registry](../reports/mr03/pattern_registry.json), `events.parquet`, `event_outcomes.parquet`, 32 feature Parquet files and banking rankings JSON/CSV.
- Frozen design, frozen selection and artifact manifest; updated [data dictionary](data_dictionary.md).

Run ID: `44da178024163bcde97a963f127d3b6a24620661819edf1d3c90fb4d4b720db6`. A separately executed complete offline replay in `data/cache/mr03_replay/` produced an identical manifest and identical hashes for every artifact. Earlier development runs are preserved in ignored cache directories and are not the acceptance outputs.

## 14. Actual automated verification

Verified on Windows x64, Python 3.12.3, pandas 3.1.1 and NumPy 2.5.5:

| Command (using the local venv interpreter) | Actual result |
|---|---|
| `python -m pytest -q` | **126 passed in 6.08s**, no skips: 83 existing + 36 new synthetic-only unit cases + 7 genuine-artifact integration cases. |
| `python -m macroswing.market.cli verify --report reports/phase02_coverage.json` | **35 immutable snapshots verified**. |
| `python -m macroswing.patterns.research --output reports/mr03 --verify` | **44 research artifacts verified**. |
| Same verification for `data/cache/mr03_replay` | **44 artifacts verified**, manifest bytes identical. |
| `python -m ruff check .` | All checks passed. |
| `python -m ruff format --check .` | 59 files already formatted. |
| `python -m pip check` | No broken requirements found. |
| `git diff --check` | Passed. |

Tests cover numerical indicator references, flat prices, warm-ups, missing/invalid inputs, future-mutation/prefix invariance, delayed extrema/pivots, all mandatory horizons/censoring, full-week alignment, purge boundaries, known BH/BY values, block sufficiency/determinism, frozen selection independent of test results, peer exclusion/future missingness, CCOLA's actual reader block, actual feature reproduction, real outcome boundaries, registry queries, path traversal and complete replay. Synthetic fixtures are confined to tests. A Parquet None-versus-NaN logical-null comparison in an integration test was normalized to nullable boolean; the final full suite passes.

## 15. Cross-platform measures and untested behavior

Pathlib, repository-relative paths, UTF-8-compatible files and portable JSON/CSV/Parquet; no OS-specific commands inside the research services, LLM dependencies or launch-time downloads. A fresh native Mac environment is required; do not copy `.venv`. macOS arm64 installation/execution and cross-platform byte-identical serialization are **not tested**. External-library formula parity, verified execution-price/corporate-action vintages, complete sector history and publication calendars remain unverified. UI/Plotly/Streamlit, launchers and MCP protocol integration are intentionally deferred.

## 16. Exact reproduction commands

From the repository root, with the existing cached snapshots and an activated environment. The following `python -m ...` commands are portable; on this Windows machine they were run using `.venv\Scripts\python.exe`. A new research output directory must be empty; completed runs are preserved.

```sh
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m pip check
python -m macroswing.market.cli verify --report reports/phase02_coverage.json
python -m macroswing.patterns.research --output reports/mr03 --verify
python -m macroswing.patterns.research --output reports/mr03_reproduced
python -m macroswing.patterns.research --output reports/mr03_reproduced --verify
```

For a fresh native Mac environment (instructions, not executed verification):

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-market-lock.txt
python -m pip install -e '.[dev,market]'
python -m pytest -q
```

Copy the permitted local snapshot directories alongside the repository; a source-only checkout does not contain ignored market data. Tests explicitly skip genuine-artifact integration when those artifacts are absent; this machine's acceptance run had no skips.

Example local query:

```python
from pathlib import Path
from macroswing.patterns.research import query_patterns, query_events
results = query_patterns(Path('reports/mr03/pattern_registry.json'),
                         ticker='AKBNK', family='sector', horizon=20,
                         research_period='test')
events = query_events(Path('reports/mr03'), ticker='ASELS',
                      start='2024-01-01', end='2026-11-23')
```

## 17. Requirement traceability

Updated [requirements](requirements.md) maps MR03 evidence to M07–M15, M37, T03–T07 and related integrity/vision requirements, without renumbering original phases. Technical computation and three price-based scenarios now have real results. M10's structural interpretation, M11's execution costs, M27's MCP transport and the full backtesting/integration requirements remain open. Fundamentals, macro, context, harness and human-review delivery obligations are not marked complete.

## 18. Remaining blockers and next authorized work

No implementation blocker remains for this scoped retrospective workstream. Phase 02's CCOLA discontinuity, missing 15 sector indices, limited peers, source/calendar gaps, historical membership/successor continuity and unavailable historical vintages persist. Block-bootstrap diagnostics are approximate and low-powered at long horizons; no profitable or statistically supported strategy is claimed. This inspected test period cannot be advertised as unseen for future rules redesigned using these results.

Recommended next authorization is a bounded macro/publication-time foundation using official FX, TCMB, Fed and CPI sources, followed by fundamental disclosure alignment and executable backtesting under explicit costs/risk constraints. A separate delivery phase must implement the local Streamlit/Plotly UI, AI/MCP integration, Windows/Mac launchers and native Mac smoke test. Stop here for user review; no next phase, commit or push has begun.
