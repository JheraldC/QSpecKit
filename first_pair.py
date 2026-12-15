"""Owner console. Schedule only the first two entries of the frozen R22 plan."""
import sys,os,secrets
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'kit'))
import study22 as s

def pair():
    s.check(os.environ['USERNAME'].lower()=='geral','Geral only')
    with s.lock():
        data,fp=s.candidate()
        s.check(s.FREEZE.exists() and fp=='8ee35a46c5c85562099d4463fd9541bf9b942faa0b96c98409d7a90e29cb3362','freeze')
        s.check(s.ORDER[:2]==['B1-S1-A','B1-S1-C'] and not s.RUNS.exists() and not s.CMD.exists(),'not fresh')
        s.deployed()
        s.check(s.command()=='continue','control')
        probe=s.CMD.parent/(secrets.token_hex(12)+'.tmp')
        with probe.open('xb'):pass
        probe.unlink()
        if sys.argv[1:]==['check']:return
        s.check(sys.argv[1:]==['run'],'check or run')
        for i,name in enumerate(s.ORDER[:2]):
            rows,seen=s.audit(fp)
            s.check(len(rows)==i and not any(r['incident'] for r in rows),'review required')
            if not s.gate():return
            s.deployed()
            if not s.exchange_one(name,data,fp,seen,rows):return
            rows=s.monitor(fp)
            s.check((s.RUNS/name/'closed').exists() and not rows[-1]['incident'],'review required')
        s.main('pause')
        s.main('status')

if __name__=='__main__':pair()
