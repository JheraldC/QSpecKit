Set-Location (Split-Path $PSScriptRoot -Parent)
$ErrorActionPreference='Stop'
$dest='C:\QSpecExchange\client\client15.py'
if(Test-Path -LiteralPath $dest){throw 'Already exists'}
if((Get-Item C:\QSpecExchange\client).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Unexpected link'}
[IO.File]::Copy((Resolve-Path .\tools\client15.py).Path,$dest,$false)
if((Get-FileHash $dest).Hash -ne (Get-FileHash .\tools\client15.py).Hash){throw 'hash'}
(Get-Acl $dest).AccessToString
