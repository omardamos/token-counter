@echo off
setlocal
cd /d "%~dp0"
set "PY=%USERPROFILE%\anaconda3\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" tokens.py --remove-daily
if errorlevel 1 (
  echo.
  echo Something went wrong. Copy the text above and send it to Claude.
  pause
)
if not errorlevel 1 pause
