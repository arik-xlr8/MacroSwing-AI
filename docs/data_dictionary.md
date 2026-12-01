# Final presentation audit fields

`execution_status` derives actual attempted inference, schema-valid response count, final evidence-validation mode, deterministic role/final fallback and MCP success/error counts without modifying historical records. `role_fallbacks` records state/category/bounded reason and distinguishes semantic model selection failure from tool execution failure. Pattern envelopes add median_return, hit_rate, effective_partition and frozen selection policy. Returns remain fractions; missing values stay unavailable. Explicit research horizon controls executed holding_sessions; pattern statistics retain their declared chronological scope.

# Project data dictionary

**Phase 07 UI extension:** `GroundedChoice.fact_indices` indexes the per-request verified scalar facts, never rows in an arbitrary user file; `evidence_ids` must reference their actual committed tools. `grounding_selection` records the accepted model choice and `grounding_rejections` bounded failure diagnostics. Financial values are reconstructed from immutable tool facts. Presentation read models retain original fractions, TRY/currency/scale labels and unavailable values. Stock comparison is paired-date normalized adjusted stock close versus index close; simulation metrics come only from `backtesting.performance`. UI `simulation_result` is the last explicit submission, not a recalculation triggered by widget changes. Recorded classroom replay preserves the original explanation mode and adds a separate display label.

## Agent case and transport extension

See [MCP schemas](agent_mcp_tools.md) and [application/memory architecture](agent_harness_architecture.md). `analysis_id` is a UUID; `question` preserves user input; `intent` and selected dates/horizons describe requested research. `state`, transition timestamps and `tool_calls` record execution. `observed_context` maps stable IDs to tool envelopes; `committed_evidence` is the smaller final justification. Envelopes include tool, ticker/period, structured data, artifact paths/SHA-256, snapshot, availability where known, quality and limitations. Null availability never means historical availability was established.

`action` uses the existing educational enum; `candidate_eligible` remains false. `explanation.mode` distinguishes validated live model output, deterministic grounded fallback and safe termination. `provider_audit` reports actual attempts/schema outcomes separately from semantic acceptance. `review` stores status, reviewer, rationale and time; genuine pending records have no fabricated reviewer. Procedural rules and implementation hashes are saved per case. SQLite revisions store canonical payload, payload hash and previous hash. Replay verifies revisions and source artifacts; it does not rerun a model.

Harness experiment `claim_count` includes text/bool/numeric scalar claims, while `numerical_claims` includes only int/float values excluding bool. A zero denominator yields null. `unverified_claim_rate` checks all claims; `numerical_hallucination_rate` checks only numeric claims. Legacy `evidence_completeness` measures valid cited-ID fraction only, not correctness of claim paths or total research coverage. Corrected metrics supersede the raw accepted experiment's mistaken numerical denominator without overwriting its immutable files.

## Execution research extension (30 November 2026)

The [backtest dictionary](backtest_dictionary.md) defines strategy contracts, the four deterministic services, all 20 accepted artifacts, cash/position accounting, signal/fill timestamps, benchmark conventions, metric formulas and missing-evidence statuses. [Acceptance](backtest_acceptance.md) records genuine results and historical-validity limits. Earlier research field definitions below remain unchanged.

## MR03 research artifacts (30 November 2026)

Exact definitions and statistical limits are in [MR03 methodology](mr03_methodology.md). Generated outputs live in `reports/mr03/`. All returns are fractional values (0.01 means 1%); all results are exploratory retrospective evidence.

| Artifact / field | Meaning |
|---|---|
| `features/{ticker}.parquet` | Explicit session index; adjusted OHLC, source volume, indicators, trailing returns, distances/slopes, price regime and peer comparisons. Missing sessions/warm-ups remain null. |
| `feature_status`, `price_available` | MISSING_PRICE, PARTIAL_WARMUP, AVAILABLE_RETROSPECTIVE; individual features may remain null after global cloud warm-up. |
| `source_price_volume_proxy` | Source close × supplied volume, not verified historical exchange turnover. |
| `return_N`, `weekly_return_5_sessions` | Trailing return requiring all N+1 prices; five-session weekly return differs from calendar-week return. |
| `completed_calendar_week_return` | Previous week-end close to current last scheduled close; published only at week completion with complete current-week observations. |
| `prior_support_level`, `prior_resistance_level` | Previously confirmed zones used for touch detection; broken zones remain eligible even if no current zone exists. |
| `support/resistance_*` | Level, clustered confirmed-pivot count, age in sessions, sum of known pivot volume, recency strength. Future reversal strength is an outcome. |
| `relative_N`, `relative_XBANK_N` | Stock trailing return minus XU100 or explicitly named XBANK return. |
| `peer_count`, `peer_median_return`, `lag_score` | Leave-subject-out 20-session comparison; `_5`, `_10`, `_60`, `_120` are alternate lookbacks. Inadequate peers produce null comparisons. |
| `events.parquet` | One ticker/rule/session record. Co-occurring rules are distinct events, not independent observations. |
| `event_id`, `snapshot_id`, `pattern_id` | Stable SHA-256 event identity, immutable source version and finite hypothesis identifier. |
| `observation_date`, `observed_at`, `confirmation_at`, `decision_not_before` | Observation and conservative session-date confirmation/decision bounds, not verified publication times. RSI confirmation is later than the extremum observation. |
| `snapshot_available_at`, `historically_actionable`, `research_mode` | Actual retrieval availability, always false, EXPLORATORY_RETROSPECTIVE. Modeled signal dates never override the vintage block. |
| Event indicator columns | RSI, bands, KAMA/slope, SMA/EMA, MACD/signal, ATR, Supertrend direction, displayed cloud, Tenkan/Kijun, prior zones, volume z-score, relative strength and zone strength. |
| `prior_comparable_events_252` | Same ticker/rule count over previous252 sessions, excluding current event and without conditioning on future success. |
| `event_outcomes.parquet` | Separate event_id × horizon table: event_session, outcome_date, forward_return, benchmark_return, relative_return, success, research_partition, partition_eligible. |
| `outcome_status` | AVAILABLE, RIGHT_CENSORED, MISSING_STOCK_SESSION, MISSING_BENCHMARK_SESSION, MISSING_PEER_OUTCOME, HOLIDAY_WEEK_NOT_COMPARABLE. AVAILABLE alone is not partition eligibility. |
| `benchmark` | XU100 or leave_subject_out_peer_median. Banking outcomes additionally include XBANK_return and relative_XBANK_return. |
| `success` | Nullable boolean: direction × stock return >0; sector rules use peer-relative return >0. Zero fails; unavailable/censored outcomes are null. |
| `pattern_registry.json` | Definition/source plus discovery, validation, test dictionaries and frozen selection/rank/status for every ticker/rule/horizon. |
| `returns`, `relative_returns`, `directional_strength` | Mean, median, sample std, q05/q25/q75/q95, minimum/maximum; strength follows the rule's success direction/basis. |
| `unconditional_*`, `directional_relative_effect` | Same-eligibility baseline distributions; direction × (conditional minus unconditional relative mean). |
| `effect_ci95`, `block_bootstrap_p_diagnostic`, `q_BH`, `q_BY` | Approximate block-bootstrap interval/tail and multiple-testing diagnostics. Missing is not evidence of no effect. |
| `event_blocks`, `total_blocks`, `nonoverlapping_events` | Temporal sample diagnostics; raw events do not equal independent samples. |
| `by_regime`, `by_year`, `false_positive_proxy` | Descriptive stability and failed-signal fraction. Classical false-positive rate is not identifiable. |
| `frozen_status`, `selected_for_oos`, `frozen_display_rank`, `validation_status` | Pre-test selection/rank, plus status reflecting later evidence. Test cannot alter frozen selection/rank. Rank is not a future-success probability. |
| `frozen_design.json`, `frozen_selection.json`, `run_manifest.json` | Configuration/rules/source/code hashes; persisted pre-test selection; output checksums and runtime versions. |
| `summary.json`, `banking_rankings.json/.csv` | Actual coverage/counts/statuses; as-of banking ranks with structural-versus-temporary interpretation pending. |

Local deterministic services prepare T03–T07 and expose `query_patterns` (ticker, sector, horizon, family, partition, status) and `query_events` (ticker, date range, pattern). `evaluate_weekday_pattern` combines occurrences and computed diagnostics. MCP protocol integration remains unimplemented.

## Phase 02 market data

The implementation is `macroswing.market.history`; each immutable snapshot contains the original provider-library CSV or imported file, `history.csv`, `history.parquet`, and `manifest.json`. Yahoo CSV is the returned yfinance table, not a claimed verbatim HTTP response. The version hashes schema, provenance, source bytes, study bounds, closed dates, quality diagnostics and every stored file hash. Changing source data, metadata or normalization creates another version. Readers verify content; they never select a moving latest snapshot implicitly.

| Field | Meaning and constraints |
|---|---|
| trading_date, ticker | Exchange-local ISO date and frozen research identity. Duplicate dates and mismatched row tickers hard-block import. |
| open, high, low, close | Positive source prices in TRY. Yahoo source OHLC is nominally split-adjusted; independent corporate-action validation remains open. No automatic repair. Invalid or incomplete bars are quarantined with reason/date. |
| adjusted_close | Source-supplied adjusted close, nullable. Yahoo describes dividend adjustment; never inferred from close. |
| volume | Source volume, nullable. Negative values rejected; zero-volume stock bars quarantined as unconfirmed trades; index zero placeholders become null. Index activity is not stock share volume. |
| dividends, splits | Source action values, nullable when absent. Zero is a provider statement of no action, not proof of a complete corporate-action ledger. Splits are retained without applying a second adjustment. |
| currency, source | TRY and named provider; mixed-currency rows are rejected. |
| observed_at, observation_time_basis | Conservative end-of-local-date timestamp using historical Europe/Istanbul offset; explicitly not the actual market close/publication time. |
| published_at | Null because exact historical publication timestamp was not established. |
| retrieved_at, available_at | Actual collection timestamp; earliest evidenced availability of this exact snapshot conservatively equals retrieval. Historical decisions before retrieval are rejected. |
| historical_vintage_reference | Null for the acquired retrospective Yahoo snapshots. No historical availability is fabricated. |
| adjustment_method | Source-specific semantics and retrieval-vintage limitations, carried on every row and in provenance. |
| quality_status | PASS_WITH_WARNINGS or INVESTIGATE for retained bars. Whole-history INVESTIGATE blocks the default reader; rejected rows remain in source files and diagnostics. |
| source_kind | Provenance distinguishes genuine_live, genuine_import and synthetic_test. Synthetic fixtures are prohibited in research ingestion by default and always rejected in coverage reports. |
| license_reference, mapping_reference | Source terms and instrument-identity evidence; these do not independently prove licensing or historical membership. |

Coverage JSON lists every mandatory instrument, accepted/source row counts, rejected row counts, source and version, dates, missing fields, corporate-action counts, calendar/benchmark gaps, partition counts and remaining blockers. Snapshot manifests include full quarantine reasons. All 30 required identities remain in reports. External comparisons are separate. Membership fields are UNKNOWN until supported by complete dated evidence.

`configs/research_partitions.yaml` adds chronological discovery/validation/test bounds, all seven authorized horizons, no shuffling, and a 120-session purge requirement. These are preparation settings; later engines must enforce them. `backtest.yaml` now includes 60/120 supplementary sessions, and `market.yaml` requests history from 2015-01-01.

## Phase 01 foundation contracts

The fields below are implemented in `macroswing.core.contracts`. The final dictionary will also document units, transformations, parameters, sources and availability rules for each later structured feature, contextual tag and outcome.

| Contract or field | Meaning and constraints |
|---|---|
| StockIdentity.ticker, yahoo_symbol | BIST identity and matching Yahoo symbol with .IS suffix. The universe validator verifies the complete instructor roster. |
| SectorIdentity.label | Nonempty simplified sector label. The fixed map preserves exact spelling, case, spaces and punctuation from PDF §5. |
| AnalysisId | UUID for joining a research case, its evidence, decisions and replay. |
| SourceMetadata.provider, source_reference | Nonblank source name and traceable record, file or URL reference. |
| SourceMetadata.retrieved_at | RetrievalTimestamp for actual collection of this version. |
| DatasetMetadata.dataset_id, version, source | Dataset identity, nonempty version identifier and source snapshot metadata. Ingestion must resolve identifiers to immutable content. |
| Observation.observed_at | ObservationTimestamp for the realized event or end of the measured period. |
| Observation.published_at | PublicationTimestamp for this release or revision, nullable when unknown. A known publication cannot precede its observation. |
| Observation.available_at | AvailabilityTimestamp, earliest evidenced access to this exact version. Required for an available value. It follows or equals known publication/observation and cannot follow retrieval. |
| Observation.historical_vintage_reference | Reference documenting point-in-time access to this exact vintage. Required to use a later-retrieved record at an earlier decision cutoff. |
| AnalysisTimestamp | Decision cutoff passed to value_as_of. Equality with the availability instant is admitted. Execution timing is evaluated separately. |
| Observation.status | AVAILABLE, MISSING (expected observation absent), UNAVAILABLE (source inaccessible or availability cannot be established). |
| Observation.value, missing_reason | Typed payload for an available observation. Use null and a nonblank reason for both missing statuses. Zero is a valid measured value. |
| EducationalAction, HarnessState, RiskGateStatus | Distinct contracts for finite analytical output, ordered workflow and gate disposition. The exact values are transcribed in requirements.md. |
| MacroRegime | Proposed research labels EXPANSION, LATE_CYCLE, CONTRACTION, RECOVERY, UNCERTAIN. A label supplies no classification rule. |

Use timezone-aware instants. Contracts normalize offsets to UTC. For real observations the source retrieval cannot precede the observation or known publication/availability. Retain source timezone and release convention in future provider metadata where needed. For a new revision, create a new version with its own public release and availability. Never backdate it to the original period.

## Configuration ownership

| File | Authority and meaning |
|---|---|
| universe.yaml | PDF §5 fixes stock identity triples and membership revalidation. External comparisons and optional membership history are separate project fields. |
| market.yaml | Required index and market fields. Yahoo adapter implemented; requested history starts 2015-01-01, with actual coverage reported per instrument. |
| macro.yaml | Domestic FX/rates/CPI and US policy measures come from §15. Two regime scopes and their labels are project proposals. |
| indicators.yaml | §7 indicator coverage without periods, thresholds or calibrated settings. |
| strategies.yaml | §29 variants. Entries, exits and weights remain open. |
| backtest.yaml | Reversal and catch-up windows are in trading sessions. Disclosure windows follow the worked example. Additional 60/120-session configuration is authorized; costs, slippage, sizing and risk constraints remain unselected. |
| harness.yaml | Exact instructor workflow, educational actions and gate statuses. Permissions and execution arrive in Phase 13. |

Future dated membership records must distinguish constituent status for an analysis date, effective dates of index changes, publication date and source, including unknown status. External sector benchmarks and peers have their own references and sector mapping. They supply comparison evidence only.


## Contextual intelligence extension

See [contextual evidence dictionary](context_dictionary.md) for macro observations and regimes, quarterly statements/metrics, disclosure reactions, event joins, news, speech, evidence and versioned artifact fields. Its timing and unit definitions govern the separately authorized roadmap 03/08/09 output. Missing fields remain unavailable and current snapshots are never relabeled as verified historical vintages.
