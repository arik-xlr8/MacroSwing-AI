@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Native environment missing. Run SETUP_WINDOWS.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m macroswing.presentation.launch %*
if errorlevel 1 (
  echo Launch failed. See the message above and docs\ui_setup.md.
  pause
  exit /b 1
)
