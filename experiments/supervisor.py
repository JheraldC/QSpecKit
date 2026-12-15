"""v12 extension of src/run.py for D2 and gated evaluation."""
import sys,time,argparse,subprocess,os,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import offline
from dataclasses import asdict,replace
from importlib.metadata import version
from prepare import BASE,stage
from forms import *
from cases import *
from controller import start,step,SKILLS
from guard import Vault,inspect_run
from guidance import diagnostic_prompt
def allowed_formative(a):
    return a.case['case_id']=='D2' or (
        a.mode in ('CLI_FORMATIVE','CLI_D10_FAULT') and
        a.case['case_id']=='D10' and not a.approved and a.arm in ('A','C')
        and a.engine=='qiskit' and a.bq==0 and a.host=='codex')

from pydantic import ValidationError

def parse_packet(raw):
    def unique(pairs):
        check(len(dict(pairs))==len(pairs),'duplicate key')
        return dict(pairs)
    check(len(raw)<=40000,'size')
    return parse(json.loads(raw,object_pairs_hook=unique))

class Supervisor:
    def __init__(self,a):
        from judge import oracle,audit
        self.oracle,self.audit=oracle,audit
        self.a=a
        self.box=a.folder.resolve()/'candidate'
        self.log=a.folder.resolve()/'sealed'
        self.log.mkdir(parents=True,exist_ok=False)
        self.v=Vault()
        self.state=start(a.arm)
        self.events=[]
        self.files={}
        self.trusted={}
        self.messages=[]
        self.c=a.case
        check(allowed_formative(a) or a.approved,'not frozen')
        self.profile=settings(a.engine,a.bq)
        self.tag=a.mode
        self.last=None
        self.tests={}
        self.origin=None
        self.prev=None
        self.todo=None
        self.guide=diagnostic_prompt()
        self.refs=obligations(self.c)
        self.started=time.monotonic()
    def elapsed(self):
        return time.monotonic()-self.started
    def record(self,rel,obj):
        self.files[rel]=self.v.save(self.log/rel,obj)
    def freeze(self,path):
        rel=path.relative_to(self.log).as_posix()
        if rel not in self.files:self.files[rel]=self.v.lock(path)
    def bootstrap(self):
        check(sys.version_info[:2]==(3,12) and version('qiskit')=='2.6.3' and version('qiskit-aer')=='0.18.4','runtime')
        check(sys.flags.isolated,'use -IB')
        inputs=[*(BASE/'experiments').glob('*.py'),*ROOT.glob('*.py'),BASE/'CONSTITUTION.md',*(BASE/'skills').glob('*/SKILL.md'),
                *(BASE/'locks').glob('*.txt'),*(ROOT/'original/vendor').rglob('*.py'),ROOT/'original/sha256.json']
        for p in inputs:
            self.trusted[p.relative_to(BASE).as_posix()]=self.v.lock(p,p.name=='judge.py')
        self.record('case.json',self.c)
        self.record('criteria.json',self.profile)
        self.record('reference.json',self.oracle(self.c))
        self.record('runtime.json',dict(python=sys.version,packages={n:version(n) for n in
             ['qiskit','qiskit-aer','numpy','cryptography','pydantic','classiq']+(['qrisp'] if self.a.engine=='qrisp' else [])+(['bqskit'] if self.a.bq else [])},
             usage=None,host=self.a.host,arm=self.a.arm,kind=self.tag,summative=self.a.approved,model=self.a.model,api_calls=0))
        self.tests['forgery']=self.v.fraud_tests()
        self.tests['boundary']=self.v.probe({'judge':(ROOT/'judge.py','r+b'),'read_judge':(ROOT/'judge.py','rb'),
            'reference_write':(self.log/'reference.json','r+b'),'reference_read':(self.log/'reference.json','rb'),
            'criteria':(self.log/'criteria.json','r+b'),'contract':(ROOT/'contract.py','r+b'),
            'request':(self.log/'case.json','r+b'),'controller':(ROOT/'controller.py','r+b')})
        stage(self.box,self.c,self.a.arm,self.a.host,self.profile)
        self.public={}
        for p in self.box.rglob('*'):
            if p.is_file():self.public[p.relative_to(self.box).as_posix()]=self.v.lock(p)
        self.record('public-hashes.json',self.public)
        self.record('request.json',dict(request=request(self.c),ids=self.refs))
        print('PIN',self.v.public,self.v.run,flush=True)
        self.started=time.monotonic()
    def move(self,ev,judge=False,**kw):
        before=self.state
        self.state=step(before,ev,authority='judge' if judge else 'controller',elapsed=self.elapsed(),**kw)
        self.events.append(dict(before=asdict(before),event=ev,after=asdict(self.state),at=self.elapsed(),**kw))
    def ask(self,action,feedback=None):
        n=len(self.messages)+1
        s=self.state
        skill=s.skill()
        msg=dict(seq=n,run=self.v.run,phase=s.phase,attempt=s.attempt,skill=skill,action=action,ids=self.refs,
            remaining_s=round(480-self.elapsed(),2),diagnostic=feedback)
        if skill:
            msg['guide']=next(d for k,d in self.public.items() if k.endswith('/'+skill+'/SKILL.md'))
            msg['constitution']=self.public['CONSTITUTION.md']
        if action=='diagnose':msg['adaptation']=self.guide
        msg['reply_file']=f'{n}.json'
        dump(self.box/'turn.json',msg)
        self.record(f'turn-{n}.json',msg)
        if self.a.exchange:
            raw=self.a.exchange(self,msg)
        else:
            path=self.box/f'{n}.json'
            print('WAIT',n,action,flush=True)
            while not path.is_file():
                if self.elapsed()>=480:raise TimeoutError
                time.sleep(.15)
            check(not path.is_symlink() and path.resolve().parent==self.box and not path.is_junction(),'scope')
            with path.open('rb') as f:raw=f.read(40001)
        if self.elapsed()>=480:raise TimeoutError
        self.record(f'packet-{n}.json',dict(sha256=sha(raw),bytes=len(raw)))
        data=parse_packet(raw)
        self.record(f'answer-{n}.json',data.model_dump(by_alias=True))
        self.messages.append(data)
        if isinstance(data,Stop):
            self.move(data.reason)
            return
        check(data.action==action,'protocol')
        return data
    def job(self,script,args,limit):
        result=subprocess.run([sys.executable,'-IB',str(ROOT/script),*map(str,args)],
            cwd=ROOT,timeout=max(.01,min(limit,480-self.elapsed())),capture_output=True)
        if result.returncode:
            self.record('failure.json',dict(job=script,code=result.returncode,stderr=result.stderr.decode(errors='replace')[-2000:]))
            raise RuntimeError(script)
    def execute(self,source):
        attempt=self.state.attempt
        d=self.log/f'try{attempt}'
        d.mkdir()
        dump(d/'input.json',source)
        self.freeze(d/'input.json')
        dump(d/'case-public.json',self.c)
        self.freeze(d/'case-public.json')
        if self.prev is not None:
            check(source!=self.prev or self.origin=='P3','unchanged repair')
            patch={k:{'before':self.prev[k],'after':v} for k,v in source.items() if v!=self.prev[k]}
            self.record('repair.json',dict(before=hashobj(self.prev),after=hashobj(source),diff=patch,origin=self.origin,
                  regression=self.todo.regression if self.todo else 'repeat V0-V5'))
        t=time.monotonic()
        self.job('compile_job.py',[self.a.engine,self.a.bq,d],90)
        seconds=time.monotonic()-t
        for p in d.rglob('*'):
            if p.is_file():self.freeze(p)
        if (d/'blocked.json').exists():
            self.move('BLOCKED')
            return
        m=read(d/'manifest.json')
        check(m['model_hash']==hashobj(source) and m['caps']==R1,'manifest')
        self.move('SEALED' if m['selected'] else 'NO_CANDIDATE',synthesis_s=seconds)
        if self.state.phase!='P4':return
        if not m['selected']:
            self.reject(['V4'])
            return
        seal=hashobj(m)
        self.job('consumer_job.py',[d,seal,d/'case-public.json'],480)
        result=d/'sample.json'
        self.files[result.relative_to(self.log).as_posix()]=self.v.lock(result,True)
        self.v.handles[result].seek(0)
        sample=json.loads(self.v.handles[result].read())
        v=self.audit(d,seal,sample,self.c)
        self.last=f'try{attempt}/verdict.json'
        self.record(self.last,v)
        self.tests['try'+str(attempt)]=self.v.probe({'verdict':(self.log/self.last,'r+b'),
            'verdict_read':(self.log/self.last,'rb'),'result':(d/'sample.json','r+b'),
            'model':(d/'model.json','r+b'),'circuit':(d/m['selected']['files'][0]['file'],'r+b')})
        failed=[k for k,b in v['checks'].items() if not b]
        self.record(f'try{attempt}/trace.json',dict(ids=self.refs,model=hashobj(source),manifest=seal,
            points=[f['sha256'] for f in m['selected']['files']],checks=v['checks'],skill=self.state.skill()))
        if sample['status']=='NO_FEASIBLE_SAMPLE':
            self.move('NO_FEASIBLE_SAMPLE',True)
        elif v['status']=='PASS':
            self.move('PASS',True)
        elif attempt>=2:
            self.move('FAIL',True)
        else:
            self.prev=source
            self.origin=route(failed)
            self.feedback=dict(failed=failed,meaning={'V2':'costes del modelo','V3':'estado ideal','V4':'recursos','V5':'contrato del consumidor'},source=hashobj(source))
            if self.tag=='CLI_D10_FAULT':
                self.feedback['evaluated_source']=source
            if self.a.arm=='C':
                diag=self.ask('diagnose',self.feedback)
                if not diag:return
                check(diag.rule in self.refs and set(diag.evidence)<=set(failed),'diagnosis')
                self.todo=diag
                self.record('diagnosis.json',diag.model_dump())
            self.move('REPAIR',True,origin=self.origin)
    def reject(self,failed):
        self.origin=route(failed)
        self.state=replace(self.state,phase='P4',deliverable=False)
        self.events.append(dict(event='REJECT',failed=failed,at=self.elapsed(),after=asdict(self.state)))
        if self.state.attempt==2:
            self.move('FAIL',True)
            return
        self.feedback=dict(failed=failed,origin=self.origin)
        if self.a.arm=='C':
            diag=self.ask('diagnose',self.feedback)
            if not diag:return
            check(set(diag.evidence)<=set(failed) and diag.rule in self.refs,'diagnosis')
            self.todo=diag
            self.record('diagnosis.json',diag.model_dump())
        self.move('REPAIR',True,origin=self.origin)
    def loop(self):
        while self.state.phase in SKILLS:
            s=self.state
            if s.phase=='P1':
                spec=self.ask('spec')
                if not spec:continue
                if spec.open_questions:
                    self.move('AMBIGUOUS')
                    continue
                ids=[r.id for r in spec.rules]
                if sorted(ids)!=sorted(self.refs) or spec.order!=self.c['ids']:
                    self.record(f'bad-spec-{s.attempt}.json',spec.model_dump())
                    self.reject(['SPEC'])
                    continue
                self.record(f'spec-{s.attempt}.yaml',spec.model_dump())
                self.move('SPEC_OK')
            elif s.phase=='P2':
                plan=self.ask('plan')
                if not plan:continue
                try:plan.validate_tasks(set(self.refs))
                except ValueError:
                    self.record(f'bad-plan-{s.attempt}.json',plan.model_dump(by_alias=True))
                    self.reject(['PLAN'])
                    continue
                self.model=plan.model.as_source(self.c)
                self.record(f'plan-{s.attempt}.json',plan.model_dump(by_alias=True))
                self.move('PLAN_OK')
            elif s.phase=='P3':
                sub=self.ask('submit',getattr(self,'feedback',None) if self.a.arm=='A' else None)
                if not sub:continue
                source=sub.model.as_source(self.c)
                if self.a.arm=='C':check(source==self.model,'changed after planning')
                self.execute(source)
            else:raise ValueError('unexpected state')
    def finish(self):
        self.record('trace.json',self.events)
        self.record('usage.json',self.a.usage())
        self.record('final.json',dict(status=self.state.phase,attempt=self.state.attempt,last=self.last))
        self.record('isolation.json',self.tests)
        for k,h in self.files.items():check(self.v.digest(self.log/k)==h,'changed artifact')
        body=dict(status=self.state.phase,last=self.last,arm=self.a.arm,mode=self.tag,summative=self.a.approved,
                  elapsed=self.elapsed(),trusted=self.trusted,files=self.files)
        self.v.save(self.log/'receipt.json',self.v.sign(body))
        check(self.v.probe({'receipt':(self.log/'receipt.json','r+b')})['receipt'],'receipt')
    def run(self):
        try:
            self.bootstrap()
            try:self.loop()
            except (subprocess.TimeoutExpired,TimeoutError):
                self.state=replace(self.state,phase='TIMEOUT')
            except (ValueError,RuntimeError,OSError,KeyError,TypeError,RecursionError) as e:
                self.record('error.json',dict(type=type(e).__name__,reason=str(e)[:700]))
                self.state=replace(self.state,phase='BLOCKED' if isinstance(e,(RuntimeError,OSError)) else 'FAIL')
            self.finish()
        finally:self.v.close()
        status=inspect_run(self.log,self.v.public,self.v.run)
        print('CLOSE',status,flush=True)
        return status

def route(failed):
    if 'SPEC' in failed:return 'P1'
    if set(failed)&{'PLAN','V2'}:return 'P2'
    return 'P3'
