# Data access, package boundaries and reproducibility

30 November 2026. Public accessibility is not redistribution permission. No blanket third-party data redistribution license was established. The academic source package therefore takes the conservative exclusion approach below; it is not a full offline financial-data distribution.

| Material | Personal Mac package | Academic source package |
|---|---|---|
| Project code/configuration/tests/methods | Included | Included |
| Original analytical prose, aggregate tables and report figures | Included | Included, with provenance and limitations |
| Yahoo normalized/raw snapshots and price/features/event tables | Existing user's local presentation cache only | Excluded; unresolved redistribution rights |
| Issuer PDFs, captured pages and contextual source/data tables | Existing user's local presentation cache only | Excluded; mixed source rights not cleared |
| Data-bearing case exports and SQLite histories | Included via consistent SQLite backup | Excluded; contain sampled source data and local history |
| Aggregate experiment metrics / verification | Included | Included; not a redistribution of the underlying price series |
| Original instructor assignment PDF | Preserved locally; not needed for runtime | Excluded from archive; authoritative source referenced by hash/section |
| .env, credentials, model weights, virtual environments | Excluded | Excluded |

The private package is solely a transfer of this user's existing local educational cache to their own presentation computer. It is not an assertion of a new redistribution license or permission to publish data. Do not upload it to Teams, public hosting or a shared repository. Keep the academic source archive separate. Review institutional/source terms before any broader sharing.

Sources reviewed: the [yfinance legal notice](https://github.com/ranaroussi/yfinance#legal-stuff) distinguishes software from Yahoo-data rights and describes personal-use constraints; [ECB copyright/disclaimer](https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html) has its own reuse conditions. Those terms do not clear the mixed Yahoo/issuer/TCMB/FRED/source bundle. The Yahoo site fetch returned429 during final audit; no restriction was bypassed. Issuer/source-specific redistribution permission remains unresolved, so original third-party materials are excluded from the submission archive.

## What the distributable archive can run

The source edition installs dependencies and launches an explicit data-access screen rather than broken charts or fake data. Its source and synthetic unit tests can be inspected/executed. Aggregate analytical reports and the final PDF are readable. Full price/pattern/context/backtest/MCP queries and exact data-bearing replay require authorized local datasets; their absence is intentional and disclosed.

After installation, run a source-only test subset:

```bash
python -m pytest -q tests/test_config.py tests/test_contracts.py tests/test_package.py
python -m streamlit run streamlit_app.py
```

The full suite includes genuine-artifact integrations and is not claimed to pass without their inputs. The original workspace's full-suite result and the extracted source subset's actual result are separately recorded in FINAL_ACCEPTANCE.md.

## Legitimate reconstruction or access

For the same authorized user, transfer the private package intact; it includes reports/phase02_coverage.json, reports/mr03, accepted context04/backtest05/agent06 run directories and pointers, pinned data/processed/market snapshots, contextual input files and data/memory/analyses.sqlite3. All paths and SHA-256 values are listed in its package manifest. Never copy an active SQLite file without a consistent backup.

For a third-party evaluator, obtain appropriate data access/permission first. The market CLI exposes acquire/import/verify (`python -m macroswing.market.cli --help`); use an authorized provider or legitimate CSV/Parquet export. Context acquisition is explicit in experiments/acquire_context.py, with authorized import services in the source. Do not bypass authentication, paywalls or platform restrictions; paid requests need approval. Source catalogs/provenance describe origins, units and extraction. Missing Fintables or approved speech inputs must be supplied legally, not fabricated.

A new acquisition creates a different version. Rebuild research into a NEW output directory using the documented market, patterns.research, evidence.research and backtesting.research workflows; do not edit immutable manifests or overwrite accepted outputs to make new data appear identical. Exact historical replay requires the exact authorized original snapshots. Fresh data can support recomputation, not guaranteed identical results. This is a material reproducibility limitation of the public/source-only delivery.
