# Run as Geral while the participant is idle. Never create or change ACLs.
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$client = 'C:\QSpecExchange\client'
$old = @{
 'client.py'='2bb3595942f3f89da6b087c9b7349fcf8b6c38d608d4cfa3f1b5641edfa2e70f'
 'usage.py'='fd7bcbb2862b8a202239fcb06a2c56f3d5e7780c78235858a299fce6ef3b6abd'
}
function Get-NormalizedHash([string]$file) {
 $sha=[Security.Cryptography.SHA256]::Create()
 try {
  $bytes=[Text.Encoding]::UTF8.GetBytes([IO.File]::ReadAllText($file).Replace("`r`n","`n"))
  return [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-','')
 } finally { $sha.Dispose() }
}
$acl=@{}
$backup=@{}
foreach($path in @('C:\QSpecExchange',$client,"$client\client.py","$client\usage.py")){
 if((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint){throw "Unexpected link $path"}
 $acl[$path]=(Get-Acl -LiteralPath $path).Sddl
}
foreach($name in $old.Keys){
 $dest=Join-Path $client $name
 $src=Join-Path $root "experiments\$name"
 if((Get-NormalizedHash $dest) -notin @($old[$name],(Get-NormalizedHash $src))){throw "Unknown client $name"}
 $backup[$dest]=[IO.File]::ReadAllBytes($dest)
}
$changed=@()
try {
 foreach($name in $old.Keys){
  $dest=Join-Path $client $name
  $src=Join-Path $root "experiments\$name"
  if((Get-FileHash $src).Hash -ne (Get-FileHash $dest).Hash){
   $changed+=$dest
   [IO.File]::WriteAllBytes($dest,[IO.File]::ReadAllBytes($src))
  }
  if((Get-FileHash $src).Hash -ne (Get-FileHash $dest).Hash){throw "Hash mismatch $name"}
  Get-FileHash $dest
 }
 foreach($path in $acl.Keys){
  if((Get-Acl -LiteralPath $path).Sddl -ne $acl[$path]){throw "ACL changed $path"}
 }
 Write-Output 'Client verified. ACL unchanged.'
} catch {
 foreach($dest in $changed){[IO.File]::WriteAllBytes($dest,$backup[$dest])}
 throw
}
