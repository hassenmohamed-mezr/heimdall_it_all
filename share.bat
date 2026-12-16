@echo off
REM Heimdall - public HTTPS link for a demo (needs the login lines in .env).
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
%PY% scripts\share.py
pause
