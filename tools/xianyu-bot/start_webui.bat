@echo off
chcp 65001 >nul
setlocal
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
cd /d "%~dp0"
echo Starting Xianyu Bot Console at http://127.0.0.1:8765 ...
"D:\code\tool_box\data\cache\pdf2zh-next-venv\Scripts\python.exe" "D:\code\tool_box\tools\xianyu-bot\webui.py"
echo.
echo Exit code: %ERRORLEVEL%
pause
