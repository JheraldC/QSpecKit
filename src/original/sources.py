# QSpecKit 11. Offline subset: PT11 remains in provenance.
"""Controles aislados de QBugGen y QPipe. No usa proveedores externos."""
import hashlib, json, math, runpy, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
V = ROOT / "vendor"
B = V / "bug"
SRC = B / "packages/qbuglm/src"
AG = B / "packages/agent/src/qbuglm_agent"
BELL = B / "examples/bell_state.qasm"

def require(ok, why):
    if not ok:
        raise ValueError(why)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")

def get_dataset():
    # Solo bajo petición. No redistribuir los datos de terceros en el ZIP.
    import urllib.request
    rel="vendor/pipe/use_cases/benchmark/json/sampled_paintcontrol.json"
    repo,sha=json.loads((ROOT/"upstream.json").read_text())["pipe"]
    url=f"https://raw.githubusercontent.com/{repo}/{sha}/"+rel.removeprefix("vendor/pipe/")
    expected=json.loads((ROOT/"sha256.json").read_text())[rel]
    with urllib.request.urlopen(url,timeout=30) as res:
        body=res.read(100000)
    require(hashlib.sha256(body).hexdigest()==expected,"SHA-256 distinto al original")
    p=ROOT/rel
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():
        require(digest(p)==expected,"Copia existente distinta")
    else:
        p.write_bytes(body)
    print("OK",rel,expected)

def prepare(out):
    require(sys.version_info[:2] == (3,12), "Se requiere Python 3.12")
    out.mkdir(parents=True, exist_ok=True)
    for rel, sha in json.loads((ROOT/"sha256.json").read_text()).items():
        if rel.endswith("sampled_paintcontrol.json"): continue
        require(digest(ROOT/rel)==sha,rel)
    info={"PT11":"not rerun"}
    prompts=runpy.run_path(str(AG/"agents/prompts.py"))
    info["prompt_keys"]=[sorted(d) for d in prompts["_build_prompt_dicts"]()]
    require(all(info["prompt_keys"]) and all(prompts[k] for k in ("BUG_FINDER_STRUCTURED_PROMPT","BUG_FIXER_STRUCTURED_PROMPT")), "prompts")
    result=subprocess.run([sys.executable,"-IB","-c","import sys;sys.path.insert(0,sys.argv[1]);from qbuglm.core.mutator import CircuitMutator",str(SRC)],capture_output=True,text=True)
    info["upstream_import"]={"code":result.returncode,"error":result.stderr.splitlines()[-1:] }
    require(result.returncode and "NameError" in result.stderr and "MutationManifest" in result.stderr,"Revisar adaptación")
    # Apache-2.0. Copia temporal con una única anotación adelantada entre comillas.
    dest=out/"compat"/"qbuglm"
    shutil.copytree(SRC/"qbuglm",dest,ignore=shutil.ignore_patterns("__pycache__"),dirs_exist_ok=True)
    shutil.copyfile(B/"LICENSE",dest.parent/"LICENSE")
    p=dest/"models/mutation.py"
    before=p.read_bytes()
    require(before.count(b"-> MutationManifest:")==1,"Cambio aguas arriba")
    p.write_bytes(b"# Modified by QSpecKit PoC 2026-12-13: quote forward annotation for 3.12.\n"+before.replace(b"-> MutationManifest:", b'-> "MutationManifest":'))
    info["annotation"]=[digest(SRC/"qbuglm/models/mutation.py"),digest(p)]
    sys.path.insert(0,str(dest.parent))
    from qbuglm.core.mutator import CircuitMutator,MutationConfig
    from qbuglm.models.mutation import MutationManifest
    from qbuglm.mutations import MutationRegistry
    d=out/"mutants"
    m=CircuitMutator(MutationConfig(output_dir=d,strategies=["gate_removal","gate_duplication"],seed=17)).mutate_circuit(BELL.read_text(),"bell")
    m.save(d/"manifest.json")
    m=MutationManifest.load(d/"manifest.json")
    info["PT08"]={"registered":sorted(MutationRegistry.list_strategy_names()),"mutants":{x.filename:digest(d/x.filename) for x in m.mutants},"original":digest(BELL),"normalized":digest(d/"bell_original.qasm")}
    require(len(m.mutants)==4 and len(info["PT08"]["registered"])==9,"Mutantes o registro")
    save(out/"sources.json",info)
    print(info)
    return m.mutants

if __name__=="__main__":
    if sys.argv[1:]==["--fetch-data"]:
        get_dataset()
    else:
        prepare(ROOT/"run")
