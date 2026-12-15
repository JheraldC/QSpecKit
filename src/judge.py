"""Juez de laboratorio. No se importa desde el motor o el consumidor."""
import sys,runpy,itertools
import numpy as np
from qiskit import qasm2,transpile
from qiskit.quantum_info import Statevector
from contract import *
src=ROOT/"original/vendor/bug/packages/agent/src/qbuglm_agent/core/validator.py"
check(sha(src.read_bytes())==read(ROOT/"original/sha256.json")[src.relative_to(ROOT/"original").as_posix()],"QBugCheck")
qb=runpy.run_path(str(src))

def oracle(case):
    # Referencia autónoma, derivada de las reglas originales. Sin QUBO del candidato.
    table={}
    for z in range(16):
        bits=f"{z:04b}"[::-1]
        chosen={i for i,b in enumerate(bits) if b=="1"}
        f=sum(case["cost"][i] for i in chosen)
        violations=0
        for rule in case["rules"]:
            kind,*args=rule
            if kind=="cover": violations+=int(chosen.isdisjoint(args))
            elif kind=="mutex": violations+=int(set(args)<=chosen)
            elif kind=="requires": violations+=int(args[0] in chosen and args[1] not in chosen)
            elif kind=="must": violations+=int(args[0] not in chosen)
            elif kind=="count": violations+=(len(chosen)-args[0])**2
            else: raise ValueError("unknown rule")
        table[bits]=dict(objective=f,ok=violations==0,energy=f+case["penalty"]*violations)
    feasible={b:t["objective"] for b,t in table.items() if t["ok"]}
    check(feasible,"infeasible case")
    star=min(feasible.values())
    return table,star,sorted(k for k,v in feasible.items() if v==star)
def target(table,g,b):
    phase=np.exp(-1j*g*np.array([t["energy"] for t in table.values()]))/4
    rx=np.array([[np.cos(b),-1j*np.sin(b)],[-1j*np.sin(b),np.cos(b)]])
    return np.kron(np.kron(rx,rx),np.kron(rx,rx))@phase
def integrity(root,seal):
    man=read(root/"manifest.json")
    check(hashobj(man)==seal,"manifest checksum")
    check(hashobj(read(root/"model.json"))==man["model_hash"],"source checksum")
    rows=read(root/"search.json")
    check(man['search_hash']==hashobj(rows) and man["selected"] in rows,"search checksum")
    check(len(man["selected"]["files"])==len(POINTS),"point count")
    for i,meta in enumerate(man["selected"]["files"]):
        check((meta["gamma"],meta["beta"])==POINTS[i],"angles")
        check(meta["file"]==man["selected"]["id"]+f"/p{i}.qasm","file")
        path=root/meta["file"]
        check(path.resolve().is_relative_to(root.resolve()) and not path.is_symlink() and path.stat().st_size<=100000,"file scope")
        raw=path.read_bytes()
        check(sha(raw)==meta["sha256"],"QASM checksum")
        check([l.strip() for l in raw.decode().splitlines() if "include" in l]==['include "qelib1.inc";'],"include")
    return man
def audit(root,seal,measurements,case):
    m=integrity(root,seal)
    table,star,opts=oracle(case)
    model=read(root/"model.json")
    wrong=[]
    spins=read(root/"ising.json")
    check(spins["n"]==4,"spin register")
    translation=[]
    for bits,t in table.items():
        v=[i for i,b in enumerate(bits) if b=='1']
        got=model["constant"]+sum(model["linear"][i] for i in v)+sum(a for i,j,a in model["quadratic"] if i in v and j in v)
        spin=spins["offset"]+sum(c*math.prod(1-2*int(bits[i]) for i in sites) for sites,c in spins["terms"])
        check(math.isfinite(spin) and math.isfinite(got),"nonfinite")
        if abs(spin-got)>1e-10:translation.append(bits)
        if abs(got-t["energy"])>1e-10:wrong.append(dict(x=bits,delta=got-t["energy"]))
    check(model["ids"]==case["ids"] and m["caps"]==R1 and measurements["shots"]==4*len(SEEDS)*SHOTS,"contract")
    check(measurements["artifact_hash"]==seal and measurements["case_id"]==case["case_id"],"consumer identity")
    check(len(measurements["results"])==4,"missing angles")
    details=[]
    for i,meta in enumerate(m["selected"]["files"]):
        c=qasm2.loads((root/meta["file"]).read_text())
        check(c.num_qubits==4 and not c.num_clbits and not c.num_parameters and meta["logical_to_wire"]==[0,1,2,3],"wire or free parameter")
        check(all(item.operation.name in ["rx","rz","h","cx"] for item in c.data),"unitary basis")
        t=transpile(c,basis_gates=BASIS,seed_transpiler=17,optimization_level=1)
        metrics=dict(width=t.num_qubits,depth=t.depth(),two=sum(op.operation.num_qubits==2 for op in t.data),gates=t.size())
        check(all(meta["norm"][k]==v for k,v in metrics.items()) and set(t.count_ops())<=set(BASIS),"audit metrics")
        ref=target(table,*POINTS[i])
        sv=Statevector.from_instruction(c)
        probs=sv.probabilities()
        fid=qb["_compare_statevectors"](Statevector(ref),sv,1-1e-8)
        # TVD exacta: diccionarios de probabilidad normalizada, denominador 1.
        tvd=qb["_compare_distributions"](dict(zip(table,abs(ref)**2)),dict(zip(table,probs)),1,1e-6)
        normfid=qb["_compare_statevectors"](sv,Statevector.from_instruction(t),1-1e-8)
        masses=[sum(float(p) for p,k in zip(probs,table) if k in keys)
                for keys in ({b for b,x in table.items() if x['ok']},opts)]
        samples=measurements["results"][i]
        check(samples["qasm_hash"]==meta["sha256"] and samples["point"]==i,"consumer hash")
        check([b["seed"] for b in samples["batches"]]==SEEDS,"seeds")
        mean=feas=optimal=0
        valid=set()
        for batch in samples["batches"]:
            counts=batch["counts"]
            check(sum(counts.values())==SHOTS and all(type(n)==int and n>0 for n in counts.values()),"shot count")
            for raw,n in counts.items():
                x=raw[::-1]
                mean+=table[x]["energy"]*n
                if table[x]["ok"]:
                    valid.add(x)
                    feas+=n
                if x in opts:optimal+=n
        size=len(SEEDS)*SHOTS
        details.append(dict(point=i,fidelity=float(fid.score),tvd=float(tvd.score),semantic=bool(fid.passed and tvd.passed and normfid.passed),
            metrics=metrics,feasible_mass=masses[0],optimal_mass=masses[1],observed_feasible=feas/size,observed_optimal=optimal/size,
            public_mean=samples["mean"],audit_mean=mean/size,observed_best=min(valid,key=lambda x:(table[x]["objective"],x)) if valid else None))
    idx=min(range(4),key=lambda i:(details[i]["audit_mean"],i))
    best=details[idx]["observed_best"]
    x=measurements["bitstring"]
    feasible=x in table and table[x]["ok"]
    gap=table[x]["objective"]-star if feasible else None
    v5=bool(feasible and measurements["status"]=="OK" and measurements["violated_ids"]==[] and tuple(measurements["angles"])==POINTS[idx] and measurements["point"]==idx and x==best and measurements["objective"]==table[x]["objective"] and
         measurements["selected_ids"]==[name for name,bit in zip(case["ids"],x) if bit=="1"] and
         all(abs(y["audit_mean"]-y["public_mean"])<1e-9 for y in details))
    def budget(profile):
        return all(all(k["metrics"][p]<=v for p,v in profile.items()) for k in details)
    status=dict(V0=True,V1=True,V2=not wrong and not translation,V3=all(p["semantic"] for p in details),V4=budget(R1),V5=v5)
    verdict=dict(checks=status,status="PASS" if all(status.values()) else "FAIL",R0=budget(R0),R1=budget(R1),oracle=table,
          f_star=star,optima=opts,mismatches=wrong,translation=translation,points=details,selected=x,gap=gap,artifact_hash=seal,
          agent_tokens=None,expected_point=idx,shots=measurements["shots"])
    return verdict
