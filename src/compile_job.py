"""Trusted subprocess. Only typed data crosses the boundary."""
import os,sys
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','RAYON_NUM_THREADS','QISKIT_NUM_PROCS'):
    os.environ[k]='1'
sys.path.insert(0,str(Path(__file__).resolve().parent))
import offline
from contract import *
from adapters import provider
from engine import synthesize
from qiskit import qasm2,transpile
from importlib.metadata import version

class Optimized:
    def __init__(self,inner,level,folder,compiler):
        self.inner,self.level,self.log,self.compiler=inner,level,folder/'bq',compiler
        self.name=inner.name+'+bq-L'+str(level)
        self.log.mkdir()
        self.cache={}
    def prepare(self,h):return self.inner.prepare(h)
    def candidates(self,prepared):yield from self.inner.candidates(prepared)
    def bind_export(self,candidate,gamma,beta):
        from bqskit import Circuit,compile
        src,wires=self.inner.bind_export(candidate,gamma,beta)
        digest=sha(src.encode())
        if digest not in self.cache:
            pin=self.log/(digest+'.in.qasm')
            pout=self.log/(digest+'.out.qasm')
            pin.write_bytes(src.encode())
            out,a,b=compile(Circuit.from_file(str(pin)),compiler=self.compiler,with_mapping=True,
                optimization_level=self.level,max_synthesis_size=3,seed=17,synthesis_epsilon=1e-10)
            check(list(a)==list(b)==wires==list(range(4)),'BQ layout')
            out.save(str(pout))
            t=transpile(qasm2.loads(pout.read_text()),basis_gates=['h','rx','rz','cx'],optimization_level=0,seed_transpiler=17)
            check(t.layout is None,'BQ map')
            self.cache[digest]=qasm2.dumps(t)
        return self.cache[digest],wires

def main():
    name,level,path=sys.argv[1:]
    level=int(level)
    folder=Path(path)
    model=read(folder/'input.json')
    obj=provider(name,model)
    check(version('qiskit')=='2.6.3','version')
    if name=='classiq':check(version('classiq')=='1.39.1' and level==0,'classiq config')
    try:
        if level:
            check(level in [1,2,3] and version('bqskit')=='1.2.1','BQ version')
            from bqskit.compiler import Compiler
            with Compiler(num_workers=1) as compiler:
                synthesize(model,Optimized(obj,level,folder,compiler),folder)
        else:synthesize(model,obj,folder)
    except PermissionError:
        if name!='classiq' or not obj.prepared_hash: raise
        dump(folder/'blocked.json',dict(status='BLOCKED',remote_requested=False,model_hash=obj.prepared_hash,args=obj.args))
if __name__=='__main__':main()
