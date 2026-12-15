"""PT05 a PT12. Solo controles locales, sin credenciales ni síntesis."""
import sys, runpy, subprocess, platform, math
from importlib.metadata import version
from sources import ROOT, BELL, AG, require, prepare, save, digest
from qiskit import qasm2, qasm3, transpile
from qiskit.quantum_info import Statevector, state_fidelity
from qiskit_aer import AerSimulator

out=ROOT/"run"
shots=4096
seed=17
sim=AerSimulator(method="statevector",device="CPU",max_parallel_threads=2)
checker=runpy.run_path(str(AG/"core/validator.py"))
ref=Statevector([1/math.sqrt(2),0,0,1/math.sqrt(2)])
def measures(c):
    c=c.remove_final_measurements(inplace=False)
    require(all(x.operation.name not in ("measure","barrier","reset") for x in c.data),"Solo controles unitarios")
    return c

def counts(c):
    r=sim.run(transpile(c,sim,seed_transpiler=seed,optimization_level=1),shots=shots,seed_simulator=seed).result().get_counts()
    require(sum(r.values())==shots,"shots")
    return dict(r)

def resources(c):
    return dict(width=c.num_qubits,depth=c.depth(),gates=c.size(),two=sum(len(i.qubits)==2 for i in c.data),ops=dict(c.count_ops()))
def limits(r,caps):
    return all(r[k]<=v for k,v in caps.items())
def assess(c):
    bare=measures(c)
    require(bare.num_qubits==2 and c.num_clbits==2,"Contrato Bell")
    z=counts(c)
    tv=checker["_compare_distributions"]({"00":shots//2,"11":shots//2},z,shots,0.05)
    sv=Statevector.from_instruction(bare)
    fid=checker["_compare_statevectors"](ref,sv,1-1e-9)
    norm=transpile(bare,basis_gates=["rz","sx","x","cx"],optimization_level=1,seed_transpiler=seed)
    require(state_fidelity(sv,Statevector.from_instruction(norm))>=1-1e-9,"Normalización")
    r=resources(norm)
    require(set(r["ops"])<={"rz","sx","x","cx"},"base")
    ok=bool(tv.passed and fid.passed)
    r1=limits(r,dict(width=4,depth=80,two=40))
    return dict(counts=z,tvd=float(tv.score),fidelity=float(fid.score),semantic=ok,
                raw=resources(bare),normalized=r,R0=limits(r,dict(width=6)),R1=r1,accepted=ok and r1)

def main():
    checks=subprocess.run([sys.executable,"-m","pip","check"],capture_output=True,text=True)
    require(checks.returncode==0,checks.stdout+checks.stderr)
    report={"PT01":{"python":sys.version,"platform":platform.platform(),"pip_check":checks.stdout.strip(),
                    "versions":{n:version(n) for n in ("classiq","qiskit","qiskit-aer","qiskit-qasm3-import","numpy")}},
            "source":"Bell QBugLM y controles locales. Sin exportación de Classiq.","shots":shots,"seed":seed}
    comparison=checker["_compare_distributions"]
    controls=[comparison({"00":shots},c,shots,0.05).score for c in ({"00":shots},{"11":shots})]
    require(controls==[0,1],"TVD de referencia")
    report["TVD_identical_disjoint"]=controls
    mutants=prepare(out)
    bell=qasm3.loads(BELL.read_text())
    b=assess(bell)
    require(b["accepted"],"control Bell")
    local=qasm2.dumps(bell)
    (out/"local.qasm").write_text(local)
    back=assess(qasm2.loads(local))
    require(back["accepted"],"QASM2")
    report["PT05-06"]={"qasm3":b,"qasm2_local":back}
    report["PT07-09"]={}
    for m in mutants:
        path=out/"mutants"/m.filename
        v=assess(qasm3.loads(path.read_text()))
        # Control de paridad sin mediciones. El original impone además igualdad de puertas.
        a=out/"unitary_reference.qasm"
        t=out/("unitary_"+m.filename)
        for src,target in [(BELL,a),(path,t)]:
            target.write_text(src.read_text().replace("measure q -> c;",""))
        old=checker["validate_circuit"](str(a),str(t),0.05,1-1e-9,shots)
        require(old.method=="fidelity" and abs(old.score-v["fidelity"])<1e-9,"Paridad de fidelidad")
        v["original"]={"passed":bool(old.passed),"gate_equal":bool(old.gate_count_passed),"fidelity":float(old.score)}
        require(v["accepted"]==(m.strategy=="gate_duplication"),m.filename)
        report["PT07-09"][m.filename]=v
    phase=assess(qasm3.loads(BELL.read_text().replace("measure","z q[0];\nmeasure")))
    require(phase["tvd"]<=0.05 and not phase["accepted"],"Fase relativa")
    report["phase"]=phase
    r=b["normalized"]
    report["PT10"]={}
    for k in ("width","depth","gates","two"):
        a=limits(r,{k:r[k]})
        f=limits(r,{k:r[k]-1})
        require(a and not f,k)
        report["PT10"][k]={"value":r[k],"at_limit":a,"minus_one":f}
    asym=BELL.read_text().replace("h q[0];\ncx q[0], q[1];","x q[0];")
    (out/"asym.qasm").write_text(asym)
    report["PT12"]={}
    for case,qasm,order in [("direct",asym,[0,1]),("cross",asym.replace("measure q -> c;","c[1] = measure q[0];\nc[0] = measure q[1];"),[1,0])]:
        c=qasm3.loads(qasm)
        raw=counts(c)
        wires={c.find_bit(i.qubits[0]).index:c.find_bit(i.clbits[0]).index for i in c.data if i.operation.name=="measure"}
        require(wires==dict(enumerate(order)),"Mapa")
        def decode(idx):
            return {"".join(key[-1-i] for i in idx):n for key,n in raw.items()}
        correct=decode(order)
        wrong=decode(order[::-1])
        require(correct=={"10":shots} and wrong=={"01":shots},"Orden")
        report["PT12"][case]={"raw":raw,"q_to_c":order,"canonical":correct,"inverted":wrong}
    save(out/"checks.json",report)
    print("OK controles locales",b,report["PT12"])

if __name__=="__main__":
    main()
