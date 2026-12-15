$ErrorActionPreference='Stop'
$dir='C:\QSpecExchange\client'
$dest=Join-Path $dir 'client21.py'
$src=Join-Path $PSScriptRoot 'client21.py'
if ((Get-Item $dir).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Unexpected link'}
if (!(Test-Path -LiteralPath $dest)) { [IO.File]::Copy($src,$dest,$false) }
if ((Get-Item $dest).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Unexpected link'}
if ((Get-FileHash $dest).Hash -ne (Get-FileHash $src).Hash) {throw 'Client hash mismatch'}
if ((Get-Acl $dest).AccessToString -ne (Get-Acl "$dir\client18.py").AccessToString) {throw 'Unexpected client permissions'}
Write-Output 'Client21 verified. ACL matches client18.'
