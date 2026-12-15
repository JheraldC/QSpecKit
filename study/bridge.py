"""Public serialization boundary. Execute ONLY in the restricted participant sandbox."""
import json,sys,time

def instrument():
    # Observational only. Arbitrary Python may sample outside Aer.
    from qiskit_aer import AerSimulator
    original=AerSimulator.run
    calls=[]
    def counted(self,circuits,*args,**kw):
        shots=kw.get('shots',self.options.shots)
        calls.append(dict(circuits=len(circuits) if isinstance(circuits,list) else 1,
                          shots=shots if type(shots)==int else None))
        return original(self,circuits,*args,**kw)
    AerSimulator.run=counted
    return calls
from pathlib import Path
from qiskit import QuantumCircuit,transpile
def encode(q):
    if not isinstance(q,QuantumCircuit) or q.num_clbits or q.num_parameters or not 1<=q.num_qubits<=24:
        raise ValueError('expected bound QuantumCircuit without classical bits')
    if any(i.operation.name in ('measure','reset','initialize') for i in q.data):
        raise ValueError('unitary circuit required')
    t=transpile(q,basis_gates=['rz','sx','x','cx'],optimization_level=1,seed_transpiler=17)
    return dict(width=t.num_qubits,gates=[[i.operation.name,[t.find_bit(b).index for b in i.qubits],
                                            list(map(float,i.operation.params))] for i in t.data])

if __name__=='__main__':
    if sys.argv[1]=='test':
        import qiskit,qiskit_aer
        assert (qiskit.__version__,qiskit_aer.__version__)==('2.6.3','0.18.4')
        q=QuantumCircuit(2)
        q.h(0)
        q.cx(0,1)
        assert encode(q)['width']==2
        q.measure_all()
        calls=instrument()
        assert sum(qiskit_aer.AerSimulator().run(q,shots=16).result().get_counts().values())==16
        assert calls==[dict(circuits=1,shots=16)]
        print('OK')
    else:
        import os
        if os.environ.get('USERNAME','').lower()!='qspecparticipante':raise SystemExit(1)
        calls=instrument()
        start=time.monotonic()
        cpu=time.process_time()
        scope={'__name__':'participant_solution'}
        exec(compile(Path('submission.py').read_text('utf8'),'submission.py','exec'),scope)
        circuit=scope['build'](json.loads(Path('data.json').read_bytes()))
        telemetry=dict(cpu_seconds=time.process_time()-cpu,elapsed=time.monotonic()-start,aer_calls=calls)
        print(json.dumps(dict(encode(circuit),telemetry=telemetry),allow_nan=False))

