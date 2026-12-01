# BIST Intelligence — local setup and presentation

Run from the repository root. The application is local Streamlit/Plotly, bound to `127.0.0.1`; it is not a publicly hosted website. Normal startup does not install dependencies, download market data or download a model. Setup requires internet for Python packages. Research and recorded demonstrations work offline once the lawful local artifacts are present.

## Windows

Use native Python 3.12 x64 with the Python launcher installed. In PowerShell:

```powershell
cd "C:\path containing spaces\MacroSwing-AI"
.\SETUP_WINDOWS.bat
.\START_WINDOWS.bat
```

After setup, double-click `START_WINDOWS.bat`. It uses `.venv\Scripts\python.exe` and opens the local browser through Streamlit. Keep the console open; Ctrl+C stops the server. `START_WINDOWS.bat --check` checks the local installation without starting a server. `START_WINDOWS.bat --headless` starts without requesting a browser, as used for verification. Default URL: `http://127.0.0.1:8501`; use `START_WINDOWS.bat --port 8502` if the port is occupied.

The Windows setup launcher was executed successfully against the existing native environment, including pinned dependencies, editable installation and preflight. Creating a completely fresh Windows environment on another machine was not tested. Existing environments and research files are never deleted by setup.

## Apple Silicon Mac

Use a native arm64 Terminal and native Python 3.12. Do not use a Rosetta Python or copy the Windows `.venv`. The Mac launcher deliberately uses a separate `.venv-mac` directory. With Python 3.12 already installed:

```bash
cd "/Users/yourname/path containing spaces/MacroSwing-AI"
uname -m
python3.12 --version
chmod +x SETUP_MAC.command START_MAC.command
./SETUP_MAC.command
./START_MAC.command
```

If Python is outside PATH, supply its native executable explicitly:

```bash
BIST_PYTHON="/opt/homebrew/bin/python3.12" ./SETUP_MAC.command
```

The equivalent manual setup is:

```bash
python3.12 -m venv .venv-mac
.venv-mac/bin/python -m pip install -r requirements-ui-lock.txt
.venv-mac/bin/python -m pip install --no-deps -e .
.venv-mac/bin/python -m macroswing.presentation.launch --check
.venv-mac/bin/python -m macroswing.presentation.launch
```

Native macOS execution is **pending**. Distribution availability was checked for CPython 3.12 on macOS 14 arm64, with the Windows-only `pywin32` pin excluded. This does not prove transitive resolution, native imports, chart rendering, MCP subprocess behavior or M1 performance. The first full foreign-platform pip attempt evaluated Windows markers and failed on `pywin32`; the real Mac environment should evaluate its Windows-only marker as false. Older macOS versions were not checked. Do not silently change the frozen numerical-library versions to force installation; record any native-install issue during the next verification phase.

## Transfer the working research workspace

No final submission archive was created in this phase. For a lawful private presentation transfer, retain relative directory structure:

- Source/configuration: `src/`, `configs/`, `.streamlit/`, `streamlit_app.py`, `pyproject.toml`, README, setup/start files and all `requirements-*-lock.txt` files.
- Research: `reports/phase02_coverage.json`, `reports/mr03/`, and the accepted `context04`, `backtest05`, `agent06` run directories plus their `latest.json` pointers. Keep the corrected agent experiment metrics, verification reports and `reports/ui07/`.
- Required source evidence: the pinned `data/processed/market/<ticker>/<version>/` directories and `data/raw/context_20261130/`. The latter contains the contextual source files referenced by immutable input hashes. Preserve additional referenced original sources/provenance for eventual auditing.
- Decision history: `data/memory/analyses.sqlite3`. Stop the app before copying; if WAL/SHM files exist, use SQLite backup rather than copying only the main database while writes are active. Classroom JSON exports can replay independently of SQLite, but review/history require the database.
- Tests and documentation: `tests/`, `experiments/`, `docs/` and the preserved assignment PDF.

Exclude `.venv/`, `.venv-mac/`, `.env`, secret stores, model weights, `.git/` when not needed, Python caches and the disposable `data/cache/ui07 relocation/` verification copy. Create private provider settings afresh on the Mac. Git source checkout alone omits ignored market/source data and decision memory. Missing files produce explicit errors rather than simulated replacements. Do not rename immutable source paths independently of their manifests.

An actual independent Windows copy in a directory containing spaces and `Ç` passed relocated source import, dashboard, stock reads, research hashes, SQLite replay and a new offline 17-call MCP analysis. It did not copy a virtual environment. This proves the tested relative-path behavior on Windows, not native Mac execution.

## Provider and offline modes

Without `.env` or API credentials, the provider defaults to offline. The AI page can also explicitly choose `offline` while the machine has a configured live provider. Forms execute only on submission; saved results persist across widget changes. Dashboard Replay buttons verify genuine recorded cases without model inference.

For an already installed native Ollama service/model, create a local ignored `.env` using the placeholders in `.env.example` and configure `MACROSWING_PROVIDER=ollama`, the installed model name and local endpoint. No launcher installs Ollama or pulls models. The Windows `llama3.1:8b` installation is not assumed to exist or perform adequately on the M1.

For a remote OpenAI-compatible provider, configure the model/base URL/key privately and explicitly approve paid use before enabling `MACROSWING_ALLOW_PAID=true`. Remote inference was not executed in this phase. Full settings and provider boundaries are in [agent provider setup](agent_provider_setup.md). Never put credentials into reports or the submission.

## Demonstration sequence

Start with Dashboard and a verified Replay. Inspect Stock Explorer and Pattern Discovery, including rejected and insufficient-sample entries. Open cached ASELS Bollinger results and compare the strategy against Buy-and-Hold and XU100. Show THYAO fundamentals, Banking, macro source limits and CCOLA's block. Use offline research if no provider is ready, or run an explicitly labelled live query. Inspect actual MCP calls/evidence, then let a real person submit their own review and reasoning. Human acceptance cannot remove data-quality blocks.

## Data rights before packaging

Redistribution clearance is unresolved for Yahoo market snapshots and derived data-bearing tables, downloaded issuer PDFs, captured source pages and contextual/news material. The [yfinance project](https://github.com/ranaroussi/yfinance#legal-stuff) distinguishes its software license from Yahoo data permissions; public availability does not establish redistribution rights. Preserve source URLs and rights references. Review applicable provider/issuer/official-source conditions and institutional permissions before distributing raw or derived files. There are no genuine speech transcripts to redistribute. This phase performed only a private local relocation test, not publication or submission packaging.
