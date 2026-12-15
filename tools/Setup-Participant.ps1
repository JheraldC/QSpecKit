#Requires -Version 5.1
#Requires -RunAsAdministrator
$ErrorActionPreference='Stop'
$name='QSpecParticipante'
$root='C:\QSpecExchange'
$project=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$owner=(Get-Acl -LiteralPath $project).GetOwner([System.Security.Principal.SecurityIdentifier])
$judge=([System.Security.Principal.NTAccount]::new($env:COMPUTERNAME,'Geral')).Translate([System.Security.Principal.SecurityIdentifier])
if(Test-Path -LiteralPath $root){throw 'La carpeta ya existe. Revisar manualmente sin sobrescribir.'}
if(Get-LocalUser | Where-Object Name -eq $name){throw 'La cuenta ya existe. Revisar sin reutilizarla automaticamente.'}
$pass=Read-Host 'Nueva contrasena local para QSpecParticipante' -AsSecureString
try { $user=New-LocalUser -Name $name -Password $pass -Description 'QSpecKit participant' -Disabled }
finally { $pass.Dispose() }
$group=Get-LocalGroup -SID 'S-1-5-32-545'
if(-not (Get-LocalGroupMember -Group $group | Where-Object SID -eq $user.SID)){
 Add-LocalGroupMember -Group $group -Member $user
}
if(Get-LocalGroupMember -SID 'S-1-5-32-544' | Where-Object SID -eq $user.SID){throw 'Unexpected admin group membership'}
$rootDir=New-Item -ItemType Directory -Path $root
$acl=Get-Acl -LiteralPath $root
$acl.SetAccessRuleProtection($true,$false)
foreach($sid in @($judge,[System.Security.Principal.SecurityIdentifier]::new('S-1-5-18'),[System.Security.Principal.SecurityIdentifier]::new('S-1-5-32-544'))){
 $acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new($sid,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))
}
$acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new($user.SID,'ReadAndExecute','ContainerInherit,ObjectInherit','None','Allow'))
Set-Acl -LiteralPath $root -AclObject $acl
$public=New-Item -ItemType Directory -Path "$root\client"
$box=New-Item -ItemType Directory -Path "$root\mail"
$acl=Get-Acl -LiteralPath $box.FullName
$acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new($user.SID,'Modify','ContainerInherit,ObjectInherit','None','Allow'))
Set-Acl -LiteralPath $box.FullName -AclObject $acl
foreach($rel in 'experiments\client.py','experiments\usage.py','tests\permissions13.py'){
 Copy-Item -LiteralPath (Join-Path $project $rel) -Destination $public.FullName
}
Enable-LocalUser -Name $name
Get-LocalUser -Name $name | Select-Object Name,Enabled
(Get-Acl -LiteralPath $box.FullName).AccessToString
