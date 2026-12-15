"""Private engineering controls only. Never supply this module or output to either agent."""
import sys,random,itertools,time,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'kit'),str(root/'src')]
import bench,numpy as np
from engine import Local,metric,normalize
from qiskit import qasm2
from qiskit_aer import AerSimulator
OUT=root/'private'/'internal-scale'
LEVELS={8:4,12:8,16:12,20:20,24:30}

def fixture(n):
    data=bench.rows('sampled_paintcontrol')[8:8+n]
    t,r=(np.array([d[k] for d in data]) for k in ('time','rate'))
    cost=t/t.sum() if n==8 else .5*(t/t.sum()-r/r.sum())
    # Preserve a feasible witness with even indices. Synthetic dependencies only.
    pool=[(k,i,j) for i,j in itertools.combinations(range(n),2)
          for k in ('mutex','requires') if (i%2 or j%2) and (k=='mutex' or i%2 or not j%2)]
    random.Random(122+n).shuffle(pool)
    rules=[]
    for k,i,j in pool:
        if (i,j)==(0,1) or any((i,j)==p[1:] for p in rules):continue
        rules.append((k,i,j))
        if len(rules)==LEVELS[n]-2:break
    return data,cost,rules

def reference(c,rules):
    n=len(c)
    count=0
    changed=np.zeros(n,dtype=int)
    best=float('inf')
    after=np.full(n,np.inf)
    for start in range(0,1<<n,65536):
        masks=np.arange(start,min(start+65536,1<<n),dtype=np.uint32)
        valid=masks[(masks&1)==1]
        for k,i,j in rules:
            valid=valid[(((valid>>i)&1)==0)|(((valid>>j)&1)==int(k=='requires'))]
        x=((valid[:,None]>>np.arange(n))&1)
        x=x[x.sum(axis=1)==n//2]
        if not len(x):continue
        values=(x*c).sum(axis=1)
        count+=len(x)
        best=min(best,float(values.min()))
        for j in range(1,n):
            remain=values[x[:,j]==0]
            changed[j]+=len(remain)
            if len(remain):after[j]=min(after[j],remain.min())
    # First non-redundant change retaining feasibility, independent of costs.
    j=next(i for i in range(1,n) if 0<changed[i]<count)
    return dict(feasible=count,minimum=best,new_mutex=[0,j],changed_feasible=int(changed[j]),after_minimum=float(after[j]))

def model(c,rules):
    n=len(c)
    # Penalty 2 exceeds the L1 bound of 1.
    a=c+2*(1-n)
    a[0]-=2
    b=np.triu(np.full((n,n),4.),1)
    for k,i,j in rules:
        b[i,j]+=2 if k=='mutex' else -2
        if k=='requires':a[i]+=2
    h=-a/2-(b+b.T).sum(axis=1)/4
    offset=2*((n//2)**2+1)+a.sum()/2+b.sum()/4
    terms=[([i],float(v)) for i,v in enumerate(h)]+[([i,j],float(b[i,j]/4)) for i,j in itertools.combinations(range(n),2)]
    rng=np.random.default_rng(17)
    for mask in (range(1<<n) if n<=12 else [0,2**n-1,*rng.integers(0,1<<n,512)]):
        x=(mask>>np.arange(n))&1
        z=1-2*x
        direct=c@x+2*((x.sum()-n//2)**2+1-x[0]+sum(x[i]*(x[j] if k=='mutex' else 1-x[j]) for k,i,j in rules))
        assert abs(direct-(offset+h@z+z@b@z/4))<1e-9
    return dict(n=n,terms=terms,offset=float(offset))

def run(n):
    data,c,rules=fixture(n)
    ref=reference(c,rules)
    qc=Local().prepare(model(c,rules))
    bound=qc.assign_parameters({p:(.13 if 'γ' in p.name else .31) for p in qc.parameters})
    circ=normalize(bound)
    qasm=qasm2.dumps(circ)
    back=qasm2.loads(qasm,custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS)
    m=metric(back)
    back.measure_all()
    sim=AerSimulator(method='statevector',max_parallel_threads=6,max_memory_mb=2048)
    start=time.monotonic()
    result=sim.run(back,shots=512,seed_simulator=17).result()
    counts=result.get_counts()
    assert sum(counts.values())==512
    valid=0
    for bits,num in counts.items():
        x=list(map(int,bits[::-1]))
        if sum(x)==n//2 and x[0] and all(not x[i] or x[j]==int(k=='requires') for k,i,j in rules):valid+=num
    row=dict(n=n,constraints=len(rules)+2,**ref,**m,valid_shots=valid,sim_seconds=round(time.monotonic()-start,3))
    print(row,flush=True)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/f'{n}.json').write_text(json.dumps(dict(control=row,data=data,rules=rules,costs=c.tolist(),source=bench.DIGEST),indent=2))
    (OUT/f'{n}.qasm').write_text(qasm)
if __name__=='__main__':
    for n in LEVELS:run(n)
