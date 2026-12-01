# Contextual evidence dictionary and methodology

This extension covers original roadmap 03, 08 and 09. All published research in this run is **EXPLORATORY_RETROSPECTIVE**. No synthetic values enter research files. Synthetic fixtures exist only in `tests/test_context.py`.

## Storage and temporal meaning

| Artifact / fields | Definition and units |
|---|---|
| `source_catalog.json` | Public URL, final URL, publisher host, actual UTC retrieval time, response type/bytes, SHA-256 and content-addressed local filename. UNAVAILABLE entries retain the actual failure. |
| `macro_observations.parquet` | One series/observation/vintage row. `value` is a rate in percent, CPI percent change, or TRY per foreign currency; `frequency` distinguishes daily, business-daily, monthly and policy changes. |
| `observation_period` | ISO observation date or last date of the observed CPI month. It is not a release date. |
| `published_at`, `available_at` | Actual timestamp or documented conservative bound when publication date is established. Null means unverified. All macro observations in this run have null actual publication/availability. |
| `effective_date` | TCMB policy-table effective date or daily Fed target-level date; never asserted to be the announcement time. |
| `assumed_available_at` | Explicit exploratory timing assumption. CPI: following month-end in Istanbul; FX: reference-date end in Berlin; TCMB: effective-date end in Istanbul; Fed: observation-date end in New York. These are not verified historical release dates. |
| `retrieved_at` | Timestamp of this download, retained separately from economic observation/release. |
| `vintage`, `vintage_reference` | Current snapshot versus independently verified release. An external vintage reference is mandatory for verified status. Current revised observations cannot pass the strict historical selector. |
| `source_snapshot`, `publication_snapshot` | SHA-256 references to immutable source bytes; statement PDFs and release-calendar evidence are separate references. |
| `quality_flags` | Explicit missing publication and historical-vintage warnings. Strict historical use fails closed. |
| `macro_regimes.parquet` | BIST session grid, macro levels, source hash and join timestamp per series, changes and separate domestic/global labels. Missing/stale input yields UNKNOWN. |
| `*_change` | Fractional FX change over 20 BIST sessions; 0.02 means 2%. Source observations carry across a maximum seven-day gap; no market prices are filled. |
| `*_change_pp` | Percentage-point rate change over 90 calendar days; annual CPI change between consecutive observed months. |
| `domestic_policy`, `global_policy` | TIGHTENING/EASING/STABLE/UNKNOWN from positive/negative/zero rate change. TCMB one-week repo alone does not capture its full funding stance, especially 2017–2018. These are not economic-cycle predictions. |
| `USDTRY_regime`, `EURTRY_regime` | TRY_DEPRECIATION above +2%, TRY_APPRECIATION below −2%, otherwise STABLE; missing lookback UNKNOWN. |
| `inflation_trend`, `inflation_level` | RISING/FALLING outside ±0.1 percentage points; HIGH when annual CPI is at least 20%. Fixed exploratory thresholds, not optimized cutoffs. |
| `fundamentals.parquet` | THYAO current report columns, 2023Q3–2025Q4; income/cash flows YTD, balance items at period-end. Nominal USD millions (`scale=1000000`). Source is issuer IFRS, not Fintables. |
| `flow_basis`, `period_start`, `period_end` | YTD or QUARTER. Quarter flows subtract the preceding same-year YTD only when available and comparable. Missing predecessor remains missing. |
| `accounting_basis`, `comparability` | IFRS/USD presentation. Subsidiary IAS29 effects, reporting changes and possible reclassifications are not normalized. Only original current columns are extracted; future comparative restatements are not substituted. These limitations prevent strict historical-vintage claims. |
| Revenue, net profit, operating cash flow | Current YTD amounts in source reports; standalone quarter derivation is separate. Net profit is consolidated total profit, not parent-only profit or EPS. |
| Debt, cash, assets, equity, current assets/liabilities, inventory | Debt sums current/noncurrent borrowings and lease liabilities when all five components are extracted. Cash excludes separately presented financial investments. Missing components make debt unavailable. |
| EBITDA, market cap, enterprise value | Unavailable in this acquisition; no EBITDAR, operating-profit proxy or current market cap substitutes silently. |
| `fundamental_metrics.json` | Ratios plus AVAILABLE/UNAVAILABLE/NONPOSITIVE_DENOMINATOR/NOT_APPLICABLE_BANK. Net/EBITDA margins use standalone quarter flows. ROE/ROA use four complete quarters and average opening/closing equity/assets. Net debt/EBITDA and P/E use TTM denominator; P/B uses current equity. Cash conversion is quarter OCF/net profit. |
| `fundamental_changes.json` | QoQ and YoY quarter-flow percentage changes as fractions and absolute changes in source units. Nonpositive prior value yields undefined percentage, retaining absolute change. Metric deltas remain separate. |
| `extraction_audit.json` | PDF page number, exact financial table row, current-column selection, missing fields and extraction status. Image-based tables are not guessed or silently OCR-filled. |
| `disclosure_reactions.*` | Issuer calendar publication-date end bound, next BIST session, prior completed session technical state, first-post-release close return base, five horizon outcomes, XU100-relative and separately labeled single-PGSUS relative return. |
| `outcome_date`, `outcome_status` | Mature evaluation timestamp; AVAILABLE, RIGHT_CENSORED or explicit missing-session reason. Outcomes are never supplied to causal feature calculations. All intermediate sessions must exist. |
| `forward_return`, `relative_return` | Fractional adjusted-close return and stock return minus XU100 return; not a factor-model abnormal return. First-session immediate reaction is excluded. No fill, portfolio, transaction-cost or slippage simulation. |
| `event_context.parquet` | Existing event ID, family, macro context, latest disclosed financial period/source and QoQ changes as of the event. Fundamentals older than 180 days or unavailable tickers remain UNAVAILABLE_OR_STALE. |
| `macro_conditioned_patterns.csv` | Existing partition-contained valid outcomes grouped by ticker/family/horizon/regime dimension. No original MR03 result is edited. |
| `macro_conditioned_indices.csv` | XU100 and XBANK return summaries by regime and seven horizons, relative to XU100. XU100 relative return is identically zero by construction. |
| `valid_n`, means, median, positive-relative fraction | Complete paired stock/benchmark observations only. Counts overlap and are not independent observations. Fewer than 20 is INCONCLUSIVE_SMALL_SAMPLE; otherwise DESCRIPTIVE_ONLY. No significance, causal, strategy-support or unseen-test claim. |
| `fundamental_hypotheses.csv` | Six fixed exploratory hypotheses: revenue/profit improvement, OCF improvement, declining debt/equity, improvement with negative 20-session XU100-relative behavior, improvement with positive KAMA slope, deterioration with RSI above 60. Missing inputs cannot satisfy a condition. |
| `news_events.json` | Genuine publisher headline, source hash/URL, original publication clock, availability, retrieval, topic, category, fact/claim/opinion and verification reference. Three 2024 Fed statements; no numerical target-rate claim or sentiment invented. |
| Speech source/segment fields | Source URL/id, speaker/channel, aware publication/availability/retrieval, local-media/model hashes for actual recognition, segment start/end seconds and `media_offset_seconds` for clip origin, text/topics/claims/stance/uncertainty. Imported transcripts remain explicitly imported. |
| `evidence_safe_failure.json` | Observed real CPI context retained; attempted strict commitment rejected for missing timing/vintage. Inherited blocks cannot be erased. Full stateful harness and human review remain future work. |
| `run_manifest.json` | Identity hash from code, source inputs, config and runtime; independent output SHA-256 map. Replays require the pinned local cache. |

## Interfaces

`macroswing.fundamentals.context` implements T08 `get_fundamental_metrics(ticker, period, *, statements, decision_at, exploratory=False)` and T09 `calculate_fundamental_change(ticker, periods, *, statements, decision_at, exploratory=False)`; older period first. `import_statements(Path)` supports authorized CSV/Parquet exports in the normalized schema. Imports preserve source labeling; they do not imply Fintables access or historical-vintage approval.

`macroswing.macro.context` implements T10 `get_macro_context(date_range, *, observations, sessions, exploratory=False, config=RegimeConfig())`. `macroswing.evidence.context.import_observations(Path)` accepts normalized CSV/Parquet; encode CSV `quality_flags` as a JSON list. `asof_observations` filters by availability before selecting a revision. Regime computation rejects unresolved duplicate observation vintages instead of silently using the last revision.

`macroswing.news.context.get_news_events(ticker_or_topic, date_range, *, records, decision_at)` implements T11. `macroswing.speech.context.get_speech_features(source_id, *, transcripts, registry, decision_at)` implements T12. Use timezone-aware timestamps; unknown timing must not be invented. These Python functions are future MCP service implementations; no MCP transport, server negotiation or LLM integration has been tested.

`verify_numeric_claim` binds a scalar claim to the hash of a deterministic tool output and rejects mismatches/missing values. The caller must obtain that output from a trusted deterministic service. This is not a cryptographic trust service or a complete harness. `evidence_bundle` separates observed and committed evidence, retains inherited hard blocks, rejects unsupported/opinion/future material and requires human review.
