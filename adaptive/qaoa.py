"""Budgeted QAOA for structured binary test selection. No evaluator imports."""
import sys,math,itertools,random,time,json,hashlib,argparse,secrets
from pathlib import Path
from collections import defaultdict
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'src'))
from engine import normalize,metric,fits,check,qasm2
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

def validate(d):
    ids,c,r=d['ids'],d['cost'],d['rules']
    n=len(ids)
    check(2<=n<=24 and len(set(ids))==n and all(type(i)==str and i for i in ids),'ids')
    check(len(c)==n and all(type(v) in (int,float) and math.isfinite(v) for v in c),'cost')
    check(r and all(isinstance(x,list) and x for x in r),'rules')
    counts=[]
    for k,*a in r:
        check(k in ('count','must','mutex','requires','cover') and len(a)==(1 if k in ('count','must') else 2),'rule')
        check(all(type(i)==int and 0<=i<n+(k=='count') for i in a) and len(set(a))==len(a),'indices')
        if k=='count':counts.append(a[0])
    check(len(counts)<=1,'ambiguous cardinality')
    p=d.get('penalty',sum(map(abs,c))+1)
    check(type(p) in (int,float) and math.isfinite(p*10000) and p>sum(map(abs,c)),'penalty must exceed objective spread bound')
    return counts[0] if counts else None,p

def score(d,x):
    loss=0
    for k,i,*rest in d['rules']:
        if k=='count':loss+=(sum(x)-i)**2
        elif k=='must':loss+=1-x[i]
        elif k=='requires':loss+=x[i]*(1-x[rest[0]])
        elif k=='mutex':loss+=x[i]*x[rest[0]]
        else:loss+=(1-x[i])*(1-x[rest[0]])
    return loss,sum(v*b for v,b in zip(d['cost'],x))

def seed_state(d,k,seed):
    # Bounded classical feasibility heuristic. Never rank seeds by objective.
    n=len(d['ids'])
    rng=random.Random(seed)
    best=None
    for _ in range(4):
        ones=set(rng.sample(range(n),k))
        x=[int(i in ones) for i in range(n)]
        for _ in range(n):
            loss=score(d,x)[0]
            if best is None or loss<best[0]:best=(loss,x.copy())
            if not loss:return x
            moves=[]
            for i,j in itertools.product(ones,set(range(n))-ones):
                x[i],x[j]=0,1
                moves.append((score(d,x)[0],rng.random(),i,j))
                x[i],x[j]=1,0
            if not moves or min(moves)[0]>=loss:break
            _,_,i,j=min(moves)
            x[i],x[j]=0,1
            ones.remove(i)
            ones.add(j)
    return best[1]

def qubo(d,p,xy):
    a=list(d['cost'])
    b=defaultdict(float)
    offset=0
    for k,i,*rest in d['rules']:
        if k=='count':
            if xy:continue # identically zero in the weight-k subspace
            offset+=p*i*i
            a=[v+p*(1-2*i) for v in a]
            for pair in itertools.combinations(range(len(a)),2):b[pair]+=2*p
        elif k=='must':
            offset+=p
            a[i]-=p
        else:
            j=rest[0]
            b[tuple(sorted((i,j)))]+= -p if k=='requires' else p
            if k=='requires':a[i]+=p
            if k=='cover':
                offset+=p
                a[i]-=p
                a[j]-=p
    return dict(schema='qubo-v1',ids=d['ids'],constant=offset,linear=a,quadratic=[[i,j,v] for (i,j),v in sorted(b.items()) if v])

def verify_plan(d,p):
    expected=qubo(d,p,False)
    if 'model' not in d:return expected
    m=d['model']
    check(m['ids']==expected['ids'] and m['schema']=='qubo-v1','P2 order')
    def coefficients(model):
        v=model['linear']
        check(len(v)==len(d['ids']),'P2 width')
        out={():model['constant'],**{(i,):a for i,a in enumerate(v)}}
        for i,j,w in model['quadratic']:
            check(type(i)==type(j)==int and 0<=i<j<len(v) and (i,j) not in out,'P2 pair')
            out[i,j]=w
        return out
    a,b=map(coefficients,(m,expected))
    check(all(type(v) in (float,int) and math.isfinite(v) for v in a.values()) and
          all(math.isclose(a.get(i,0),b.get(i,0),abs_tol=1e-9,rel_tol=1e-12) for i in a.keys()|b.keys()),
          'P2 model inconsistent with public rules')
    return m

def mix(q,beta):
    for parity in (0,1):
        for i in range(parity,q.num_qubits-1,2):
            q.rxx(beta,i,i+1)
            q.ryy(beta,i,i+1)

def circuit(d,x,gamma,beta,layers,penalty):
    m=d['model'] if x is None and 'model' in d and penalty==d.get('penalty') else qubo(d,penalty,x is not None)
    a=[-v/2 for v in m['linear']]
    for i,j,v in m['quadratic']:
        a[i]-=v/4
        a[j]-=v/4
    q=QuantumCircuit(len(a))
    if x is None:q.h(range(len(a)))
    else:
        for i,t in enumerate(x):
            if t:q.x(i)
        mix(q,.38)
    for _ in range(layers):
        for i,v in enumerate(a):q.rz(2*gamma*v,i)
        for i,j,v in m['quadratic']:q.rzz(gamma*v/2,i,j)
        if x is None:q.rx(2*beta,range(len(a)))
        else:mix(q,beta)
    return normalize(q)

def branch_seed(d,k,seed,budget=256):
    """First feasible leaf only. Propagate implications, conflicts and cardinality."""
    n=len(d['ids'])
    rng=random.Random(seed)
    noise=max(map(abs,d['cost']))*.3
    order=sorted(range(n),key=lambda i:d['cost'][i]+rng.uniform(-noise,noise))
    stack=[{}]
    nodes=0
    while stack and nodes<budget:
        fixed=stack.pop()
        nodes+=1
        try:
            def assign(i,value):
                if fixed.setdefault(i,value)!=value:raise ValueError
            while True:
                size=len(fixed)
                for kind,i,*tail in d['rules']:
                    if kind=='count':continue
                    if kind=='must':
                        assign(i,1)
                        continue
                    j=tail[0]
                    # The forbidden pair is 11, 10 or 00.
                    a,b={'mutex':(1,1),'requires':(1,0),'cover':(0,0)}[kind]
                    if fixed.get(i)==a:assign(j,1-b)
                    if fixed.get(j)==b:assign(i,1-a)
                need=k-sum(fixed.values())
                free=n-len(fixed)
                if not 0<=need<=free:raise ValueError
                if need in (0,free):
                    for i in order:
                        if i not in fixed:assign(i,int(need>0))
                if len(fixed)==size:break
        except ValueError:continue
        if len(fixed)==n:return [fixed[i] for i in range(n)],nodes
        i=next(j for j in order if j not in fixed)
        stack.extend([fixed|{i:0},fixed|{i:1}])
    return None,nodes

def blocks(d,x):
    # Disjoint swaps preserve count. For unary/binary rules it suffices to
    # check every single and pair of swaps against the unchanged seed.
    def valid(moves):
        y=x.copy()
        for i,j in moves:y[i],y[j]=0,1
        return not score(d,y)[0]
    pairs=[]
    used=set()
    for i,j in sorted(itertools.product([i for i,b in enumerate(x) if b],
                                        [j for j,b in enumerate(x) if not b]),
                      key=lambda t:d['cost'][t[1]]-d['cost'][t[0]]):
        if i in used or j in used:continue
        if valid([(i,j)]) and all(valid([pair,(i,j)]) for pair in pairs):
            pairs.append((i,j))
            used.update([i,j])
    return pairs

def constrained(d,x,pairs,g,b,layers):
    q=QuantumCircuit(len(x))
    for i,bit in enumerate(x):
        if bit:q.x(i)
    for i,j in pairs:
        q.rxx(math.pi/4,i,j)
        q.ryy(math.pi/4,i,j)
    for _ in range(layers):
        for i,j in pairs:
            for a in (i,j):q.rz(-g*d['cost'][a],a)
            q.rxx(b,i,j)
            q.ryy(b,i,j)
    return normalize(q)

def angles(d,pairs):
    # Expected cost on each independent two-state block, single layer.
    gaps=[d['cost'][j]-d['cost'][i] for i,j in pairs]
    scale=max(map(abs,gaps)) or 1
    def energy(t):
        g,b=t
        return sum(w*(1+math.cos(g*w)*math.sin(2*b))/2 for w in gaps)
    return min(itertools.product([v/scale for v in (.25,.7,1.4,2.4,3.2,4.8)],
                                 [-.65,-.32,.32,.65]),key=energy)

def search(d,out,*,shots=8192,trials=8,max_p=3,seconds=240,seed=17,caps=None):
    cpu_start=time.process_time()
    k,p=validate(d)
    original=verify_plan(d,p)
    check(128<=shots<=1000000 and 2<=trials<=64 and 1<=max_p<=6 and 0<seconds<=3600,'budget')
    caps=caps if caps is not None else dict(width=24,two=2500,depth=2000)
    check(all(type(caps.get(key))==int and caps[key]>0 for key in ('width','two','depth')),'caps')
    out.mkdir(parents=True,exist_ok=False)
    def save(name,v):(out/name).write_text(json.dumps(v,indent=2,allow_nan=False),encoding='utf8')
    started=time.monotonic()
    expired=lambda:time.monotonic()-started>=seconds
    sim=AerSimulator(method='statevector',max_memory_mb=2048,max_parallel_threads=6)
    x=seed_state(d,k,seed) if k is not None else None
    branches=[]
    log=[]
    spent=0
    best=None
    save('input.json',d)
    save('source.json',original)
    def sample(params,num,final=False):
        nonlocal spent
        xy,g,b,l,w=params
        restricted=type(xy) is int
        if restricted:
            block=branches[xy]
            q=constrained(d,block['seed'],block['pairs'],g,b,l)
        else:q=circuit(d,x if xy else None,g,b,l,w)
        row=dict(strategy='BLOCK' if restricted else 'XY' if xy else 'X',branch=xy if restricted else None,gamma=g,beta=b,p=l,penalty=w,
                 resources=metric(q),final=final,shots=0,seed=seed+len(log))
        log.append(row)
        if not fits(row['resources'],caps):
            row['status']='RESOURCE_LIMIT'
            return
        if expired():
            row['status']='TIME_LIMIT'
            return
        source=qasm2.dumps(q)
        back=qasm2.loads(source,custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS)
        back.measure_all()
        counts=sim.run(back,shots=num,seed_simulator=row['seed']).result().get_counts()
        spent+=num
        check(sum(counts.values())==num and spent<=shots,'shot accounting')
        valid=0
        choices=[]
        violations=0
        for bits,freq in counts.items():
            logical=bits[::-1]
            state=list(map(int,logical))
            if xy:check(sum(state)==k,'weight changed')
            loss,cost=score(d,state)
            if restricted:check(loss==0,'block leakage')
            violations+=freq*loss
            if loss==0:
                valid+=freq
                choices.append((cost,logical))
        cost,bits=min(choices) if choices else (None,None)
        row.update(status='FEASIBLE' if valid else 'NO_FEASIBLE_SAMPLE',shots=num,valid=valid,
                   rate=valid/num,mean_violation=violations/num,objective=cost,bits=bits,
                   sha256=hashlib.sha256(source.encode()).hexdigest())
        save(f'counts-{len(log)}.json',counts)
        if final:
            (out/'kernel.qasm').write_bytes(source.encode())
            save('model.json',dict(schema='restricted-linear',cost=d['cost'],**block) if restricted else qubo(d,w,xy))
        return row
    # Fixed total. Fresh final validation gets half, independently seeded.
    reserve=shots//2
    for i in range(trials):
        left=shots-reserve-spent
        if expired() or left<32:break
        choice=None
        if k is not None and i in (0,3,5):
            state,nodes=branch_seed(d,k,seed+i)
            moves=blocks(d,state) if state else []
            branches.append(dict(seed=state,nodes=nodes,pairs=moves,grid=24 if moves else 0))
            if moves:
                g,b=angles(d,moves)
                choice=(len(branches)-1,g,b,1,p)
        if choice:params=choice
        elif i==2 and branches and branches[0]['pairs']:params=(False,.08/p,-.25,1,p)
        elif i<2:
            params=(i==1 and x is not None,.08/p,(-.25 if i==0 else -.17),1,p)
            if i==1 and x is None:params=(False,.24/p,-.4,1,p)
        elif best is None:break
        else:
            xy,g,b,l,w=best[1]
            if i%3==2:
                params=(xy,g*.75,b*.8,min(max_p,l+1),w)
            elif i%3==0:
                params=(xy,g*1.4,b-.08,l,p*1.5 if w==p else p)
            else:
                params=(xy,g*.6,b+.12,l,w)
        # Explore cheaply; increase sampling for promising regions or rare events.
        target=512 if i<2 else 1024 if best and best[1][0] is params[0] else 512
        if i>=2 and best and best[0][0]:target=2048
        num=min(left,target,max(32,left-128*(trials-i-1)))
        r=sample(params,num)
        if r is None:continue
        # Prefer repeated feasibility over one lucky draw; keep sparse fallback.
        rank=(r['valid']==0,r['valid']<5,r['objective'] if r['valid'] else r['mean_violation'],-r['rate'],r['resources']['two'])
        if best is None or rank<best[0]:best=(rank,params)
    result=None
    if best and not expired():result=sample(best[1],shots-spent,True)
    status='TIME_LIMIT' if expired() else result['status'] if result else 'RESOURCE_LIMIT'
    report=dict(cpu_seconds=time.process_time()-cpu_start,status=status,case=d.get('case_id'),elapsed=time.monotonic()-started,used=spent,
                diagnosis=('Review sampling budget and constraints; infeasibility not proven' if status=='NO_FEASIBLE_SAMPLE'
                           else 'No tested circuit fits' if status=='RESOURCE_LIMIT' else status),
                budgets=dict(shots=shots,trials=trials,max_p=max_p,seconds=seconds,caps=caps),
                branches=branches,seed_state=x,seed_score=score(d,x) if x is not None else None,
                trials=log,final=result,selected_ids=[i for i,t in zip(d['ids'],result['bits']) if t=='1']
                if status=='FEASIBLE' else [])
    save('report.json',report)
    return report

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('input',type=Path)
    ap.add_argument('--plan',type=Path)
    for name,default in dict(shots=8192,trials=8,max_p=3,seconds=240,seed=17,width=24,depth=2000,two=2500).items():
        ap.add_argument('--'+name.replace('_','-'),type=int,default=default)
    kw=vars(ap.parse_args())
    d=json.loads(kw.pop('input').read_text(encoding='utf-8-sig'))
    plan=kw.pop('plan')
    if plan:
        m=json.loads(plan.read_text(encoding='utf-8-sig'))['model']
        check('model' not in d or d['model']==m,'conflicting sources')
        d['model']=m
    caps={k:kw.pop(k) for k in ('width','depth','two')}
    out=BASE/'work'/('adaptive-'+secrets.token_hex(6))
    r=search(d,out,caps=caps,**kw)
    print(out,r['status'],r['used'],r['selected_ids'],r['final'])
    if r['status']!='FEASIBLE':sys.exit(2)
