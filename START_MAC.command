#!/bin/bash
set -u
cd -- "$(dirname -- "$0")" || exit 1
if [ ! -x ".venv-mac/bin/python" ]; then
  echo "Native Mac environment missing. Run SETUP_MAC.command first. Do not copy a Windows virtual environment."
  read -r -p "Press Return to close. "
  exit 1
fi
".venv-mac/bin/python" -m macroswing.presentation.launch "$@"
result=$?
if [ "$result" -ne 0 ]; then
  echo "Startup failed. See docs/ui_setup.md."
  read -r -p "Press Return to close. "
fi
exit "$result"
