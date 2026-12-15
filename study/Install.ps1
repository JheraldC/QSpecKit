$ErrorActionPreference='Stop'
if ($env:USERNAME -ne 'Geral') {throw 'Use Geral'}
& "$PSScriptRoot\..\kit\Deploy.ps1"
$dir='C:\QSpecExchange\client'
foreach ($name in 'listener.py','blocks.py','bridge.py','Start.ps1'){
    $src=Join-Path $PSScriptRoot $name
    $dest=Join-Path $dir $name
    if (!(Test-Path -LiteralPath $dest)) {[IO.File]::Copy($src,$dest,$false)}
    if ((Get-Item -LiteralPath $dest).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'link'}
    if ($name -eq 'bridge.py' -and (Get-FileHash $dest).Hash -eq '65D4BBE020E07384934E4863D99AED8B986544DDBF0B26BCC4B70AEF05C66046'){
        if ((Get-Acl $dest).AccessToString -ne (Get-Acl "$dir\client21.py").AccessToString) {throw 'ACL mismatch'}
        [IO.File]::WriteAllBytes($dest,[IO.File]::ReadAllBytes($src))
    }
    if ((Get-FileHash $dest).Hash -ne (Get-FileHash $src).Hash) {throw "Version mismatch $name"}
    if ((Get-Acl $dest).AccessToString -ne (Get-Acl "$dir\client21.py").AccessToString) {throw 'ACL mismatch'}
}
Write-Output 'Pilot client verified'

