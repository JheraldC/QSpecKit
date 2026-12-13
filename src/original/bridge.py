"""PT02-PT06. Predeterminado local. La opción remota exige cuota gratuita comprobada."""
import argparse, json
from classiq.interface.executor.execution_preferences import ExecutionPreferences
from classiq.interface.generator.model.constraints import Constraints
from classiq.interface.generator.model.preferences.preferences import Preferences
from importlib.metadata import version
from sources import ROOT,save,require,digest
from classiq import qfunc, Output, QArray, QBit, allocate, H, X, control, create_model, synthesize, export, TargetLanguage

@qfunc
def main(q: Output[QArray[QBit]]):
    allocate(2,q)
    H(q[0])
    control(q[0],lambda: X(q[1]))

def probe():
    parser=argparse.ArgumentParser()
    parser.add_argument("--confirm-free-synthesis",action="store_true",help="Solo tras verificar acceso, autorización y coste adicional cero.")
    args=parser.parse_args()
    out=ROOT/"run"
    out.mkdir(exist_ok=True)
    require(version("classiq")=="1.39.1","Comprobar API y acceso de otra versión")
    info={"sdk":version("classiq"),"remote_requested":args.confirm_free_synthesis,"cost_verified_by_script":False}
    try:
        # Comprobación local interna específica del SDK fijado. No exporta secretos.
        from classiq._internals.client import client
        tm=client()._token_manager
        usable=tm.has_usable_access_token() and not tm.is_authentication_skipped
        info["usable_local_session"]=usable
    except Exception as e:
        usable=False
        info["local_probe_error"]={"type":type(e).__module__+"."+type(e).__name__, "winerror":getattr(e,"winerror",None),"errno":getattr(e,"errno",None),"function":getattr(e,"funcname",None)}
    info.update(PT02="Acceso y cuota sin confirmar",PT03="Pendiente",PT04="Bloqueada",PT05="Bloqueada",PT06="Bloqueada")
    save(out/"bridge.json",info)
    info["constraint_fields"]=sorted(Constraints.model_fields)
    info["timeout_seconds"]=90
    model=create_model(main,constraints=Constraints(max_width=2),preferences=Preferences(timeout_seconds=90,random_seed=17),execution_preferences=ExecutionPreferences(random_seed=17))
    parsed=json.loads(str(model))
    require(parsed["constraints"]["max_width"]==2 and parsed["preferences"]["timeout_seconds"]==90,"Configuración Qmod")
    # Vista reproducible, nunca como entrada del sintetizador. Guardar aparte el modelo bruto.
    def view(v):
        if isinstance(v,list):
            return list(map(view,v))
        if isinstance(v,dict):
            return {k:sorted(w) if k=="basis_gates" and isinstance(w,list) else view(w)
                    for k,w in v.items() if k not in {"file_name","uuid","back_ref","compressed_debug_info"}}
        return v
    save(out/"structure.json",view(parsed))
    info["structural_hash"]=digest(out/"structure.json")
    path=out/"bell_model.json"
    path.write_bytes(str(model).encode("utf-8"))
    info.update(PT03="Modelo local generado. Síntesis pendiente",model_hash=digest(path))
    save(out/"bridge.json",info)
    print(info)
    if not args.confirm_free_synthesis:
        return
    require(usable,"Autenticar previamente en el SDK. Confirmar la cuota sin coste antes de reintentar.")
    # Una única solicitud explícita. Sin ejecución en hardware.
    prog=synthesize(model)
    info.update(PT02="Acceso confirmado por síntesis. Cuota declarada por operador",PT03="Sintetizado")
    save(out/"bridge.json",info)
    txt=export(prog,target_language=TargetLanguage.QASM2)
    require(txt.strip() and "OPENQASM 2" in txt,"Revisar formato exportado")
    path=out/"classiq.qasm"
    path.write_bytes(txt.encode())
    info.update(PT04="Exportado",qasm_sha256=digest(path))
    save(out/"bridge.json",info)
    from checks import qasm2,assess
    c=qasm2.loads(txt)
    info.update(PT05="Importado")
    save(out/"bridge.json",info)
    require(c.num_qubits==2,"Inspeccionar auxiliares y mapa de salida")
    if c.num_clbits==0:
        c.measure_all()
        info["added_measurements_on_copy"]=True
    info["result"]=assess(c)
    info["PT06"]="Simulado"
    save(out/"bridge.json",info)
    require(info["result"]["accepted"],"Bell no aceptado")
    print(info)
if __name__=="__main__":
    probe()
