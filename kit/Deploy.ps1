$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$dir='C:\QSpecExchange\client'
if ((Get-Item -LiteralPath $dir).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'link'}
foreach($rel in 'kit\participant.py','tools\client21.py','tools\client16.py','experiments\client.py','experiments\usage.py','tests\permissions13.py'){
  $src=Join-Path $root $rel
  $dest=Join-Path $dir (Split-Path $rel -Leaf)
  if (!(Test-Path -LiteralPath $dest)) {[IO.File]::Copy($src,$dest,$false)}
  if ((Get-Item -LiteralPath $dest).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'link'}
  if ((Get-FileHash $dest).Hash -ne (Get-FileHash $src).Hash) {throw "Hash mismatch $dest"}
  if ((Get-Acl $dest).AccessToString -ne (Get-Acl "$dir\client21.py").AccessToString) {throw 'ACL mismatch'}
}
Write-Output 'Public client verified'
