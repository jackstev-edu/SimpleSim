@echo off
rem SimpleSim (Windows): double-click this file. The first run sets everything up inside this folder.
cd /d "%~dp0"
if not exist "deploy\local\start.ps1" (
  echo Please unzip the SimpleSim folder first: right-click the zip file, choose Extract All,
  echo then double-click this file inside the unzipped folder.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "deploy\local\start.ps1" %*
if errorlevel 1 pause
