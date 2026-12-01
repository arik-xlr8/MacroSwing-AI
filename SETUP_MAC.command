#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
trap 'echo "Setup failed. Check native Python 3.12, internet access and docs/ui_setup.md. Existing data was preserved."; read -r -p "Press Return to close. "' ERR
if [ "$(uname -m)" != "arm64" ]; then
  echo "This delivery targets a native Apple Silicon Terminal (arm64). Disable Rosetta for Terminal."
  exit 1
fi
PYTHON_BIN="${BIST_PYTHON:-python3.12}"
"$PYTHON_BIN" -c 'import platform,sys; assert sys.version_info[:2] == (3,12); assert platform.machine() == "arm64", "Native arm64 Python required"'
if [ ! -x ".venv-mac/bin/python" ]; then
  "$PYTHON_BIN" -m venv .venv-mac
fi
.venv-mac/bin/python -m pip --isolated install --index-url https://pypi.org/simple -r requirements-ui-lock.txt
.venv-mac/bin/python -m pip --isolated install --index-url https://pypi.org/simple --no-deps -e .
.venv-mac/bin/python -m macroswing.presentation.launch --check
echo "Setup complete. Double-click START_MAC.command. No model or market data was downloaded."
read -r -p "Press Return to close. "
