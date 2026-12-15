param([Parameter(Mandatory=$true)][ValidatePattern('^(D10F18-C|B[12]-[SM][12]-[AC])$')][string]$Name)
$ErrorActionPreference='Stop'
$folder=Join-Path 'C:\QSpecExchange\mail' $Name
if (!(Test-Path -LiteralPath "$folder\done" -PathType Leaf)) {throw 'Mailbox still open'}
if ((Get-Item -LiteralPath $folder).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Unexpected link'}
if (Get-ChildItem -LiteralPath $folder -Recurse -Force -Attributes ReparsePoint) {throw 'Unexpected link'}
$account="$env:COMPUTERNAME\QSpecParticipante"
icacls.exe $folder /deny "$($account):(OI)(CI)(F)" /T /L /Q
if ($LASTEXITCODE -ne 0) {throw 'ACL change failed'}
(Get-Acl -LiteralPath $folder).AccessToString
