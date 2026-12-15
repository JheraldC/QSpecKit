"""QSpecKit runner. Reuse the frozen supervisor loop, workers and verifier."""
import sys, os, time, json, secrets, subprocess
from pathlib import Path
from types import SimpleNamespace
from importlib.metadata import version
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path[:0]=[str(HERE),str(BASE/'src'),str(BASE/'experiments'),str(BASE/'tools')]
import supervisor as sup
from contract import *
from guard import Vault,inspect_run
from contracts18 import ContractTurns
from usage import summary
from judge import oracle,audit
from bench import case
MODEL='gpt-6.2-sol'
PROFILE=sup.settings('qiskit',0)
SOURCES=[BASE/'CONSTITUTION.md',BASE/'requirements.txt',*HERE.glob('*.py'),
         *HERE.glob('*.ps1'),*ROOT.glob('*.py'),*(BASE/'skills').glob('*/SKILL.md'),
         *(ROOT/'original/vendor').rglob('*.py'),ROOT/'original/sha256.json',
         *(BASE/'experiments'/k for k in ['client.py','supervisor.py','usage.py']),
         *(BASE/'tools'/k for k in ['client16.py','client21.py','contracts18.py']),
         BASE/'tests/permissions13.py']
def code_hashes():
    return {p.relative_to(BASE).as_posix():sha(p.read_bytes()) for p in SOURCES}

def atomic(file,obj):
    tmp=file.with_name(file.name+'.'+secrets.token_hex(6)+'.tmp')
    with tmp.open('x',encoding='utf8') as f:
        json.dump(obj,f,allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(file)

def safe(file,limit=100000):
    check(not file.is_symlink() and file.resolve()==file and file.is_file()
          and file.stat().st_size<=limit,'unsafe reply')
    return read(file)

def tree(d):
    files={}
    for f in d.rglob('*'):
        check(not f.is_symlink() and not f.is_junction(),'link')
        if f.is_file():files[f.relative_to(d).as_posix()]=sha(f.read_bytes())
    return files

def stage(d,c,arm):
    sup.stage(d,c,arm,'codex',PROFILE)
    req=d/'request.md'
    text=req.read_text('utf8')
    check(text.count('Usa penalización 20 por regla')==1,'template changed')
    req.write_text(text.replace('Usa penalización 20 por regla',
        f"Usa penalización {c['penalty']} por regla"),'utf8')
    desc=c.get('source',{}).get('objective',c.get('requirement',''))
    if desc:
        with (d/'request.md').open('a',encoding='utf8') as f:
            f.write('\n'+desc+'\nLos costes firmados de data.json ya están escalados. Úsalos tal cual. '
                    'Las reglas del encargo son adaptaciones experimentales. El índice lógico 0 es el primer ID.')

def options(folder,c,arm,mode,exchange):
    return SimpleNamespace(folder=folder,case=c,arm=arm,mode=mode,exchange=exchange,
        approved=False,host='codex',model=MODEL,engine='qiskit',bq=0,usage=lambda:summary([]),
        mail=None,protocol=None)

class Base(sup.Supervisor):
    # The historical bootstrap requires Classiq and a synthetic whitelist.
    # Retain its locks and signatures without changing the v21 fingerprint.
    def __init__(self,a):
        if a.approved:
            check(a.mode=='SUMMATIVE' and a.protocol and a.case==case(a.folder.name.split('-')[1]),'gate')
        else:
            check(a.mode in ('LOCAL','DEMO','REPLAY','CONTROL'),'invalid mode')
        self.a=a
        self.c=a.case
        self.oracle,self.audit=oracle,audit
        self.box=a.folder.resolve()/'candidate'
        self.log=a.folder.resolve()/'sealed'
        self.log.mkdir(parents=True,exist_ok=False)
        self.v=Vault()
        self.state=sup.start(a.arm)
        self.events,self.messages=[],[]
        self.files,self.trusted,self.tests={},{},{}
        self.profile=PROFILE
        self.tag=a.mode
        self.last=self.origin=self.prev=self.todo=None
        self.guide=sup.diagnostic_prompt()
        self.refs=sup.obligations(self.c)
        self.started=time.monotonic()

    def bootstrap(self):
        check(sys.flags.isolated and sys.version_info[:2]==(3,12),'use Python 3.12 -IB')
        packages={k:version(k) for k in ('qiskit','qiskit-aer','numpy','cryptography','pydantic')}
        check(packages['qiskit']=='2.6.3' and packages['qiskit-aer']=='0.18.4','runtime')
        for p in SOURCES:
            if p.name=='contracts18.py' and self.a.arm=='C':continue
            self.trusted[p.relative_to(BASE).as_posix()]=self.v.lock(p,p==ROOT/'judge.py')
        self.record('case.json',self.c)
        self.record('criteria.json',self.profile)
        ref=self.oracle(self.c)
        self.record('reference.json',ref)
        self.record('runtime.json',dict(python=sys.version,packages=packages,arm=self.a.arm,
            kind=self.tag,summative=self.a.approved,model=self.a.model,protocol=self.a.protocol))
        self.tests['forgery']=self.v.fraud_tests()
        self.tests['boundary']=self.v.probe({'judge':(ROOT/'judge.py','rb'),
            'reference':(self.log/'reference.json','rb'),'criteria':(self.log/'criteria.json','r+b')})
        stage(self.box,self.c,self.a.arm)
        self.public={p.relative_to(self.box).as_posix():self.v.lock(p) for p in self.box.rglob('*') if p.is_file()}
        self.record('public-hashes.json',self.public)
        self.record('request.json',dict(request=(self.box/'request.md').read_text('utf8'),ids=self.refs))
        if self.a.mail:
            check(tree(self.a.mail)==self.public,'mail mismatch')
        if self.a.approved:
            check(hashobj(ref)==self.a.ref_hash and self.public==self.a.expected,'case mismatch')
        print('PIN',self.v.public,self.v.run,flush=True)
        self.started=time.monotonic()

class Runner(ContractTurns,Base):
    def bootstrap(self):
        super().bootstrap()
        if self.a.approved:check(self.trusted==self.a.code,'runner changed')

def execute(a):
    runner=Runner(a)
    dump(a.folder/'pin.json',[runner.v.public,runner.v.run])
    return runner.run()

class Relay:
    def __init__(self,mail,seen=(),notify=None,failed=None):
        self.mail,self.seen,self.notify,self.failed=mail,seen,notify,failed
        self.rows=[]
        self.thread=None
    def usage(self):return summary(self.rows)
    def __call__(self,s,msg):
        n=msg['seq']
        if self.notify:self.notify(s,msg,self.usage())
        self.rows.append(dict(seq=n,action=msg['action'],attempt=msg['attempt'],raw=None))
        atomic(self.mail/f'q{n}.json',dict(msg,model=MODEL))
        p=self.mail/f'a{n}.json'
        while not p.exists():
            if self.failed and self.failed():raise RuntimeError('participant incident')
            if s.elapsed()>=480:raise TimeoutError
            time.sleep(.15)
        data=safe(p,90000)
        meta=data.get('meta',{})
        h=meta.get('thread_hash')
        if not (data.get('seq')==n and data.get('model')==MODEL and
                meta.get('reported_model') in (None,MODEL) and meta.get('resumed') is (n>1) and
                isinstance(h,str) and len(h)==64 and h not in self.seen and
                (n==1 or self.thread==h) and isinstance(data.get('answer'),str)):
            raise RuntimeError('invalid transport, thread or model')
        self.thread=h
        s.record(f'client-{n}.json',meta)
        self.rows[-1].update(thread_hash=h,resumed=n>1,raw=data.get('usage'))
        if self.usage()['total'] is None:raise RuntimeError('usage continuity')
        if self.notify:self.notify(s,msg,self.usage())
        return data['answer'].encode()
