"""Offline control test only. Reuse historical answers and a synthetic diagnosis."""
import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from fault17 import *

def test(arm):
    old=BASE/'work'/('D10M-'+arm)
    folder=Path(tempfile.mkdtemp(prefix='fixture17-'+arm,dir=BASE/'work'))
    assert inspect_run(old/'sealed',*read(old/'pin.json'))=='PASS'
    a=config(folder)
    a.case=read(old/'sealed/case.json')
    a.arm=arm
    a.replay=True
    a.mode='CLI_D10_FAULT'
    a.model='OFFLINE_FIXTURE'
    def respond(s,msg):
        what=msg['action']
        if what=='diagnose':
            assert 'V2' in msg['diagnostic']['failed']
            assert msg['skill']=='quantum-converge'
            return json.dumps(dict(action=what,bug_type='semantic_deviation',rule='OBJ',
                location='linear[0]',symptom='cost mismatch',evidence=['V2'],cause='fixture',
                change='restore submitted source',regression='repeat V0-V5')).encode()
        idx={'spec':1,'plan':2,'submit':3}[what] if arm=='C' else 1
        return (old/'sealed'/f'answer-{idx}.json').read_bytes()
    a.exchange=respond
    s=Rehearsal(a)
    dump(folder/'pin.json',[s.v.public,s.v.run])
    assert s.run()=='PASS',folder
    assert not read(s.log/'try1/verdict.json')['checks']['V2']
    assert all(read(s.log/'try2/verdict.json')['checks'].values())
    patch=read(s.log/'repair.json')
    inj=read(s.log/'injection.json')
    assert patch['before']==inj['evaluated'] and patch['after']==inj['submitted']
    assert (s.log/'diagnosis.json').exists()==(arm=='C')
    print('OFFLINE',arm,folder.name,'V2 failed then V0-V5 passed')
if __name__=='__main__':
    for arm in 'AC':test(arm)
