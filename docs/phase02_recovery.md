# Phase 02 recovery acceptance report

**Status: PARTIAL. Verified 30 November 2026. Phase 03 has not started.**

## Audit and actual changes

The supplied root assignment PDF and `docs/assignment.pdf` are identical (SHA-256 `492fcdb9df6f0fda0165b8ff28ad3fd3e366b12ff2e17f10f8fcbf1ba2bc0bfa`). All 16 pages, the requirements matrix, roadmap and previous progress report were read. Both PDFs are preserved. The checkout was commit `2ae6e81`, with only the user-added root PDF untracked. It contained Phase 01, 52 tests, empty provider packages and data placeholders. The previously described Phase 02 adapters, importer, 96-test suite and cached datasets were absent. No files were recovered from an imagined earlier implementation.

Reused the existing src package, Pydantic contracts, fixed universe, configuration validation and tests. Added:

- `data_sources/yahoo.py`: bounded sequential acquisition, preserved provider output, explicit adjustment options, failure recording and stop-on-rate-limit behavior.
- `data_sources/references.py`: public official-reference capture with retrieval timestamps and hashes.
- `market/history.py`: genuine CSV/Parquet import, validation, quarantine diagnostics, immutable content-addressed snapshots, verified reads and conservative historical access guards.
- `market/calendar.py`, `coverage.py`, `partitions.py`, `cli.py`: official calendar parsing, explicit missingness and benchmark alignment, full-universe coverage, chronological configuration and offline commands.
- `configs/research_partitions.yaml`: 1/3/5/10/20/60/120-session horizons; discovery 2015–2020, validation 2021–2023, test 2024–2026-11-23; no shuffling; 120-session purge configuration. No patterns, indicators, outcomes or backtests were implemented.
- Market dependency extra and `requirements-market-lock.txt`, 31 new regression test cases, updated vision, architecture, dictionary, roadmap and progress documentation.

The planned MCP T01/T02 argument and provenance semantics are preserved at the service boundary; actual MCP exposure remains Phase 12. No broker, paid API, LLM service, commit or push was used.

## Sources and observed results

| Source / operation | Actual result and disposition |
|---|---|
| Yahoo/yfinance 1.8.0 pilot, ASELS.IS | One successful historical request: 3,029 source rows, including holiday placeholders. No HTTP 429 observed. Pilot retained separately and excluded from aggregate counts. |
| Yahoo sequential bulk | 30/30 required stocks, XU100.IS, XBANK.IS and GARAN/ISCTR/YKBNK.IS acquired. 50 instruments attempted; 35 returned histories. |
| Other Yahoo sector symbols | XHOLD, XULAS, XTCRT, XKMYA, XGIDA, XILTM, XMANA, XELKT, XTAST, XSGRT, XGMYO, XTEKS, XINSA, XMADN and XUTEK with `.IS` returned `YFPricesMissingError`. This means these requests returned no history, not that the exchange indices are delisted. No repeated retries or alternate-host bypass. |
| Borsa Istanbul official references | Holiday tables, September 2026 constituent-review notice and TRALT code-change PDF retrieved with HTTP 200. The KAP earthquake closure notice was also captured. |
| Local repository CSV/Parquet audit | No pre-existing genuine market dataset. All current research histories came from the successful Yahoo run. |
| Mendeley research archive | [Bist_dataset, DOI 10.17632/g2vz7gsb64.1](https://data.mendeley.com/datasets/g2vz7gsb64/1) was investigated as a fallback. Catalog accessible; author states 1997–2021 and CC BY 4.0. File-level fields, provenance and coverage were not verified; no archive data adopted because Yahoo succeeded. |
| Official historical exports | [Borsa Istanbul Index Data](https://www.borsaistanbul.com/en/index/index-data) directs historical files to DataStore. No purchase or authenticated export was attempted. An entitled manual export remains an option for missing benchmarks. |
| İş Yatırım | No automated access attempted, as instructed. |

The initial environment was Python 3.12.3 without project dependencies. Sandboxed installation failed because `PIP_NO_INDEX=1` and network access was restricted. Installation succeeded in a local `.venv` with approved network access. A test invocation while installation was still running produced two import collection errors; the completed installation passed the original 52 tests. The first pilot invocation also preceded completed installation and made no Yahoo request. The successful pilot and bulk used yfinance 1.8.0, pandas 3.1.1, pyarrow 26.0.1, pydantic 2.14.4 and pytest 9.2.0.

The earlier 429 cannot be attributed confidently: that environment and adapter are absent. This run establishes present accessibility in this environment, not whether the earlier cause was transient, dependency-related or provider-side. No proxy rotation, cookie manipulation, user-agent workaround or rate-limit evasion was introduced.

Yahoo data is retained for this local personal educational study. The [yfinance project](https://github.com/ranaroussi/yfinance#legal-stuff) identifies its research purpose and points to Yahoo's separate data terms; its software license is not a redistribution license for the data. A Yahoo legal-page fetch through web research returned status 999. No broader rights are asserted; provider data stays git-ignored. Class submission or redistribution of raw files needs appropriate rights.

## Coverage and quality

The authoritative outputs are [coverage.md](../reports/phase02_coverage.md) and [coverage.json](../reports/phase02_coverage.json). The JSON pins 35 exact normalized snapshots, the source-manifest hash, calendar hash, provenance, per-field missingness, partition counts and session gaps. Earlier timestamped coverage files are intermediate checkpoints, not the final snapshot selection.

| Measure | Verified result |
|---|---:|
| Required stocks with acquired history | 30 / 30 |
| Missing required stock instruments | 0 |
| Source stock rows before validation | 88,607 |
| Structurally accepted genuine stock bars | 87,001 |
| Stock histories allowed by the default reader | 29, containing 84,022 bars |
| CCOLA bars retained under INVESTIGATE | 2,979 |
| All acquired instruments | 35 |
| Source rows across these instruments | 103,750 |
| Structurally accepted genuine bars overall | 101,877 |
| Quarantined source rows overall | 1,873 |
| Synthetic observations in research data/reports | 0 |
| XU100 / XBANK bars | 2,974 / 2,966 |
| GARAN / ISCTR / YKBNK bars | 2,979 / 2,979 / 2,978 |

The maximum accepted window is **2015-01-02 through 2026-11-23**. MAVI begins 2017-06-15, ENJSA 2018-02-08 and MPARK 2018-02-13. All other required histories begin 2015-01-02. No pre-listing bars were invented. Every instrument's dates and counts are in the coverage table.

The 24 simplified sectors all have stock price coverage. Banking additionally has XBANK and the three external peers explicitly illustrated in assignment §11. Six sectors have two internal members (one other peer per subject); seventeen other singleton sectors have no independent comparison. These are insufficient for a broad sector study. No bank benchmark is relabeled as a benchmark for an unrelated sector.

Quality findings:

- Official closed dates and weekends are excluded, while half days remain eligible. The [KAP notice](https://www.kap.org.tr/en/Bildirim/1111497) also excludes 2023-02-08 through 2023-02-14, including cancelled February 8 trades.
- Quarantine reasons overlap: 1,571 closed-session rows, 1,724 stock zero-volume rows and 138 rows with missing OHLC. Zero-volume stock records remain in the preserved source, but are not accepted as confirmed trading observations. No duplicate dates or invalid OHLC relationships survived validation; no automated repairs were made.
- All retained prices and adjusted closes are source-supplied. XU100 has one zero-volume placeholder represented as unknown volume. Missing values are never copied from close or replaced by zero. Index volume is provider-reported index activity, not shares of an investable index security.
- CCOLA drops from close 846.0 on 2024-07-31 to 78.2727279663086 on 2024-08-01; adjusted close also breaks. The source records an 11:1 split on 2024-08-13. This is a potential adjustment discontinuity, not a verified investment loss or a license to repair prices by guessing. The default reader blocks the entire CCOLA history pending review; explicit investigative loading retains the warning.
- SASA lacks 156 expected calendar sessions within its available span; KCHOL lacks 16 and ASELS 14. These gaps include quarantined zero-volume/missing bars. XU100 lacks eight expected sessions, including several December 25 dates. Stock dates outside benchmark coverage are retained and reported. No forward filling or compression of missing sessions is allowed for later horizon calculations.
- [Yahoo adjustment documentation](https://ranaroussi.github.io/yfinance/advanced/price_adjustment.html) describes split-adjusted OHLC and dividend-adjusted `Adj Close` when `auto_adjust=False`. The source has known defects, as CCOLA demonstrates. Original nominal historical prices and exact point-in-time adjustment factors are not established. All snapshots state retrieval-date vintage and independently unverified corporate actions.
- Observation date, conservative local end-of-date bound, unknown publication time, retrieval and availability are separate. The timestamp bound uses historical Europe/Istanbul offsets; it is not an asserted exchange closing timestamp. Availability of this exact vintage is conservatively retrieval time. Historical decision access before retrieval is blocked; retrospective data inspection is not a verified historical strategy decision.
- The [official TRALT notice](https://www.borsaistanbul.com/files/duyuru-41008-TR.pdf) identifies KOZAL's change effective 2025-11-24. No manual splice or ticker substitution was performed. The provider's backfilled successor history is preserved; older merger/rename continuity, including OYAKC/TURSG, is not independently audited.
- The [September 2026 review](https://www.borsaistanbul.com/en/announcement/15598/bist-stock-indices-periodic-review) was checked and preserved. It is a changes notice, not a complete dated constituent baseline. No mandatory ticker appears in its BIST 100 entry/exit rows, but that does not establish membership. Current and historical membership stay UNKNOWN. The 2026 frozen selection remains subject to survivorship, listing and coverage bias; it cannot represent the complete historical BIST 100 population.

## Verification and reproduction

All commands below run from the repository root in PowerShell. Offline source replay reproduces the pinned snapshot contents; fresh downloads may legitimately produce new vintages and hashes.

```powershell
# Installation (network or a local wheel cache required).
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-market-lock.txt
.\.venv\Scripts\python.exe -m pip install -e '.[dev,market]'

# Successful source acquisition used this command. On a repeat, choose a NEW output directory.
.\.venv\Scripts\python.exe -m macroswing.data_sources.yahoo --pilot --output data/raw/yahoo_pilot_new
# Inspect pilot result first; do not run bulk after a rate limit.
.\.venv\Scripts\python.exe -m macroswing.data_sources.yahoo --output data/raw/yahoo_recovery_new
.\.venv\Scripts\python.exe -m macroswing.data_sources.references --output data/raw/official_references_new

# Exact offline replay of the preserved successful run; idempotent for identical content.
.\.venv\Scripts\python.exe -m macroswing.market.cli normalize-yahoo --manifest data/raw/yahoo_recovery_20261130/manifest.json --calendar data/raw/official_references_20261130/holidays.html --report reports/phase02_coverage
.\.venv\Scripts\python.exe -m macroswing.market.cli verify --report reports/phase02_coverage.json

# Checks.
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m pip check
```

Final recorded results: **83 passed**; checksum verification **35 immutable snapshots**; Ruff checks and format check pass; `pip check`: **No broken requirements found**. The offline replay produced the same counts and pinned versions. All price fixtures used by tests are labeled synthetic and written only under pytest temporary directories. No live test is silently skipped: the real acquisition is separately documented above, and the regression suite is offline.

Tests cover invalid OHLC and prices, absent adjusted close/volume, index zero-volume semantics, negative actions, duplicate dates, incorrect ticker/currency, nonfinite prices, weekends/closures, out-of-window/future dates, split preservation without double adjustment, raw CSV/Parquet import equivalence, immutable replay and tampering, historical access rejection, explicit missing-stock reporting, rate-limit stop, chronology, boundary eligibility and gap-preserving alignment. Full historical membership, exact adjustment correctness, all exceptional exchange closures, licensed alternatives, later MCP transport and actual backtest execution remain unverified.

## Authorized manual import, if needed

1. Use an existing entitled official/licensed account or ask the university for an authorized export. For Borsa Istanbul, navigate from its Index Data page to DataStore and select the required index/history product. Account/product access may require licensing; no purchase is authorized by this phase. Do not scrape İş Yatırım or bypass protected downloads.
2. Export daily dates, symbol, OHLC, volume and separately identified adjusted close for 2015-01-01 through 2026-11-23 (or the available period). Save the untouched original under a new local input directory. Obtain the provider's adjustment definition, currency and permitted-use documentation. If the export contains only index close, preserve it separately; this OHLC importer correctly rejects it until an explicit close-only adapter is authorized.
3. Prepare UTF-8 CSV (ISO `trading_date`, decimal point, no thousands separators) or Parquet with `trading_date,open,high,low,close`; optional `adjusted_close,volume,dividends,splits,ticker,currency`. Blank missing fields stay blank. Never generate unavailable OHLC or adjusted prices. Keep the original export and document any column renaming.
4. Create a JSON sidecar matching `Provenance` in `market/history.py`: `ticker`, `provider_symbol`, `kind` (`stock`, `index`, `external_peer`), `provider`, `source_reference`, actual timezone-aware `retrieved_at`, `currency` (`TRY`), `adjustment_method`, `license_reference`, `source_kind` (`genuine_import`), and `mapping_reference`. Use actual source evidence, not placeholders. For a permitted unadjusted export state that in `adjustment_method`; leave adjusted close absent.
5. Import and inspect the returned quality report and immutable version:

```powershell
.\.venv\Scripts\python.exe -m macroswing.market.cli import --file data/raw/manual_export/XU100.csv --metadata data/raw/manual_export/XU100.metadata.json --calendar data/raw/official_references_20261130/holidays.html --start 2015-01-01 --end 2026-11-23
```

The importer does not silently replace existing versions or make the imported instrument part of the required roster. Build a new explicitly selected coverage report with `build_coverage`/`write_coverage` after reviewing the new version; preserve the current pinned report.

## Phase acceptance and next scope

M03 is partial: the exact 30-member roster remains frozen, and the current review was inspected, but complete dated membership is unresolved. M04 is partial: genuine multi-year stock/XU100/bank data and reproducible storage exist, but sector benchmarks, adjustment audit and historical-vintage proof are incomplete. R05 and the Phase 02 configuration portion of X03 are implemented. X04 remains partial because broad dated external sector comparisons are missing.

**Phase 03 can proceed, after explicit authorization, with macro-source ingestion, release/vintage calendars and deterministic alignment against clearly selected market subsets.** The available data does not authorize completed strategy claims or a full-universe backtest. The recommended next scope is the roadmap's Phase 03 domestic FX, TCMB policy, Fed target range and TÜİK CPI foundation, with unknown-vintage rejection. Before actual pattern/backtest use, separately resolve CCOLA, calendar gaps, membership and sector coverage, and define admissible historical price-vintage evidence. No Phase 03 implementation was started.
