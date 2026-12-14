"""Optional D10M client. Keep v14 prompts and accounting byte-for-byte."""
import sys,re,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE if (HERE/'client.py').exists() else HERE.parent/'experiments'))
import client

FLAGS=['--enable','prefer_mxc','--disable','apps','--disable','plugins','-c','approval_policy="never"',
       '-c','sandbox_mode="read-only"']
original=client.call

def optimized(cx,args,cwd,timeout,body=None):
    if args[0]=='exec':
        args=[*FLAGS,*args]
    return original(cx,args,cwd,timeout,body)

def check_cli(cx,folder):
    def run(args):
        r=original(cx,args,folder,30)
        if r.returncode:
            raise SystemExit((r.stderr or r.stdout).decode(errors='replace')[-900:])
        return r.stdout.decode(errors='replace')
    if run(['--version']).strip()!='codex-cli 0.174.0':
        raise SystemExit('Expected codex-cli 0.174.0')
    for sub in (['exec'],['exec','resume']):
        run(FLAGS+sub+['--help'])
    listing=run(FLAGS+['features','list'])
    for flag,val in [('prefer_mxc','true'),('apps','false'),('plugins','false'),('shell_tool','true')]:
        if not re.search(r'(?m)^'+flag+r'\s+.*\s+'+val+r'\s*$',listing):
            raise SystemExit('Check feature '+flag)
    print('CLI 0.174.0 | prefer_mxc on | apps off | plugins off | shell on')
    # Probe only public documents. No model or evaluator invocation.
    files=['request.md','data.json','profile.yaml','submit.schema.json']
    if folder.name.endswith('-C'):
        files+=['CONSTITUTION.md']+['.agents/skills/quantum-'+skill+'/SKILL.md'
            for skill in ('specify','plan','synthesize','converge')]
        if len(list((folder/'.agents').rglob('SKILL.md')))!=4:raise SystemExit('Expected four skills')
    if any(not (folder/p).is_file() for p in files):raise SystemExit('Missing public input')
    # Only fixed, developer-defined names. ConstrainedLanguage supports native cmdlets.
    code=("$ErrorActionPreference='Stop'; $null=Get-Content -Raw -Encoding UTF8 -LiteralPath "
          +','.join("'"+name+"'" for name in files)+"; 'READ_OK'")
    out=run(FLAGS+['sandbox','--','powershell.exe','-NoProfile','-NonInteractive','-Command',code])
    if 'READ_OK' not in out.splitlines():raise SystemExit('Sandbox read not verified')
    print('READ_OK',len(files))

if __name__=='__main__':
    if len(sys.argv)!=4:raise SystemExit('client16.py check|wait|run mailbox codex.exe')
    mode,folder,cx=sys.argv[1:]
    path=Path(folder).resolve()
    if path.parent!=Path(r'C:\QSpecExchange\mail') or path.name not in ('D10-A','D10M-A','D10M-C'):
        raise SystemExit('Unexpected mailbox')
    if mode=='wait':
        import time
        if path.exists():raise SystemExit('Expected unused mailbox')
        print('Waiting for supervisor',path.name,flush=True)
        deadline=time.monotonic()+900
        while not (path/'q1.json').is_file():
            if time.monotonic()>deadline or (path/'done').exists():raise SystemExit('No active supervisor')
            time.sleep(.25)
        subprocess.run(['git','-C',str(path),'init','-q'],check=True)
        mode='run'
    check_cli(cx,path)
    if mode=='check':sys.exit(0)
    if not (path/'q1.json').is_file():raise SystemExit('Missing supervisor request')
    if mode!='run' or path.name=='D10-A' or any((path/f).exists() for f in ('done','a1.json')):
        raise SystemExit('Fresh D10M required')
    sys.argv=[sys.argv[0],str(path),cx]
    client.call=optimized
    client.main()
