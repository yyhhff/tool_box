@echo off
chcp 65001 >nul
setlocal
rem ============================================================
rem  tool_box project Python environment self-check (read-only)
rem  - verifies data\cache\toolbox-venv exists and is a real venv
rem  - verifies interpreter is 3.11.x and key deps are importable
rem  - verifies pip and python point to the same environment
rem  - NEVER deletes or rebuilds anything; prints the rebuild command only
rem ============================================================
cd /d "%~dp0.."
set "PY=%~dp0..\data\cache\toolbox-venv\Scripts\python.exe"
set "PIP=%~dp0..\data\cache\toolbox-venv\Scripts\pip.exe"
set FAIL=0

echo ============================================
echo  tool_box Python environment self-check
echo ============================================
echo.

if not exist "%PY%" (
    echo [FAIL] project venv not found: %PY%
    set FAIL=1
    goto :rebuild
)
echo [PASS] venv python exists: %PY%

"%PY%" -c "import sys; assert sys.prefix != sys.base_prefix; assert sys.version_info[:2] == (3, 11)" >nul 2>nul
if errorlevel 1 (
    echo [FAIL] venv is broken or not Python 3.11
    set FAIL=1
) else (
    echo [PASS] real venv with Python 3.11
    "%PY%" -c "import sys; print('       ' + sys.version.split()[0] + ' | ' + sys.executable)"
)

"%PY%" -c "import fastapi, uvicorn, sqlalchemy, apscheduler, croniter" >nul 2>nul
if errorlevel 1 (
    echo [FAIL] key dependencies missing
    set FAIL=1
) else (
    echo [PASS] key dependencies importable
)

"%PY%" -m pip --version 2>nul | findstr /c:"toolbox-venv" >nul
if errorlevel 1 (
    echo [FAIL] python -m pip is not from the project venv
    set FAIL=1
) else (
    "%PIP%" --version 2>nul | findstr /c:"toolbox-venv" >nul
    if errorlevel 1 (
        echo [FAIL] pip.exe is not from the project venv
        set FAIL=1
    ) else (
        echo [PASS] python and pip point to the same venv
    )
)

goto :summary

:rebuild
echo.
echo [HINT] rebuild with system Python 3.11 ^(run from cmd/PowerShell, NOT WorkBuddy terminal^):
echo   "C:\Users\Karen\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.11_qbz5n2kfra8p0\python.exe" -m venv --system-site-packages "D:\code\tool_box\data\cache\toolbox-venv"

:summary
echo.
if "%FAIL%"=="1" (
    echo ===== Environment check FAILED. =====
    pause
    exit /b 1
)
echo ===== Environment check passed. =====
exit /b 0
