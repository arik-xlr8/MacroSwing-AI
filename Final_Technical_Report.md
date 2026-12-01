# BIST Intelligence: An Agentic Historical Pattern Discovery and Financial Research Harness

CSE-481 Engineering Economics · Akdeniz University

Instructor: Dr. Alper Özcan

Student: [EDIT: full name] · Student number: [EDIT: student number]

Final technical report · 30 November 2026

Educational retrospective research. No brokerage integration, real orders, managed funds or personalized investment advice.

## Abstract

BIST Intelligence investigates recurring historical conditions in Turkish equities through deterministic event studies, execution-aware simulation and a controlled language-model research interface. The fixed assignment universe contains 30 stocks; all histories were acquired, while 29 qualify for default structural analysis and CCOLA remains blocked. The accepted collection contains 101,877 market observations across stocks, peers and indices. A finite 46-hypothesis design produced 317,743 events and 8,208 ticker/rule/horizon evaluations. No pattern attained statistically supported status. Of 450 execution attempts, 324 produced genuine-data simulations; no investment candidate passed strict historical verification. These negative and inconclusive results are central findings, not missing success labels.

The original contribution is a unified investigation of short-, medium- and long-horizon conditions, including 20, 60 and 120 trading sessions, with sample diagnostics, chronological partitions and explicit evidence limits. Seventeen MCP tools expose independently testable Python services to six constrained agent roles within a 17-state harness. SQLite revisions support human review and exact recorded replay. A twelve-page Streamlit application makes source coverage, results and failures inspectable. Final local-model verification used a 60-session ASELS query: 17 MCP calls and 13 schema-valid responses produced an evidence-validated REJECT_SIGNAL conclusion. Historical vintages, broader fundamentals, speech, native Mac execution and genuine human acceptance remain incomplete. The report distinguishes implemented software from fulfilled academic research requirements.

## Contents

1. Research question and contribution
2. Universe, sources and data quality
3. Technical indicators and reversal events
4. Sector, calendar and medium/long research
5. Fundamentals, macro and contextual evidence
6. Chronological evaluation and statistical safeguards
7. Historical strategy design and execution
8. Verified research and benchmark results
9. Financial strategy variants A–E
10. System, MCP and agent architecture
11. Evidence, risk, memory and human review
12. Agent-harness experiments A–E
13. Application and final acceptance corrections
14. Testing, reproducibility and delivery
15. Limitations, future work and conclusion
16. References and deliverable coverage

## 1. Research question and contribution

The project asks whether observable financial conditions recur and whether their subsequent behavior is stable enough to justify further educational investigation. It does not assume that a recurring event predicts an investable opportunity. The instructor's four scenarios are sector catch-up, weekday/multi-day patterns, technical reversal events, and quarterly fundamentals with post-disclosure reactions [1]. The implementation connects these scenarios with a common evidence and quality framework.

The medium/long extension studies 20-, 60- and 120-session outcomes alongside 1, 3, 5 and 10 sessions. Its contribution is an inspectable research workflow: a named hypothesis is linked to its events, eligible samples, chronological diagnostics, benchmarks and execution assumptions. Positive observations remain visible even when they fail selection. No optional machine-learning predictor was fitted; effort went into deterministic reproducibility, temporal safeguards and classroom use.

The central distinction is between an association in retrieved historical data, a simulated strategy result and a historically actionable decision. A later-retrieved adjusted series can support the first two under explicit exploratory labels; it does not establish that the exact data vintage was available at the original decision time. Strong conclusions are withheld accordingly.

## 2. Universe, sources and data quality

The fixed 30-stock roster and simplified sectors are in configs/universe.yaml. GARAN, ISCTR and YKBNK are additional banking peers, not replacements for mandatory stocks. XU100 is the broad-market comparator and XBANK the acquired banking index. Historical membership is not verified, so applying a 2026-selected universe to earlier years introduces survivorship and selection bias.

| Coverage item | Verified result | Interpretation |
|---|---:|---|
| Mandatory histories acquired | 30 / 30 | Acquisition is not eligibility |
| Mandatory stocks analyzed | 29 | CCOLA is blocked |
| Accepted market observations | 101,877 | All acquired instruments |
| Eligible mandatory-stock bars | 84,022 | MR03 input subset |
| Verified market snapshots | 35 | 30 stocks, 3 peers, 2 indices |
| Market coverage | 2015-01-02 to 2026-11-23 | Some listings begin later |
| Macro observations / series | 16,386 / 7 | Release proof incomplete |
| Parsed issuer reports | 10 | THYAO only |

Yahoo histories were retrieved using yfinance. Normalized records preserve source bytes, hashes, retrieval/availability timestamps, adjustments, quarantine reasons and snapshot identities. USD/TRY and EUR/TRY use the official ECB reference archive; USD/TRY is TRY-per-EUR divided by USD-per-EUR. This alternative is disclosed rather than presented as EVDS acquisition. TCMB supplies policy and republished TÜİK inflation observations; Federal Reserve target levels are distributed through FRED. THYAO issuer IFRS reports provide the fundamental subset, not a Fintables historical export.

Missing, duplicate, nonpositive and structurally inconsistent observations are checked. Unknown sessions are not interpolated into forward returns. CCOLA's adjustment discontinuity remains unresolved. Missing sector indices, SASA/XU100 calendar gaps, corporate-action verification and successor/membership continuity remain limitations. Hashes detect stored-byte changes; they do not prove historical source truth.

Observation, publication, availability, retrieval and decision times have different meanings. Exact historical publication clocks and vintages are often unavailable. Conservative date bounds are labeled assumptions; strict historical actionability stays false. Dictionaries preserve units and missing states rather than converting unavailable evidence to zero.

## 3. Technical indicators and reversal events

The engine implements SMA/EMA, Wilder RSI, MACD, Bollinger Bands, ATR, KAMA, Supertrend, Ichimoku, confirmed support/resistance zones and activity features. Defaults include SMA/EMA20, SMA60, RSI14, MACD12/26/9, KAMA10 with fast2/slow30 and Ichimoku9/26/52 with 26-session cloud displacement. Seeds, warm-up and gap behavior are specified in docs/mr03_methodology.md; external-library numerical parity is not claimed.

OHLC values use the daily adjusted-close/source-close factor; volume remains source volume. This is an adjusted-price proxy, not independently verified historical tradable OHLC. Close times volume is labeled a price-volume proxy, not verified exchange turnover. Recursive indicators restart across gaps. Cloud displacement uses earlier spans; extrema and pivots enter only after confirmation.

All eight required reversal families are represented: lower-, middle- and upper-Bollinger behavior; RSI peaks/troughs; Supertrend flips; KAMA changes/crosses; Ichimoku breakout/rejection/return; and support/resistance touches. Twenty-two named reversal rules form part of the finite design. Events retain observation/confirmation times, source versions, technical state and separate matured outcomes. A touch is not itself a successful reversal.

An upward rule succeeds when forward adjusted-price return is positive; downward rules reverse the sign. Zero is a failure, while missing/censored windows have no outcome. This event hit rate omits allocation and costs and is neither a future probability nor classifier accuracy. Regime/year diagnostics and combined conditions expose instability rather than hiding failed signals.

## 4. Sector, calendar and medium/long research

Banking comparisons require at least two other eligible peers, exclude the subject from medians and freeze peer identities at signal time. The simple catch-up rule requires stock20 minus peer-median20 below minus five percentage points while peer median20 exceeds plus five percent. Stabilization adds positive KAMA slope and close above SMA20. Future missing data censors the selected peer window rather than selecting surviving peers retrospectively. XBANK and XU100 remain separate comparators.

Twenty-three sector labels lack adequate independent peers. Fundamental/macro evidence is insufficient to classify structural versus temporary laggards reliably. Banking results are exploratory and cannot establish an all-sector catch-up opportunity.

Nine calendar/sequence hypotheses include weekday weakness, three-down-session rebound, large daily moves, end-of-week continuation/reversal and market-conditioned rules. Named Monday-to-Friday and Wednesday-to-Friday rules use exact four-/two-session outcomes and reject holiday-shortened spans. These supplement the seven standard horizons. Unconditional comparisons match eligibility and maturity.

Six medium/long conditions examine momentum persistence, deep drawdown recovery, consolidation breakout, prolonged below-trend recovery, relative weakness with KAMA recovery, and agreement between stock trend and market state. Seven combined rules study technical conjunctions. No parameter optimizer searched for profitable recipes. The final test period has already been inspected; redesigned hypotheses require a new unseen holdout.

## 5. Fundamentals, macro and contextual evidence

Ten THYAO quarterly reports cover 2023Q3–2025Q4. Fifteen issuer PDFs were acquired; five image-table reports were not counted as successfully parsed. Values use nominal USD millions and separate year-to-date from individual-quarter flows. QoQ/YoY changes, revenue, net profit, assets/equity, cash, liquidity and cash flow are calculated where inputs permit. EBITDA, historical valuations and some debt components remain unavailable. Industrial ratios are not blindly applied to banks.

Disclosure timing uses the issuer calendar and conservative end-of-date availability when the clock is unknown. The next exchange session is first eligible; returns begin at its close, excluding the immediate initial-session reaction. Ten disclosures yield 50 horizon records and 38 complete stock/XU100 pairs. A single airline peer is not represented as a sufficient sector basket.

| Horizon | Complete pairs | Mean stock return | Mean difference vs XU100 |
|---|---:|---:|---:|
| 1 session | 10 | 0.7828% | +0.4077 pp |
| 5 sessions | 9 | 1.7181% | +0.4276 pp |
| 20 sessions | 9 | 2.4759% | +0.8788 pp |
| 60 sessions | 6 | -4.0720% | -2.6480 pp |
| 120 sessions | 4 | 2.0287% | -3.9642 pp |

All six fundamental hypotheses remain inconclusive with small samples. The differences do not establish causation. Restatements, accounting comparability, missing vintages and one-company coverage limit inference.

Seven macro series comprise FX, TCMB policy, Fed lower/upper targets and monthly/annual CPI. Fixed exploratory regimes use 90-day rate changes, 20-session FX moves and monthly inflation trends. Missing/stale values produce UNKNOWN; these limited variables do not classify a complete business cycle. Release/vintage histories remain incomplete, so joins describe retrieved data rather than verified historical decision sets.

Three official Fed releases from September, November and December 2024 provide genuine timestamped news metadata. Broader company news is missing. No instructor-approved speech media was supplied: actual STT and genuine transcripts are BLOCKED. A prepared import/recognition interface is not completed speech research. Numerical commentary requires deterministic verification; opinion stays contextual.

## 6. Chronological evaluation and statistical safeguards

Discovery spans 2015–2020, validation 2021–2023 and test 2024–2026-11-23. Outcomes must mature within their partition. MR03 purges the last 120 discovery/validation sessions; execution also accounts for next-open timing. Trailing features may use earlier observations, but future outcomes cannot define earlier signals. Missing intermediate bars invalidate a forward window.

For close P and horizon h, R(t,h) = P(t+h)/P(t) - 1. Relative return is stock return minus the named benchmark return. The diagnostic effect compares conditional and unconditional relative means with rule direction applied. Counts, means, medians, quantiles, successes/failures and year/regime breakdowns are retained. A classical false-positive rate is not identifiable without true null labels; failed-signal fraction is explicitly a proxy.

Block-bootstrap diagnostics use length max(h+1,20), 499 seeded replicates, at least 20 eligible events and eight event-containing blocks. Raw events are not independent samples: overlapping 60/120-session returns share price paths. Intervals depend on stationarity/block assumptions and do not eliminate longer dependence.

BH and conservative BY adjustments cover the full ticker/rule/horizon family in each partition; unavailable tests enter as p=1. Selection requires positive effects and BY q <= 0.10 in discovery and validation before test evaluation. Minimum bootstrap p=0.002 has limited resolution against thousands of tests, reducing power. Zero support means no rule passed this standard, not proof that every true effect is zero.

Frozen ranking uses pre-test evidence rather than test returns. Rule-semantics repairs and prior test inspection are disclosed. Regime changes, survivorship, corporate actions and retrospective vintages constrain inference. Renaming the inspected test set cannot make it unseen again.

## 7. Historical strategy design and execution

Fifty frozen specifications generate 450 partition/cost attempts. Nine executable technical/sector families include Bollinger, RSI, combined oversold, trend recovery, catch-up, multiday rebound, momentum, drawdown recovery and consolidation breakout. Fundamental/macro definitions and full-context variants require unavailable verified evidence.

Completed-close signals execute at a subsequent modeled open under explicit gap rules. The engine maintains shared cash, bounded positions and fixed-session exits. The representative configuration starts with TRY100,000, allocates 25% at signal close and permits four positions. It is an adjusted-OHLC proxy; no broker, market impact, capacity or order book is modeled.

Per-side commission/slippage assumptions are zero (0/0 bp), baseline (10/5 bp) and higher (25/15 bp). One basis point is 0.01%. These are educational assumptions, not broker quotations. Critical missing endpoints block execution; stale marks remain warnings. Terminal holdings and completed P&L reconcile to equity.

Cumulative return = ending equity / initial capital - 1. Drawdown = equity / running maximum equity - 1. Sharpe annualizes daily mean excess return divided by daily sample standard deviation using 252 sessions and an illustrative zero risk-free rate. Win rate = winning completed trades / completed trades. Undefined ratios remain unavailable. Nominal TRY returns do not measure inflation-adjusted purchasing power.

## 8. Verified research and benchmark results

MR03 evaluated 8,208 results: 2,806 rejected, 859 unstable and 4,543 insufficient-sample entries, with zero statistically supported patterns. The 317,743 events produced 2,026,657 outcome rows, of which 1,620,387 were partition eligible. These overlap and are not independent experiments.

![MR03 status counts](reports/final/figures/pattern_status.png)

<!-- PATTERN_TABLE -->
The following ASELS 60-session rows retain registry order, not a best-return selection. Values are from the test partition.

| Pattern | Test n | Mean | Median | Hit rate | Status |
|---|---:|---:|---:|---:|---|
| cloud_rejection_top | 5 | -7.94% | -12.14% | 80.00% | INSUFFICIENT_SAMPLE |
| cloud_return_from_above | 3 | 5.51% | 9.49% | 33.33% | INSUFFICIENT_SAMPLE |
| lower_band_low_rsi | 2 | 8.27% | 8.27% | 100.00% | INSUFFICIENT_SAMPLE |
| cloud_breakout_down | 5 | 7.70% | 6.58% | 20.00% | INSUFFICIENT_SAMPLE |
| momentum_persistence | 265 | 23.09% | 23.88% | 82.64% | REJECTED_PATTERN |

<!-- END_PATTERN_TABLE -->

Backtesting executed 324 of 450 attempts: 228 EXECUTED_EXPLORATORY and 96 EXECUTED_WITH_WARNINGS. Another 117 attempts lacked context/peers and nine were CCOLA blocks. Actions were 316 REJECT_SIGNAL, 125 INVESTIGATE and nine ANALYSIS_UNSAFE, with zero verified investment candidates. The 10,752 trade records span overlapping experiments, not one pooled track record.

### ASELS Bollinger: profitability is not benchmark outperformance

The predeclared ASELS_bollinger_reversal_5 example uses the 2024–2026 test partition, baseline costs and a common observed session grid for strategy, Buy-and-Hold and XU100. It is a five-session example, distinct from the final 60-session research query. The report generator verifies that all three curves use identical sessions.

<!-- EXAMPLE_TABLE -->
Observed common session range: 2024-01-02–2026-11-23.

| Metric | Verified value |
|---|---:|
| Strategy return | 20.6344% |
| XU100 return | 47.9474% |
| Buy-and-Hold return | 624.5148% |
| Difference vs XU100 (pp) | -27.3129 pp |
| Win rate | 85.0000% |
| Maximum drawdown | -3.3546% |
| Mean exposure | 3.5255% |
| Sharpe | 1.3935 |
| Completed trades | 20 |

<!-- END_EXAMPLE_TABLE -->

![Actual baseline equity curves](reports/final/figures/equity.png)

![Actual strategy drawdown](reports/final/figures/drawdown.png)

Benchmarks buy the first open and sell the final predeclared open using fixed shares, common costs and capital. Benchmark exposure is effectively full; mean strategy exposure is only 3.5255%. These are not exposure-controlled alpha estimates. Stock adjusted histories and price-index observations differ in dividend treatment; no independent dividend ledger or total-return reconstruction was performed. One stock and two index stale valuation sessions remain disclosed.

Seventeen of twenty trades won, but 85% historical win rate is not prediction accuracy: no classifier was evaluated. Positive net return measures simulated profitability. Negative XU100 difference measures benchmark underperformance. Sharpe describes path volatility relative to the assumed zero risk-free rate, not data validity or future safety. Low drawdown partly reflects low exposure. The rule is rejected for unsupported parent evidence, benchmark underperformance, unstable chronological returns, stale marks and unverified historical publication/vintages.

Zero-cost return is 22.5108%, baseline 20.6344% and higher-cost 17.5798%. These illustrate sensitivity, not a recommendation. Positive returns never override missing evidence or quality blocks.

## 9. Financial strategy variants A–E

Financial variants are cumulative: A technical; B adds sector; C fundamentals; D macro; E verified news and speech. A common predefined KAMA-cross base avoids separately optimizing each variant. Missing evidence is not favorable and receives unavailable, not zero, performance.

| Variant | Executed period/cost attempts | Main limitation |
|---|---:|---|
| A | 27 | Unsupported technical evidence and vintages |
| B | 9 | Only banking has adequate peers |
| C | 0 | Verified fundamental prerequisites missing |
| D | 0 | Cumulative macro prerequisites missing |
| E | 0 | News/speech and prior prerequisites missing |

On the AKBNK common baseline test subset, A returned +39.1768% with 22 trades and B -0.9589% with three trades. Filters change exposure and sample size. This sparse comparison does not demonstrate improvement from the specified sector filter. C–E incremental effects are not evaluable. Financial A–E differ from the harness experiments below.

## 10. System, MCP and agent architecture

![Implemented local architecture](reports/final/figures/architecture.png)

Financial services use explicit inputs and deterministic calculations. The presentation layer reads service results rather than recalculating performance. Hash-verified JSON/Parquet/CSV artifacts retain versions; repository-relative paths support transfer. The application is local and bound to 127.0.0.1.

Seventeen actual MCP tools use the Python SDK's stdio transport. The fifteen assignment tools cover stock/index history, indicators, reversals, zones, sector ranking, weekdays, fundamental metrics/changes, macro, news, speech, backtesting, quality and evidence. query_patterns and preview_strategies are extensions. Bounded typed arguments refer to fixed artifacts, not arbitrary executable expressions or caller-controlled paths. General-purpose academic tool contracts remain partially bounded adapters.

Six roles share a provider: Financial Orchestrator, Market & Relative-Value, Fundamental & Macro, News & Speech, Strategy & Backtest, and Risk & Data Quality. Ollama, an OpenAI-compatible API and explicit offline mode are supported. Genuine llama3.1:8b inference was executed; remote live inference is unverified. Offline routing is not an LLM.

The 17-state harness controls mandatory operations, adjacent transitions, role/tool allowlists, budgets and safe termination. It loads market data, checks quality, runs technical/sector/pattern/fundamental/macro/context services, builds evidence, previews strategies, backtests, gates risk, explains and waits for human review before closing. Missing mandatory tool completion prevents advancement. Hard blocks take an explicit safe-termination edge and record skipped states.

## 11. Evidence, risk, memory and human review

Observed context contains actual tool results; committed evidence is the smaller justification. Envelopes bind values to tools, source versions and hashes. Committed retrospective evidence does not certify point-in-time availability. Source text is treated as untrusted data, never permission to change the workflow.

The final model selects allowed evidence IDs, verified-fact indices and approved interpretation codes. Python supplies financial numbers and the deterministic action. The unchanged exact validator rejects wrong IDs, paths, values, actions and unsupported codes. Bounded retries precede explicitly labeled grounded fallback. This sacrifices free prose to prevent LLM financial arithmetic from entering accepted facts.

Quality states separate pass, warning, investigate and hard-block outcomes. CCOLA blocks calculation; missing context and weak samples remain visible. Candidate eligibility stays false. Human ACCEPT acknowledges the analytical conclusion, not investment suitability, and cannot remove strict historical blocks or create orders.

Temporal memory is pinned research; procedural memory stores workflow/permissions/code hashes; episodic memory is SQLite with append-only canonical revisions and chained hashes. Replay verifies the chain and referenced files, then returns the recorded result without inference. It is not repeated stochastic generation or cryptographically signed external storage. Reviewer identity is trusted local input, not remote authentication.

No genuine human review was complete at final audit. The user's case c8adb117-ed7b-40de-b032-36d6147e1d68 remains PENDING_REVIEW and unchanged. Tests use labeled synthetic reviewers in isolated databases. A real presenter must enter their own identity, rationale and ACCEPT/MODIFY/REJECT decision; no approval was fabricated.

## 12. Agent-harness experiments A–E

Two questions produced ten genuine local-model cells. A receives common source information without model tool calls; B adds bounded MCP selection; C adds state/role constraints; D validates evidence/action; E adds memory and pending review/replay. Raw outputs are quarantined. Source-preparation calls are disclosed separately and excluded from model tool-call counts.

<!-- EXPERIMENT_TABLE -->
| Profile | Question | Tool calls | Seconds | Unverified claim rate | Accepted |
|---|---:|---:|---:|---:|---|
| A | 1 | 0 | 6.58 | 1.0 | None |
| B | 1 | 0 | 7.81 | 1.0 | None |
| C | 1 | 4 | 9.86 | 1.0 | None |
| D | 1 | 4 | 9.27 | 1.0 | False |
| E | 1 | 4 | 9.89 | 1.0 | False |
| A | 2 | 0 | 5.73 | 1.0 | None |
| B | 2 | 0 | 6.61 | 1.0 | None |
| C | 2 | 4 | 9.25 | 1.0 | None |
| D | 2 | 4 | 9.27 | 1.0 | False |
| E | 2 | 4 | 9.38 | 1.0 | False |

<!-- END_EXPERIMENT_TABLE -->

All 30 experimental claims were text/hash references with invalid scalar JSON paths. Corrected numerical hallucination rate is unavailable because there were zero numerical claims; it is not zero percent. Legacy evidence completeness measures valid cited-ID fraction, not factual grounding or research coverage. D/E rejected unsupported outputs. Earlier erroneous denominators remain preserved with a separately identified correction.

This tiny experiment demonstrates boundary enforcement, not model superiority, human-review benefit or a statistically reliable latency advantage. Costs are unavailable rather than invented. Exact E replay was tested; fresh stochastic-answer reproducibility was not established. Later compact grounding succeeded on representative queries without rewriting these experiment cells.

## 13. Application and final acceptance corrections

The twelve pages are Dashboard, Stock Explorer, Pattern Discovery, Technical Analysis, Sector Analysis, Fundamentals, Macro & Context, Strategy & Backtesting, AI Research Assistant, Decision History, Experiments and Data Quality. All 30 tickers remain selectable; missing evidence and CCOLA's block are explicit. Plotly uses genuine data. Forms trigger bounded computation; ordinary widget changes do not rerun research.

The user's case exposed misleading readiness text: CONFIGURED_NOT_YET_VERIFIED and live_inference=false were initial configuration, while the recorded analysis had valid live responses. The corrected UI derives inference attempts, schema success, final evidence validation, role fallback and MCP failures separately. Old records are not rewritten.

Seven prior role fallbacks followed schema-valid responses; all 17 MCP tools succeeded. Source inspection places these ValueErrors in role/tool authorization or evidence-ID membership checks. Rejected proposals were not stored, so exact invalid aliases/IDs cannot be recovered. Compact role prompts now use relevant ID/tool/status summaries; new fallbacks retain bounded reasons. Validators and warnings remain active.

Explicit horizon controls remain authoritative. Numerical wording conflicts and medium/long wording with a very short selection produce warnings; 20/60/120 sessions are suggested. A cached-Bollinger mismatch was corrected: non-default horizons execute the existing simulator with the selected holding period. Pattern statistics use their frozen chronological partition, clearly distinguished from requested overall history. Committed tables now show IDs, horizons, counts, mean/median returns, hit rates, relative returns, sample status and relevant backtest/rejection evidence.

The genuine final 60-session ASELS query, case 0f0ccd32-7f1f-4b46-b060-6094f6e0a81a, took 28.17 seconds. It recorded 17 successful MCP calls, 13 schema-valid model responses and a final evidence-validated explanation with zero role fallbacks in this run. It returned REJECT_SIGNAL, HUMAN_REVIEW and PENDING_REVIEW. Twelve source references passed exact replay. One success is not a broad reliability estimate.

## 14. Testing, reproducibility and delivery

Phase07 had 288 passing tests. Final verification passed 291 tests in 61.83 seconds with no skips; lint, formatting and dependency checks passed. Final regression commands/results and archive smoke checks are recorded in reports/final/verification.json and FINAL_ACCEPTANCE.md. Tests cover numerical behavior, temporal boundaries, gaps, quality blocks, MCP, invalid model claims, states, replay, synthetic review fixtures, UI interactions and explicit-horizon/audit corrections. Synthetic fixtures remain separate from research.

Immutable verification covers 35 market snapshots, 44 MR03 artifacts, 22 contextual artifacts and 20 backtest artifacts. No full research recomputation was needed. Prior offline replays reproduced accepted hashes; final verification preserves findings and the assignment PDF. Report figures are actual calculated tables/curves, not fabricated screenshots. No classroom video was recorded.

Windows startup, AppTest and MCP are verified. Native MacBook Air M1 execution remains NOT TESTED. The Mac must create its own arm64 Python3.12 environment. Setup downloads dependencies; ordinary startup does not download datasets or model weights. Ollama is optional for offline research/replay. Native imports, chart rendering and M1 performance require user execution evidence.

Two archives have different purposes. The personal Mac cache preserves the user's local research and SQLite records for private transfer and is not cleared for third-party redistribution. The academic source archive excludes unresolved third-party datasets, source PDFs/pages and data-bearing event/price tables. It contains code, tests, methods, aggregate reports, provenance/exclusion instructions and an explicit source-edition data-access screen. Full research requires authorized cache access. Fresh acquisition produces a different vintage and cannot be called exact snapshot replay.

## 15. Limitations, future work and conclusion

CCOLA's discontinuity, absent sector indices/peers, uncertain constituent history, corporate actions and adjusted vintages constrain all claims. Fundamentals cover THYAO only and lack EBITDA/valuations; accounting/publication uncertainties remain. Macro release history is incomplete; news is limited to three releases; no approved speech or actual STT exists. Full-context variants and strict candidates remain blocked.

Multiple testing, finite bootstrap resolution, overlapping outcomes and changing regimes limit power. Previously inspected tests are not unseen. Nominal TRY returns omit inflation adjustment; dividend-basis and exposure differences complicate benchmarks. Execution proxies omit capacity and realistic order books. These limitations prevent causal or investability claims.

Software limits include bounded natural-language routing, remaining possible model fallbacks, unverified remote inference, trusted local review identity, untested concurrent use and unavailable browser/native Mac visual verification. Human acceptance and the upcoming classroom demonstration remain pending. Source-archive data exclusions constrain full reproduction until lawful access is supplied.

Next work should prioritize licensed point-in-time data, independently verified corporate actions, broader peers/fundamentals, approved speech, a genuinely untouched holdout, native M1 acceptance and real review. Broader LLM experiments should safely retain rejected proposals and use meaningful factual-error denominators.

The delivered system provides a transparent negative result: none of 8,208 pattern evaluations met the declared support standard, and no investment candidate passed strict historical verification. Positive returns or high win rates cannot overcome unsupported evidence, benchmark underperformance or unavailable vintages. The useful outcome is an auditable separation of observations, hypotheses, execution assumptions, model interpretation and human judgment.

## 16. References and deliverable coverage

[1] Özcan, A. Integrated BIST100 Agentic Financial Analytics Harness. CSE-481 assignment, Akdeniz University, 2026; section36, physical page14. Original assignment SHA-256: 492fcdb9df6f0fda0165b8ff28ad3fd3e366b12ff2e17f10f8fcbf1ba2bc0bfa.

[2] Project primary evidence: reports/mr03/run_manifest.json; reports/context04/latest.json; reports/backtest05/latest.json; reports/agent06/latest.json. Methods: docs/mr03_methodology.md, docs/context_dictionary.md, docs/backtest_dictionary.md, docs/agent_mcp_tools.md and docs/agent_harness_architecture.md.

[3] yfinance legal/data-use notice: https://github.com/ranaroussi/yfinance#legal-stuff (accessed 30 November 2026). The software license does not establish Yahoo-data redistribution rights.

[4] ECB copyright/disclaimer: https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html (accessed 30 November 2026). Actual source URLs/retrieval hashes are retained in the contextual source catalog.

[5] Python Software Foundation, macOS releases: https://www.python.org/downloads/macos/ (accessed 30 November 2026). Native Python3.12 is the documented environment.

[6] Measured experiments and verification: reports/agent06/experiment_metrics_corrected.json; reports/ui07/verification.json; reports/final/live_verification.json; reports/final/verification.json. Full section36 mapping: FINAL_DELIVERABLES_INDEX.md.

Source deliverables are auditable; full academic compliance is not claimed. Sector generalization, fundamental breadth, contextual/speech completion, genuine acceptance and the future classroom demonstration remain partial or blocked. The index distinguishes implementation from research completion.
