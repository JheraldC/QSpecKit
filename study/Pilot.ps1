$ErrorActionPreference='Stop'
& "$PSScriptRoot\Install.ps1"
$py=(Resolve-Path "$PSScriptRoot\..\..\poc312\.venv\Scripts\python.exe").Path
& $py -IB "$PSScriptRoot\run.py" pilot
if ($LASTEXITCODE) {throw 'Pilot stopped. Check current mailbox and incident before retrying.'}

