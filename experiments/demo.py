import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from supervisor import *
from types import SimpleNamespace
def d2():
    return dict(case_id='D2',ids=['E','F','G','H'],cost=[3,1,4,5],penalty=20,rules=[['cover',0,1],['cover',2,3],['requires',0,2]])
def config(path):
    return SimpleNamespace(folder=Path(path),arm='C',host='codex',approved=False,model='ND',case=d2(),engine='qiskit',bq=0,exchange=None,mode='CODEX_CURRENT_SESSION',usage=lambda:dict(total=None))
if __name__=='__main__': Supervisor(config(sys.argv[1])).run()
