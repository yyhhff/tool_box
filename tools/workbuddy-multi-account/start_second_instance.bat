@echo off
chcp 65001 >nul
setlocal
title WorkBuddy Second Instance (different account)
cd /d "%~dp0"

rem NOTE: keep this file ASCII-only. cmd pre-reads a buffer using the system
rem ANSI code page BEFORE chcp takes effect (TASK-0041/0044).

rem ============================================================
rem  Launch a SECOND WorkBuddy window logged into a DIFFERENT account.
rem
rem  Mechanism (5.13.1 bundle reverse-engineered, TASK-0153):
rem  - singleton lock has no custom key -> keyed by userData dir, so a
rem    separate configDir gives a separate lock (real second instance).
rem  - userData = WORKBUDDY_USER_DATA_DIR || join(configDir,"app")
rem    configDir = WORKBUDDY_CONFIG_DIR || CODEBUDDY_CONFIG_DIR || ~/.workbuddy
rem    NOTE: CLI --user-data-dir is overwritten by setPath, so use the env var.
rem  - auth file = join(configDir,"auth","<auth-id>.info"), workbuddy.db and
rem    clipboard-images also live under configDir -> fully isolated.
rem  - a single instance can only hold ONE session (switchAccount overwrites),
rem    so two accounts REQUIRE two processes with two configDirs.
rem
rem  Usage: double-click to launch; or run with --dry-run to check only.
rem ============================================================

rem === Step 1: isolated configDir for the second instance ===
for %%P in ("%~dp0..\..\data\cache\workbuddy-second-config") do set "SECOND_CONFIG_DIR=%%~fP"
set "WORKBUDDY_CONFIG_DIR=%SECOND_CONFIG_DIR%"

rem === Step 2: locate the real Electron binary (not the top-level shell) ===
rem The top-level WorkBuddy.exe is a bootstrap shell that forwards to a running
rem instance; the real binary lives in versions\<ver>\WorkBuddy-app.exe.
set "WB_ROOT=G:\WorkBuddy"
if defined WORKBUDDY_APP_EXE (
    set "APP_EXE=%WORKBUDDY_APP_EXE%"
) else (
    set "APP_EXE="
    for /f "delims=" %%V in ('dir /b /ad /o-d "%WB_ROOT%\versions" 2^>nul') do (
        if not defined APP_EXE set "APP_EXE=%WB_ROOT%\versions\%%V\WorkBuddy-app.exe"
    )
)
if not defined APP_EXE (
    echo [ERROR] no WorkBuddy-app.exe found under %WB_ROOT%\versions
    echo [HINT] set WORKBUDDY_APP_EXE to the full path of WorkBuddy-app.exe
    pause
    exit /b 1
)
if not exist "%APP_EXE%" (
    echo [ERROR] app binary not found: %APP_EXE%
    pause
    exit /b 1
)

rem === Step 3: clean env inherited from the WorkBuddy IDE terminal ===
rem These carry MCP bearer tokens / IPC pipes / session / auth path bound to
rem the FIRST account. The second instance must NOT see them (cross-account
rem contamination = top risk). `set "VAR="` removes the variable.
set "CODEBUDDY_MCP_CONFIG="
set "CODEBUDDY_DOCUMENT_IPC_ADDRESS="
set "CODEBUDDY_SESSION_ID="
set "CODEBUDDY_CONVERSATION_MESSAGE_ID="
set "CODEBUDDY_AUTH_FILE_PATH="
set "WORKBUDDY_STARTUP_PID="
set "PAC="

echo ============================================
echo   WorkBuddy Second Instance
echo ============================================
echo [config] WORKBUDDY_CONFIG_DIR = %WORKBUDDY_CONFIG_DIR%
echo [app]    binary = %APP_EXE%
echo [env]    cleared inherited MCP / IPC / session / auth vars
echo [note]   log into the OTHER account in the new window
echo.

if /i "%~1"=="--dry-run" (
    echo [dry-run] checks only, no process started.
    exit /b 0
)

echo [start] launching second WorkBuddy window...
start "" "%APP_EXE%"
echo [done] a new window should appear. Log in with the other account.
echo [warn] do NOT use the multi-account tool's switch/restart while dual-running:
echo        stop_client() kills ALL WorkBuddy-app.exe processes, including this one.
pause
exit /b 0
