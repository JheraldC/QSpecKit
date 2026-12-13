"""Creates clean candidate workspaces, never launches A/C."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import offline
from cases import *
from forms import TYPES
from controller import SKILLS
BASE=ROOT.parent
def stage(folder,case,arm,host,profile):
    folder.mkdir(parents=True,exist_ok=False)
    (folder/'request.md').write_text(request(case),'utf8')
    dump(folder/'data.json',case)
    dump(folder/'profile.yaml',profile)
    if arm=='C':
        (folder/'CONSTITUTION.md').write_bytes((BASE/'CONSTITUTION.md').read_bytes())
        for n in SKILLS.values():
            rel=Path('skills')/n/'SKILL.md'
            dest=folder/('.agents' if host=='codex' else '.claude')/rel
            dest.parent.mkdir(parents=True)
            dest.write_bytes((BASE/rel).read_bytes())
    for cls in TYPES:
        if arm=='C' or cls.__name__ in ('Submit','Stop'):
            dump(folder/(cls.__name__.lower()+'.schema.json'),cls.model_json_schema())
    (folder/'PROMPT.md').write_text('Resuelve request.md de acuerdo con data.json y profile.yaml. Sigue el turno actual y su esquema. '+
        ('Activa únicamente la skill indicada en cada fase. Lee la constitución.' if arm=='C' else 'Entrega directamente submit con tu propio modelo matemático.'),'utf8')
def prepare(dest,host):
    profile=settings('qiskit',0)
    schedule=[]
    for block,order in [(1,['S1','S2','M1','M2']),(2,['M2','M1','S2','S1'])]:
        for name in order:
            first=(name in ['S1','M2'])==(block==1)
            hashes=[]
            for arm in ('AC' if first else 'CA'):
                rel=f'B{block}-{name}-{arm}'
                folder=dest/rel
                stage(folder,make(name),arm,host,profile)
                hashes.append({k:sha((folder/k).read_bytes()) for k in ['request.md','data.json','profile.yaml','submit.schema.json','stop.schema.json']})
                schedule.append(dict(id=rel,shared=hashes[-1],status='NOT_STARTED'))
            check(hashes[0]==hashes[1],'asymmetry')
    dump(dest/'schedule.json',schedule)
    return schedule
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('destination',type=Path)
    p.add_argument('--host',choices=['codex','claude'],default='codex')
    a=p.parse_args()
    print(len(prepare(a.destination,a.host)),'prepared only')
