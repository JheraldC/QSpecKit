import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from demo import config
from supervisor import *
from usage import summary
from guard import verify
E=BASE/'experiments'
plan=E/'plan'
schedule=read(plan/'schedule.json')
results=BASE/'results'
freeze=BASE/'freeze.json'
def fingerprint():
    paths=[p for sub in ['src','experiments','skills','locks'] for p in (BASE/sub).rglob('*') if p.is_file() and '__pycache__' not in p.parts and 'run' not in p.parts]+[BASE/'CONSTITUTION.md']
    return hashobj({p.relative_to(BASE).as_posix():sha(p.read_bytes()) for p in paths})
def validate():
    check(len(schedule)==16 and len(set(s['id'] for s in schedule))==16,'size')
    for i,s in enumerate(schedule):
        d=plan/s['id']
        check(s['shared']==schedule[i^1]['shared'],'pair')
        check(all(sha((d/k).read_bytes())==h for k,h in s['shared'].items()),'hash')
        c=s['id'].endswith('-C')
        check((d/'CONSTITUTION.md').exists()==c and len(list(d.rglob('SKILL.md')))==4*c,'treatment')
        check(read(d/'data.json')==make(s['id'].split('-')[1]),'case')
        check(hashobj(read(d/'profile.yaml'))==hashobj(settings('qiskit',0)),'profile')
        check(not any((d/k).exists() for k in ['reference.json','verdict.json','model.json','sample.json']),'leak')
    print('16 prepared, 8 pairs')
def relay(directory,usage):
    def exchange(s,msg):
        n=msg['seq']
        packet=dict(msg,model=s.a.model)
        tmp=directory/f'q{n}.tmp'
        dump(tmp,packet)
        tmp.rename(directory/f'q{n}.json')
        path=directory/f'a{n}.json'
        while not path.exists():
            if s.elapsed()>=480:raise TimeoutError
            time.sleep(.15)
        check(path.resolve().parent==directory and not path.is_symlink() and path.stat().st_size<90000,'invalid reply')
        data=read(path)
        check(data['seq']==n and data['model']==s.a.model and type(data['answer'])==str,'response')
        meta=data.get('meta')
        if meta is not None:
            check(isinstance(meta,dict) and set(meta)=={'thread_hash','resumed','reported_model','guide_command'},'metadata')
            check(meta['resumed']==(n>1) and meta['reported_model'] in (None,s.a.model),'session or model mismatch')
            if n==1:s.thread_hash=meta['thread_hash']
            check(s.thread_hash==meta['thread_hash'],'thread changed')
            s.record(f'client-{n}.json',meta)
        elif s.a.mode.startswith('CLI'):raise RuntimeError('missing client evidence')
        u=data.get('usage',{})
        keys=['input_tokens','output_tokens','cached_input_tokens','reasoning_output_tokens']
        row={k:u.get(k) if type(u.get(k))==int and u[k]>=0 else None for k in keys}
        row['total']=sum(row[k] for k in keys[:2]) if None not in [row[k] for k in keys[:2]] else None
        usage.append(row)
        return data['answer'].encode()
    return exchange
def run(id,directory,model):
    check(directory.is_absolute() and not directory.resolve().is_relative_to(BASE),'external path required')
    directory=directory.resolve()
    sample=id=='D2'
    a=config((BASE/'work'/'native-D2') if sample else results/id)
    if sample:stage(directory,a.case,'C','codex',settings('qiskit',0))
    else:
        check(freeze.exists(),'NOT FROZEN')
        approval=read(freeze)
        check(approval==dict(model=model,sha256=fingerprint(),approved=True),'protocol changed')
        for item in schedule:
            prior=results/item['id']
            if not prior.exists():break
            inspect_run(prior/'sealed',*read(prior/'pin.json'))
        else:raise ValueError('finished')
        check(id==item['id'],'out of order')
        a.approved=True
        a.arm=id[-1]
        a.case=make(id.split('-')[1])
        shutil.copytree(plan/id,directory)
    usage=[]
    a.mode='CLI'
    a.model=model
    a.exchange=relay(directory,usage)
    a.usage=lambda:summary(usage)
    supervisor=Supervisor(a)
    dump(a.folder/'pin.json',[supervisor.v.public,supervisor.v.run])
    try:supervisor.run()
    finally:(directory/'done').touch()
if __name__=='__main__':
    validate()
    op=sys.argv[1]
    if op=='freeze':
        check(not freeze.exists() and sys.argv[3]=='APPROVED' and sys.argv[2].strip() not in ('','ND'),'approval')
        dump(freeze,dict(model=sys.argv[2],sha256=fingerprint(),approved=True))
    elif op=='run':run(sys.argv[2],Path(sys.argv[3]),sys.argv[4])
    elif op!='check':raise ValueError(op)
