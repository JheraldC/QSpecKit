"""Geral only. Disposable QPipe rehearsal, no R22 calendar identifiers."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'kit'))
import study22 as s
from runtime import *
from preflight import fault_source

dest=s.EX/'client'
out=BASE/'private'/'D12'
public=Path(__file__).with_name('d12_client.py')

class Pilot(Runner):
    def bootstrap(self):
        super().bootstrap()
        for p in (Path(__file__),public,BASE/'experiments/preflight.py'):
            self.trusted[p.relative_to(BASE).as_posix()]=self.v.lock(p)
    def execute(self,source):
        check(not self.a.approved and self.c==case('DEMO'),'D12 only')
        if self.a.arm=='C' and self.state.attempt==1:
            changed=fault_source(source)
            self.record('injection.json',dict(field='linear[0]',delta=1,submitted=hashobj(source),evaluated=hashobj(changed)))
            source=changed
        super().execute(source)
    def ask(self,action,feedback=None):
        if action=='diagnose' and self.prev is not None:
            feedback=dict(feedback,evaluated_source=self.prev)
        return super().ask(action,feedback)

def review(folder,arm,seen):
    d=folder/'sealed'
    status=inspect_run(d,*read(folder/'pin.json'))
    rec=read(d/'receipt.json')['payload']
    check(not rec['summative'] and rec['arm']==arm and read(d/'case.json')==case('DEMO'),'scope')
    u=read(d/'usage.json')
    check(summary(u['turns'])==u and u['total'] is not None,'usage')
    ids=set()
    signals=set()
    for t in u['turns']:
        n=t['seq']
        m=read(d/f'client-{n}.json')
        q=read(d/f'turn-{n}.json')
        check(m['reported_model']==MODEL and m['thread_hash']==t['thread_hash'],'model')
        ids.add(m['thread_hash'])
        if arm=='A':check(not q['skill'],'guide in A')
        elif m['guide_command']:signals.add(q['skill'])
    check(len(ids)==1 and ids.isdisjoint(seen),'session')
    seen.update(ids)
    print(arm,status,MODEL,'signed',*ids,'tokens',u['total'],[t['incremental']['total'] for t in u['turns']],flush=True)
    check(status=='PASS','functional validation incomplete')
    if arm=='C':
        check(all((d/f).exists() for f in ['injection.json','diagnosis.json','repair.json']) and read(d/'repair.json')['diff'],'repair')
        missing=set(sup.SKILLS.values())-signals
        print('Skill command signals',sorted(signals),'unconfirmed',sorted(missing))
        check(not missing,'review missing skill reads in participant rollout')

def run(arm,seen):
    name='D12-'+arm
    folder=out/name
    box=s.EX/'mail'/name
    nonce=secrets.token_hex(16)
    reply=box.parent/('ack-'+nonce+'.json')
    def ack():return s.safe(reply,512)['state'] if reply.exists() else 'WAIT'
    atomic(dest/(name+'.go'),dict(nonce=nonce))
    s.wait_for(ack,'READY',300)
    relay=Relay(box,seen,failed=lambda:ack()=='INCIDENT')
    a=options(folder,case('DEMO'),arm,'CONTROL',relay)
    a.mail,a.usage=box,relay.usage
    runner=Pilot(a)
    dump(folder/'pin.json',[runner.v.public,runner.v.run])
    check(not box.exists() and box.resolve()==box,'mail')
    stage(box,a.case,arm)
    try:
        runner.run()
    finally:
        check(box.resolve()==box and not box.is_junction(),'mail changed')
        (box/'done').touch(exist_ok=False)
        try:s.wait_for(ack,'CLOSED',40)
        finally:
            subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-File',str(out/'close.ps1'),name],check=True)
            atomic(dest/(name+'.acl'),dict(nonce=nonce))
    s.wait_for(ack,'DENIED',300)
    dump(folder/'closure.json',s.safe(reply))
    review(folder,arm,seen)

if __name__=='__main__':
    check(os.environ['USERNAME'].lower()=='geral','owner')
    with s.lock():
        check(not s.FREEZE.exists() and not s.RUNS.exists() and not out.exists(),'fresh pre-study only')
        s.deployed()
        check(all(not p.exists() for name in ('D12-A','D12-C') for p in
                  (s.EX/'mail'/name,dest/(name+'.go'),dest/(name+'.acl'))),'stale D12')
        close=(HERE/'close.ps1').read_text()
        pattern='^R22-B[12]-[SM][12]-[AC]$'
        check(close.count(pattern)==1,'closure template')
        if sys.argv[1:]==['check']:
            for arm in 'AC':
                with __import__('tempfile').TemporaryDirectory() as t:
                    box=Path(t)/'box'
                    a=options(Path(t)/'local',case('DEMO'),arm,'CONTROL',Relay(box))
                    a.mail=box
                    stage(box,a.case,arm)
                    pilot=Pilot(a)
                    try:pilot.bootstrap()
                    finally:pilot.v.close()
            print('D12 offline check OK')
        else:
            check(sys.argv[1:]==['run'] and (dest/public.name).read_bytes()==public.read_bytes(),'check or run with installed client')
            out.mkdir()
            (out/'close.ps1').write_text(close.replace(pattern,'^D12-[AC]'))
            seen=set()
            for arm in 'AC':run(arm,seen)
            print('D12 verified, non-summative')
