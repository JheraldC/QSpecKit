"""Stage a fresh single-user workspace. No shared experiment files."""
import sys,shutil
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]

def stage(dest):
    dest.mkdir(parents=True,exist_ok=False)
    for rel in ('CONSTITUTION.md','src/contract.py','src/engine.py','adaptive/qaoa.py'):
        target=dest/rel
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(BASE/rel,target)
    for name in ('quantum-specify','quantum-plan','quantum-synthesize','quantum-converge'):
        folder=dest/'.agents'/'skills'/name
        folder.mkdir(parents=True)
        source=BASE/('adaptive' if name in ('quantum-synthesize','quantum-converge') else 'skills')
        shutil.copyfile(source/name/'SKILL.md',folder/'SKILL.md')
    (dest/'AGENTS.md').write_text("""Consulta CONSTITUTION.md. Usa quantum-specify, quantum-plan, quantum-synthesize y quantum-converge en ese orden.
En este espacio local las entregas son archivos. Usa los requisitos y datos pÃºblicos del usuario. Si faltan decisiones necesarias, solicita aclaraciÃ³n.
El ejemplo completo está en examples/. Para un proyecto propio trabaja en la raíz con request.md, data.json y profile.json.
P1 guarda spec.yaml y P2 plan.json con model en qubo-v1. MantÃ©n source.json con ids, cost, rules y penalty derivados de la especificaciÃ³n.
Los Ã­ndices inician en cero. cost es el vector lineal a minimizar. Cada regla se representa como una lista con nombre y argumentos.
Admite count k, must i, mutex i j, requires i j y cover i j. La penalizaciÃ³n debe superar la suma de valores absolutos de cost.
Si el encargo no es representable no omitas requisitos. Detente y explica el lÃ­mite.
El perfil adaptativo consta de los lÃ­mites entregados por el usuario o los valores por defecto de adaptive/qaoa.py. No uses el perfil histÃ³rico R1.
""",encoding='utf8')
    return dest

if __name__=='__main__':
    print(stage(Path(sys.argv[1]).resolve()))
