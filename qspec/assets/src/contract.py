"""Contrato de intercambio de la prueba. No contiene la referencia del juez."""
from pathlib import Path
from typing import Protocol
import json, hashlib, math
ROOT=Path(__file__).resolve().parent
POINTS=[(0.,0.),(.07,-.23),(.13,.31),(.21,-.41)]
SEEDS=[17,29,43]
SHOTS=512
R0={"width":6}
R1={"width":4,"depth":80,"two":40}
BASIS=["rz","sx","x","cx"]
def check(ok,msg):
    if not ok: raise ValueError(msg)
def read(path):
    return json.loads(Path(path).read_bytes())
def dump(path,data):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes((json.dumps(data,sort_keys=True,indent=2,allow_nan=False,ensure_ascii=False)+"\n").encode())
def sha(b):
    return hashlib.sha256(b).hexdigest()
def hashobj(obj):
    return sha(json.dumps(obj,sort_keys=True,allow_nan=False,separators=(",",":")).encode())
def ising(m):
    """x=(1-Z)/2. Una sola entrada por par. El offset se archiva."""
    ids=m['ids']
    n=len(ids)
    check(m['schema']=='qubo-v1' and n==4 and len(set(ids))==4 and len(m['linear'])==n,'schema')
    def number(v):
        check(type(v) in (int,float) and math.isfinite(v),'coefficient')
        return v
    h=[-number(v)/2 for v in m['linear']]
    offset=number(m['constant'])-sum(h)
    pairs={}
    for i,j,b in m['quadratic']:
        check(type(i)==type(j)==int and 0<=i<j<n and (i,j) not in pairs,'pair')
        v=number(b)/4
        pairs[i,j]=v
        h[i]-=v
        h[j]-=v
        offset+=v
    terms=[([i],v) for i,v in enumerate(h) if v]+[([i,j],v) for (i,j),v in sorted(pairs.items()) if v]
    check(terms,'constant-only model')
    return dict(n=n,offset=offset,terms=terms)
class Provider(Protocol):
    name: str
    def prepare(self, h:dict): ...
    def candidates(self, prepared): ...
    def bind_export(self, candidate, gamma:float, beta:float)->tuple[str,list[int]]: ...
