$ErrorActionPreference='Stop'
if ($env:USERNAME -ne 'QSpecParticipante') {throw 'Use QSpecParticipante'}
$envDir=Join-Path $HOME 'qspec-pilot-env'
$python=Join-Path $envDir 'Scripts\python.exe'
if (!(Test-Path -LiteralPath $python)){
    py -3.12 -IB -m venv $envDir
    if ($LASTEXITCODE) {throw 'Python 3.12 venv failed'}
}
& $python -IB -c "import qiskit,qiskit_aer;assert (qiskit.__version__,qiskit_aer.__version__)==('2.6.3','0.18.4')"
if ($LASTEXITCODE) {
    & $python -IB -m pip install --only-binary=:all: qiskit==2.6.3 qiskit-aer==0.18.4
    if ($LASTEXITCODE) {throw 'Qiskit install failed'}
}
py -3.12 -IB "$PSScriptRoot\listener.py"
if ($LASTEXITCODE) {throw 'Participant stopped'}

