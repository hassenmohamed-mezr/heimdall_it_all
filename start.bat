@echo off
REM Heimdall - double-click to install (first time) and run.
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
%PY% scripts\launch.py %*
if errorlevel 1 pause
