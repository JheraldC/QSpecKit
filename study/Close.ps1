param([Parameter(Mandatory=$true)][ValidatePattern('^(P[0-9a-f]{8}|S[0-9a-f]{8}-B[123])-(8|12|16|20|24)-[BM]-[AC]$')][string]$Name)
$ErrorActionPreference='Stop'
$dir=Join-Path 'C:\QSpecExchange\mail' $Name
if (!(Test-Path -LiteralPath "$dir\done" -PathType Leaf)){throw 'missing closure'}
if ((Get-Item $dir).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'link'}
if (Get-ChildItem -LiteralPath $dir -Recurse -Force -Attributes ReparsePoint){throw 'link'}
icacls.exe $dir /deny "$env:COMPUTERNAME\QSpecParticipante:(OI)(CI)(F)" /T /L /Q
if ($LASTEXITCODE -ne 0){throw 'ACL error'}

