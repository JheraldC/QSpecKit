from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'experiments'))
from preflight import *

class Rehearsal(FaultRehearsal):
    def bootstrap(self):
        super().bootstrap()
        for file in ('client16.py','client17.py','fault17.py'):
            p=BASE/'tools'/file
            self.trusted['tools/'+file]=self.v.lock(p)
        self.record('profile17.json',dict(replay=getattr(self.a,'replay',False),prefer_mxc=True,apps=False,plugins=False,approval_policy='never',
                     sandbox='read-only',expected_cli='0.174.0',formative=True))

def main(arm):
    check(arm in ('A','C'),'D10F only')
    root=Path(r'C:\QSpecExchange')
    for rel in ('tools/client17.py','tools/client16.py','experiments/client.py','experiments/usage.py'):
        check((BASE/rel).read_bytes()==(root/'client'/Path(rel).name).read_bytes(),'client mismatch')
    name='D10F-'+arm
    box=root/'mail'/name
    a=config(BASE/'work'/name)
    check(not box.exists() and not a.folder.exists(),'fresh mailbox required')
    a.case=dict(case_id='D10',ids=['J','K','P','V'],cost=[4,2,5,3],penalty=20,rules=[['count',2],['requires',3,0],['mutex',1,2]])
    a.arm=arm
    a.mode='CLI_D10_FAULT'
    a.model='gpt-6.2-sol'
    rows=[]
    a.exchange=relay(box,rows)
    a.usage=lambda:summary(rows)
    s=Rehearsal(a)
    dump(a.folder/'pin.json',[s.v.public,s.v.run])
    stage(box,a.case,arm,'codex',settings('qiskit',0))
    try:s.run()
    finally:(box/'done').touch()
    print('tokens',a.usage()['total'])
if __name__=='__main__':main(sys.argv[1])
