@echo off
rem One-time setup for the course: creates .venv and installs LangGraph and the Anthropic SDK.
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo Python was not found. Install Python 3.10 or newer from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" during the install. Then run this file again.
  echo.
  pause
  exit /b 1
)

echo Creating the course environment (.venv)...
python -m venv .venv
if errorlevel 1 goto :failed

echo Installing LangGraph and the Anthropic SDK (this takes a minute)...
.venv\Scripts\python -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 goto :failed

echo.
echo All set! Open course.html in Chrome and start with "Start here".
echo.
pause
exit /b 0

:failed
echo.
echo Setup failed. Scroll up to see the error message.
echo If it mentions "ensurepip" or a path that is too long: move this folder somewhere
echo with a short path, for example C:\LangGraph, delete the .venv folder, and run setup.cmd again.
pause
exit /b 1
