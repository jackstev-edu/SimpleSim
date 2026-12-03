#!/bin/sh
# SimpleSim (macOS and Linux): double-click this file, or run: sh "Launch SimpleSim GUI.command"
# First run: puts its own Python 3.12 and the pinned packages in the .simplesim folder and fetches the trained models.
# Later runs: start the app at once. Nothing is installed outside this folder and no password is asked for.

cd "$(dirname "$0")" || exit 1
BOX="$PWD/.simplesim"
UV="$BOX/uv/uv"
PY="$BOX/venv/bin/python"
export UV_CACHE_DIR="$BOX/cache" UV_PYTHON_INSTALL_DIR="$BOX/python"

stop_with_help() {
  echo
  echo "SETUP DID NOT FINISH ($1)."
  echo "1. Check that you are connected to the internet."
  echo "2. Open the launcher again. It continues where it stopped."
  echo "3. Still stuck? See 'If the launcher fails' in README.md."
  exit 1
}

# Optional chat key: asked for until one is saved. It is typed hidden and kept only in this folder.
SAVED=""
[ -f openai_key.txt ] && SAVED="$(tr -d '[:space:]' < openai_key.txt)"
if [ -z "$OPENAI_API_KEY" ] && [ -z "$SAVED" ] && [ -t 0 ]; then
  echo "The chat needs an OpenAI key. Nothing shows on screen while you paste; that is normal."
  printf "Paste an OpenAI key to turn on the chat, or press Enter to skip: "
  trap 'stty echo 2>/dev/null; exit 130' INT TERM  # Ctrl+C must not leave the terminal with echo off
  stty -echo 2>/dev/null
  IFS= read -r KEY
  stty echo 2>/dev/null
  trap - INT TERM
  echo
  KEY="$(printf '%s' "$KEY" | tr -d '[:space:]')"
  if [ -n "$KEY" ]; then
    (umask 077; printf '%s\n' "$KEY" > openai_key.txt)  # gitignored; the launcher reads it below
    echo "Key saved in openai_key.txt in this folder."
  fi
  unset KEY
  echo
fi
unset SAVED

if [ ! -f "$BOX/ready" ]; then
  echo "SimpleSim: first-time setup. This happens once and takes about 5 minutes."
  echo "You do not need to do anything. Everything is saved inside this folder."
  echo
  mkdir -p "$BOX"

  if [ ! -x "$UV" ]; then
    echo "Step 1 of 3: getting the installer (a few seconds)..."
    # UV_UNMANAGED_INSTALL keeps uv in this folder and leaves the shell profile alone
    curl -LsSf https://astral.sh/uv/0.12.5/install.sh | env UV_UNMANAGED_INSTALL="$BOX/uv" sh || stop_with_help "step 1, the installer download"
    [ -x "$UV" ] || stop_with_help "step 1, the installer download"
  fi

  echo "Step 2 of 3: getting Python and the packages (a few minutes)..."
  if [ ! -x "$PY" ]; then
    "$UV" venv --quiet --python 3.12 --python-preference only-managed "$BOX/venv" || stop_with_help "step 2, Python"
  fi
  # wheels only, so no compiler is needed
  "$UV" pip install --only-binary :all: --python "$PY" -r requirements-demo.txt || stop_with_help "step 2, the packages"

  echo "Step 3 of 3: getting the trained prediction models (about a minute)..."
  "$PY" deploy/local/fetch_models.py  # hash-checked download; never fails the setup
  # Loads each model once. A model that could not be downloaded is trained here instead.
  "$PY" -c "from src.models.datasets import FAMILY_DIRS; from src.models.gp import trained_gp; [trained_gp(f) for f in FAMILY_DIRS]" \
    || stop_with_help "step 3, the models"

  date > "$BOX/ready"
  echo "Setup finished."
  echo
fi

# The saved key is a one-line file next to the launcher, never committed (see .gitignore).
if [ -z "$OPENAI_API_KEY" ] && [ -s openai_key.txt ]; then
  OPENAI_API_KEY="$(tr -d '[:space:]' < openai_key.txt)"
  export OPENAI_API_KEY
fi
if [ -n "$OPENAI_API_KEY" ]; then echo "Chat assistant: on."; else echo "Chat assistant: off (no OpenAI key). Everything else works."; fi

echo "Starting SimpleSim. Your browser opens by itself."
echo "Keep this window open while you use the app. To stop the app, close this window."
echo
exec "$PY" launch_gui.py "$@"
