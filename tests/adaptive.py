"""Run with Python 3.12 -IB. No agents or study data."""
import sys,tempfile,unittest,itertools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'adaptive'))
from qaoa import *
from qiskit.quantum_info import Statevector

class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((BASE/'examples/input.json').read_bytes())
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out=Path(tmp.name)/'trial'

    def test_terms(self):
        self.d['rules'] += [['cover',0,3],['requires',2,1],['must',3]]
        for xy in [True,False]:
            m=qubo(self.d,11,xy)
            for x in itertools.product((0,1),repeat=4):
                if xy and sum(x)!=2:continue
                z=m['constant']+sum(a*b for a,b in zip(m['linear'],x))+sum(v*x[i]*x[j] for i,j,v in m['quadratic'])
                loss,c=score(self.d,x)
                self.assertEqual(z,c+11*loss)
    def test_plan(self):
        self.d['model']=qubo(self.d,11,False)
        verify_plan(self.d,11)
        self.d['model']['constant']+=1
        with self.assertRaises(ValueError):search(self.d,self.out)
    def test_weight(self):
        for p in (1,2,3):
            q=circuit(self.d,[1,0,0,1],.11,-.21,p,11)
            probs=Statevector.from_instruction(q).probabilities()
            self.assertLess(sum(v for i,v in enumerate(probs) if i.bit_count()!=2),1e-12)
    def test_caps(self):
        r=search(self.d,self.out,caps=dict(width=4,depth=1,two=1))
        self.assertEqual((r['status'],r['used']),('RESOURCE_LIMIT',0))
    def test_no_sample(self):
        self.d['rules']+=[['must',0],['must',1]]
        r=search(self.d,self.out,shots=512)
        self.assertEqual(r['status'],'NO_FEASIBLE_SAMPLE')
        self.assertFalse(r['selected_ids'])
    def test_no_count(self):
        self.d['rules']=[['requires',0,1]]
        r=search(self.d,self.out,shots=256)
        self.assertTrue(all(t['strategy']=='X' for t in r['trials']))
    def test_budget(self):
        r=search(self.d,self.out,shots=1024,max_p=2)
        self.assertEqual(sum(t['shots'] for t in r['trials']),1024)
        self.assertTrue(all(t['p']<=2 for t in r['trials']))
        self.assertEqual(r['status'],'FEASIBLE')
        self.assertEqual(hashlib.sha256((self.out/'kernel.qasm').read_bytes()).hexdigest(),r['final']['sha256'])
    def test_deadline(self):
        self.assertEqual(search(self.d,self.out,seconds=1e-10)['status'],'TIME_LIMIT')

if __name__=='__main__':unittest.main(verbosity=2)
