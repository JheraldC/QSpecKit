param([Parameter(Mandatory=$true)][ValidateSet('D10-A','D10-C','D10F-A','D10F-C')][string]$Id,
      [Parameter(Mandatory=$true)][string]$Model)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$py=(Resolve-Path "$root\..\poc312\.venv\Scripts\python.exe").Path
$box="C:\QSpecExchange\mail\$Id"
if($Model.Trim() -in @('','ND') -or $Model -match '\s'){throw 'Enter exact model ID'}
if((Test-Path $box) -or (Test-Path "$root\work\$Id")){throw 'Existing run. Do not overwrite.'}
if(!(Test-Path 'C:\QSpecExchange\mail' -PathType Container)){throw 'Missing exchange'}
foreach($file in 'client.py','usage.py'){
 if((Get-FileHash "$root\experiments\$file").Hash -ne (Get-FileHash "C:\QSpecExchange\client\$file").Hash){throw 'Client mismatch'}
}
& $py -IB "$root\experiments\study.py" check
if($LASTEXITCODE){throw 'Plan failed'}
$params=@($Id.Substring($Id.Length-1),$box,$Model)
if($Id.StartsWith('D10F-')){$params+='--fault'}
& $py -IB "$root\experiments\preflight.py" @params
if($LASTEXITCODE){throw 'D10 failed'}
& $py -IB "$root\experiments\review14.py"
if($LASTEXITCODE){throw 'Review failed'}
