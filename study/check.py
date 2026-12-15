"""Offline scripted integration fixtures. Never call Codex, open exchange, or score a real agent."""
import sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import *
from bridge import encode
from cryptography.exceptions import InvalidSignature

def control(d,change):
    n=len(d['rows'])
    ids=[v['id'] for v in d['rows']]
    t=sum(v['time'] for v in d['rows'])
    r=sum(v['rate'] for v in d['rows'])
    costs=[v['time']/t if n==8 else .5*(v['time']/t-v['rate']/r) for v in d['rows']]
    rules=[['count',n//2],['must',0]]
    for rule in list(d['answers'].values())[3:]+([d['change']] if change else []):
        i,j=[ids.index(x) for x in re.findall(r't\d+',rule)]
        rules.append(['requires' if 'exige' in rule else 'mutex',i,j])
    src=dict(ids=ids,cost=costs,rules=rules,penalty=2)
    return dict(source=src,model=qaoa.qubo(src,2,False))

class Tests(unittest.TestCase):
    def test_mailbox(self):
        import threading
        with tempfile.TemporaryDirectory() as tmp:
            box=Path(tmp).resolve()/'test-A'
            stage(box,case(8,True),'A',None)
            def reply():
                for i in [1,2]:
                    end=time.monotonic()+5
                    while not (box/f'q{i}.json').exists() and time.monotonic()<end:time.sleep(.01)
                    msg=s.read(box/f'q{i}.json')
                    s.atomic(box/f'a{i}.json',dict(seq=i,echo=msg['prompt']))
            worker=threading.Thread(target=reply)
            worker.start()
            send=Relay(box,lambda:'READY')
            for i in [1,2]:
                self.assertEqual(send(dict(timeout=3,prompt=str(i))),dict(seq=i,echo=str(i)))
            worker.join()
            s.atomic(box/'a3.json',{})
            with self.assertRaises(ValueError):send(dict(timeout=3,prompt='3'))

    def test_asymmetric(self):
        q=QuantumCircuit(8)
        q.x(0)
        q.cx(0,2)
        q.x(4)
        q.x(6)
        with tempfile.TemporaryDirectory() as tmp:
            result=evaluate(case(8,True),False,decode(encode(q)['gates'],8),Path(tmp))
            self.assertEqual((result['bits'],result['valid']),('10101010',4096))

    def test_block_support(self):
        from qiskit.quantum_info import Statevector
        src=control(case(8,True),False)['source']
        for seed in range(12):
            x,nodes=qaoa.branch_seed(src,4,seed)
            self.assertLessEqual(nodes,256)
            pairs=qaoa.blocks(src,x)
            self.assertTrue(pairs)
            g,b=qaoa.angles(src,pairs)
            q=qaoa.constrained(src,x,pairs,g,b,1)
            probs=Statevector.from_instruction(q).probabilities()
            for mask,p in enumerate(probs):
                if p>1e-12:
                    bits=[(mask>>i)&1 for i in range(8)]
                    self.assertEqual(qaoa.score(src,bits)[0],0)
            self.assertLessEqual(sum(p>1e-12 for p in probs),2**len(pairs))
        self.assertEqual(qaoa.branch_seed(src,4,17,0),(None,0))
        src['rules'] += [['cover',1,2],['must',1],['must',2]]
        self.assertIsNone(qaoa.branch_seed(src,4,17)[0])

    def test_partial(self):
        src=control(case(8,True),False)['source']
        original=copy.deepcopy(src)
        with self.assertRaises(ValueError):edit_source(src,{'source':{}})
        with self.assertRaises(ValueError):edit_source(src,{'patch':{'replace_rules':[[0,['count',9],['count',1]]]}})
        new=edit_source(src,{'patch':{'add_rules':[['mutex',0,1]],'cost_edits':[[0,.1]]}})
        self.assertEqual(src,original)
        self.assertEqual(new['rules'][:-1],src['rules'])
        self.assertEqual(new['cost'][0],.1)
        m=expand(new,new['ids'])
        m['linear'][0]+=4e-10
        qaoa.verify_plan(dict(new,model=m),2)
        m['linear'][0]+=.001
        with self.assertRaises(ValueError):qaoa.verify_plan(dict(new,model=m),2)

    def test_design(self):
        self.assertEqual([len(schedule(p)) for p in [True,False]],[6,30])
        for pilot in [True,False]:
            for n in LEVELS:
                d=case(n,pilot)
                self.assertNotEqual(d['rows'],case(n,not pilot)['rows'])
                self.assertTrue(0<d['ref']['changed_feasible']<d['ref']['feasible'])
                self.assertFalse(clarify(d,'')['ids'])
                self.assertEqual(clarify(d,' '.join(d['hidden']))['ids'],d['hidden'])
                self.assertEqual(clarify(d,'Conflicto X1 X2')['conflict'],True if n>=16 else None)
                for change in (False,True):
                    src=control(d,change)['source']
                    self.assertTrue(np.allclose(src['cost'],d['cost']))
                    self.assertEqual(src['rules'][2:],[list(x) for x in d['rules']]+
                        ([['mutex',*d['ref']['new_mutex']]] if change else []))

    def test_sessions_and_repair(self):
        seen=set()
        with tempfile.TemporaryDirectory() as tmp:
            for arm in 'AC':
                prior=None
                for change in (False,True):
                    d=case(8,True)
                    item=control(d,change)
                    name=arm+str(change)
                    box=Path(tmp)/name
                    out=Path(tmp)/('private-'+name)
                    out.mkdir()
                    stage(box,d,arm,prior)
                    self.assertEqual(len(list(box.rglob('SKILL.md'))),4 if arm=='C' else 0)
                    self.assertNotIn('ref',s.read(box/'data.json')[0])
                    seq=0
                    def fake(msg):
                        nonlocal seq
                        if msg.get('build'):
                            if not (box/'first-submission.py').exists():return dict(error='control')
                            q=QuantumCircuit(8)
                            q.h(range(8))
                            return encode(q)
                        seq+=1
                        prompt=msg['prompt']
                        if 'quantum-converge' in prompt and (box/'report.json').exists():
                            report=s.read(box/'report.json')
                            self.assertEqual(sum(sum(s.read(p).values()) for p in box.glob('counts-*.json')),report['used'])
                        obj=dict(message='control',documentation='control',python='fixture only',spec={'rules':[]},synthesize=True)
                        if 'quantum-plan' in prompt:
                            if 'edit-base.json' in prompt:
                                old=s.read(box/'edit-base.json')
                                obj['patch']={'add_rules':item['source']['rules'][len(old['rules']):]}
                            else:obj['source']=item['source']
                        if 'quantum-synthesize' in prompt and not (box/'first-plan.json').exists():
                            obj.update(synthesize=False,checks='fixture decline')
                        return dict(model=s.MODEL,thread_hash=s.sha(name.encode()),raw=dict(input_tokens=100*seq,output_tokens=10*seq),
                                    reads=re.findall('quantum-([a-z]+)/SKILL.md',prompt),text=json.dumps(obj))
                    e,prior=flow(d,arm,prior,box,out,fake,seen)
                    self.assertTrue(e['recovered'],e)
                    self.assertEqual(e['tokens'],seq*110)
                    v=Vault()
                    s.atomic(out/'pin.json',[v.public,v.run])
                    try:seal(out,v,e)
                    finally:v.close()
                    self.assertEqual(audit(out)['final'],'PASS')
                    rec=s.read(out/'receipt.json')
                    rec['payload']['tokens']=1
                    with self.assertRaises(InvalidSignature):verify(rec,v.public,v.run)
                    (out/'delivery.json').write_text('{}')
                    with self.assertRaises(ValueError):audit(out)
            self.assertEqual(len(seen),4)

    def test_negative(self):
        with self.assertRaises(ValueError):decode([['cx',[1,1],[]]],8)
        with self.assertRaises(ValueError):decode([['rz',[1],[math.nan]]],8)
        with tempfile.TemporaryDirectory() as tmp:
            q=QuantumCircuit(8)
            q.x(0)
            self.assertEqual(evaluate(case(8,True),False,q,Path(tmp))['status'],'NO_FEASIBLE_SAMPLE')
            for _ in range(2001):q.x(1)
            self.assertEqual(evaluate(case(8,True),False,q,Path(tmp))['status'],'LIMIT')

if __name__=='__main__':unittest.main(verbosity=2)

