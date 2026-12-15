"""Offline fixtures and independent local calibration, never imported by the participant."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bench import *
sys.path[:0]=[str(BASE/'src'),str(BASE/'experiments'),str(BASE/'tools')]
import offline
from contract import *
from judge import oracle,audit
from engine import synthesize,Local
from consumer import consume
import tempfile

def control(c):
    # Independent of judge.oracle. Valid only for local count/mutex/requires/must fixtures.
    m=dict(schema='qubo-v1',ids=c['ids'],constant=0,linear=c['cost'].copy(),quadratic=[])
    q={}
    def pair(i,j,v):
        k=tuple(sorted((i,j)))
        q[k]=q.get(k,0)+v
    p=c['penalty']
    for kind,a,*b in c['rules']:
        if kind=='count':
            m['constant']+=p*a*a
            for i in range(4):
                m['linear'][i]+=p*(1-2*a)
                for j in range(i+1,4):pair(i,j,2*p)
        elif kind=='mutex':pair(a,b[0],p)
        elif kind=='must':
            m['constant']+=p
            m['linear'][a]-=p
        elif kind=='requires':
            m['linear'][a]+=p
            pair(a,b[0],-p)
        else:raise ValueError(kind)
    m['quadratic']=[[i,j,v] for (i,j),v in sorted(q.items()) if v]
    return m

def evaluate(c,m,d):
    manifest=synthesize(m,Local(),d)
    check(manifest['status']=='SELECTED','no eligible strategy')
    seal=hashobj(manifest)
    sample=consume(d,seal,c)
    verdict=audit(d,seal,sample,c)
    dump(d/'sample.json',sample)
    dump(d/'verdict.json',verdict)
    return manifest,sample,verdict

def calibrate(name):
    c=case(name)
    table,star,opts=oracle(c)
    check(4<=sum(map(abs,c['cost']))<8<c['penalty'],'bound')
    feasible=[b for b,v in table.items() if v['ok']]
    check(feasible and min(v['energy'] for v in table.values() if not v['ok'])>max(table[b]['objective'] for b in feasible),'dominance')
    s=c['source']
    for b,v in table.items():
        raw=sum(r[s['field']] for bit,r in zip(b,s['rows']) if bit=='1')
        check(abs(v['objective']-raw*s['scale']*(-1 if s['field']=='rate' else 1))<1e-12,'scale')
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        m,sample,v=evaluate(c,control(c),d)
        check(v['status']=='PASS' and v['R0'] and v['R1'],'audit')
        pts=v['points']
        out=dict(case=name,ids=c['ids'],feasible=len(feasible),scale=s['scale'],worst=m['selected']['worst'],
                 candidates=m['candidates'],R0=v['R0'],R1=v['R1'],shots=v['shots'],gap=v['gap'],
                 min_fidelity=min(x['fidelity'] for x in pts),max_tvd=max(x['tvd'] for x in pts),
                 optimal_mass=[x['optimal_mass'] for x in pts],feasible_mass=[x['feasible_mass'] for x in pts],
                 winner=sample['point'],checks=v['checks'])
        dump(BASE/'private'/'calibration'/(name+'.json'),out)
        print(name,out['feasible'],out['scale'],out['worst'],out['gap'],out['min_fidelity'],out['max_tvd'],out['optimal_mass'])
if __name__=='__main__':
    for name in ('S1','S2','M1','M2','DEMO'):calibrate(name)
