"""Approved schedule. Explicit freeze and one block per invocation."""
import sys,os,time,secrets,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run,candidate
from pilot import ROOT,HERE,PUBLIC,s,case,fingerprint

BASE=ROOT/'private'/'study-final'
LOCK=BASE/'freeze.json'

def usable(a,delivery):
    sub=delivery.get('submission') or {}
    return bool(sub.get('python') if a=='A' else sub.get('source'))

def inspect(base,fp,plan):
    seen=set()
    rows=[]
    missing=False
    for job in plan:
        label='S'+fp[:8]+'-'+job['id']
        folder=base/label
        if not folder.exists():
            missing=True
            continue
        s.check(not missing,'out of order')
        if (folder/'blocked.json').exists():
            s.check(job['stage']=='M' and rows and rows[-1]['pair']==job['pair'] and
                    not usable(job['arm'],s.read(base/rows[-1]['name']/'delivery.json')),'invalid dependency')
            rows.append(dict(job,name=label,final='DEPENDENCY_BLOCKED'))
            continue
        s.check((folder/'receipt.json').exists(),'Incomplete session: review incident '+label)
        r=run.audit(folder)
        s.check(r['summative'] and r['protocol']==fp and r['name']==label and r['arm']==job['arm']
                and r['thread'] not in seen and r['acl']=='DENIED' and r['model']==s.MODEL,'invalid receipt')
        seen.add(r['thread'])
        e=s.read(folder/('try2' if r['repair'] else 'try1')/'evaluation.json')
        m=e.get('resources',{})
        rows.append(dict(job,name=label,valid=e.get('valid'),depth=m.get('depth'),two=m.get('two'),
                         gates=m.get('gates'),**{k:r[k] for k in ('initial','final','repair','recovered','gap','seconds','tokens','thread')}))
    return rows,seen

def export(base,rows):
    if not rows:return
    with (base/'verified.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        w.writerows(rows)
    path=base/'review.csv'
    if len(rows)==60 and not path.exists():
        with path.open('x',newline='') as f:
            w=csv.writer(f)
            w.writerow(['name','model','qaoa','budget','clarification','trace','reproduction','validation','change','evidence'])
            for r in rows:w.writerow([r['name']]+['']*9)

def process(op,base,fp,data,send):
    plan=data['schedule']
    rows,seen=inspect(base,fp,plan)
    export(base,rows)
    print('Completed',len(rows),'/ 60')
    if op=='status':return
    start=(int(op[1])-1)*20
    s.check(start<=len(rows)<start+20,'block unavailable or completed')
    for job in plan[len(rows):start+20]:
        label='S'+fp[:8]+'-'+job['id']
        _,n,phase,a=job['id'].split('-')
        d=case(int(n),False)
        s.check(s.hashobj(d)==data['cases'][n]['case_sha'],'case mismatch')
        prior=None
        if phase=='M':
            prev=base/label.replace('-M-','-B-')
            run.audit(prev)
            prior=s.read(prev/'delivery.json')
            if not usable(a,prior):
                (base/label).mkdir()
                s.atomic(base/label/'blocked.json',dict(dependency=prev.name))
                continue
        send(base/label,label,d,a,prior,seen,data['implementation'],official=fp)
    rows,_=inspect(base,fp,plan)
    export(base,rows)
    print('PAUSED',op,len(rows),'/ 60')

def main(op):
    s.check(op in ('freeze','status','B1','B2','B3'),'freeze | status | B1 | B2 | B3')
    with s.lock():
        fp,data=candidate.prepare()
        if op=='freeze':
            BASE.mkdir(parents=True,exist_ok=True)
            with LOCK.open('x') as f:f.write(fp)
            print('FROZEN',fp)
            return
        s.check(LOCK.read_text()==fp,'freeze mismatch')
        if op=='status':return process(op,BASE,fp,data,None)
        s.check(os.environ['USERNAME'].lower()=='geral','Geral only')
        s.deployed()
        for name in PUBLIC+['blocks.py']:
            s.check((s.EX/'client'/name).read_bytes()==(HERE/name).read_bytes(),'client mismatch')
        try:process(op,BASE,fp,data,run.dispatch)
        finally:s.atomic(s.EX/'client/blocks.json',dict(name='END',block=op,nonce=secrets.token_hex(16)))

if __name__=='__main__':main(sys.argv[1])
