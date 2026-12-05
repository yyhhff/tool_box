@echo off
chcp 65001 >nul
title WorkBuddy Multi-Account Manager
cd /d "%~dp0"

rem NOTE: keep this file ASCII-only. cmd pre-reads a buffer using the system
rem ANSI code page BEFORE chcp takes effect; non-ASCII near the top gets mangled
rem and can break the powershell calls below (TASK-0041/0044).
rem
rem TASK-0052: this script NO LONGER picks a port. The server binds its own
rem socket and writes data\cache\workbuddy-multi-account\port.json. Both cleanup
rem and the browser helper read that file, so there is no port guessing and no
rem chance of opening french-learner's page by mistake.

echo ============================================
echo   WorkBuddy Multi-Account Manager
echo   Auto check-in daily 09:00 / status watch every 5 min
echo   Close this window to stop the service
echo ============================================
echo.

set "PORT_FILE=%~dp0..\..\data\cache\workbuddy-multi-account\port.json"
set "PY=%~dp0..\..\data\cache\toolbox-venv\Scripts\python.exe"

rem === Step 1: stop stale instances of THIS tool (dedicated range 8010-8029) ===
echo [cleanup] Checking for a stale instance of this tool...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0cleanup_old_service.ps1" -PortFile "%PORT_FILE%" -PortStart 8000 -PortEnd 8029
if errorlevel 1 echo [cleanup] WARN: cleanup script failed, continuing to start anyway
echo.

rem === Step 2: project venv check (never depend on PATH python) ===
if not exist "%PY%" (
    echo [ERROR] project venv not found: %PY%
    echo [HINT] run tools\check_env.bat to see how to rebuild it
    pause
    exit /b 1
)
"%PY%" -c "import fastapi, uvicorn, sqlalchemy, apscheduler" 2>nul
if errorlevel 1 (
    echo [INFO] installing dependencies into project venv...
    "%PY%" -m pip install -r "%~dp0requirements.txt"
    echo.
)

rem === Step 3: start browser helper in background ===
rem It reads the registry, verifies /health service identity, and opens ONLY
rem this tool's panel. If verification fails it opens nothing instead of a
rem wrong page.
if defined MULTIACCT_NO_BROWSER (
    echo [browser] auto-open disabled by MULTIACCT_NO_BROWSER
) else (
    echo [browser] will open the panel once this service is verified...
    start "" /min powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0open_browser.ps1" -PortFile "%PORT_FILE%" -TimeoutSec 60
)

rem === Step 4: run the server in the foreground ===
rem Absolute path makes the process identifiable by cleanup_old_service.ps1.
echo [start] launching server (port chosen by server, see port.json) ...
"%PY%" "%~dp0server.py"
pause
exit /b 0
