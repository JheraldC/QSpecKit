"""Bounded owner console for R22. Absolute stops at 2 or 10."""
import sys,os,secrets
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'kit'))
import study22 as s

def pair():
    s.check(os.environ['USERNAME'].lower()=='geral','Geral only')
    with s.lock():
        data,fp=s.candidate()
        s.check(s.FREEZE.exists() and fp=='8ee35a46c5c85562099d4463fd9541bf9b942faa0b96c98409d7a90e29cb3362','freeze')
        op=sys.argv[1:]
        more=op in (['check-eight'],['next-eight'])
        if more:
            rows,seen=s.audit(fp)
            s.check(len(rows)==2 and len(seen)==2 and s.command()=='pause','expected pause after first pair')
            s.check(all(not r['incident'] and (s.RUNS/r['id']/'closed').exists() for r in rows),'review required')
            s.check(s.read(s.CMD)['name']=='R22-'+s.ORDER[1],'unexpected client state')
            s.check(all(not (s.EX/'mail'/('R22-'+n)).exists() for n in s.ORDER[2:10]),'stale mailbox')
            print('Next',s.ORDER[2:10],'stop at 10')
        else:
            s.check(s.ORDER[:2]==['B1-S1-A','B1-S1-C'] and not s.RUNS.exists() and not s.CMD.exists(),'not fresh')
            s.check(s.command()=='continue','control')
        s.deployed()
        if op==['check-eight']:return
        probe=s.CMD.parent/(secrets.token_hex(12)+'.tmp')
        with probe.open('xb'):pass
        probe.unlink()
        if sys.argv[1:]==['check']:return
        s.check(op in (['run'],['next-eight']),'unknown command')
        if more:s.main('continue')
        for i in (range(2,10) if more else range(2)):
            name=s.ORDER[i]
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
