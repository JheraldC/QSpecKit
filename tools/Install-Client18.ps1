$ErrorActionPreference = 'Stop'
$target = 'C:\QSpecExchange\client'
$dest = Join-Path $target 'client18.py'
$source = Join-Path $PSScriptRoot 'client18.py'
if ((Get-Item $target).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Unexpected link'}
if (!(Test-Path -LiteralPath $dest)) {
    [IO.File]::Copy($source, $dest, $false)
}
if ((Get-Item $dest).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Unexpected link'}
if ((Get-FileHash $dest).Hash -ne (Get-FileHash $source).Hash) {throw 'Hash mismatch'}
if ((Get-Acl $dest).AccessToString -ne (Get-Acl "$target\client17.py").AccessToString) {throw 'ACL mismatch'}
Write-Output 'Client18 verified. ACL matches client17.'
