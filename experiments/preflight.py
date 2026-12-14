"""Non-summative CLI rehearsal. Start from an external public folder."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import *
def main():
    _,arm,path,model=sys.argv
    check(arm in ('A','C') and model not in ('','ND'),'arm or model')
    box=Path(path).resolve()
    check(not box.is_relative_to(BASE) and not box.exists(),'needs fresh external mailbox')
    a=config(BASE/'work'/('D10-'+arm))
    a.case=dict(case_id='D10',ids=['J','K','P','V'],cost=[4,2,5,3],penalty=20,rules=[['count',2],['requires',3,0],['mutex',1,2]])
    a.arm=arm
    a.model=model
    a.mode='CLI_FORMATIVE'
    stage(box,a.case,arm,'codex',settings('qiskit',0))
    rows=[]
    a.exchange=relay(box,rows)
    a.usage=lambda:summary(rows)
    s=Supervisor(a)
    dump(a.folder/'pin.json',[s.v.public,s.v.run])
    try:s.run()
    finally:(box/'done').touch()
if __name__=='__main__':main()
