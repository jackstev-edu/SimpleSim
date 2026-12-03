# SimpleSim launcher for Windows. "Launch SimpleSim GUI.bat" starts this file.
# First run: puts its own Python 3.12 and the pinned packages in the .simplesim folder and fetches the trained models.
# Later runs: start the app at once. Nothing is installed outside this folder and no admin rights are used.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location -LiteralPath $root
$box = Join-Path $root ".simplesim"
$uv = Join-Path $box "uv\uv.exe"
$py = Join-Path $box "venv\Scripts\python.exe"
$env:UV_CACHE_DIR = Join-Path $box "cache"
$env:UV_PYTHON_INSTALL_DIR = Join-Path $box "python"

function Stop-WithHelp([string]$step) {
    Write-Host ""
    Write-Host "SETUP DID NOT FINISH ($step)." -ForegroundColor Yellow
    Write-Host "1. Check that you are connected to the internet."
    Write-Host "2. Double-click the launcher again. It continues where it stopped."
    Write-Host "3. Still stuck? See 'If the launcher fails' in README.md."
    exit 1
}

# Optional chat key: asked for until one is saved. It is typed hidden and kept only in this folder.
$keyFile = Join-Path $root "openai_key.txt"
$saved = ""
if (Test-Path -LiteralPath $keyFile) { $saved = ("" + (Get-Content -LiteralPath $keyFile -Raw)).Trim() }
if (-not $env:OPENAI_API_KEY -and -not $saved -and -not ([Console]::IsInputRedirected)) {
    Write-Host "The chat needs an OpenAI key. To paste, press Ctrl+V or right-click. The key shows as stars."
    $typed = Read-Host "Paste an OpenAI key to turn on the chat, or press Enter to skip" -AsSecureString
    $key = (New-Object System.Net.NetworkCredential("", $typed)).Password.Trim()  # plain text stays in memory only
    if ($key) {
        [IO.File]::WriteAllText($keyFile, $key)  # gitignored; the launcher reads it below
        Write-Host "Key saved in openai_key.txt in this folder."
    }
    $key = $null
    Write-Host ""
}

if (-not (Test-Path -LiteralPath (Join-Path $box "ready"))) {
    Write-Host "SimpleSim: first-time setup. This happens once and takes about 5 minutes."
    Write-Host "You do not need to do anything. Everything is saved inside this folder."
    Write-Host ""
    New-Item -ItemType Directory -Force -Path $box | Out-Null

    if (-not (Test-Path -LiteralPath $uv)) {
        Write-Host "Step 1 of 3: getting the installer (a few seconds)..."
        $env:UV_UNMANAGED_INSTALL = Join-Path $box "uv"  # keeps uv in this folder and leaves PATH alone
        $get = "[Net.ServicePointManager]::SecurityProtocol = 'Tls12'; irm https://astral.sh/uv/0.12.5/install.ps1 | iex"
        powershell -NoProfile -ExecutionPolicy Bypass -Command $get
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $uv)) { Stop-WithHelp "step 1, the installer download" }
    }

    Write-Host "Step 2 of 3: getting Python and the packages (a few minutes)..."
    if (-not (Test-Path -LiteralPath $py)) {
        & $uv venv --quiet --python 3.12 --python-preference only-managed (Join-Path $box "venv")
        if ($LASTEXITCODE -ne 0) { Stop-WithHelp "step 2, Python" }
    }
    & $uv pip install --only-binary :all: --python $py -r requirements-demo.txt  # wheels only, so no compiler is needed
    if ($LASTEXITCODE -ne 0) { Stop-WithHelp "step 2, the packages" }

    Write-Host "Step 3 of 3: getting the trained prediction models (about a minute)..."
    & $py (Join-Path $root "deploy\local\fetch_models.py")  # hash-checked download; never fails the setup
    # Loads each model once. A model that could not be downloaded is trained here instead.
    & $py -c "from src.models.datasets import FAMILY_DIRS; from src.models.gp import trained_gp; [trained_gp(f) for f in FAMILY_DIRS]"
    if ($LASTEXITCODE -ne 0) { Stop-WithHelp "step 3, the models" }

    Set-Content -LiteralPath (Join-Path $box "ready") -Value (Get-Date -Format s)
    Write-Host "Setup finished."
    Write-Host ""
}

# The saved key is a one-line file next to the launcher, never committed (see .gitignore).
if (-not $env:OPENAI_API_KEY -and (Test-Path -LiteralPath $keyFile)) {
    $key = (Get-Content -LiteralPath $keyFile -Raw).Trim()
    if ($key) { $env:OPENAI_API_KEY = $key }
}
if ($env:OPENAI_API_KEY) { Write-Host "Chat assistant: on." } else { Write-Host "Chat assistant: off (no OpenAI key). Everything else works." }

Write-Host "Starting SimpleSim. Your browser opens by itself."
Write-Host "Keep this window open while you use the app. To stop the app, close this window."
Write-Host ""
& $py launch_gui.py @args
exit $LASTEXITCODE
