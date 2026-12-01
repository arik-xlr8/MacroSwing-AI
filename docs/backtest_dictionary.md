# Execution research data dictionary

This extends the existing market, MR03 and context dictionaries. The immutable accepted directory is named by `reports/backtest05/latest.json`. Synthetic fixtures exist only in `tests/test_backtesting.py`; research artifacts contain genuine cached observations.

## Contracts and services

`strategies.specification.StrategySpec` is a frozen, JSON-serializable Pydantic contract. It records identifier/version, hypothesis, named family, unique ticker universe, cumulative A–E variant, holding sessions, capital, allocation, position limit, per-side basis-point costs, fractional quantities, price basis, execution/terminal policies, required evidence, chronological date bounds, research mode and risk limits. Unknown fields, invalid horizons, nonfinite values and missing variant prerequisites are rejected. The predefined origin means reuse of MR03 rules; the execution interpretation itself is a new exploratory hypothesis, with no statistically supported parent pattern.

| Service | Inputs | Outputs and limits |
|---|---|---|
| `strategies.specification.generate_strategy_variants` | Validated base spec | Five validated cumulative specs; same base technical rule, horizon and portfolio assumptions |
| `backtesting.engine.check_data_quality` | Spec, aligned OHLC frames, source metadata | Status, blocks and warnings; CCOLA always blocked; strict mode requires historical vintage verification |
| `backtesting.engine.run_backtest` | Spec, bars, MR03 features, metadata, period/stage, optional verified context | Execution or blocked status, quality, spec; executed runs add equity/trade/order/audit frames and terminal positions |
| `backtesting.performance.calculate_performance` | Equity frame, completed trades, initial capital | Deterministic metrics; undefined statistics are `None` |
| `risk.strategy.evaluate_strategy` | Execution result, metrics, benchmark/cost/chronology diagnostics | Enumerated action, gate, machine-readable reasons, candidate eligibility false and human review pending |

The low-level `simulate` kernel accepts already validated causal Boolean masks and is intended for accounting and tests. External callers must use the quality-checked service and immutable loader. Metadata assertions alone do not authenticate external evidence. DataFrames are internal Python return types; JSON registry/CSV/Parquet are the serializable boundary. Future MCP adapters must validate request schemas, resolve trusted snapshots and serialize these outputs. No transport is implemented.

## Output tables

All tabular returns are decimal fractions, not percentages. Amounts are nominal illustrative TRY, quantities fractional shares, cost inputs basis points. `scenario_id` is a deterministic hash prefix binding spec, chronological stage and cost scenario. `run_id` binds the full design, source/code hashes and runtime versions.

| Artifact | Fields and interpretation |
|---|---|
| `frozen_design.json` | All 50 specs, finite costs, partitions, hashes, runtime, no-selection flag; written before simulation |
| `strategy_registry.json` | 450 attempt records; nested metrics, benchmarks, missing evidence, source quality, terminal positions and evaluation reasons. Blocked attempts omit performance, rather than claiming zero return |
| `performance.csv` | Flat registry for filtering; unavailable metrics are empty cells; legitimate no-trade executed strategies can have zero return |
| `equity_curves.parquet` | Scenario/session; cash, market value, equity, position count, exposure, commission, attributed slippage, stale mark count, drawdown and daily return |
| `entry_orders.parquet` | Accepted entries; ticker, signal/entry sessions, signal-time budget, actual entry cash, quantity, entry timestamp and signal availability bound |
| `trade_logs.parquet` | Completed trades; signal/entry/exit sessions, timestamps, OPEN phase, reference/fill prices, quantity, entry/exit fees and cash, P&L, return, actual/planned hold, delayed exit and historical-actionability flag |
| `execution_audit.parquet` | Rejected/ignored signals, canceled entry, deferred exit, stale valuation and partition purge reasons |
| `period_returns.parquet` | Scenario, monthly/annual frequency, calendar period and compounded daily return |
| `benchmark_curves.parquet` | Same curve fields, keyed by `stage\|cost\|ticker(s)`; fixed-share first-open/last-open benchmark |
| `variant_comparison.csv` | All A–E attempts, including missing prerequisites and evidence blocks |
| `cost_sensitivity.csv` | Zero/baseline/higher cost attempts, return, attributed cost and return drag versus zero |
| `regime_attribution.csv` | Scenario and retrospective domestic/global/inflation/FX regime, completed-trade count/mean/median; never a verified historical entry filter |
| `classroom_example.json` | Nine period/cost cases for the predeclared ASELS Bollinger five-session example |
| `summary.json`, `run_manifest.json` | Counts/status/limitations and hashes of all 20 output artifacts; manifest itself is not recursively hashed |

Registry entry counts and completed-trade counts differ if terminal positions remain open. The genuine accepted run has no terminal positions; synthetic tests exercise the unliquidated case. Experiments overlap: the aggregate 10,752 completed-trade records are not independent observations or one combined portfolio.

## Execution and timing

Signal on session t uses its close; entry is t+1 open. Missing/invalid next open cancels that entry, with no fabricated fill or automatic retry. Exit is entry+h open; missing exit opens defer until a valid open. No future price is inspected to admit a signal. Missing close prices carry the last known mark for valuation only and increment stale flags. A terminal position remains marked and explicitly unliquidated. Signals observed while already holding the ticker are ignored, including a signal before its next scheduled exit. Existing exits run before new entries; simultaneous entries sort by ticker.

Budgets equal signal-close equity times configured allocation. Each entry spends the smaller of budget and available cash; all fees are included. No negative cash, borrowing or shorting. Cash earns zero interest. Quantity = spend / [open × (1 + slippage) × (1 + commission)]. Exit cash = quantity × open × (1 − slippage) × (1 − commission). Net P&L = exit cash − entry cash. Unrealized P&L = last marked value − original entry cash, without hypothetical future liquidation costs. Slippage is embedded in fill prices; its separate monetary attribution is never deducted twice.

Historical daily data proves session dates, not exact exchange fill clocks. Entry/exit ISO strings are Europe/Istanbul session-start bounds with `execution_phase=OPEN`; the signal bound is session end. They are not asserted historical clock timestamps. Source retrieval times remain in source metadata. Context requires eligible/supportive flags, release availability at or before the signal bound, nonempty source snapshot and vintage reference. No current genuine context satisfies the strict requirement, so it is not used for entries.

Open/high/low/close use the same retrieved adjusted-close/raw-close factor. This is an adjusted-price execution proxy; splits/dividends are not additionally credited. Fractional shares, no liquidity/capacity/price-limit model and retrospective adjustments limit execution realism. Source revision and corporate-action vintages remain unverified.

## Metric formulas

Equity E = cash + marked position values. Return = final E / initial capital − 1. Daily return = E(t)/E(t−1) − 1, with initial capital preceding the first row. Drawdown = E / maximum(initial capital, equity observed so far) − 1; maximum drawdown is its minimum, a nonpositive fraction. CAGR = (final/initial)^(365.25/calendar days) − 1, unavailable for zero elapsed days.

Volatility = sample standard deviation of daily returns × sqrt(252). Sharpe = mean(daily return − daily risk-free rate) / sample standard deviation × sqrt(252), with risk-free annual rate zero. It is unavailable for zero/undefined variance. This zero-rate convention is illustrative, especially in high-inflation TRY conditions. No real or inflation-adjusted return is calculated.

Win rate = positive completed net trades / all completed trades, including flat trades in the denominator. Profit factor = sum positive P&L / absolute sum negative P&L; unavailable without losses. Mean/median and fifth percentile trade returns use net entry-cash returns. Average hold counts grid sessions between actual fills. Exposure is marked holdings/equity, averaged across every period session; exposed-session fraction counts any holding. Downside RMS = sqrt(sum negative daily returns squared / all session count). Benchmark difference is the arithmetic difference in cumulative returns in percentage-point form when displayed; it is not alpha. Monthly/annual summaries compound the daily returns and include partial calendar periods.

Benchmarks share capital, session range and per-side costs, but are fully invested from first open to last open. Strategy exposure varies. XU100/XBANK are price-index proxies; stocks use adjusted histories that may incorporate dividends. This return-basis difference and missing benchmark marks prevent interpreting raw differences as a controlled superiority test. No-trade benchmark trade statistics are unavailable and are not used as strategy win-rate comparisons.
