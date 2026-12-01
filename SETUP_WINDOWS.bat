@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv ".venv"
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import sys; assert sys.version_info[:2] == (3,12), 'Python 3.12 required'"
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip --isolated install --index-url https://pypi.org/simple -r requirements-ui-lock.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip --isolated install --index-url https://pypi.org/simple --no-deps -e .
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m macroswing.presentation.launch --check
if errorlevel 1 goto failed
echo Setup complete. Double-click START_WINDOWS.bat.
pause
exit /b 0
:failed
echo Setup failed. Install native Python 3.12 x64 with the Python launcher.
echo Check internet access for dependency installation and docs\ui_setup.md.
echo Existing research data and environment have not been deleted.
pause
exit /b 1
