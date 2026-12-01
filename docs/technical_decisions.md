# Technical decisions

## Phase 02 recovery decisions (30 November 2026)

- Verified environment: Windows Python 3.12.3; versions pinned in `requirements-market-lock.txt`. Existing core package and contracts reused. Data dependencies are optional via `[market]`; tests for this phase require `[dev,market]`.
- Request 2015-01-01 through 2026-11-23 inclusive, using Yahoo's exclusive end 2026-11-24. One pilot succeeded; bulk ran sequentially with 1.5-second spacing and a 15-second SDK request timeout. Stop on rate limit; no custom retries, host switching, repair or protection bypass.
- Preserve raw returned tables and create immutable hash-addressed CSV/Parquet snapshots. Keep local provider data ignored by Git and do not assert redistribution rights. Require explicit snapshot selection for future MCP-compatible service readers.
- Do not guess adjusted prices, fill missing sessions, relabel index zero volume as verified activity, or repair CCOLA's discontinuity automatically. Retain all 30 stocks and report CCOLA as INVESTIGATE. Missing sector indices and membership remain explicit.
- Store retrospective prices separately from claims about historical availability: published time and vintage evidence are unknown, so decision-time reads before retrieval fail. Provider-adjusted histories are useful for inspected data development, not sufficient proof of a valid historical strategy.
- Freeze chronological partition settings and 1/3/5/10/20/60/120-session horizons before research. No Phase 03+ algorithms, architectural rebuild, ML experiment or presentation layer is included.
- The start-date decision is resolved as a requested window; actual coverage varies. Sector benchmark availability, dated membership, successor continuity and corporate-action reconciliation remain unresolved. See [acceptance](phase02_recovery.md).

## Historical Phase 01 decisions

- Python 3.11+ src-layout package with setuptools and editable installation. Python 3.14 is available locally. Core types use Pydantic v2. Safe YAML parsing rejects duplicate keys, schema extras and incompatible universe or workflow changes.
- Keep configuration in the checkout and pass its directory explicitly. The roster digest validates the normalized instructor triples independently of order. The original table order is preserved in the template. Dates are timezone-aware and normalized to UTC.
- Use typed missingness, dataset versions and a conservative historical access check. Historical archives require evidence for the exact vintage. A later phase must verify references and custody.
- Pytest and Ruff are development extras. SQLite is available in Python. Parquet and SQLite are proposed for versioned series and case logs respectively. Adopt Pandas, NumPy, SciPy, statsmodels, Parquet tooling, yfinance and FastMCP only when their owning phases need them.
- Deterministic research services sit inside provider, LLM, API and presentation adapters. Future OpenAI and Ollama adapters must satisfy the same interface. Phase 01 requires no external credentials, market access or model calls.
- Execution is educational and offline in this phase. Exact price prediction and ML are outside the initial plan.

## Open decisions

| Decision | Evidence or approval needed | Revisit |
|---|---|---|
| Historical dataset start date (resolved request; coverage incomplete) | Requested 2015-01-01; actual coverage and unresolved adjustment/membership constraints are in the Phase 02 report | 02 |
| Fundamental data access method | Permitted Fintables access, historical statements and publication/vintage fidelity | 08 |
| Macroeconomic data provider access | Official channels, credentials if needed, revision histories, release granularity and terms | 03 |
| Instructor-approved video sources | Fixed approved channels/segments and permitted transcript retention | 09 |
| Exact macro regime classification rules | Reproducible hypotheses, separate domestic/global specifications and uncertainty treatment | 03 |
| Strategy entry and exit rules | Predeclared signals, confirmation windows, execution timing and validation design | 10 |
| Position sizing and risk constraints | Comparable exposure, cost/slippage and risk protocol for all variants | 10–11 |
| Factor scoring weights, if used | Economic rationale, sensitivity study and out-of-sample protocol | 10–11 |
| Frontend framework | Review/replay usability and read-model/API boundaries | 14 |
| Final LLM provider | Reproducibility, permitted access, measured cost/latency and privacy | 12–14 |

Also open are sector benchmark availability, historic peer membership, disclosure-time precision and licensed news coverage. Source gaps are reported explicitly. No numeric financial threshold or rate-to-regime rule has been selected.


## Contextual workstream decisions ? 30 November 2026

The earlier open macro-rule decision now has an explicitly exploratory implementation: 90-calendar-day rate change, 20-session FX ?2%, annual CPI trend ?0.1 percentage points and 20% high-inflation threshold. These settings are fixed in `configs/context_research.json` and are not approved as a profitable strategy or an economic-cycle model. Official ECB FX replaces the unavailable attempted FRED FX series; issuer IFRS PDFs replace unavailable authorized Fintables exports without relabeling. Unknown publication/vintage information blocks strict research. A missing approved speech list blocks actual STT. See [acceptance](context_acceptance.md) for limitations and actual evidence.
