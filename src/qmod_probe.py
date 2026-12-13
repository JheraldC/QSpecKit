"""Ruta Classiq de preparación local. Ninguna llamada de red autorizada."""
from contract import ROOT,read,dump,ising,sha,check
import classiq as cq
import json
from importlib.metadata import version

class Classiq:
    name="classiq"
    def __init__(self, authorized_synthesis=None, verified_map=None):
        self.submit=authorized_synthesis
        self.resolve_map=verified_map
        self.prepared_hash=None
    def prepare(self,h):
        terms=[cq.PauliTerm(pauli=[cq.Pauli.Z if i in idx else cq.Pauli.I for i in range(h['n'])],coefficient=v) for idx,v in h["terms"]]
        @cq.qfunc
        def main(gamma:cq.CReal,beta:cq.CReal,q:cq.Output[cq.QArray[cq.QBit]]):
            cq.allocate(4,q)
            cq.qaoa_init(q)
            cq.qaoa_layer(gamma,2*beta,terms,q)
        model=cq.create_model(main,constraints=cq.Constraints(max_width=4),preferences=cq.Preferences(timeout_seconds=90,random_seed=17))
        self.prepared_hash=sha(str(model).encode())
        self.args=[arg["name"] for arg in next(f for f in json.loads(str(model))["functions"] if f["name"]=="main")["positional_arg_declarations"]]
        return model
    def candidates(self,prepared):
        # La PoC no suministra cliente remoto ni credenciales. Futuro: función autorizada y mapa verificado.
        if self.submit is None or self.resolve_map is None:
            raise PermissionError("ACCESS_RESTRICTED: síntesis Classiq deshabilitada")
        yield "classiq",self.submit(prepared)
    def bind_export(self,candidate,gamma,beta):
        if self.resolve_map is None:raise PermissionError("mapping required")
        bound=cq.assign_parameters(candidate,{"gamma":gamma,"beta":beta})
        text=cq.export(bound,target_language=cq.TargetLanguage.QASM2)
        wires=self.resolve_map(bound,text)
        check(wires==list(range(4)),"El perfil D0 solo acepta mapa identidad certificado")
        return text,wires
