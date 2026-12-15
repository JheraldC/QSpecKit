$ErrorActionPreference='Stop'
$py=Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $py)) {throw 'Run install.ps1 first'}
$target=if ($args[0] -eq 'study') {'kit\study22.py'} else {'kit\app.py'}
$tail=@($args)
if ($args[0] -eq 'study') { $tail=@($args | Select-Object -Skip 1) }
& $py -IB -X utf8 (Join-Path $PSScriptRoot $target) @tail
if ($LASTEXITCODE) {throw "QSpecKit failed ($LASTEXITCODE)"}
