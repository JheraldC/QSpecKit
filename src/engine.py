"""Motor local de síntesis y selección. Sin referencia privada, optimizador clásico ni etiqueta de brazo."""
from contract import *
from qiskit import qasm2, transpile
from qiskit.quantum_info import SparsePauliOp
from qiskit.circuit.library import qaoa_ansatz
import time,sys

def metric(c):
    return dict(width=c.num_qubits,depth=c.depth(),two=sum(len(x.qubits)==2 for x in c.data),gates=c.size(),ops=dict(c.count_ops()))
def fits(values,caps):
    return all(values[k]<=v for k,v in caps.items())
def normalize(c):
    return transpile(c,basis_gates=BASIS,optimization_level=1,seed_transpiler=17)
def ranking(r):
    v=r["worst"]
    return (v["depth"],v["two"],v["gates"],r["id"])
def choose(rows,caps):
    pool=[r for r in rows if fits(r['worst'],caps)]
    return min(pool,key=ranking) if pool else None

class Local:
    name="qiskit-local"
    def prepare(self,h):
        terms=[("Z"*len(sites),sites,v) for sites,v in h["terms"]]
        op=SparsePauliOp.from_sparse_list(terms,num_qubits=h["n"])
        return qaoa_ansatz(op,reps=1,flatten=True)
    def candidates(self,prepared):
        # Solo se reordenan exponentes ZZ que conmutan. No se construyen puertas a mano.
        pos=[i for i,g in enumerate(prepared.data) if g.operation.name=="rzz"]
        if pos:
            check(all(g.operation.name in ("rzz","rz") for g in prepared.data[min(pos):max(pos)+1]),"noncommuting block")
        for strategy in ("serial","matching"):
            variant=prepared.copy()
            if strategy=="matching":
                todo=[prepared.data[i] for i in pos]
                ordered=[]
                while todo:
                    used=set()
                    for g in todo[:]:
                        if not used.intersection(g.qubits):
                            used.update(g.qubits)
                            ordered.append(g)
                            todo.remove(g)
                for i,g in zip(pos,ordered): variant.data[i]=g
            for opt in (0,2):
                t=transpile(variant,basis_gates=["h","rx","rz","cx"],optimization_level=opt,seed_transpiler=17)
                check(t.layout is None and t.num_qubits==4,"unexpected layout")
                yield f"{strategy}-L{opt}",t
    def bind_export(self,candidate,gamma,beta):
        params={p.name:p for p in candidate.parameters}
        check(set(params)=={"γ[0]","β[0]"},"angles")
        bound=candidate.assign_parameters({params["γ[0]"]:gamma,params["β[0]"]:beta})
        check(not bound.parameters and not bound.num_clbits,"unbound")
        return qasm2.dumps(bound),list(range(4))

def synthesize(model,provider:Provider,folder,caps=R1):
    start=time.perf_counter()
    h=ising(model)
    prepared=provider.prepare(h)
    rows=[]
    for label,candidate in provider.candidates(prepared):
        files=[]
        for i,(g,b) in enumerate(POINTS):
            text,wires=provider.bind_export(candidate,g,b)
            stream=text.encode()
            raw=qasm2.loads(text)
            check(not raw.num_parameters and not raw.num_clbits,"unitary")
            norm=normalize(raw)
            rel=f"{label}/p{i}.qasm"
            path=folder/rel
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(stream)
            files.append(dict(file=rel,sha256=sha(stream),gamma=g,beta=b,logical_to_wire=wires,
                              raw=metric(raw),norm=metric(norm)))
        worst={k:max(f["norm"][k] for f in files) for k in ("width","depth","two","gates")}
        rows.append(dict(id=label,files=files,worst=worst,R0=fits(worst,R0),R1=fits(worst,R1),eligible=fits(worst,caps)))
    winner=choose(rows,caps)
    dump(folder/"search.json",rows)
    dump(folder/"model.json",model)
    dump(folder/"ising.json",h)
    result=dict(schema="kernel-v1",provider=provider.name,model_hash=hashobj(model),caps=caps,
                template_count=1,candidates=len(rows),bindings=4*len(rows),
                selected=winner,search_hash=hashobj(rows),status="SELECTED" if winner else "NO_CANDIDATE",
                seconds=time.perf_counter()-start)
    dump(folder/"manifest.json",result)
    return result
if __name__=="__main__":
    r=synthesize(read(sys.argv[1]),Local(),Path(sys.argv[2]))
    print(r["status"],r["selected"]["id"] if r["selected"] else "-",r["seconds"])
