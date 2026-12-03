#!/bin/bash
# SimpleSim user test (macOS). Run in Terminal:  bash start.sh
# First run: installs uv, Python 3.12 and the packages (a few minutes). Later runs: opens the app at once.

cd "$(dirname "$0")" || exit 1
trap 'echo; echo "SETUP OR START FAILED. Please copy ALL the text in this window and send it to Yunus."; exit 1' ERR
set -e

export PATH="$HOME/.local/bin:$PATH"
if ! command -v uv >/dev/null 2>&1; then
  echo "Step 1/3: installing uv, a small Python installer (one time)..."
  curl -LsSf https://astral.sh/uv/0.12.5/install.sh | sh
fi

if [ ! -x app/.venv/bin/python ]; then
  echo "Step 2/3: installing Python 3.12 and the packages (one time, a few minutes)..."
  uv venv --python 3.12 --python-preference only-managed app/.venv
  uv pip install --only-binary :all: --python app/.venv/bin/python -r requirements-test.txt  # wheels only: no compiler needed
fi

if [ ! -f app/.models-ready ]; then
  echo "Step 2b/3: training the prediction models (one time, up to 10 minutes)..."
  (cd app && .venv/bin/python -c "from src.models.datasets import FAMILY_DIRS; from src.models.gp import trained_gp; [trained_gp(f) for f in FAMILY_DIRS]")  # cached on disk, so the tasks don't wait for it
  touch app/.models-ready
fi

if [ ! -s api_key.txt ]; then
  echo "api_key.txt is missing or empty."
  false
fi
export OPENAI_API_KEY="$(tr -d '[:space:]' < api_key.txt)"
export SIMPLESIM_MODE=debug               # gpt-6-luna
export SIMPLESIM_SESSION_BUDGET_USD=1.00  # the app stops the assistant at $1 per start

echo "Step 3/3: starting the app. Your browser opens by itself."
echo "Leave this window open while you test. To quit the app: click this window, then press Control + C."
cd app
trap - ERR
.venv/bin/python launch_gui.py || echo "THE APP STOPPED WITH AN ERROR. Please copy ALL the text in this window and send it to Yunus."
