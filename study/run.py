"""Internal paired pilot only. Staged, signed, auditable, never starts official runs."""
import sys,os,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pilot import *

def seal(out,v,body):
    inventory=s.tree(out)
    for rel,digest in inventory.items():
        s.check(v.lock(out/rel)==digest,'changed artifact')
    v.save(out/'receipt.json',v.sign(dict(body,artifacts=inventory)))

def audit(out):
    pin=s.read(out/'pin.json')
    data=verify(s.read(out/'receipt.json'),*pin)
    tree=s.tree(out)
    del tree['receipt.json']
    s.check(tree==data['artifacts'],'artifact mismatch')
    usage=s.read(out/'usage.json')
    s.check(summary(usage['turns'])==usage and usage['total']==data['tokens'] and usage['sessions']==1
            and data['thread']==usage['turns'][0]['thread_hash'],'usage mismatch')
    return data

def dispatch(out,name,d,arm,prior,seen,fp,official=None):
    box=s.EX/'mail'/name
    nonce=secrets.token_hex(16)
    reply=box.parent/('ack-'+nonce+'.json')
    def ack():
        if not reply.exists():return 'WAIT'
        data=s.safe(reply,512)
        s.check(data['nonce']==nonce,'handshake')
        return data['state']
    def wait(state,sec):
        end=time.monotonic()+sec
        while time.monotonic()<end:
            status=ack()
            if status==state:return
            if status=='INCIDENT':raise RuntimeError('participant incident')
            time.sleep(.25)
        raise TimeoutError(state)
    s.check(not box.exists() and box.resolve()==box,'old box')
    s.atomic(s.EX/'client'/('blocks.json' if official else 'pilot.json'),dict(name=name,nonce=nonce,expires=time.time()+600))
    print('Waiting',name,flush=True)
    wait('READY',600)
    out.mkdir()
    v=Vault()
    try:
        s.atomic(out/'pin.json',[v.public,v.run])
        print('PIN',v.public,v.run,flush=True)
        s.atomic(out/'case.json',d)
        try:
            stage(box,d,arm,prior)
            s.atomic(out/'input.json',s.tree(box))
            evidence,deliver=flow(d,arm,prior,box,out,Relay(box,ack),seen)
        finally:
            if box.exists():
                s.check(box.resolve()==box and not box.is_junction(),'unsafe mailbox')
                (box/'done').touch(exist_ok=False)
                try:wait('CLOSED',50)
                finally:subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-File',str(HERE/'Close.ps1'),name],check=True)
                wait('DENIED',60)
        s.check(fingerprint()==fp,'code changed')
        seal(out,v,dict(evidence,name=name,arm=arm,model=s.MODEL,protocol=official or fp,acl='DENIED',summative=bool(official)))
    except BaseException as exc:
        s.atomic(out/'incident.json',dict(error=type(exc).__name__,reason=str(exc)[:240]))
        raise
    finally:v.close()
    result=audit(out)
    print(name,result['initial'],result['final'],result['tokens'],'signed',flush=True)
    return deliver

def calendar():
    BASE.mkdir(exist_ok=True,parents=True)
    for pilot in [True,False]:
        with (BASE/('pilot.csv' if pilot else 'candidate.csv')).open('w',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(['block','n','arm','stage','initial','final','gap','repair','recovered','seconds','tokens',
                             'clarifications','conflict','trace','reproducibility','regression','model_review'])
            for b,n,a in schedule(pilot):
                for phase in ['base','maintenance']:writer.writerow([b,n,a,phase]+['']*13)
    print('Pilot 6 flows, draft 30 flows. Two sessions per flow. No freeze.',fingerprint())

def export(base,seen):
    cols=['name','arm','model','initial','final','gap','repair','recovered','seconds','tokens',
          'documentation_present','manual_review','acl','thread','protocol']
    rows=[]
    for folder in sorted(base.glob('P*')):
        if not (folder/'receipt.json').exists():
            print(folder.name,'INCOMPLETE')
            continue
        r=audit(folder)
        s.check(r['thread'] not in seen and r['name']==folder.name and not r['summative'],'identity mismatch')
        seen.add(r['thread'])
        d=r['discovery'] or {}
        rows.append({k:r[k] for k in cols}|dict(mentioned=len(d['ids']) if d else None,
                    missing=d.get('missing'),conflict=d.get('conflict'),skills=' '.join(r['signals'])))
        print(folder.name,r['final'],r['tokens'],r['gap'],r['manual_review'])
    with (base/'verified.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols+['mentioned','missing','conflict','skills'])
        w.writeheader()
        w.writerows(rows)
    if not (base/'review.csv').exists() and len(rows)==12:
        with (base/'review.csv').open('x',newline='') as f:
            w=csv.writer(f)
            w.writerow(['name','model','qaoa','budget','clarification','trace','reproduction','validation','change','evidence'])
            for r in rows:w.writerow([r['name']]+['']*9)

def review_rows(base,expected):
    path=base/'review.csv'
    with path.open(encoding='utf-8-sig',newline='') as stream:
        rows=list(csv.DictReader(stream))
    s.check(len(rows)==len(expected) and {r['name'] for r in rows}==set(expected),'review ids')
    return rows

def main():
    if sys.argv[1:]==['review']:
        for base in [*BASE.glob('P????????'),ROOT/'private/study-final']:
            path=base/'review.csv'
            if not path.exists():continue
            official=base.name=='study-final'
            names=[p.name for p in base.glob('S*' if official else 'P*') if p.is_dir()]
            s.check(len(names)==(60 if official else 12),'review count')
            rows=review_rows(base,names)
            for r in rows:
                if official and (base/r['name']/'blocked.json').exists():continue
                audit(base/r['name'])
                if not r['evidence'].strip():
                    print(r['name'],'PENDING')
                    continue
                keys=['trace','reproduction','validation','change' if '-M-' in r['name'] else 'clarification']
                marks=[r[k] for k in keys]
                s.check(all(v in ('0','1','2','NA') for v in marks),'review mark')
                s.check(all(r[k] in ('yes','no','unknown') for k in ('model','qaoa','budget')),'technical review')
                print(r['name'],dict(zip(keys,marks)),sum(int(v) for v in marks if v!='NA'),'/',2*sum(v!='NA' for v in marks))
        return
    if sys.argv[1:]==['prepare']:return calendar()
    if sys.argv[1:]==['audit']:
        seen=set()
        for base in BASE.glob('P????????'):
            if base.is_dir():export(base,seen)
        return
    single=sys.argv[1:]==['maintenance24']
    s.check((single or sys.argv[1:]==['pilot']) and os.getenv('USERNAME','').lower()=='geral','prepare | audit | maintenance24 | pilot (Geral only)')
    s.deployed()
    for f in PUBLIC:s.check((s.EX/'client'/f).read_bytes()==(HERE/f).read_bytes(),'participant version')
    with s.lock():
        fp=fingerprint()
        seen=set()
        if single:
            original=BASE/'Pf3de3b4b'/'Pf3de3b4b-24-B-C'
            receipt=audit(original)
            s.check(receipt['final']=='PASS' and receipt['arm']=='C','base delivery')
            prior=s.read(original/'delivery.json')
            d=case(24,True)
            s.check(s.hashobj(d)==s.hashobj(s.read(original/'case.json')),'case changed')
            base=BASE/('P'+secrets.token_hex(4))
            base.mkdir()
            label=base.name+'-24-M-C'
            s.atomic(base/'manifest.json',dict(protocol=fp,origin=original.name,source_hash=receipt['artifacts']['delivery.json'],
                     profile=PROFILE,schedule=[label],summative=False))
            dispatch(base/label,label,d,'C',prior,{receipt['thread']},fp)
            export(base,set())
            print('Maintenance check complete.',base)
            return
        base=BASE/('P'+secrets.token_hex(4))
        base.mkdir(parents=True)
        s.atomic(base/'manifest.json',dict(protocol=fp,profile=PROFILE,source=bench.url(KEY),sha=bench.DIGEST[KEY],
                                        schedule=schedule(True),summative=False))
        for _,n,a in schedule(True):
            d=case(n,True)
            prior=None
            for phase in 'BM':
                label=f'{base.name}-{n}-{phase}-{a}'
                prior=dispatch(base/label,label,d,a,prior,seen,fp)
        export(base,set())
        print('Pilot complete. Review documentation and source before interpreting.',base)
if __name__=='__main__':main()

