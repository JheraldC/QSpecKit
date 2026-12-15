"""Disposable Windows fixtures only. No CLI, no writes to the exchange or study."""
import sys,tempfile,threading,unittest,time,json,subprocess
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'kit'))
import study22 as s
import participant as worker
from local import control
from runtime import *

class Test(unittest.TestCase):
    def test_source(self):
        self.assertEqual(case('S1')['ids'],['t0','t1','t2','t3'])
        self.assertEqual(case('M1')['ids'],['t2','t4','t51','t54'])
        for k,n in zip(('S1','S2','M1','M2'),(6,4,6,2)):
            c=case(k)
            self.assertEqual(sum(v['ok'] for v in oracle(c)[0].values()),n)
            self.assertEqual(c,case(k))
            def identities(d):return {(d['source']['dataset'],i) for i in d['ids']}
            self.assertTrue(identities(case('DEMO')).isdisjoint(identities(c)))

    def test_controls(self):
        with tempfile.TemporaryDirectory() as t,patch.object(s,'CONTROL',Path(t)/'control'):
            atomic(s.CONTROL,dict(op='pause'))
            thread=threading.Timer(.15,atomic,args=(s.CONTROL,dict(op='continue')))
            thread.start()
            self.assertTrue(s.gate())
            thread.join()
            atomic(s.CONTROL,dict(op='cancel'))
            self.assertFalse(s.gate())
            with self.assertRaises(RuntimeError):s.wait_for(lambda:'QUOTA','READY',1)
            atomic(s.CONTROL,dict(op='continue'))
            with self.assertRaises(TimeoutError):s.wait_for(lambda:'WAIT','READY',.01)

    def test_scheduler_mock(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp)
            calls=[]
            def fixture(name,*args):
                calls.append(dict(id=name,incident=len(calls)==2))
                (t/name).mkdir()
                (t/name/'closed').touch()
                return True
            with patch.multiple(s,FREEZE=t/'fake',CONTROL=t/'ctrl',CMD=t/'cmd',RUNS=t,
                    deployed=lambda:None,exchange_one=fixture,monitor=lambda fp:calls,audit=lambda fp:(calls,set())):
                with self.assertRaises(ValueError):s.batch({},'fixture','start')
                atomic(t/'fake',dict(approved=True,sha256='fixture'))
                s.batch({},'fixture','start')
                self.assertEqual(len(calls),3)
                with self.assertRaises(ValueError):s.batch({},'fixture','start')
                with patch.object(sys,'argv',['test','resume','REVIEWED-'+calls[-1]['id']]):
                    s.batch({},'fixture','resume')
                self.assertEqual([r['id'] for r in calls],s.ORDER)

    def test_reuse(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            h='a'*64
            atomic(p/'a1.json',dict(seq=1,model=MODEL,answer='{}',meta=dict(thread_hash=h,resumed=False)))
            with self.assertRaises(RuntimeError):
                Relay(p,{h})(None,dict(seq=1,action='submit',attempt=1))

    def test_loopback(self):
        # Reuse the actual server handshake, relay, signing and client event parser.
        # Only fixture D10 and simulated Git/ACL/CLI, not an official run.
        with tempfile.TemporaryDirectory(dir=BASE/'work') as tmp:
            t=Path(tmp).resolve()
            mail=t/'mail'
            mail.mkdir()
            cmd=t/'client/r22.json'
            cmd.parent.mkdir()
            plan=t/'fixtures'
            results=t/'local'
            name='B1-S1-A'
            c=read(BASE/'private/replay/case.json')
            stage(plan/name/'input',c,'A')
            def fake_exec(a):
                a.approved=False
                a.mode='CONTROL'
                return execute(a)
            errors=[]
            def work():
                try:
                    s.wait_for(lambda:'GO' if cmd.exists() else 'WAIT','GO',15)
                    nonce=read(cmd)['nonce']
                    worker.signal(nonce,'READY')
                    box=mail/('R22-'+name)
                    s.wait_for(lambda:'GO' if (box/'q1.json').exists() else 'WAIT','GO',30)
                    worker.signal(nonce,'ACTIVE')
                    q=read(box/'q1.json')
                    self.assertFalse(q['skill'])
                    self.assertFalse((box/'.agents').exists())
                    def fake(cx,args,cwd,timeout,body=None):
                        if args[0]=='login':return SimpleNamespace(stdout=b'Logged in using ChatGPT',stderr=b'',returncode=0)
                        events=[dict(type='thread.started',thread_id='offline-A'),
                                dict(type='item.completed',item=dict(type='agent_message',
                                    text=json.dumps(read(BASE/'private/replay/answer-3.json')))),
                                dict(type='turn.completed',usage=dict(input_tokens=12,output_tokens=5))]
                        return SimpleNamespace(stdout='\n'.join(map(json.dumps,events)).encode(),returncode=0)
                    with (patch.object(worker.mx.client,'call'),patch.object(sys,'argv',list(sys.argv)),
                          patch.object(worker.mx,'check_cli'),patch.object(worker.c,'invoke',fake),
                          patch.object(worker.c,'rollout',return_value='fixture'),
                          patch.object(worker.c,'context',return_value=1)):
                        worker.one(box,'fixture')
                    worker.signal(nonce,'CLOSED')
                except BaseException as e:
                    errors.append(e)
                    if cmd.exists():worker.signal(read(cmd)['nonce'],'INCIDENT')
            real=subprocess.run
            def sub(*args,**kw):
                if args[0][0]=='powershell.exe':
                    self.assertTrue((mail/('R22-'+name)/'done').is_file())
                    return SimpleNamespace(returncode=0)
                return real(*args,**kw)
            with patch.multiple(s,EX=t,CMD=cmd,PLAN=plan,RUNS=results,STATE=t/'status',CONTROL=t/'control',
                                case=lambda _:c,execute=fake_exec),patch.object(worker,'MAIL',mail),patch.object(subprocess,'run',sub):
                thread=threading.Thread(target=work,daemon=True)
                thread.start()
                data=dict(code=code_hashes(),files={name:dict(ref='fixture',public={})})
                self.assertTrue(s.exchange_one(name,data,'offline',set(),[]))
                thread.join(10)
                self.assertFalse(errors)
                p=results/name
                self.assertEqual(inspect_run(p/'sealed',*read(p/'pin.json')),'PASS')
                self.assertFalse(read(p/'sealed/receipt.json')['payload']['summative'])
                self.assertEqual(read(p/'sealed/usage.json')['total'],17)
                with self.assertRaisesRegex(ValueError,'duplicate'):s.exchange_one(name,data,'offline',set(),[])

if __name__=='__main__':unittest.main(verbosity=2)
