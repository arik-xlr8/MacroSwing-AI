# Fundamental, Macro & Contextual Intelligence — acceptance report

30 November 2026. This is the separately authorized workstream following MR03, covering original roadmap **03**, **08**, and **09**. It preserves their original identifiers. The earlier MR03 execution name does not rename roadmap 03. The authoritative assignment, approved vision, complete request and prerequisite reports were read; existing tests and source/artifact checks were run before implementation.

## 1. Actual status

| Workstream | Status | What remains |
|---|---|---|
| 03 Macro Regime Engine | PARTIAL | Seven genuine series, deterministic regimes and descriptive integration implemented; historical release/vintage proof incomplete. |
| 08 Fundamental Analysis | PARTIAL | One company, ten quarterly reports, metrics and Scenario 4 implemented; other 29 companies, EBITDA/valuation inputs, robust sector comparison and vintage proof incomplete. |
| 09 News intelligence | PARTIAL | Three genuine timestamped official releases and validated query service; broader company/category coverage incomplete. |
| 09 Speech intelligence | BLOCKED | Import and optional local recognition workflow prepared; no instructor-approved list/media, no actual recognition or genuine transcript. |

Phase 01 remains COMPLETE, Phase 02 remains PARTIAL and MR03 remains COMPLETE within its authorized exploratory scope. Later full backtesting, MCP transport, AI, stateful harness and UI phases are not completed by this work.

## 2. Repository changes

Added bounded public-source acquisition; normalized macro storage, explicit timing/vintage contracts and strict versus exploratory selectors; configurable domestic/global regimes; issuer PDF extraction with page/row audit; authorized CSV/Parquet import; YTD-to-quarter conversion, metrics and QoQ/YoY services; disclosure-event returns; MR03 macro/fundamental joins; news schemas and source extraction; approved transcript import and local-only STT adapter; numerical-claim comparison and observed/committed evidence gates; immutable research orchestration and verification. Added configuration, tests, a contextual dependency overlay, source/methodology dictionary, speech completion instructions and acceptance documentation. Existing market histories were reused and MR03 outputs were not rebuilt or edited.

## 3. Macro acquisition and coverage

**16,386 normalized observations** across seven scalar series. The Fed target range accounts for two series; CPI monthly and annual changes account for two. Market-regime history covers **2,982 BIST sessions**, 2015-01-02 through 2026-11-23.

| Series | Rows | Observation coverage | Actual source |
|---|---:|---|---|
| USD/TRY | 3,300 | 2014-01-02–2026-11-23 | ECB euro reference archive; derived TRY-per-EUR / USD-per-EUR cross |
| EUR/TRY | 3,300 | 2014-01-02–2026-11-23 | ECB euro reference archive |
| TCMB policy | 58 changes | 2010-05-20–2026-10-23 | TCMB one-week repo table |
| Fed lower / upper | 4,710 each | 2014-01-01–2026-11-23 | Federal Reserve Board daily target levels distributed by FRED |
| Türkiye CPI monthly / annual | 154 each | 2014-01-31–2026-10-31 | TÜİK observations republished in TCMB's inflation table |

All URLs, actual retrieval times, byte hashes and acquisition failures are in `source_catalog.json`. No EVDS/TCMB/Fintables API credential was present under the checked standard environment names. The attempted FRED USDTRY identifier returned 404 and remains recorded as unavailable; it was not used. Official ECB data supplies the clearly labeled alternative. No paid API was used. Optional unemployment/industrial/commodity series were not pursued.

## 4. Fundamentals by company and quarter

**THYAO: 2023Q3, 2023Q4, all four quarters of 2024, and all four quarters of 2025.** Fifteen original issuer PDFs were downloaded; ten expose the required text tables. 2023Q1/Q2 and 2026Q1/Q2/Q3 contain image-based financial tables requiring reviewed extraction. The issuer's retrieved calendar also lacks an explicit 2026Q2 financial-results release date. No date was inferred from a silent-period ending or earnings call.

The mandatory roster remains unchanged. ASELS, TUPRS, BIMAS, AKBNK, KCHOL, EREGL, TCELL, CCOLA, MGROS, SASA, TRALT, FROTO, ENKAI, PGSUS, MPARK, EKGYO, GUBRF, TURSG, ENJSA, TTKOM, OYAKC, AKSEN, ISMEN, ARCLK, ECILC, MAVI, PETKM, TOASO and KRDMD have no acquired statement subset in this run. Machine-readable coverage lists every company.

Fintables' public THYAO page was inspected but exposed no accessible historical financial table values; no authorized export was supplied. The alternative is explicitly issuer IFRS in nominal USD millions, not Fintables. Revenue, net profit, assets/equity, cash, inventory, current assets/liabilities and OCF are extracted. Debt requires all borrowing/lease components; 2023Q3 debt remains missing. EBITDA and valuation inputs remain unavailable. Financial-table column interpretation was checked against rendered report pages; the row/page extraction audit is retained. No OCR-generated or manually invented numbers were inserted.

## 5. Disclosure events and timing

**10 dated disclosures, 50 event/horizon records, 38 complete paired return windows.** Mandatory 1/5/20-session horizons and 60/120 extensions are present. The release date comes from the issuer calendar, bounded at 23:59:59 Istanbul because the actual clock is unknown. The first possible session is the next exchange session; technical context is the preceding completed session. Return measurement begins at that next session's close and therefore excludes the immediate first-session reaction. This is a descriptive event study, not an assumed executable fill.

XU100 provides benchmark-relative returns. PGSUS is reported only as a single-peer comparison; one peer is insufficient for a sector basket. Incomplete stock or benchmark sessions invalidate the full window; no prices are filled. All historical actionability flags remain false.

## 6. Regimes

Domestic TCMB and global Fed tightening/easing/stable states use 90-calendar-day target-rate changes. FX depreciation/appreciation uses 20 BIST sessions with ±2% thresholds. Annual inflation trend uses successive monthly annual readings and ±0.1 percentage points; high inflation means at least 20% annual CPI. Missing/stale data produce UNKNOWN. These fixed exploratory settings are in `configs/context_research.json`; they are not tuned to outcomes. Economic-cycle expansion/recession labels are not inferred from these limited series.

## 7. Genuine findings and limitations

| Horizon | Complete paired n | Mean stock return | Mean return minus XU100 |
|---|---:|---:|---:|
| 1 | 10 | 0.7828% | +0.4077 percentage points |
| 5 | 9 | 1.7181% | +0.4276 percentage points |
| 20 | 9 | 2.4759% | +0.8788 percentage points |
| 60 | 6 | −4.0720% | −2.6480 percentage points |
| 120 | 4 | 2.0287% | −3.9642 percentage points |

All six fundamental hypotheses are **INCONCLUSIVE_SMALL_SAMPLE**. For example, the revenue-and-profit-improvement subset has only three valid 20-session observations, averaging approximately −2.6103 percentage points versus XU100. Cash-flow improvement has five valid 20-session observations, averaging approximately −0.5190 percentage points. These values do not establish a predictive relationship or a profitable strategy. Negative-base profit growth remains undefined; absolute changes are retained.

All **317,743 MR03 events** receive contextual records. Macro summaries use **1,620,387** valid partition-contained outcome rows. New summaries group ticker/family/horizon by six macro dimensions and separately describe XU100/XBANK. They remain descriptive; events overlap, multiple comparisons are substantial and the original MR03 test set was already inspected. No new independent out-of-sample claim is made. Original MR03 results remain 0 supported / 2,806 rejected / 859 unstable / 4,543 insufficient-sample.

## 8. News

Three genuine Federal Reserve FOMC statement metadata records: 2024-09-18, 2024-11-07 and 2024-12-18, each at its stated 14:00 New York release clock with correct daylight/standard offset. Source headline, URL, hash, publisher, availability and retrieval remain separate. The verified fact is the official release metadata, not an invented sentiment or numerical policy claim. Company news and other event categories remain sparse/unacquired.

## 9. Speech

Zero approved sources, zero recognition runs, zero genuine imported transcripts. `configs/approved_speech_sources.json` is deliberately empty. [Exact completion workflow](speech_workflow.md) explains authorization, local media/model setup, timestamps, transcript import versus recognition, claim verification and review. Actual Whisper execution, model accuracy and native Mac behavior remain untested.

## 10. Publication and vintage limits

Current macro tables lack complete original publication/vintage calendars. CPI's exploratory availability uses the following month-end, never observation month-end. FX/policy/Fed date bounds are assumptions, not verified announcements. Policy effective dates remain separate from announcement clocks; announced future rates cannot become current early. Unknown release dates block strict use. Archived issuer PDFs and current market snapshots lack independently established immutable historical versions. Later comparative restatements are not used, but reclassifications and subsidiary inflation-accounting effects remain comparability limitations. All strict historical decision/backtest use remains blocked.

## 11. Evidence and service readiness

T08–T12 deterministic Python services are implemented with explicit datasets, decision cutoffs and opt-in exploratory use. CSV/Parquet import supports legitimate exports. `verify_numeric_claim` checks a scalar against a concrete tool output and binds its hash. Evidence assembly retains observed context, refuses unsupported/future/opinion commitment and preserves inherited blocks. A genuine CPI safe-failure bundle is published. Human review remains pending. No MCP transport, LLM integration or complete state machine is claimed.

## 12. Reports and artifacts

`reports/context04/latest.json` points to [the accepted research report](../reports/context04/runs/9556fd4a2bdab41b6be7d9902d884d4f6bc1d1e368271a3ed7961865a7f9f37e/research_report.md) in immutable run `9556fd4a2bdab41b6be7d9902d884d4f6bc1d1e368271a3ed7961865a7f9f37e`. Its 22 hashed outputs include coverage, macro observations/regimes, fundamentals, metrics/changes, extraction audit, disclosure records and summaries, six hypotheses, event context, macro-conditioned patterns/indices, news, speech coverage, blockers, source catalog, evidence safe failure, summary and research report. `run_manifest.json` pins inputs/code/config/runtime and output hashes. Read [dictionary and methodology](context_dictionary.md) for every field, unit, timing and inference limit. Earlier development attempts are retained; only the latest pointer identifies the accepted run. Raw third-party source files remain in the ignored local cache and must be transferred lawfully with the project for offline replay.

## 13. Verification

**Actual final result: 175 tests passed (126 baseline + 49 new); 35 market snapshots, 44 MR03 artifacts and 22 contextual artifacts verified. All 22 output hashes and the full run manifest match an independent offline recomputation. Ruff lint, code formatting and pip dependency checks pass.** Commands and results are recorded in `reports/context04/verification.json` and the latest progress entry. Baseline before changes: 126 tests, 35 market snapshots, 44 MR03 artifacts. New checks cover publication/revision filtering, effective dates, unknown/stale regimes, independent domestic/global changes, quarterly versus YTD accounting, basis mismatch, undefined/bank ratios, disclosure timing, forward/relative returns, imports, causal joins, news provenance, speech authorization/metadata, numerical claims, inherited evidence blocks, portable paths and genuine-data artifact integrity. Actual recognition and macOS execution remain untested.

Whole-repository `ruff check .` passes. Whole-repository `ruff format --check .` identifies one pre-existing unformatted Python example in `docs/mr03_acceptance.md`; that prior acceptance document is preserved. Code-scope formatting (`src tests experiments`) passes. No baseline findings were changed to satisfy a formatting check.

## 14. Reproduction

From the project root, using the activated environment on either platform:

```text
python -m pip install -r requirements-context-lock.txt
python -m pip install -e ".[dev,market,context]"
python -m pytest -q
python -m ruff check .
python -m ruff format --check src tests experiments
python -m pip check
python -m macroswing.market.cli verify --report reports/phase02_coverage.json
python -m macroswing.patterns.research --verify
python -m macroswing.evidence.research
```

The last command is offline and returns the content-addressed directory. Verify it with `python -m macroswing.evidence.research --verify <directory>`. To recompute independently, supply a **new** `--output <directory>` and compare its manifest `files` hashes to the accepted run. Existing directories are verified, never silently overwritten. Source acquisition is a separate explicit command, `python experiments/acquire_context.py`, requiring network access and current permission; a fresh acquisition is a different snapshot, not historical replay. Run from another working directory with an explicit absolute `--root` if necessary.

## 15. Portability

Paths use pathlib and repository-relative POSIX manifest entries; storage is JSON/CSV/Parquet and timestamps use IANA zones with tzdata. Core research has no GPU, frontend, broker or LLM dependency. Python 3.12.3 on Windows x64 was exercised. The Mac M1 requires an actual dependency-install/offline-replay smoke test; no native macOS success is asserted. Optional recognition may require a separate environment and FFmpeg. START_WINDOWS.bat / START_MAC.command and the final UI remain later delivery work.

## 16. Requirement traceability

M05/M06 and X02/X03: genuine macro data, time/vintage safeguards and separate configurable contexts implemented, strict historical evidence partial. M16/M17/M18/R06: genuine issuer subset, quarterly metrics/changes and Scenario 4 implemented, all-company/Fintables/valuation/sector/vintage coverage partial. M19/M20: lawful source metadata and news queries partial. M21: authorization and transcript/claim workflow implemented, actual approved-source STT blocked. M27/T08–T12: service implementations ready for integration; MCP protocol remains pending. M30/M31/M32: contextual evidence and hard-block preparation supplied; full harness remains pending. M37/M38/M39: actual exploratory outputs, dictionary and reproducibility supplied for this scope, final delivery obligations remain open. M01/M02/M41 restrictions and distinctions remain in force.

## 17. Remaining blockers

Original release/vintage verification; EVDS/authorized Fintables export access; 29 missing statement companies; five image-table extractions and the missing 2026Q2 release date; missing EBITDA and historical valuation inputs; nominal-USD/accounting comparability; insufficient airline peers and broader sector coverage; small overlapping disclosure samples; sparse company news; missing approved speech media; unresolved CCOLA price discontinuity; execution/cost-aware backtesting; Mac smoke test. No provider restriction was bypassed and no missing input was labeled neutral or favorable.

## 18. Recommended next workstream and stop

After review, authorize a bounded deadline-priority integration workstream: expose the verified read models with visible quality blocks, implement the required harness/MCP/replay demonstration and native Mac smoke test, and define an honest minimal execution-aware backtest scope. Keep data recovery and approved speech completion explicit rather than claiming these partial phases complete. No further phase, UI, full backtest, AI system, commit or push is started here. This workstream stops for user review.
