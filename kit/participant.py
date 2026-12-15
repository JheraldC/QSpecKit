"""Public client only. One clean process per mailbox. No private imports."""
import os,sys,time,json,re,subprocess,shutil,secrets
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'tools')]
import client21 as c
from client21 import mx,ensure
COMMAND=c.ROOT/'client'/'r22.json'
MAIL=c.ROOT/'mail'
def cxpath():
    exe=shutil.which('codex.exe') or next((Path.home()/'AppData/Local/Microsoft/WinGet/Packages').glob('OpenAI.Codex*/codex-x86_64-pc-windows-msvc.exe'),None) or shutil.which('codex.cmd')
    ensure(exe,'Codex CLI not found')
    return str(exe)

def check_auth(cx):
    r=mx.original(cx,['login','status'],HERE,20)
    ensure(not r.returncode and b'logged in using chatgpt' in (r.stdout+r.stderr).lower(),'Use ChatGPT login')
    ensure(mx.original(cx,['--version'],HERE,20).stdout.strip()==b'codex-cli 0.174.0','CLI mismatch')

def one(folder,cx,official=True):
    ensure(folder.resolve()==folder and not any((folder/f).exists() for f in ('done','a1.json','.git')),'fresh mailbox')
    if folder.name.endswith('-A'):
        ensure(not any((folder/f).exists() for f in ('.agents','CONSTITUTION.md','AGENTS.md')),'guides in A')
    subprocess.run(['git','-C',str(folder),'init','-q'],check=True)
    mx.check_cli(cx,folder)
    verified=[]
    def invoke(*args,**kwargs):
        r=c.invoke(*args,**kwargs)
        if r.returncode:
            buf=(r.stderr+r.stdout).lower()
            raise SystemExit('QUOTA' if any(x in buf for x in (b'quota',b'usage limit',b'429',b'rate_limit')) else 'CLI_ERROR')
        if args[1][0]=='exec':
            events=[json.loads(l) for l in r.stdout.splitlines() if l.startswith(b'{')]
            tid=next(e['thread_id'] for e in events if e.get('type')=='thread.started')
            digest=c.hashlib.sha256(tid.encode()).hexdigest()
            count=c.context(c.rollout(digest),True)
            ensure(count==len(verified)+1 and (not verified or verified[-1]==digest),'session continuity')
            verified.append(digest)
            # Record only the effective model from the verified rollout. No local paths or credentials.
            ensure(all(e.get('model') in (None,c.MODEL) for e in events),'conflicting CLI model')
            start=next(e for e in events if e.get('type')=='thread.started')
            start['model']=c.MODEL
            r.stdout=b'\n'.join(json.dumps(e).encode() for e in events)
        return r
    mx.client.call=invoke
    sys.argv=[sys.argv[0],str(folder),cx]
    mx.client.main()

def signal(nonce,state):
    tmp=MAIL/(secrets.token_hex(16)+'.tmp')
    with tmp.open('x') as f:json.dump(dict(nonce=nonce,state=state),f)
    tmp.replace(MAIL/('ack-'+nonce+'.json'))

def serve(cx):
    ensure(os.getenv('USERNAME','').lower()=='qspecparticipante','Participant only')
    import ctypes
    ensure(not ctypes.windll.shell32.IsUserAnAdmin(),'Standard token required')
    import msvcrt
    with (Path.home()/'qspec-r22.lock').open('a+b') as lock:
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        prior=json.loads(COMMAND.read_bytes()) if COMMAND.exists() else {}
        prev=prior.get('nonce') if prior.get('name')=='END' else None
        print('LISTENING R22',flush=True)
        while True:
            time.sleep(.4)
            if not COMMAND.exists():continue
            data=json.loads(COMMAND.read_bytes())
            nonce,name=data['nonce'],data['name']
            ensure(re.fullmatch('[a-f0-9]{32}',nonce),'nonce')
            if prev==nonce:continue
            prev=nonce
            if name=='END':return
            ensure(re.fullmatch('R22-'+c.NAME,name),'id')
            box=MAIL/name
            try:
                if box.exists() and (MAIL/('ack-'+nonce+'.json')).exists():
                    continue
                ensure(not box.exists(),'old mailbox')
                c.preflight(cx)
                signal(nonce,'READY')
                while not (box/'q1.json').exists():
                    if not COMMAND.exists() or json.loads(COMMAND.read_bytes())['nonce']!=nonce:return
                    if time.time()-(MAIL/('ack-'+nonce+'.json')).stat().st_mtime>5:signal(nonce,'READY')
                    time.sleep(.15)
                signal(nonce,'ACTIVE')
                r=subprocess.run([sys.executable,'-IB',__file__,'child',name,cx],timeout=510,capture_output=True)
                if r.returncode:
                    signal(nonce,'QUOTA' if b'QUOTA' in r.stderr else 'INCIDENT')
                    print('STOP',name,'check CLI, authentication, model and permissions',flush=True)
                    return
                ensure((box/'done').exists(),'no closure')
                signal(nonce,'CLOSED')
            except BaseException:
                signal(nonce,'INCIDENT')
                raise

if __name__=='__main__':
    if sys.argv[1]=='child':
        import ctypes
        ensure(not ctypes.windll.shell32.IsUserAnAdmin(),'Standard token required')
        name,cx=sys.argv[2:]
        ensure(re.fullmatch('R22-'+c.NAME,name) and os.getenv('USERNAME','').lower()=='qspecparticipante','identity')
        one(MAIL/name,cx)
    elif sys.argv[1]=='serve':serve(sys.argv[2] if len(sys.argv)>2 else cxpath())
    elif sys.argv[1]=='check':c.preflight(sys.argv[2] if len(sys.argv)>2 else cxpath())
    elif sys.argv[1]=='local':one(Path(sys.argv[2]),sys.argv[3],False)
    else:raise SystemExit('check | serve')
