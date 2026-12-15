param([switch]$Offline,[string]$Cache)
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
    if ($Offline) {
        if (!$Cache) {throw 'Provide -Cache <uv cache>'}
        $env:UV_CACHE_DIR=(Resolve-Path $Cache).Path
        if (!(Test-Path .venv\Scripts\python.exe)) {uv venv --offline --python 3.12 .venv}
        uv pip install --offline --link-mode copy --python .venv\Scripts\python.exe -r requirements.txt
    } else {
        if (!(Test-Path .venv\Scripts\python.exe)) {py -3.12 -m venv .venv}
        & .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    }
    if ($LASTEXITCODE) {throw 'Installation failed'}
    & .\.venv\Scripts\python.exe -IB -c "import sys;assert sys.version_info[:2]==(3,12)"
    if ($LASTEXITCODE) {throw 'Requires Python 3.12'}
    if ($Offline) { & .\.venv\Scripts\python.exe -IB kit/bench.py }
    else { & .\.venv\Scripts\python.exe -IB kit/bench.py fetch }
    if ($LASTEXITCODE) {throw 'Dataset check failed'}
} finally {Pop-Location}
