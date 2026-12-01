# Historical strategy and execution verification acceptance

30 November 2026. This is the separately authorized execution workstream for original roadmap 10 and 11, following market recovery, MR03 and contextual intelligence. The complete assignment and prerequisite documentation were read. The approved request is preserved in the user's attachment. Existing research findings and phase identifiers are retained.

## 1. Actual status

**Authorized exploratory implementation complete; strict historical verification remains PARTIAL/BLOCKED.** Roadmap 10 is complete within this bounded scope; roadmap 11 remains partial because historical vintages, complete context, independent unseen validation and full-universe coverage are unavailable. No verified investment candidate exists. Human review is pending. No later AI, MCP, harness or UI phase was started.

## 2. Repository changes

Added `strategies/specification.py`, `backtesting/engine.py`, `backtesting/performance.py`, `backtesting/research.py`, `risk/strategy.py`, `configs/strategy_research.json` and targeted tests. Added this report and the [execution dictionary](backtest_dictionary.md); updated progress, architecture, roadmap and requirement traceability. The original `configs/backtest.yaml` foundation is preserved; the new finite research config owns this execution experiment. Prior source modules, thresholds, research results and user PDFs were preserved. No dependencies were added.

## 3. Strategy families

Bollinger lower-band reversal, confirmed RSI recovery, combined oversold recovery, Supertrend trend recovery, banking laggard catch-up, three-down rebound, medium/long momentum persistence, extended drawdown recovery and consolidation breakout reuse named MR03 rules. Fundamental improvement and macro-conditioned definitions require verified supportive evidence and are currently blocked. A–E share a predefined KAMA-cross technical base. This is a bounded evidence ablation, not a search over technical recipes. Horizons 1/3/5/10/20/60/120 sessions are implemented and exercised. Rules reused from MR03 do not inherit statistical support; all execution hypotheses remain exploratory.

## 4. Genuine execution counts

**50 frozen definitions × three partitions × three cost assumptions = 450 attempts.** Of these, **324 executed**: 228 `EXECUTED_EXPLORATORY` and 96 `EXECUTED_WITH_WARNINGS`. There are 117 `BLOCKED_MISSING_CONTEXT` attempts (including insufficient sector peers) and nine `BLOCKED_DATA_QUALITY` CCOLA attempts. Executed scenarios produced **10,752 completed trade records across overlapping experiments**, not independent observations or one pooled strategy. Zero synthetic observations entered the research. Each execution counted here includes the possibility of a legitimate no-signal period; no-trade strategies remain visible.

## 5. Representative computed performance

The table uses test partition 2024-01-01 through 2026-11-23, its observed market sessions, initial capital 100,000 TRY, 25% signal-close allocation, at most four positions, and baseline costs. Returns are nominal adjusted-price exploratory proxies. These examples were chosen by family and representative ticker; they are not a best-return selection.

| Predefined strategy | Return | Ending TRY | Trades | Max drawdown | Sharpe | Win rate |
|---|---:|---:|---:|---:|---:|---:|
| ASELS Bollinger, 5 sessions | 20.6344% | 120,634.44 | 20 | -3.3546% | 1.3935 | 85.00% |
| THYAO Bollinger, 5 sessions | 3.2479% | 103,247.87 | 26 | -3.1125% | 0.2875 | 53.85% |
| AKBNK sector catch-up, 20 sessions | 2.9849% | 102,984.88 | 7 | -4.2941% | 0.2666 | 42.86% |
| ASELS momentum, 60 sessions | 72.6169% | 172,616.88 | 8 | -9.0689% | 1.9101 | 87.50% |
| ASELS momentum, 120 sessions | 86.5149% | 186,514.85 | 4 | -6.7041% | 1.9198 | 100.00% |

The apparently attractive long-horizon outcomes have only eight/four completed trades and no supported parent pattern. Their win rates are not future-success probabilities. The predeclared classroom example is ASELS Bollinger, chosen before this run; it is rejected despite its positive test return.

## 6. Buy-and-Hold and index comparisons

Baseline test Buy-and-Hold returns are **ASELS +624.5148%, THYAO +44.4570%, AKBNK +95.1412%**. XU100 is **+47.9474%**, XBANK **+79.4554%**. ASELS Bollinger trails XU100 by **27.3129 percentage points** and stock Buy-and-Hold by **603.8804 points**. Banking catch-up trails XU100 by **44.9625 points** and XBANK by **76.4705 points**.

All share session range, capital and cost assumptions. Benchmarks buy first open and sell the predeclared final open; strategy fills follow its own next-open signals. Benchmark exposure is effectively full; ASELS Bollinger mean exposure is only **3.5255%**. Stock adjusted histories and price indices differ in dividend treatment. These are explicit reference comparisons, not exposure-controlled alpha estimates. Missing index/stock closes produce flagged stale benchmark marks; missing endpoint opens would make comparison unavailable. No missing sector index was invented.

## 7. Transaction-cost sensitivity

| ASELS Bollinger test scenario | Commission/slippage per side | Return | Ending TRY | Attributed trading cost TRY |
|---|---|---:|---:|---:|
| Zero | 0/0 bp | 22.5108% | 122,510.81 | 0.00 |
| Baseline | 10/5 bp | 20.6344% | 120,634.44 | 1,674.54 |
| Higher | 25/15 bp | 17.5798% | 117,579.77 | 4,398.56 |

Baseline return drag versus zero is **1.8764 points**; higher-cost drag is **4.9310 points**. Compounding and changed position quantities mean drag is not simply the sum of cash fees. The commission/slippage assumptions are illustrative, not broker quotations. All scenarios are in `cost_sensitivity.csv`.

## 8. Risk metrics and gate

Mandatory return, Sharpe, maximum drawdown, win rate and benchmark differences are computed alongside CAGR, volatility, trade counts, winning/losing/flat trades, mean/median net trade return, profit factor, actual holding duration, exposure, commissions, attributed slippage, ending equity, worst day, downside RMS and fifth-percentile trade return. Monthly/annual return and daily drawdown curves are saved. Undefined values are null/empty, not invented numbers; report `nan` denotes unavailable Sharpe for no-variance paths.

All 450 attempts have deterministic gate outcomes: **316 REJECT_SIGNAL, 125 INVESTIGATE, nine ANALYSIS_UNSAFE; zero candidate-eligible**. Fewer than 20 trades, drawdown beyond 30%, negative index-relative return, cost drag over five points, unstable chronological signs, stale marks, missing benchmarks, unsupported patterns and missing vintage proof are recorded. The preliminary gate never promotes a strategy merely because returns are positive. This is not the full future stateful harness.

## 9. Strategy variants A–E

A executes for ASELS, THYAO and AKBNK: **27 period/cost attempts**. B executes only for AKBNK: **nine attempts**; ASELS/THYAO B are blocked in 18 attempts because sufficient other sector peers are missing. C/D/E each have **27 blocked attempts**, because cumulative evidence prerequisites are unavailable. Fundamental-improvement and macro-conditioned standalone definitions add another 18 blocked attempts. CCOLA is separately blocked nine times.

On the AKBNK common ticker/date subset, baseline test A returned **+39.1768% with 22 trades**, while B returned **-0.9589% with three trades**. This sparse comparison supplies no evidence that adding the specified sector filter improves performance. Common eligible signal days differ by construction; the inference is limited by differing exposure and sample size. C–E incremental effects are **not evaluable**, and are not assigned zero performance. E requires news **and** verified speech. These financial strategies are distinct from the future five agent-harness experiments.

## 10. Rejected, unsupported and blocked cases

The classroom ASELS Bollinger example has positive test returns but negative benchmark-relative performance, changing return signs across periods, stale valuations and unverified historical sources; it is `REJECT_SIGNAL`. The 60/120-session ASELS momentum cases are `INVESTIGATE`, with insufficient trades and unsupported parent patterns despite positive returns. CCOLA is `ANALYSIS_UNSAFE` regardless of requested strategy. Missing context is `INVESTIGATE` with blocked execution, never imputed favorably. MR03's **zero supported patterns** and all 44 immutable artifacts remain unchanged.

## 11. Historical execution and corporate actions

Signals execute at next session open, never the same close. Entry budgets use preceding-close equity; cash and fees constrain quantities. Due exits run before entries. Duplicate ticker holdings are prevented; simultaneous requests sort by ticker. Missing next opens cancel entry; missing scheduled exit opens defer exit. Missing closes carry explicitly flagged last marks for valuation only. Unclosed terminal holdings remain marked and disclosed without fictional sale proceeds. No genuine run ended with an open position; synthetic tests verify that branch.

Holding h exits at entry+h open, after h session intervals. Fractional shares and consistent adjusted OHLC are used; dividends/splits are not double-credited. Session timestamp bounds are not precise historical exchange clocks. All simulations remain adjusted-price exploratory proxies because vintage/corporate-action execution evidence is unverified. Optional stops/targets, liquidity, price limits, taxes and capacity models were not implemented. Cash interest is zero. No real transactions, broker connection or new data download occurred.

## 12. Chronological verification

Frozen design executes discovery 2015–2020, validation 2021–2023, then test 2024–2026-11-23. Discovery/validation preserve the existing 120-session trailing purge plus one session for next-open delay; every planned exit fits its own partition. Cash resets per partition; causal feature warmup may use earlier observations. Missing future prices do not pre-filter entries. Chronological sign stability is a post-run diagnostic, not a selection rule.

No unrestricted search, shuffled split or return-based selection was conducted. MR03 already inspected the final period, so it is **not a new unseen holdout**. Existing multiple-testing thresholds were unchanged; no new significance claim or substitute weak test was introduced. No strategy is asserted to pass formal out-of-sample verification. Regime attribution is retrospective, separated from entry decisions. Rolling walk-forward optimization was not added.

## 13. Artifacts

[Latest accepted run pointer](../reports/backtest05/latest.json) identifies `aa0707cae265f244723ba66cc61ee405899609a5642ce385f9c1945b85c0490e`. Its manifest hashes **20 artifacts**: frozen design, strategy registry, performance CSV, equity/trade/order/audit/period/benchmark Parquet, A–E/cost/regime CSV, summary, classroom example and six readable reports (methodology, strategy performance, benchmark comparison, variants, costs, risk/limitations). The [dictionary](backtest_dictionary.md) defines their fields and formulas. An earlier exploratory build remains preserved in `runs/`; only the latest pointer identifies acceptance.

## 14. Automated verification

Baseline was **175 passing tests** before implementation. Final suite: **222 passed**, including **47 new cases**, no skips. Synthetic fixtures check next-open timing, future-price independence, costs/slippage by hand calculation, cash/position limits, all horizons, missing entries/exits/marks, terminal valuation, 120+1 purge, drawdown, null metrics, benchmark opens, finite-price validation, context release/vintage blocks, CCOLA, strict quality, risk reasons, deterministic kernel replay and safe portable manifest paths. Genuine-artifact integration checks counts, nonnegative cash, equity identities, timing and net-trade accounting.

Ruff lint, formatting of all 56 code files, dependency checks and whitespace checks pass. Existing market/MR03/context and new-run integrity checks and the independent complete offline replay are recorded with actual command results in [verification.json](../reports/backtest05/verification.json). Whole-repository format checking retains the pre-existing Python-example issue in `docs/mr03_acceptance.md`; the earlier acceptance file was preserved. No native Mac execution is claimed.

## 15. Reproduction

Use the existing installed environment and lawfully transferred pinned local cache. No network is used by these commands. On Windows substitute `.venv\Scripts\python.exe` for `python`; on macOS activate a newly created native environment first. A replay destination must be new; existing immutable output directories are verified, not overwritten.

```sh
python -m pytest -q
python -m ruff check .
python -m ruff format --check src tests experiments
python -m pip check
python -m macroswing.market.cli verify --report reports/phase02_coverage.json
python -m macroswing.patterns.research --verify
python -m macroswing.evidence.research --verify reports/context04/runs/9556fd4a2bdab41b6be7d9902d884d4f6bc1d1e368271a3ed7961865a7f9f37e
python -m macroswing.backtesting.research
python -m macroswing.backtesting.research --verify reports/backtest05/runs/aa0707cae265f244723ba66cc61ee405899609a5642ce385f9c1945b85c0490e
python -m macroswing.backtesting.research --output reports/backtest05/new_offline_replay
```

Compare the new manifest and its 20 hashes with the accepted manifest. Run identity includes runtime versions; byte identity across different dependency/platform versions is not assumed. No commit or push occurred.

## 16. MCP and UI readiness

The four requested deterministic services exist and use existing contract conventions. Structured artifacts support predefined backtests, two-variant comparisons, trades, curves, benchmark differences, cost sensitivity, drawdown and rejection evidence without LLM arithmetic. A future adapter must resolve trusted snapshots and convert internal frames to transport schemas. Streamlit can consume the same registry and artifacts for selectors, metric cards, curves and warnings. Complete MCP transport, orchestration and frontend remain deliberately unimplemented.

## 17. Portability

Verified on Windows x64 with Python 3.12.3 and the existing dependencies. Paths use `pathlib` and repository-relative manifest names; artifacts are JSON/CSV/Parquet. No Windows-only runtime dependency or new heavyweight library was introduced. Cached sources support offline use. macOS arm64/M1 installation and execution are **untested** and require a native environment and lawful cache transfer, not the Windows virtual environment.

## 18. Requirement traceability

Updated M22–M26, M27/T13/T14, M31, M37–M39, X02/X03/X05 with implemented evidence and remaining limits in [requirements](requirements.md). Financial A–E definitions and supported execution mechanisms are present; strict historical validation, complete contextual effects, all scenario coverage and final delivery are still open. Roadmap identifiers 10/11/12/13/14/15 were preserved. No original obligation is silently marked complete by this bounded experiment.

## 19. Remaining blockers

Historical source/adjustment vintages and opening-price authenticity; CCOLA discontinuity; historical membership/survivorship and sector gaps; missing release-vintage histories; limited THYAO fundamentals and absent verified contextual speech; sparse long-horizon trades; already inspected test period; missing capacity and exact-clock evidence; native Mac execution; and human review. These limitations cannot be solved by favorable returns or an LLM explanation. Strict strategy claims remain blocked.

## 20. Recommended next authorization

Implement a bounded **AI harness integration and replay** workstream: wrap deterministic services in validated MCP/tool schemas; enforce the existing 17-state workflow and tool allowlists; bind numerical claims to artifact hashes; propagate quality and strict-history blocks; provide provider-independent orchestration and separate agent-harness experiment versions; persist human review and replay; add a read-only demonstration and run a native M1 smoke test. Contextual gaps remain visible. This is a recommendation only; no subsequent phase has begun. **Stopped for user review.**
