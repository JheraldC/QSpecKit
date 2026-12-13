"""Consumidor independiente de las etiquetas A/C. Solo usa muestras, modelo y contrato públicos."""
import sys
from contract import *
from qiskit import qasm2
from qiskit_aer import AerSimulator

def consume(folder,seal,case):
    manifest=read(folder/"manifest.json")
    check(hashobj(manifest)==seal and manifest["status"]=="SELECTED","manifest")
    model=read(folder/"model.json")
    check(hashobj(model)==manifest["model_hash"] and model["ids"]==case["ids"],"model")
    sim=AerSimulator(method="statevector",device="CPU",max_parallel_threads=2)
    results=[]
    for p,meta in enumerate(manifest["selected"]["files"]):
        raw=(folder/meta["file"]).read_bytes()
        check(sha(raw)==meta["sha256"],"sha")
        c=qasm2.loads(raw.decode())
        wires=meta["logical_to_wire"]
        check(c.num_qubits==4 and sorted(wires)==list(range(4)) and not c.num_clbits,"map")
        c.measure_all()
        batches=[]
        observed={}
        for seed in SEEDS:
            counts=dict(sim.run(c,shots=SHOTS,seed_simulator=seed).result().get_counts())
            check(sum(counts.values())==SHOTS,"shots")
            cost=valid=0
            for rawbits,n in counts.items():
                bits="".join(rawbits[-1-i] for i in wires)
                x=list(map(int,bits))
                energy=model["constant"]+sum(a*b for a,b in zip(model["linear"],x))+sum(v*x[i]*x[j] for i,j,v in model["quadratic"])
                cost+=energy*n
                def valid_rule(rule):
                    kind,i,*other=rule
                    if kind=="must":return x[i]
                    if kind=="count":return sum(x)==i
                    j,=other
                    return {"cover":x[i]+x[j]>=1,"mutex":x[i]*x[j]==0,
                            "requires":x[i]<=x[j]}[kind]
                if all(valid_rule(rule) for rule in case["rules"]):
                    valid+=n
                    observed[bits]=sum(a*b for a,b in zip(case["cost"],x))
            batches.append(dict(seed=seed,counts=counts,mean=cost/SHOTS,feasible=valid/SHOTS))
        best=min(observed,key=lambda b:(observed[b],b)) if observed else None
        results.append(dict(point=p,mean=sum(t["mean"] for t in batches)/len(batches),batches=batches,
                            best=best,objective=observed.get(best),qasm_hash=meta["sha256"]))
    r=min(results,key=lambda t:(t["mean"],t["point"]))
    bits=r["best"]
    return dict(case_id=case["case_id"],artifact_hash=seal,point=r["point"],results=results,
                status="OK" if bits else "NO_FEASIBLE_SAMPLE",bitstring=bits,objective=r["objective"],
                violated_ids=[] if bits else None,selected_ids=[v for v,b in zip(case["ids"],bits) if b=="1"] if bits else [],
                angles=POINTS[r["point"]],transform="measure_all on copy, q[i] -> c[i]",shots=len(results)*SHOTS*len(SEEDS))
if __name__=="__main__":
    dump(Path(sys.argv[3]),consume(Path(sys.argv[1]),sys.argv[2],read(sys.argv[4])))
