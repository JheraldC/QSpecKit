param([Parameter(Mandatory=$true)][ValidatePattern('^R22-B[12]-[SM][12]-[AC]$')][string]$Name)
$ErrorActionPreference='Stop'
$dir=Join-Path 'C:\QSpecExchange\mail' $Name
if (!(Test-Path -LiteralPath "$dir\done" -PathType Leaf)){throw 'missing closure'}
if ((Get-Item $dir).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'link'}
if (Get-ChildItem -LiteralPath $dir -Recurse -Force -Attributes ReparsePoint){throw 'link'}
icacls.exe $dir /deny "$env:COMPUTERNAME\QSpecParticipante:(OI)(CI)(F)" /T /L /Q
if ($LASTEXITCODE -ne 0){throw 'ACL error'}
