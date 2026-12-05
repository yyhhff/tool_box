@echo off
chcp 65001 >nul
setlocal
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
cd /d "%~dp0..\.."
set "PY=%~dp0..\..\data\cache\toolbox-venv\Scripts\python.exe"
echo ================================================
echo  Game Video Kit - Mobile Upload Server
echo  Phone + PC on the same WiFi, then open the
echo  URL printed below in the phone browser.
echo ================================================
echo.
if not exist "%PY%" (
    echo [ERROR] project venv not found: %PY%
    echo [HINT] run tools\check_env.bat to see how to rebuild it
    pause
    exit /b 1
)
"%PY%" "tools\game-video-kit\main.py" serve
echo.
echo Exit code: %ERRORLEVEL%
pause
