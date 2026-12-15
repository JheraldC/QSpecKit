$ErrorActionPreference='Stop'
$src=Join-Path $PSScriptRoot 'client15.py'
$dest='C:\QSpecExchange\client\client15.py'
foreach($path in 'C:\QSpecExchange','C:\QSpecExchange\client',$dest){
 if((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Unexpected link'}
}
$hash=(Get-FileHash $src).Hash
$before=(Get-FileHash $dest).Hash
if($before -eq $hash){Write-Output 'Already verified';return}
if($before -ne '2138304B3277238B8F39ABC994E41555ECC6D7437A4B66E3897E1548A13702AE'){throw 'Unexpected version'}
$acl=(Get-Acl $dest).Sddl
$bytes=[IO.File]::ReadAllBytes($src)
$backup=[IO.File]::ReadAllBytes($dest)
$stream=[IO.File]::Open($dest,'Open','ReadWrite','None')
try {
 $stream.Write($bytes,0,$bytes.Length)
 $stream.SetLength($bytes.Length)
} catch {
 $stream.Position=0
 $stream.Write($backup,0,$backup.Length)
 $stream.SetLength($backup.Length)
 throw
} finally {$stream.Dispose()}
if((Get-FileHash $dest).Hash -ne $hash -or (Get-Acl $dest).Sddl -ne $acl){throw 'Verify hash and ACL'}
Write-Output 'Client verified. ACL unchanged.'
