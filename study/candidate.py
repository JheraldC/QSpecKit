"""Private dry run. No mailbox, inference, freeze or experimental dispatch."""
import sys,csv,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pilot import ROOT,HERE,case,schedule,stage,s,PROFILE,bench,KEY,fingerprint

def prepare():
    cases={}
    plan=[]
    counts={'AC':0,'CA':0}
    with tempfile.TemporaryDirectory() as temp:
        for i,(b,n,a) in enumerate(schedule(False)):
            if n not in cases:
                d=case(n,False)
                assert d['rows']!=case(n,True)['rows']
                assert 0<d['ref']['changed_feasible']<d['ref']['feasible']
                hashes={}
                for arm in 'AC':
                    box=Path(temp)/f'{n}-{arm}'
                    stage(box,d,arm,None)
                    hashes[arm]=s.tree(box)
                assert len(hashes['A'])==4 and len(hashes['C'])==9
                assert all(hashes['C'][k]==v for k,v in hashes['A'].items())
                cases[n]=dict(case_sha=s.hashobj(d),inputs=hashes,rules=len(d['rules'])+2,
                              missing=len(d['hidden']),conflict='X1.' in d['draft'])
            if i%2==0:
                assert schedule(False)[i+1]==(b,n,'C' if a=='A' else 'A')
                counts['AC' if a=='A' else 'CA']+=1
            for phase in 'BM':
                plan.append(dict(id=f'B{b}-{n}-{phase}-{a}',pair=f'B{b}-{n}',arm=a,stage=phase))
    assert len(plan)==len({p['id'] for p in plan})==60 and sorted(counts.values())==[7,8]
    data=dict(status='candidate',profile=PROFILE,implementation=fingerprint(),schedule=plan,
              cases={str(k):v for k,v in cases.items()},source=bench.url(KEY),sha=bench.DIGEST[KEY],
              protocol=s.sha((HERE/'PROTOCOL.md').read_bytes()))
    digest=s.hashobj(data)
    dest=ROOT/'private'/'candidate'/digest
    dest.mkdir(parents=True,exist_ok=True)
    if not (dest/'manifest.json').exists():s.atomic(dest/'manifest.json',data)
    s.check(s.hashobj(s.read(dest/'manifest.json'))==digest,'manifest mismatch')
    for name,fields in [('results','initial final repair recovered gap seconds tokens valid depth two gates incident'),
                        ('review','model qaoa budget clarification trace reproduction validation change evidence')]:
        path=dest/(name+'.csv')
        if path.exists():continue
        with path.open('x',newline='') as out:
            writer=csv.DictWriter(out,fieldnames=list(plan[0])+fields.split())
            writer.writeheader()
            writer.writerows(plan)
    print(digest,counts,len(plan),'sessions, dry run only')
    for n,k in cases.items():print(n,k['rules'],k['missing'],k['conflict'])

    return digest,data

if __name__=='__main__':prepare()
