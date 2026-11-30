@echo off
setlocal
REM HIMDAL - full installer. Double-click once on a new PC: installs everything and creates the desktop icons.
cd /d "%~dp0"
title HIMDAL installer
echo.
echo === HIMDAL installer ===

set "PY="
where py >nul 2>nul
if not errorlevel 1 (
  py -3 --version >nul 2>nul
  if not errorlevel 1 set "PY=py -3"
)
if not defined PY (
  where python >nul 2>nul
  if not errorlevel 1 set "PY=python"
)
if not defined PY (
  echo.
  echo Python was not found. Install Python 3.14 or newer from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH", then run install.bat again.
  pause
  exit /b 1
)
where git >nul 2>nul
if errorlevel 1 (
  echo.
  echo Git was not found. Install it from https://git-scm.com/download/win and run install.bat again.
  pause
  exit /b 1
)

echo.
echo [1/3] Downloading components, libraries and model weights.
echo       First time only: about 10 GB, it can take 20-40 minutes. Do not close this window.
%PY% scripts\launch.py --setup-only
if errorlevel 1 (
  echo.
  echo Setup did not finish. Read the messages above, fix the problem, then run install.bat again.
  echo It continues from where it stopped.
  pause
  exit /b 1
)

echo.
echo [2/3] Creating the desktop icons...
%PY% scripts\make_shortcut.py
if errorlevel 1 (
  echo.
  echo The icons could not be created. You can still start HIMDAL with start.bat.
  pause
  exit /b 1
)

echo.
echo [3/3] Installation finished. Use the HIMDAL icon on your Desktop from now on.
echo.
choice /c YN /m "Start HIMDAL now"
if errorlevel 2 goto end
call "%~dp0start.bat"
:end
pause
