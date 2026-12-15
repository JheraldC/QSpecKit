"""Disposable owner-side calibration. Compare only AFTER submission."""
import sys,secrets,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scale import fixture,LEVELS,reference,root
sys.path.insert(0,str(root/'adaptive'))
from qaoa import search
folder=root/'private'/('adaptive-'+secrets.token_hex(5))
print(folder,flush=True)
for n in LEVELS:
    data,c,rules=fixture(n)
    d=dict(case_id='internal-'+str(n),ids=[v['id'] for v in data],cost=c.tolist(),
           rules=[['count',n//2],['must',0]]+[list(v) for v in rules],penalty=2)
    r=search(d,folder/str(n))
    ref=reference(c,rules)
    f=r['final']
    assert f and r['used']<=8192
    gap=None
    if f['bits']:
        x=[int(b) for b in f['bits']]
        assert sum(x)==n//2 and x[0] and all(not x[i] or x[j]==int(k=='requires') for k,i,j in rules)
        gap=float(c@x-ref['minimum'])
        assert gap>=-1e-10
    row=dict(n=n,valid=f['valid'],shots=f['shots'],strategy=f['strategy'],layers=f['p'],
             seed_score=r['seed_score'],gap=gap,resources=f['resources'],elapsed=r['elapsed'])
    (folder/str(n)/'external.json').write_text(json.dumps(row,indent=2))
    print(row,flush=True)
    from qiskit import qasm2
    from qiskit_aer import AerSimulator
    q=qasm2.loads((folder/str(n)/'kernel.qasm').read_text(),custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS)
    q.measure_all()
    repeats={}
    for seed in (29,43):
        counts=AerSimulator(method='statevector',max_parallel_threads=6,max_memory_mb=2048).run(q,shots=4096,seed_simulator=seed).result().get_counts()
        valid=0
        for key,num in counts.items():
            x=list(map(int,key[::-1]))
            if sum(x)==n//2 and x[0] and all(not x[i] or x[j]==int(k=='requires') for k,i,j in rules):valid+=num
        repeats[seed]=valid
    (folder/str(n)/'repeat.json').write_text(json.dumps(repeats))
    print('fixed circuit holdouts',repeats,flush=True)
