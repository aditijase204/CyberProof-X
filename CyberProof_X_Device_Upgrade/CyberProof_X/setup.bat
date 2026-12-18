@echo off
cd /d "%~dp0"
echo CyberProof X setup - creating isolated Python environment...
where py >nul 2>nul
if errorlevel 1 (
  python -m venv .venv
) else (
  py -3 -m venv .venv
)
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo Setup complete. Double-click run.bat.
pause
exit /b 0
:failed
echo Setup failed. Check Python and your internet connection.
pause
exit /b 1
