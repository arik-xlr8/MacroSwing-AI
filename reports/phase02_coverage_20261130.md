# Phase 02 market-data coverage

Status: **PARTIAL**.

Stocks: 30/30. Genuine normalized stock observations: 87,001. All instruments: 101,877. Synthetic observations: 0.

Dates: 2015-01-02 through 2026-11-23. XU100 available: True.

Rows below are structurally validated source bars, not investment findings. INVESTIGATE histories require explicit review before loading. The JSON report includes exact versions, sources, missing fields and session gaps.

| Instrument | Accepted rows | First | Last | Quality | Quarantined |
|---|---:|---|---|---|---:|
| ASELS | 2968 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 61 |
| TUPRS | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| BIMAS | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| THYAO | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| AKBNK | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| KCHOL | 2966 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 63 |
| EREGL | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| TCELL | 2978 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 51 |
| CCOLA | 2979 | 2015-01-02 | 2026-11-23 | INVESTIGATE | 50 |
| MGROS | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| SASA | 2826 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 203 |
| TRALT | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| FROTO | 2980 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 49 |
| ENKAI | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| PGSUS | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| MPARK | 2193 | 2018-02-13 | 2026-11-23 | PASS_WITH_WARNINGS | 23 |
| EKGYO | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| GUBRF | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| TURSG | 2978 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 51 |
| ENJSA | 2196 | 2018-02-08 | 2026-11-23 | PASS_WITH_WARNINGS | 23 |
| TTKOM | 2980 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 49 |
| OYAKC | 2974 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 55 |
| AKSEN | 2980 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 49 |
| ISMEN | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| ARCLK | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| ECILC | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| MAVI | 2360 | 2017-06-15 | 2026-11-23 | PASS_WITH_WARNINGS | 29 |
| PETKM | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| TOASO | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| KRDMD | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| GARAN | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| ISCTR | 2979 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 50 |
| XBANK | 2966 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 62 |
| XELKT | 0 | - | - | UNAVAILABLE | 0 |
| XGIDA | 0 | - | - | UNAVAILABLE | 0 |
| XGMYO | 0 | - | - | UNAVAILABLE | 0 |
| XHOLD | 0 | - | - | UNAVAILABLE | 0 |
| XILTM | 0 | - | - | UNAVAILABLE | 0 |
| XINSA | 0 | - | - | UNAVAILABLE | 0 |
| XKMYA | 0 | - | - | UNAVAILABLE | 0 |
| XMADN | 0 | - | - | UNAVAILABLE | 0 |
| XMANA | 0 | - | - | UNAVAILABLE | 0 |
| XSGRT | 0 | - | - | UNAVAILABLE | 0 |
| XTAST | 0 | - | - | UNAVAILABLE | 0 |
| XTCRT | 0 | - | - | UNAVAILABLE | 0 |
| XTEKS | 0 | - | - | UNAVAILABLE | 0 |
| XU100 | 2974 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 54 |
| XULAS | 0 | - | - | UNAVAILABLE | 0 |
| XUTEK | 0 | - | - | UNAVAILABLE | 0 |
| YKBNK | 2978 | 2015-01-02 | 2026-11-23 | PASS_WITH_WARNINGS | 51 |

## Sector coverage

| Sector | Stock histories | External peers / index | Status |
|---|---|---|---|
| Automotive | FROTO, TOASO | - | SPARSE_ONE_OTHER_PEER |
| Banking | AKBNK | GARAN, ISCTR, YKBNK, XBANK | AVAILABLE |
| Basic Metals / Steel | EREGL, KRDMD | - | SPARSE_ONE_OTHER_PEER |
| Brokerage / Capital Markets | ISMEN | - | INSUFFICIENT_PEERS |
| Cement | OYAKC | - | INSUFFICIENT_PEERS |
| Chemicals / Fertilizer | GUBRF | - | INSUFFICIENT_PEERS |
| Chemicals / Plastics | SASA | - | INSUFFICIENT_PEERS |
| Construction | ENKAI | - | INSUFFICIENT_PEERS |
| Durables / Machinery | ARCLK | - | INSUFFICIENT_PEERS |
| Electric Utilities | AKSEN, ENJSA | - | SPARSE_ONE_OTHER_PEER |
| Food & Beverage | CCOLA | - | INSUFFICIENT_PEERS |
| Healthcare | MPARK | - | INSUFFICIENT_PEERS |
| Healthcare / Pharmaceuticals | ECILC | - | INSUFFICIENT_PEERS |
| Holding / Investment | KCHOL | - | INSUFFICIENT_PEERS |
| Insurance | TURSG | - | INSUFFICIENT_PEERS |
| Mining | TRALT | - | INSUFFICIENT_PEERS |
| Petrochemicals | PETKM | - | INSUFFICIENT_PEERS |
| Petroleum / Refining | TUPRS | - | INSUFFICIENT_PEERS |
| Real Estate Investment Trust | EKGYO | - | INSUFFICIENT_PEERS |
| Retail / Apparel | MAVI | - | INSUFFICIENT_PEERS |
| Retail Trade | BIMAS, MGROS | - | SPARSE_ONE_OTHER_PEER |
| Technology / Defense | ASELS | - | INSUFFICIENT_PEERS |
| Telecommunications | TCELL, TTKOM | - | SPARSE_ONE_OTHER_PEER |
| Transportation / Airlines | PGSUS, THYAO | - | SPARSE_ONE_OTHER_PEER |

## Remaining blockers

- Current and historical BIST membership not fully verified; frozen 2026 cohort has survivorship bias.
- Historical vintage/publication timestamps and corporate actions lack independent verification.
- Most simplified sectors lack a sufficiently broad verified comparison basket.
- Extreme price changes require review; affected histories blocked by default loader.
