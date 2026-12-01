# MacBook Air M1 presentation setup

Native macOS execution is NOT TESTED. Windows and relocation results do not certify M1 execution. Transfer BIST_Intelligence_Mac_Presentation.zip privately to your own Mac; do not upload this cache to Teams or distribute it. Extract the archive completely to a writable folder. Keep its relative paths intact.

In a native Terminal (not Rosetta), substitute the actual extracted location:

```bash
cd "$HOME/Downloads/BIST_Intelligence_Mac_Presentation"
python3 --version
uname -m
python3.12 --version
python3.12 -c "import platform; print(platform.machine())"
chmod +x SETUP_MAC.command START_MAC.command
./SETUP_MAC.command
./START_MAC.command
```

Both architecture checks should report arm64. Install native Python3.12 if missing. The [Python macOS releases page](https://www.python.org/downloads/macos/) provides a3.12.10 universal2 installer; run its arm64 interpreter. If you already use native Homebrew, its python@3.12 package is another option. Do not copy the Windows .venv. For an explicit interpreter path:

```bash
BIST_PYTHON="/opt/homebrew/bin/python3.12" ./SETUP_MAC.command
```

Setup creates .venv-mac and installs pinned packages; it requires internet and may take several minutes. Normal start uses that environment and local cache, opens localhost:8501, and downloads neither market data nor models. Keep Terminal open; Ctrl+C stops the app. If8501 is occupied, use ./START_MAC.command --port8502 with a space: `./START_MAC.command --port 8502`. Check without serving: `./START_MAC.command --check`.

The archive contains no .env, API key, venv or model binaries. Default mode is offline. No Ollama installation is required for research charts, deterministic queries, human review or recorded replay. Optional local AI: install native Ollama through its official distribution yourself, start it and use an already installed compatible model. No automatic model download is part of setup. Create a private ignored .env using .env.example; set MACROSWING_PROVIDER=ollama and MACROSWING_MODEL to the installed model. See docs/agent_provider_setup.md for exact endpoint/settings.

Optional remote API: use MACROSWING_PROVIDER=openai, approved model/base URL and a private API key. Remote live execution is unverified; paid requests require your explicit authorization before enabling MACROSWING_ALLOW_PAID=true. Never insert a real key into any report or archive.

## Actual native smoke checklist

- [ ] Setup succeeds with native Python3.12/arm64; record macOS/Python versions.
- [ ] Application starts; Dashboard shows101,877 observations and8,208 results, zero supported.
- [ ] ASELS Stock Explorer and technical charts load.
- [ ] Pattern Discovery60-session selection and sample statuses work.
- [ ] Cached ASELS Bollinger test/baseline backtest displays curves and20 trades.
- [ ] New offline60-session research reaches HUMAN_REVIEW with actual MCP calls.
- [ ] THYAO quarterly/disclosure data and macro views load.
- [ ] Dashboard classroom cases and final SQLite case replay without inference.
- [ ] Your genuine human review saves with your actual identity/reason.
- [ ] CCOLA remains blocked.
- [ ] No Windows path/import/subprocess errors; visually inspect table/chart sizing.

If a check fails, preserve the error and do not silently change numerical-library pins. Use the report/offline recorded evidence as the backup presentation. Source-only submission is intentionally limited without authorized datasets. See DATA_ACCESS_AND_RIGHTS.md. Report regeneration is a development operation; the delivered PDF needs no report-generation dependencies on the Mac.
