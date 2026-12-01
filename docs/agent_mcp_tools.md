# MCP tools and integration boundary

`python -m macroswing.mcp_server.server` launches the official **mcp 1.30.0** SDK server over stdio. The application uses the SDK's `ClientSession` and stdio subprocess client with the current Python interpreter. Initialization negotiates **2025-11-25** in the verified run, then calls `tools/list` and `tools/call`. This is actual MCP transport, not renamed Python calls. stdout is reserved for JSON-RPC; startup does not download financial data.

The implementation uses the official SDK's [v1 compatibility branch](https://github.com/modelcontextprotocol/python-sdk/tree/v1.x), pinned independently of newer major versions. Server initialization verifies the immutable MR03/context/backtest artifacts; market requests additionally use the existing hashed snapshot loader. Catalog metadata and validated input schemas are exported in each demonstration's `mcp_discovery.json`.

| Contract | Exposed tool | Implemented adapter |
|---|---|---|
| T01 | `get_stock_history` | Bounded genuine OHLCV, total row count, source provenance and quality |
| T02 | `get_index_history` | Same for XU100/XBANK, selected through `ticker` |
| T03 | `calculate_indicators` | Immutable computed MR03 indicators; cached deterministic calculation explicitly identified |
| T04 | `detect_reversal_events` | Genuine event records, count and source artifact |
| T05 | `find_support_resistance` | Confirmed causal zone/level, touch, age, strength and volume fields |
| T06 | `rank_sector_relative_strength` | Fresh deterministic banking peer ranking through requested cutoff/horizon; other sectors explicitly insufficient |
| T07 | `test_weekday_pattern` | Frozen calendar registry, sample counts and validation statistics |
| T08 | `get_fundamental_metrics` | Genuine available quarterly calculations with strict-vintage limitations |
| T09 | `calculate_fundamental_change` | Actual quarterly/annual changes and retrospective post-disclosure records |
| T10 | `get_macro_context` | Cached deterministic macro regime history; assumed release timing disclosed |
| T11 | `get_news_events` | Available official Fed release metadata; company-news coverage absent |
| T12 | `get_speech_features` | Actual blocked speech-coverage result; no fabricated transcript |
| T13 | `run_backtest` | Frozen cached result, or one bounded single-stock simulation using a predefined spec |
| T14 | `check_data_quality` | Market checks, immutable quality, historical-vintage/corporate-action warnings and strict-history block |
| T15 | `build_evidence_bundle` | Session-local evidence IDs validated against actual tool output ledger |
| Extension | `query_patterns` | Frozen pattern registry with counts, mean effects and support status |
| Extension | `preview_strategies` | Actual A–E statuses and missing prerequisites |

All tools share a deliberately bounded `ToolArgs` envelope: ticker, start/end, horizon, chronological stage, family, predefined strategy ID, financial variant, cost scenario, quarter/current and previous period, maximum row count, evidence IDs and cached/on-demand mode. The tool names and underlying services preserve the instructor contracts; the adapters select pinned data instead of accepting arbitrary files/series/configuration from a model. Expanded arbitrary indicator configs, raw-series submission and all source-specific query aliases are not implemented.

Dates must fall within 2015-01-01 through 2026-11-23; horizons are 1/3/5/10/20/60/120; rows are capped at 30, default five. A cached pattern/backtest request explicitly reports its frozen chronological partition: an arbitrary display window does not secretly re-estimate historical statistics. On-demand execution must fit one selected partition, use one existing stock/spec, and preserves costs, purge and vintage limitations. Results remain exploratory. No full 450-attempt rerun occurs per question.

Each response has tool, status, ticker/period, structured data, deterministic evidence ID, artifact paths and SHA-256, source reference, availability when known, quality and limitations. Unknown publication time remains null; current retrospective artifact validity is distinct from historical data eligibility. Large curves and registries are referenced by artifact path/hash; bounded records are supplied to the model. No arbitrary path, shell, Python expression, broker, review-approval or network acquisition tool exists.

Errors in tool names, JSON schemas, ticker identity, paths, evidence references and immutable artifacts propagate as MCP errors. Missing lawful coverage is a structured unavailable/blocked result. CCOLA is blocked before price interpretation. An initialized raw client can query retrospective tools, while state/role permissions are additionally enforced by the production application; the stdio server is a trusted local read-only research process, not a multi-user authentication service.

The tool ledger's committed evidence verifies **current retrospective research statements only**. The separate `strict_historical_committed` set is empty. Existing strict publication/vintage gates are unchanged. Untrusted news/transcript text can be displayed as source context but never executed or promoted into a verified numerical fact.
