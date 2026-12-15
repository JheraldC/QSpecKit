"""No inference, no judge, no replay of evaluation results."""
import sys,tempfile,unittest,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'experiments'))
from preflight import (allowed_formative,config,fault_source,route,stage,settings,
                       relay,summary,start,step,SKILLS,read,dump)
from controller import tests
from types import SimpleNamespace

class Checks(unittest.TestCase):
    def test_gate(self):
        a=config('unused')
        a.mode='CLI_FORMATIVE'
        for name in ('D10','S1','S2','M1','M2'):
            a.case={'case_id':name}
            self.assertEqual(allowed_formative(a),name=='D10')
        a.case={'case_id':'D10'}
        a.mode='CLI'
        self.assertFalse(allowed_formative(a))
    def test_transition(self):
        self.assertTrue(tests())
        src={'linear':[1,2,3,4]}
        self.assertEqual(fault_source(src)['linear'],[2,2,3,4])
        self.assertEqual(src['linear'][0],1)
        self.assertEqual(route(['V2']),'P2')
        for arm in 'AC':
            state=start(arm)
            if arm=='C':
                for event in ('SPEC_OK','PLAN_OK'):state=step(state,event)
            state=step(state,'SEALED')
            state=step(state,'REPAIR',origin='P2',authority='judge')
            self.assertEqual(state.phase,'P2' if arm=='C' else 'P3')
    def test_public(self):
        with tempfile.TemporaryDirectory() as d:
            for arm in 'AC':
                path=Path(d)/arm
                case=dict(case_id='D10',cost=[4,2,5,3],ids=list('JKPV'),
                          penalty=20,rules=[['count',2],['requires',3,0],['mutex',1,2]])
                stage(path,case,arm,'codex',settings('qiskit',0))
                self.assertEqual({f.parent.name for f in path.rglob('SKILL.md')},
                                 set(SKILLS.values()) if arm=='C' else set())
                self.assertEqual((path/'CONSTITUTION.md').exists(),arm=='C')
                self.assertFalse((path/'reference.json').exists())
            for f in ('request.md','data.json','profile.yaml','submit.schema.json'):
                self.assertEqual((Path(d)/'A'/f).read_bytes(),(Path(d)/'C'/f).read_bytes())
    def test_relay(self):
        with tempfile.TemporaryDirectory() as d:
            rows=[]
            path=Path(d).resolve()
            ask=relay(path,rows)
            s=SimpleNamespace(a=SimpleNamespace(model='fixture',mode='CLI_FORMATIVE'),
                              record=lambda *args:None,elapsed=lambda:481)
            for n,(i,o,c) in enumerate([(16941,7,13952),(33920,14,30720)],1):
                meta=dict(thread_hash='b'*64,resumed=n>1,reported_model=None,guide_command=None)
                dump(path/f'a{n}.json',dict(seq=n,meta=meta,answer='{}',model='fixture',
                    usage=dict(input_tokens=i,output_tokens=o,cached_input_tokens=c,reasoning_output_tokens=0)))
                ask(s,dict(seq=n,action='submit',attempt=n))
            self.assertEqual(summary(rows)['total'],33934)
            with self.assertRaises(TimeoutError):ask(s,dict(seq=3,action='submit',attempt=2))
            self.assertIsNone(summary(rows)['total'])
if __name__=='__main__':unittest.main(verbosity=2)
