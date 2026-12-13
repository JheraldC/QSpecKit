"""Check evidence against the run pins published outside each receipt."""
import sys
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'src'))
import offline
from guard import inspect_run
from contract import *
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal
from forms import TYPES
class Output(BaseModel):
    model_config=ConfigDict(extra='allow',strict=True,allow_inf_nan=False)
class Metric(Output):
    width:int
    depth:int
    two:int
    gates:int
class Export(Output):
    file:str
    sha256:str=Field(pattern='^[a-f0-9]{64}$')
    gamma:float
    beta:float
    logical_to_wire:list[int]
    norm:Metric
    raw:Metric
class Candidate(Output):
    id:str
    worst:Metric
    files:list[Export]=Field(min_length=4,max_length=4)
    eligible:bool
class Manifest(Output):
    schema_:Literal['kernel-v1']=Field(alias='schema')
    model_hash:str
    search_hash:str
    selected:Candidate|None
    provider:str
    candidates:int
    caps:dict[str,int]
    status:Literal['SELECTED','NO_CANDIDATE']
class Sample(Output):
    case_id:str
    artifact_hash:str
    point:int
    bitstring:str|None
    objective:float|None
    violated_ids:list[str]|None
    selected_ids:list[str]
    status:Literal['OK','NO_FEASIBLE_SAMPLE']
    shots:Literal[6144]
    results:list[dict]=Field(min_length=4,max_length=4)
class Verdict(Output):
    checks:dict[str,bool]
    status:Literal['PASS','FAIL']
    R0:bool
    R1:bool
    points:list[dict]=Field(min_length=4,max_length=4)
    selected:str|None
    gap:float|None
    artifact_hash:str
class Receipt(Output):
    public:str=Field(pattern='^[a-f0-9]{64}$')
    signature:str=Field(pattern='^[a-f0-9]{128}$')
    payload:dict
def main():
    if '--schemas' in sys.argv:
        for cls in TYPES+[Manifest,Sample,Verdict,Receipt]:
            dump(BASE/'schemas'/(cls.__name__.lower()+'.json'),cls.model_json_schema())
    results={}
    for name,pin in read(BASE/'pins.json').items():
        d=BASE/'evidence'/name/'sealed'
        status=inspect_run(d,*pin.split())
        receipt=Receipt.model_validate(read(d/'receipt.json'))
        assert receipt.payload['summative']==False
        expected='BLOCKED' if name=='CQ' else 'PASS'
        check(status==expected,name)
        if name=='CQ':
            check(not read(d/'try1/blocked.json')['remote_requested'],'remote')
            results[name]=dict(status=status)
            continue
        rows=[]
        for i in (1,2):
            root=d/f'try{i}'
            ver=Verdict.model_validate(read(root/'verdict.json'))
            man=Manifest.model_validate(read(root/'manifest.json'))
            sample=Sample.model_validate(read(root/'sample.json'))
            check(ver.artifact_hash==sample.artifact_hash==hashobj(read(root/'manifest.json')),'hash')
            check(ver.status==('FAIL' if i==1 else 'PASS'),'cycle')
            check(ver.status=='FAIL' or all(ver.checks.values()),'acceptance')
            check(man.selected.eligible,'ineligible')
            rows.append(dict(status=ver.status,provider=man.provider,metrics=man.selected.worst.model_dump(),strategy=man.selected.id,
                             fidelity_min=min(x['fidelity'] for x in ver.points),tvd_max=max(x['tvd'] for x in ver.points),
                             failures=[k for k,v in ver.checks.items() if not v],shots=sample.shots,point=sample.point))
        results[name]=rows
    check(results['D1']==results['Replay'],'replay summary')
    for i in [1,2]:
        d=BASE/'evidence/D1/sealed'/f'try{i}'
        r=BASE/'evidence/Replay/sealed'/f'try{i}'
        check(read(d/'search.json')==read(r/'search.json'),'circuits')
        check(read(d/'sample.json')['results']==read(r/'sample.json')['results'],'samples')
    if '--schemas' in sys.argv:dump(BASE/'evidence/verified.json',results)
    print('All five receipts verified. D1 reproduced, including circuits and seeded counts.')
if __name__=='__main__':main()
