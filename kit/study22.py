"""Separate R22 namespace. Never opens v21 for writing."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from runtime import *
import csv,msvcrt,shutil
from contextlib import contextmanager

ROOT22=BASE/'private'/'R22'
PLAN=ROOT22/'plan'
RUNS=ROOT22/'results'
FREEZE=ROOT22/'approval.json'
STATE=ROOT22/'status.json'
CONTROL=ROOT22/'control.json'
EX=Path(r'C:\QSpecExchange')
CMD=EX/'client'/'r22.json'
ORDER=['B'+str(i)+'-'+pair[:2]+'-'+arm for i,block in enumerate(
    ['S1AC S2CA M1CA M2AC','M2CA M1AC S2AC S1CA'],1) for pair in block.split() for arm in pair[2:]]
CLIENT=['kit/participant.py','tools/client21.py','tools/client16.py','experiments/client.py','experiments/usage.py','tests/permissions13.py']

def candidate():
    code=code_hashes()
    with __import__('tempfile').TemporaryDirectory() as t:
        tmp=Path(t)/'plan'
        files={}
        for name in ORDER:
            c=case(name.split('-')[1])
            d=tmp/name
            stage(d/'input',c,name[-1])
            dump(d/'reference.json',oracle(c))
            files[name]=dict(public=tree(d/'input'),ref=hashobj(oracle(c)))
        for name in ORDER[::2]:
            a,b=[files[name[:-1]+arm]['public'] for arm in 'AC']
            check(all(a[k]==b[k] for k in a if k!='PROMPT.md'),'shared files differ')
            check(not any('SKILL' in k for k in a) and sum('SKILL' in k for k in b)==4,'skills')
        dump(tmp/'schedule.json',ORDER)
        if not PLAN.exists():
            PLAN.parent.mkdir(parents=True,exist_ok=True)
            shutil.copytree(tmp,PLAN)
        check(tree(tmp)==tree(PLAN),'changed plan')
    data=dict(revision=22,order=ORDER,code=code,files=files,profile=PROFILE,cli='0.174.0',
              model=MODEL,effort='medium',bq=0,permission='qspec',historical=sha((BASE/'freeze.json').read_bytes()))
    fp=hashobj(data)
    if FREEZE.exists():check(read(FREEZE)==dict(approved=True,sha256=fp),'changed protocol')
    else:atomic(ROOT22/'candidate.json',data)
    print('R22',fp,'frozen',FREEZE.exists(),flush=True)
    return data,fp

def deployed():
    for rel in CLIENT:
        target=EX/'client'/Path(rel).name
        check(target.resolve()==target and target.read_bytes()==(BASE/rel).read_bytes(),rel)

def audit(fp):
    seen=set()
    rows=[]
    for name in ORDER:
        p=RUNS/name
        if not p.exists():continue
        check(name==ORDER[len(rows)],'nonconsecutive')
        d=p/'sealed'
        status=inspect_run(d,*read(p/'pin.json'))
        rec=read(d/'receipt.json')['payload']
        check(rec['summative'] and rec['arm']==name[-1] and read(d/'runtime.json')['protocol']==fp and
              read(d/'case.json')==case(name.split('-')[1]),'receipt mismatch')
        u=read(d/'usage.json')
        check(summary(u['turns'])==u,'tokens')
        ids={r.get('thread_hash') for r in u['turns']}-{None}
        check(len(ids)<=1 and seen.isdisjoint(ids),'session reuse')
        for t in u['turns']:
            if t.get('thread_hash'):
                meta=read(d/f"client-{t['seq']}.json")
                check(meta['reported_model']==MODEL and meta['thread_hash']==t['thread_hash'],'client metadata')
        seen.update(ids)
        trace=read(d/'trace.json')
        repair=any(e['event']=='REPAIR' for e in trace)
        v=d/'try1/verdict.json'
        initial=read(v)['status'] if v.exists() else ('FAIL' if repair or any(e['event']=='REJECT' for e in trace) else status)
        gap=read(d/rec['last'])['gap'] if status=='PASS' else None
        rows.append(dict(id=name,initial=initial,final=status,repair=int(repair),
                        recovered=int(status=='PASS') if repair else None,gap=gap,
                        seconds=round(rec['elapsed'],3),tokens=u['total'],incident=(p/'incident.json').exists()))
    if rows:
        with (ROOT22/'flows.csv').open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    return rows,seen

def state(**kw):
    atomic(STATE,dict(updated=time.time(),**kw))
    print(json.dumps(kw),flush=True)

def command():
    return read(CONTROL)['op'] if CONTROL.exists() else 'continue'

def gate():
    while command()=='pause':time.sleep(.5)
    return command()!='cancel'

@contextmanager
def lock():
    ROOT22.mkdir(parents=True,exist_ok=True)
    with (ROOT22/'owner.lock').open('a+b') as f:
        msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        yield

def wait_for(fn,expected,limit):
    end=time.monotonic()+limit
    while time.monotonic()<end:
        x=fn()
        if x==expected:return
        if x in ('INCIDENT','QUOTA'):raise RuntimeError(x)
        if expected=='READY' and command()=='cancel':raise RuntimeError('cancel before start')
        time.sleep(.2)
    raise TimeoutError('waiting for '+expected)

def exchange_one(name,data,fp,seen,previous):
    label='R22-'+name
    mail=EX/'mail'/label
    folder=RUNS/name
    check(not mail.exists() and not folder.exists(),'duplicate')
    nonce=secrets.token_hex(16)
    reply=mail.parent/('ack-'+nonce+'.json')
    def ack():
        if not reply.exists():return 'WAIT'
        x=safe(reply,512)
        check(x['nonce']==nonce,'wrong handshake')
        return x['state']
    def notify(s,msg,u):
        state(done=len(previous),current=name,phase=msg['phase'],attempt=msg['attempt'],
              participant=ack(),seconds=round(s.elapsed(),2),tokens=u['total'],started=time.time()-s.elapsed())
    state(done=len(previous),current=name,participant='WAIT')
    atomic(CMD,dict(name=label,nonce=nonce))
    wait_for(ack,'READY',300)
    if not gate():return False
    check(ack()=='READY' and time.time()-reply.stat().st_mtime<15,'lost participant')
    relay=Relay(mail,seen,notify,lambda:ack() in ('INCIDENT','QUOTA'))
    a=options(folder,case(name.split('-')[1]),name[-1],'SUMMATIVE',relay)
    a.approved=True
    a.protocol=fp
    a.code=data['code']
    a.ref_hash=data['files'][name]['ref']
    a.expected=data['files'][name]['public']
    a.mail=mail
    a.usage=relay.usage
    check(mail.resolve()==mail and not mail.exists(),'mail scope')
    shutil.copytree(PLAN/name/'input',mail)
    try:
        status=execute(a)
    finally:
        check(mail.resolve()==mail and not mail.is_junction(),'mail changed')
        (mail/'done').touch(exist_ok=False)
        try:wait_for(ack,'CLOSED',35)
        except Exception as e:
            atomic(folder/'incident.json',dict(reason=str(e),participant=ack()))
        finally:
            subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-File',str(HERE/'close.ps1'),label],check=True)
            (folder/'closed').touch(exist_ok=False)
    if status in ('BLOCKED','TIMEOUT','TAMPER') or relay.usage()['total'] is None or (folder/'sealed/failure.json').exists():
        atomic(folder/'incident.json',dict(reason=status,participant=ack()))
    return True

def monitor(fp):
    rows,_=audit(fp)
    counts={k:sum(r['final']==k for r in rows) for k in ('PASS','FAIL','TIMEOUT','BLOCKED')}
    state(done=len(rows),initial_pass=sum(r['initial']=='PASS' for r in rows),
          final=counts,incidents=sum(r['incident'] for r in rows),last=rows[-1] if rows else None)
    return rows

def batch(data,fp,op):
    check(FREEZE.exists() and read(FREEZE)==dict(approved=True,sha256=fp),'approval required')
    deployed()
    rows,seen=audit(fp)
    check(op!='start' or not rows,'use resume')
    for row in rows:check((RUNS/row['id']/'closed').exists(),'unconfirmed ACL closure')
    if rows and rows[-1]['incident']:
        check(op=='resume' and len(sys.argv)==3 and sys.argv[2]=='REVIEWED-'+rows[-1]['id'],'review incident first')
        atomic(RUNS/rows[-1]['id']/'reviewed.json',dict(time=time.time()))
    atomic(CONTROL,dict(op='continue'))
    try:
        while len(rows)<16 and gate():
            deployed()
            try:
                if not exchange_one(ORDER[len(rows)],data,fp,seen,rows):break
            except Exception as e:
                state(done=len(rows),current=ORDER[len(rows)],participant='STOP',incident=str(e)[:240])
                raise
            rows=monitor(fp)
            if rows[-1]['incident']:break
            rows,seen=audit(fp)
    finally:
        atomic(CMD,dict(name='END',nonce=secrets.token_hex(16)))

def main(op):
    check(os.getenv('USERNAME','').lower()=='geral','owner only')
    if op in ('pause','continue','cancel'):
        atomic(CONTROL,dict(op=op));print(op,'at flow boundary');return
    if op=='status':
        st=read(STATE) if STATE.exists() else dict(done=0)
        if 'started' in st:st['wall_since_start']=round(time.time()-st['started'],1)
        print(command(),st)
        if (ROOT22/'flows.csv').exists():print((ROOT22/'flows.csv').read_text('utf-8-sig'))
        return
    with lock():
        data,fp=candidate()
        if op=='prepare':
            print('16 prepared. No inference.');return
        if op=='audit':monitor(fp);return
        if op=='freeze':
            deployed()
            check(sys.argv[2:]==['APPROVED-'+fp] and not RUNS.exists(),'approval required')
            with FREEZE.open('x') as f:json.dump(dict(approved=True,sha256=fp),f)
            return
        check(op in ('start','resume'),'unknown command')
        batch(data,fp,op)
if __name__=='__main__':main(sys.argv[1])
