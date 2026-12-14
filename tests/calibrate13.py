"""Discardable, independent of treatment. Evaluate a fixed pool under four filters."""
from pathlib import Path
import sys,tempfile,itertools
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import offline
from engine import *
from judge import audit
from consumer import consume
profiles={'R0':R0,'R1':R1,'moderate':dict(width=4,depth=24,two=16),'strict':dict(width=4,depth=16,two=12)}
edges=list(itertools.combinations(range(4),2))
cases={'D3':[0],'D4':[0,5],'D5':[0,1,2],'D6':[0,3,5],'D7':[0,2,3,5],'D8':[0,1,2,3,4],'D9':list(range(6))}
out={}
for name,idx in cases.items():
    pairs=[edges[i] for i in idx]
    case=dict(ids=list('WXYZ'),case_id=name,cost=[1,3,5,7],rules=[['cover',i,j] for i,j in pairs],penalty=20)
    model=dict(ids=case['ids'],schema='qubo-v1',constant=20*len(idx),linear=[a-20*sum(i in p for p in pairs) for i,a in enumerate(case['cost'])],quadratic=[[i,j,20] for i,j in pairs])
    with tempfile.TemporaryDirectory() as folder:
        d=Path(folder)
        m=synthesize(model,Local(),d)
        pool=read(d/'search.json')
        seal=hashobj(m)
        v=audit(d,seal,consume(d,seal,case),case)
        check(v['status']=='PASS','baseline')
        filters={}
        for label,caps in profiles.items():
            winner=choose(pool,caps)
            filters[label]=dict(count=sum(fits(x['worst'],caps) for x in pool),winner=winner['id'] if winner else None)
        out[name]=dict(case=case,baseline=v['checks'],metrics={x['id']:x['worst'] for x in pool},filters=filters)
        print(name,m['selected']['worst'],[t['count'] for t in filters.values()])
dump(ROOT.parent/'reports/calibration13.json',dict(profiles=profiles,cases=out))
