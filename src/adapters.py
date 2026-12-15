"""QSpecKit v11. Formative Qrisp port + optimizer for live, bound exports."""
from contract import *
from engine import Local
from qiskit import qasm2,transpile
import numpy as np
class QrispProvider:
    name="qrisp-0.6.3"
    def __init__(self,model):self.model=model
    def prepare(self,h):
        from importlib.metadata import version
        check(version("qrisp")=="0.6.3","version")
        from qrisp import QuantumVariable
        from qrisp.algorithms.qaoa.problems.QUBO import QUBO_problem
        check(ising(self.model)==h,"mismatched input")
        q=np.diag(np.array(self.model["linear"],float))
        for i,j,v in self.model["quadratic"]: q[i,j]=v
        var=QuantumVariable(4)
        circ,pars=QUBO_problem(q).compile_circuit(var,1)
        check(list(map(str,pars))==["gamma_0","beta_0"] and list(circ.qubits)==list(var.reg),"order")
        return circ,pars,float(np.sqrt(np.linalg.norm(q)))
    def candidates(self,prepared):
        yield "qr",prepared
    def bind_export(self,candidate,gamma,beta):
        circ,pars,scale=candidate
        c=circ.bind_parameters({pars[0]:scale*gamma,pars[1]:beta}).to_qiskit()
        t=transpile(c,basis_gates=["h","rx","rz","cx"],optimization_level=0,seed_transpiler=17)
        check(t.layout is None,"permutation")
        return qasm2.dumps(t),list(range(4))

def provider(name,m):
    if name=="qiskit":return Local()
    if name=="qrisp":return QrispProvider(m)
    if name=="classiq":
        from qmod_probe import Classiq
        return Classiq()
    raise ValueError(name)

