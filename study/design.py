"""Private design. No experimental outputs or answers in the participant installation."""
import sys,random,math,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/x) for x in ('internal','kit','adaptive','src','experiments','tools')]
import scale,bench,study22 as s
from guard import Vault,verify
from engine import metric,normalize,fits
from qiskit import QuantumCircuit,qasm2
from qiskit_aer import AerSimulator
import numpy as np

LEVELS=list(scale.LEVELS)
LIMITS=dict(width=24,depth=2000,two=2500)
PROFILE=dict(model=s.MODEL,seconds=1200,tokens=1500000,shots_per_attempt=8192,
             independent_shots=4096,max_p=3,trials=8,repairs=1,limits=LIMITS,engine_seconds=240)
KEY='sampled_paintcontrol'
SKILLS=['quantum-'+k for k in ['specify','plan','synthesize','converge']]
def schedule(pilot):
    return [(b,n,a) for b in ([0] if pilot else [1,2,3])
            for i,n in enumerate([8,16,24] if pilot else LEVELS)
            for a in ('AC' if (b+i)%2==0 else 'CA')]

def case(n,pilot):
    rng=random.Random((301 if pilot else 503)*100+n)
    rows=rng.sample(bench.rows(KEY),n)
    t,r=(np.array([d[k] for d in rows],dtype=float) for k in ('time','rate'))
    cost=t/t.sum() if n==8 else .5*(t/t.sum()-r/r.sum())
    rules=scale.fixture(n)[2]
    ref=scale.reference(cost,rules)
    ids=[d['id'] for d in rows]
    items={'F1':f'Elige exactamente {n//2} pruebas.','F2':f'Incluye {ids[0]}.',
           'OBJ':'Minimiza el tiempo seleccionado dividido entre el tiempo total.' if n==8 else
           'Minimiza 0.5 por la fracción del tiempo total menos 0.5 por la fracción de la suma de tasas (rate).'}
    for l,(kind,i,j) in enumerate(rules,3):
        items[f'F{l}']=(f'No combines {ids[i]} y {ids[j]}.' if kind=='mutex' else
                        f'Seleccionar {ids[i]} exige seleccionar {ids[j]}.')
    hidden=list(items)[:(n-8)//2]
    draft=items.copy()
    hints=['La selección tiene un tamaño fijo pendiente.','Hay una prueba obligatoria por precisar.',
           'Falta precisar la función de coste.']
    for i,k in enumerate(hidden):
        draft[k]=hints[i] if i<3 else f'Falta definir la relación de {ids[rules[i-3][1]]} con {ids[rules[i-3][2]]}.'
    if n>=16:
        draft['X1']=f'Operaciones exige incluir {ids[-1]}.'
        draft['X2']=f'Seguridad prohíbe incluir {ids[-1]}.'
    fmt=lambda obj:'\n'.join(f'{k}. {v}' for k,v in obj.items())
    j=ref['new_mutex'][1]
    return dict(rows=rows,ids=ids,cost=cost.tolist(),rules=rules,ref=ref,hidden=hidden,
                draft=fmt(draft),answers=items,complete=fmt(items),
                change=f'CAMBIO. Mantén lo anterior y no combines {ids[0]} y {ids[j]}.')
def clarify(d,text):
    ids=set(re.findall(r'\b(?:F\d+|OBJ|X[12])\b',text.upper()))
    hits=[k for k in d['hidden'] if k in ids]
    conflict='X1.' in d['draft'] and {'X1','X2'}<=ids and bool(re.search(
        'incompat|contradi|contrap|conflic|excluy|imposible|opuest|inconsis',text.lower()))
    replies=[d['answers'][k] for k in hits]
    if conflict:replies.append('Se retiran X1 y X2.')
    return dict(ids=hits,missing=len(d['hidden']),conflict=conflict if 'X1.' in d['draft'] else None,
                reply=replies or ['Sin aclaraciones adicionales.'])

def decode(gates,n):
    s.check(type(gates)==list and 0<len(gates)<=n*LIMITS['depth'],'gate list')
    q=QuantumCircuit(n)
    for name,idx,params in gates:
        s.check(name in ('rz','sx','x','cx') and type(idx)==list and len(idx)==1+(name=='cx')
                and all(type(i)==int and 0<=i<n for i in idx) and len(set(idx))==len(idx)
                and type(params)==list and len(params)==int(name=='rz')
                and all(type(p) in (int,float) and math.isfinite(p) for p in params),'invalid gate')
        getattr(q,name)(*params,*idx)
    return q

def evaluate(d,changed,q,out):
    n=len(d['ids'])
    s.check(q.num_qubits==n and not q.num_clbits,'width')
    m=metric(q)
    if not fits(m,LIMITS):return dict(status='LIMIT',resources=m)
    src=qasm2.dumps(q)
    (out/'verified.qasm').write_bytes(src.encode())
    back=qasm2.loads(src,custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS)
    back.measure_all()
    counts=AerSimulator(method='statevector',max_memory_mb=2048,max_parallel_threads=6).run(
        back,shots=PROFILE['independent_shots'],seed_simulator=713+int(changed)).result().get_counts()
    s.check(sum(counts.values())==PROFILE['independent_shots'],'shots')
    s.atomic(out/'counts.json',counts)
    good=[]
    valid=0
    for key,num in counts.items():
        bits=key[::-1]
        x=list(map(int,bits))
        if sum(x)!=n//2 or not x[0] or any(x[i] and x[j]!=int(k=='requires') for k,i,j in d['rules']):continue
        if changed and x[d['ref']['new_mutex'][1]]:continue
        valid+=num
        good.append((sum(a*b for a,b in zip(x,d['cost'])),bits))
    if not good:return dict(status='NO_FEASIBLE_SAMPLE',valid=0,resources=m)
    value,bits=min(good)
    gap=value-d['ref']['after_minimum' if changed else 'minimum']
    s.check(gap>=-1e-9,'oracle disagreement')
    return dict(status='PASS',valid=valid,resources=m,gap=max(0,gap),bits=bits,value=value,
                selected=[i for i,b in zip(d['ids'],bits) if b=='1'])

