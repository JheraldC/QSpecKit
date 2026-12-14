"""Non-summative CLI rehearsal. Start from an external public folder."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import *
def fault_source(source):
    linear=source['linear'].copy()
    linear[0]+=1
    return dict(source,linear=linear)

class FaultRehearsal(Supervisor):
    def execute(self,source):
        check(self.tag=='CLI_D10_FAULT' and not self.a.approved and
              self.c['case_id']=='D10','only D10')
        if self.state.attempt==1:
            changed=fault_source(source)
            self.record('injection.json',dict(field='linear[0]',delta=1,
                        submitted=hashobj(source),evaluated=hashobj(changed)))
            source=changed
        super().execute(source)

def main():
    fault=len(sys.argv)==5 and sys.argv[-1]=='--fault'
    check(len(sys.argv)==4 or fault,'arm mailbox model [--fault]')
    _,arm,path,model=sys.argv[:4]
    check(arm in ('A','C') and model not in ('','ND'),'arm or model')
    box=Path(path).resolve()
    check(not box.is_relative_to(BASE) and not box.exists(),'needs fresh external mailbox')
    name=('D10F-' if fault else 'D10-')+arm
    check(box.name==name and not (BASE/'work'/name).exists(),'fresh matching D10 mailbox required')
    a=config(BASE/'work'/name)
    a.case=dict(case_id='D10',ids=['J','K','P','V'],cost=[4,2,5,3],penalty=20,rules=[['count',2],['requires',3,0],['mutex',1,2]])
    a.arm=arm
    a.model=model
    a.mode='CLI_D10_FAULT' if fault else 'CLI_FORMATIVE'
    stage(box,a.case,arm,'codex',settings('qiskit',0))
    rows=[]
    a.exchange=relay(box,rows)
    a.usage=lambda:summary(rows)
    s=(FaultRehearsal if fault else Supervisor)(a)
    dump(a.folder/'pin.json',[s.v.public,s.v.run])
    try:s.run()
    finally:(box/'done').touch()
if __name__=='__main__':main()
