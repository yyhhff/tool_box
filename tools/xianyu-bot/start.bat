@echo off
chcp 65001 >nul
setlocal
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
set GOOFISH_NO_CHROME_BOOTSTRAP=1
set NODE_OPTIONS=--max-old-space-size=128
cd /d "%~dp0"
echo Starting Xianyu bot...
"D:\code\tool_box\data\cache\pdf2zh-next-venv\Scripts\python.exe" "D:\code\tool_box\tools\xianyu-bot\bot.py"
echo.
echo Exit code: %ERRORLEVEL%
pause
