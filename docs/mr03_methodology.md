# MR03 market research methodology

The user authorized this prioritized workstream on 30 November 2026 as execution “Phase 03.” It implements market research from roadmap phases 04–07 and event-study portions of 11. The original Phase 03 remains **Macro Regime Engine**, unimplemented. This is an educational retrospective event study, not a trading strategy, portfolio simulation, verified historical-vintage experiment or prediction service.

## Inputs and temporal meaning

`reports/phase02_coverage.json` pins immutable local snapshots. Every used snapshot is verified with the existing reader. INVESTIGATE blocks remain active; CCOLA stays in the mandatory roster and is excluded from calculations with an explicit HARD_BLOCK entry. Unavailable indices are not replaced by invented data. Raw files and quarantined rows are not changed. No new market download or paid request is needed.

OHLC values are multiplied by the same daily `adjusted_close / source_close` factor, preserving candle relationships and using a consistent dividend/split-adjusted research basis. Volume is the supplied observation. `source_price_volume_proxy` is source close times reported volume: it is **not verified historical TRY turnover** because source prices/volumes may already reflect split adjustments. Corporate-action vintage and historical tradable prices remain unverified.

The session grid uses weekdays minus the snapshot's official holidays and documented February 2023 closure. Half-days remain sessions. Missing observed bars remain missing; forward windows require **all** intervening sessions. Recursive indicators restart after an OHLC gap. A 120-session return is never silently shortened to 120 surviving records. Coverage and sample counts therefore differ.

All indicator arithmetic is trailing. `observed_at` records the signal observation date; `confirmation_at` records the earliest completed session needed by the rule. RSI extrema are observed at t−1 and confirmed at t. The 23:59:59 Europe/Istanbul timestamps are conservative session-date bounds, **not verified exchange publication times**. `decision_not_before` is a modeled earliest signal-use bound, not evidence that this snapshot existed then. `snapshot_available_at` separately records actual retrieval availability. Every event has `historically_actionable=false` and `EXPLORATORY_RETROSPECTIVE`; the existing strict as-of reader still refuses this snapshot at earlier historical decisions. No claim of fully actionable historical signals is made.

## Technical definitions

The active defaults are in `configs/market_research.yaml`; `configs/indicators.yaml` preserves the original family-coverage contract. These defaults are declared research assumptions, not calibrated optima.

| Family | Definition and default |
|---|---|
| SMA / EMA | 20-session SMA; EMA alpha 2/(20+1), seeded with the first complete 20-session SMA. Trend baseline SMA60. |
| RSI | Wilder 14-delta gain/loss averages, alpha 1/14. No loss with gain gives 100; entirely flat gives 50. |
| MACD | SMA-seeded EMA12 minus EMA26; EMA9 of valid MACD values is the signal line; histogram is their difference. |
| Bollinger | SMA20 ± 2 population standard deviations (ddof=0); width divided by middle band. |
| ATR | Wilder14 true ranges using preceding close; first range unavailable, seed after 14 valid ranges. |
| KAMA | Efficiency ratio10; fast2/slow30 smoothing constants, squared; initial recursion from previous close. Flat efficiency zero. |
| Supertrend | Midpoint ± 3 ATR; recursively maintained final bands; direction flips on close crossing the active band. Initial direction follows close versus midpoint. |
| Ichimoku | Tenkan9, Kijun26, span B52; today's cloud is the 26-session positive displacement of previously calculated spans. No future cloud/chikou value enters signals. |
| Support / resistance | Unique local low/high with radius2, only added after two-session confirmation; trailing120 pivot history; cluster within 1% of cluster mean. Nearest support below / resistance above close, touches, age, sum of known pivot volume and sum of 1/(1+age) strength. Touch rules use the previous session's confirmed zone with a fixed 1% tolerance. |
| Returns / activity | Session1/5/10/20/60/120 close returns, five-session weekly return and completed calendar-week return, annualized20 sample volatility (sqrt252), volume20 population z-score. Zero deviation yields unavailable z-score. |
| Price regime | XU100 close versus SMA60 × volatility20 above/below35%; UNKNOWN when warm-up/observations are insufficient. This is not a macro regime. |

The [TA-Lib function reference](https://ta-lib.org/functions/) was consulted for indicator-family terminology. This implementation explicitly documents its own seed/flat-series conventions; numerical parity with an external technical-analysis library has not been established.

## Bounded hypothesis space and success rules

The frozen design enumerates 46 identifiers: 22 reversal rules spanning all eight mandatory families, nine calendar/sequence rules, seven combined rules, six medium/long rules, and two sector rules. There is no parameter grid search or machine-learning fitting. `frozen_design.json` contains each rule description and complete configuration/code/input hashes. Comparisons across single and combined conditions are separate hypotheses in the same correction family.

Reversal rules cover lower/upper touches; middle tests from above/below; confirmed RSI peaks/troughs; Supertrend flips; KAMA slope flips/crosses; cloud breakout/rejection/return; Tenkan/Kijun crosses; and support/resistance touches. Touches are signals, not successful reversals. A success is `direction × forward adjusted-price return > 0`; zero counts as failure. Direction is +1 for upward and −1 for downward hypotheses. Directional return measures reversal strength. There is no assertion that a short sale was executable.

Calendar rules cover negative Monday to Friday, three down sessions, negative Monday–Tuesday–Wednesday to Friday, large daily down/up (3%), positive Friday continuation/reversal, and a down stock in an upward XU100 regime. Named Friday outcomes use exactly four sessions after Monday or two after Wednesday and reject holiday-shortened spans. These special 2/4-session horizons supplement the mandatory 1/3/5/10/20/60/120 horizons used by reversal rules. General continuation/rebound sequences operate on consecutive declared sessions.

Combined rules cover lower band + RSI<35; yesterday's lower touch + confirmed trough + positive KAMA slope; bullish Supertrend + positive volume z-score; KAMA up-cross + improving relative20; support + low RSI; cloud up-break + positive market regime; and ten sessions above trend + positive relative60.

Medium/long rules use 20/60/120-session outcomes: relative60 below −5 percentage points + KAMA recovery; positive60/120 momentum; drawdown120 at least25% + SMA recovery; prior20 range no wider than12% + breakout; recovery after at least15 of20 below-trend sessions; and KAMA recovery agreeing with stock20 momentum and upward market regime.

## Sector evidence

The mandatory simplified sector map is preserved. The acquired GARAN, ISCTR and YKBNK snapshots are explicitly external Banking peers alongside AKBNK; they do not become mandatory study stocks. Require at least two **other** stocks with complete trailing-window observations. Peer medians always exclude the subject. Rolling peer comparisons are available at 5/10/20/60/120 sessions. XBANK comparisons remain distinctly labeled; XU100 means broad-market comparison, never a substitute sector index.

The simple hypothesis is stock20 minus other-peer median20 below −5 percentage points while peer median20 exceeds +5%. The stabilized hypothesis additionally requires positive KAMA slope and close above SMA20. Both have 5/10/20/60/120 forward outcomes. Peer identities are frozen at signal time based on trailing eligibility. If any selected peer subsequently has missing bars, the outcome is censored; future data cannot select a surviving subset. Success means positive stock return minus the median future return of these peers. Median catch-up size, persistent underperformance (failure fraction), and yearly/regime distributions are retained. Historical sector/index membership is not verified; structural-versus-temporary explanations remain pending fundamentals and macro.

Twenty-three non-banking sector labels lack the required independent peers (including the blocked CCOLA sector). They remain visible as insufficient evidence. Banking supports exploratory comparisons across four stocks, subject to date-level gaps.

## Chronological evaluation and statistics

Discovery is 2015–2020, validation 2021–2023, and final test 2024–2026-11-23, exactly as previously frozen. All labels must mature in their own partition. The last120 sessions of discovery and validation are conservatively purged at every horizon. Test labels are right-censored normally. Trailing validation/test features may use preceding price observations, as would an online calculation; no feature parameters are fitted on later data.

Each ticker/rule/horizon/partition records eligible count, success/failure, hit rate, raw and relative distributions (mean, median, sample standard deviation, 5/25/75/95 percentiles, extrema), unconditional distributions, and yearly/regime results. Baselines use the same feature eligibility, partition/maturity, missingness and exact-week rules but do not require the candidate signal. This controls horizon/coverage, not all confounding covariates. Price-derived regime subsets are descriptive, not additional optimized strategy choices.

The diagnostic effect is direction × (conditional mean relative return − unconditional mean relative return). Bootstrap chronological blocks of length max(horizon+1,20), using deterministic multinomial block weights, 499 replicates and a key-derived seed. This retains local overlap/serial adjacency. At least20 events in at least8 event-containing blocks are required. Greedily counted nonoverlapping events and block counts are reported separately. The 95% interval is a percentile block-bootstrap interval; the two-sided centered-bootstrap tail diagnostic uses a plus-one correction. These approximate diagnostics do **not** prove stationarity or handle dependence beyond the chosen block length. Long-horizon intervals can remain unavailable even with many overlapping events.

BH and the more conservative BY corrections are computed across **all** ticker/rule/horizon combinations separately in each partition; unavailable tests enter as p=1. BY is used for selection because cross-stock/rule dependence is not known to satisfy BH's positive-dependence assumptions. The [SciPy statistical documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.false_discovery_control.html) describes this distinction; the correction itself is implemented and numerically tested without a SciPy dependency. Bootstrap p-values are approximations, so adjusted q-values are diagnostics rather than a formal guarantee of calibrated FDR. With499 replicates, minimum p=0.002; thousands of tests and BY impose very low power. Failure to support a rule is not proof that its true effect is zero.

Selection requires sufficient samples, positive directional relative effect and BY q≤0.10 in both discovery and validation. `frozen_selection.json` is written before any test evaluation. Every rule remains visible, including unselected test diagnostics, but only frozen-selected rules may become OUT_OF_SAMPLE_SUPPORTED. Test results never update parameters, frozen selection or display rank. A future workstream that uses the inspected final test period to redesign rules must disclose that this period is no longer unseen for that redesign.

Implementation verification replayed the test partition after correcting support-touch eligibility to include broken prior zones. This was a rule-semantics repair, not performance tuning; thresholds and selection policy stayed fixed. The acceptance results are therefore not advertised as a sealed, never-inspected trial. Official and emergency closure calendars also lack a full publication-time history, so calendar-week completion flags cannot independently prove historical actionability.

Statuses distinguish INSUFFICIENT_SAMPLE, REJECTED_PATTERN, UNSTABLE_PATTERN, DISCOVERY_CANDIDATE, VALIDATION_SUPPORTED and OUT_OF_SAMPLE_SUPPORTED. Display rank orders frozen selection first, then validation BY q ascending, validation directional relative effect descending and stable identifier. It is a transparent evidence ordering, not a future-success probability. Detailed sample, regime, downside and deterioration evidence remains accessible rather than collapsed into an invented confidence number.

`false_positive_proxy` means failed signals divided by eligible signals. A classical statistical false-positive rate cannot be identified without ground-truth null labels, so it is not fabricated. Event success also omits transaction costs and execution timing. Portfolio performance, sizing, Sharpe/drawdown and capital allocation belong to the later authorized backtesting workstream.

## Reuse and portability

The calculation layer uses Python, pandas, NumPy, Pydantic and pathlib. CLI/service code contains no shell commands, usernames, drive letters or platform-specific launch requirements. Paths in manifests use repository-relative POSIX notation; traversal and absolute paths are rejected for source references. JSON is UTF-8 compatible, Parquet carries typed tables, and CSV supports simple inspection. `run_manifest.json` pins artifact hashes and runtime versions; new runs require empty destinations and never overwrite completed runs.

T03–T06 have deterministic calculation functions; calendar-mask `test_weekday_pattern` and `evaluate_weekday_pattern` (occurrences plus registry diagnostics) prepare T07. `query_patterns` filters ticker/sector/horizon/family/partition/status; `query_events` filters dates/ticker/pattern. Feature Parquet is date-indexed for later charting. These are local services, **not tested MCP protocol integration**. No AI, dashboard or launcher is implemented.

Windows execution is tested. Native Apple Silicon macOS execution, dependency installation there, and cross-platform binary-identical Parquet serialization remain untested. Create a fresh Mac environment; do not copy the Windows `.venv`. Cached market snapshots must be transferred locally subject to source rights; no launch-time market download is required.
