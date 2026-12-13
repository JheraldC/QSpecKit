"""Local regression tests, no agent and no summative flows."""
from pathlib import Path
import sys,tempfile,shutil,copy
from io import BytesIO
from zipfile import ZipFile
BASE=Path(__file__).resolve().parents[1]
src=BASE/'src'
sys.path[:0]=[str(src),str(src/'original')]
import offline
from run import parse_packet
from forms import TYPES
from controller import tests
from prepare import prepare
from contract import *
from judge import audit,oracle,target,qb
from engine import choose
from guard import inspect_run
from qiskit import qasm2,qasm3
from qiskit.quantum_info import Statevector
from checks import main as bell
from sources import prepare as mutate

def quality(folder):
    case=read(folder/'case.json')
    d=folder/'try2'
    table=oracle(case)[0]
    meta=read(d/'manifest.json')['selected']['files'][1]
    correct=Statevector(target(table,*POINTS[1]))
    c=qasm2.loads((d/meta['file']).read_text())
    check(qb['_compare_statevectors'](correct,Statevector.from_instruction(c),1-1e-8).passed,'positive')
    import qbuglm.core.mutator as gen
    loc=output/'qaoa'
    mut=gen.CircuitMutator(gen.MutationConfig(output_dir=loc,strategies=['gate_removal'],max_mutations_per_strategy=5,seed=17))
    manifest=mut.mutate_circuit(qasm3.dumps(c),'D1_p1')
    manifest.save(loc/'manifest.json')
    results={}
    for item in manifest.mutants:
        circuit=qasm3.loads((loc/item.filename).read_text())
        fid=qb['_compare_statevectors'](correct,Statevector.from_instruction(circuit),1-1e-8)
        results[item.filename]=dict(score=float(fid.score),accepted=bool(fid.passed))
    check(results and any(not x['accepted'] for x in results.values()),'negative')
    return results

def rejects(f):
    try:f()
    except (TypeError,ValueError,PermissionError,IndexError,KeyError) as e:return type(e).__name__
    raise AssertionError('accepted')
def main():
    check(not output.exists(),'new output required')
    output.mkdir(parents=True)
    bundle=(BASE/'provenance/QSpecKit_Motores.zip').read_bytes()
    history={}
    for name in ['QSpecKit_Motores.zip','QSpecKit_Local_D0.zip','QSpecKit_PoC.zip']:
        if history:
            with ZipFile(BytesIO(bundle)) as z:bundle=z.read(next(p for p in z.namelist() if p.endswith(name)))
        history[name]=sha(bundle)
        with ZipFile(BytesIO(bundle)) as z:check(z.testzip() is None,'zip')
    check(history['QSpecKit_Motores.zip']=='1ee4e5b9b184a6e08d8e1c2fea15697c0d470aad49a226be75ff581a3a6fa272','archive')
    dump(output/'archives.json',history)
    fsm=tests()
    dump(output/'states.json',fsm)
    d=BASE/'evidence/D1/sealed'
    key,run=(BASE/'D1.pin').read_text().split()
    check(inspect_run(d,key,run)=='PASS','receipt')
    case=read(d/'case.json')
    good=d/'try2'
    m=read(good/'manifest.json')
    seal=hashobj(m)
    sample=read(good/'sample.json')
    check(audit(good,seal,sample,case)['status']=='PASS','positive')
    negatives={}
    for label,data in [('fake_status',b'{"action":"PASS"}'),('duplicate',b'{"action":"plan","action":"submit"}'),
                       ('injection',b'{"action":"submit","model":{},"status":"PASS"}')]:
        negatives[label]=rejects(lambda:parse_packet(data))
    sample['bitstring']='1001'
    check(not audit(good,seal,sample,case)['checks']['V5'],'forbidden')
    negatives['forbidden']='V5'
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for host in ('codex','claude'):
            schedule=prepare(folder/host,host)
            for item in schedule:
                f=folder/host/item['id']
                check(len(list(f.rglob('SKILL.md')))==(4 if item['id'].endswith('-C') else 0),'skills')
                check(not any((f/k).exists() for k in ['model.json','reference.json','verdict.json']),'leak')
            dump(output/(host+'-schedule.json'),schedule)
        changed=folder/'tampered'
        shutil.copytree(d,changed)
        (changed/'try2/model.json').write_bytes(b'{}')
        negatives['changed_after_close']=rejects(lambda:inspect_run(changed,key,run))
        negatives['manifest']=rejects(lambda:audit(changed/'try2',seal,sample,case))
        other=copy.deepcopy(read(d/'plan-2.json'))
        other['tasks'][0]['needs']=['T3']
        negatives['cycle']=rejects(lambda:parse_packet(json.dumps(other).encode()).validate_tasks(set(other['terms'])))
    rows=read(good/'search.json')
    check(choose(rows,R1)==m['selected'] and choose(rows,{'width':3}) is None,'selection')
    bell()
    for k in ['sources.json','checks.json']:
        shutil.copyfile(src/'original/run'/k,output/k)
    shutil.copytree(src/'original/run/mutants',output/'bell')
    info=dict(states=len(fsm),negative=negatives,qaoa=quality(d),prepared_pairs_per_host=len(schedule)//2,started=0,receipt='PASS')
    dump(output/'summary.json',info)
    print(info)
if __name__=='__main__':
    output=Path(sys.argv[1]).resolve()
    main()
