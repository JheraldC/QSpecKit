"""Public participant. No imports from the research workspace."""
import sys,os,json,time,subprocess,secrets,re,ctypes,msvcrt
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import participant as p
from participant import c,ensure
CMD=HERE/'pilot.json'
PY=Path.home()/'qspec-pilot-env/Scripts/python.exe'

def bridge(cx,box,test=False):
    args=c.mx.FLAGS+['sandbox','-P','qspec','--',str(PY),'-IB',str(HERE/'bridge.py'),'test' if test else 'run']
    r=c.mx.original(cx,args,box,240)
    if test:
        ensure(not r.returncode and r.stdout.strip()==b'OK','Qiskit unavailable under MXC')
        return
    if r.returncode:return {'error':r.stderr.decode(errors='replace')[-400:]}
    return json.loads(r.stdout.splitlines()[-1])

def answer(cx,box,msg,tid,seq):
    args=['exec']+(['resume'] if tid else ['--sandbox','read-only'])
    args+=['--ignore-user-config','--skip-git-repo-check','--json','-m',c.MODEL,
           '-c','forced_login_method="chatgpt"','-c','model_provider="openai"',
           '-c','features.memories=false','-c','model_reasoning_effort="medium"']
    if tid:args.extend([*c.ensure_flags,tid])
    r=c.invoke(cx,args+['-'],box,msg['timeout'],msg['prompt'].encode())
    ensure(not r.returncode,'CLI error or quota')
    events=[json.loads(l) for l in r.stdout.splitlines() if l.startswith(b'{')]
    new=next(e['thread_id'] for e in events if e['type']=='thread.started')
    h=c.hashlib.sha256(new.encode()).hexdigest()
    ensure((not tid or tid==new) and c.context(c.rollout(h),True)==seq,'thread mismatch')
    items=[e['item'] for e in events if e['type']=='item.completed']
    texts=[i['text'] for i in items if i['type']=='agent_message']
    commands=[i['command'] for i in items if i.get('type')=='command_execution' and i.get('exit_code')==0]
    reads=[k for k in ['specify','plan','synthesize','converge'] if any(
        'quantum-'+k+'/skill.md' in cmd.lower().replace('\\','/') for cmd in commands)]
    return new,dict(model=c.MODEL,thread_hash=h,raw=c.terminal(events),reads=reads,
                    text=texts[-1] if texts else '')

def one(cx,name,nonce):
    box=p.MAIL/name
    ensure(not box.exists(),'old box')
    c.preflight(cx)
    bridge(cx,HERE,True)
    p.signal(nonce,'READY')
    end=time.monotonic()+1500
    tid=None
    seq=0
    step=1
    while time.monotonic()<end:
        if (box/'done').exists():
            p.signal(nonce,'CLOSED')
            for _ in range(300):
                try:
                    with (box/'request.md').open('rb'):pass
                except PermissionError:
                    p.signal(nonce,'DENIED')
                    return
                time.sleep(.2)
            raise SystemExit('ACL not closed')
        q=box/f'q{step}.json'
        if not q.exists():
            time.sleep(.2)
            continue
        if step==1:
            ensure(box.resolve()==box and not (box/'.git').exists(),'unsafe box')
            ensure(bool((box/'.agents').exists())==name.endswith('-C'),'wrong guides')
            subprocess.run(['git','-C',str(box),'init','-q'],check=True)
            c.mx.check_cli(cx,box)
        msg=json.loads(q.read_bytes())
        if msg.get('build'):
            try:obj=bridge(cx,box)
            except (IndexError,ValueError,subprocess.TimeoutExpired):obj={'error':'build failed'}
        else:
            seq+=1
            tid,obj=answer(cx,box,msg,tid,seq)
        tmp=box/(secrets.token_hex(10)+'.tmp')
        tmp.write_text(json.dumps(obj,allow_nan=False),'utf8')
        tmp.replace(box/f'a{step}.json')
        step+=1
    raise SystemExit('supervisor timeout')

def serve():
    ensure(os.environ['USERNAME'].lower()=='qspecparticipante' and not ctypes.windll.shell32.IsUserAnAdmin(),'standard participant only')
    cx=p.cxpath()
    with (Path.home()/'qspec-r22.lock').open('a+b') as f:
        msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        c.preflight(cx)
        bridge(cx,HERE,True)
        print('LISTENING PILOT',flush=True)
        prev=None
        while True:
            time.sleep(.4)
            if not CMD.exists():continue
            req=json.loads(CMD.read_bytes())
            name,nonce=req['name'],req['nonce']
            ensure(re.fullmatch('[0-9a-f]{32}',nonce),'nonce')
            if prev==nonce or (p.MAIL/f'ack-{nonce}.json').exists():continue
            prev=nonce
            ensure(re.fullmatch('P[0-9a-f]{8}-(8|16|24)-[BM]-[AC]',name),'pilot only')
            try:one(cx,name,nonce)
            except BaseException:
                p.signal(nonce,'INCIDENT')
                raise

if __name__=='__main__':serve()

