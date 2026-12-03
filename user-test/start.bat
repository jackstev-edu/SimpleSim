@echo off
rem SimpleSim user test (Windows). Double-click this file.
rem First run: installs uv, Python 3.12 and the packages (a few minutes). Later runs: opens the app at once.
cd /d "%~dp0"
set "PATH=%USERPROFILE%\.local\bin;%PATH%"

where uv >nul 2>nul
if errorlevel 1 (
  echo Step 1/3: installing uv, a small Python installer ^(one time^)...
  powershell -NoProfile -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/0.12.5/install.ps1 | iex" || goto failed
)

if not exist "app\.venv\Scripts\python.exe" (
  echo Step 2/3: installing Python 3.12 and the packages ^(one time, a few minutes^)...
  uv venv --python 3.12 --python-preference only-managed app\.venv || goto failed
  rem wheels only: no compiler needed
  uv pip install --only-binary :all: --python app\.venv\Scripts\python.exe -r requirements-test.txt || goto failed
)

rem cached on disk, so the tasks don't wait for it
if not exist "app\.models-ready" (
  echo Step 2b/3: training the prediction models ^(one time, up to 10 minutes^)...
  pushd app
  .venv\Scripts\python.exe -c "from src.models.datasets import FAMILY_DIRS; from src.models.gp import trained_gp; [trained_gp(f) for f in FAMILY_DIRS]" || (popd & goto failed)
  popd
  type nul > app\.models-ready
)

set "OPENAI_API_KEY="
for /f "usebackq delims=" %%k in (`powershell -NoProfile -c "(Get-Content api_key.txt -Raw).Trim()"`) do set "OPENAI_API_KEY=%%k"
if "%OPENAI_API_KEY%"=="" (
  echo api_key.txt is missing or empty.
  goto failed
)
rem gpt-6-luna, and the app stops the assistant at $1 per start
set SIMPLESIM_MODE=debug
set SIMPLESIM_SESSION_BUDGET_USD=1.00

echo Step 3/3: starting the app. Your browser opens by itself.
echo Leave this window open while you test. To quit the app: click this window, then press Control + C.
cd app
.venv\Scripts\python.exe launch_gui.py
if errorlevel 1 echo THE APP STOPPED WITH AN ERROR. Please copy ALL the text in this window and send it to Yunus.
pause
exit /b

:failed
echo.
echo SETUP OR START FAILED. Please copy ALL the text in this window and send it to Yunus.
pause
exit /b 1
