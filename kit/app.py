"""Single-account teaching and development CLI. Never creates official runs."""
import sys,tempfile,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from runtime import *
from guard import verify
from participant import cxpath,check_auth
from qiskit import qasm2

REPLAY=BASE/'private'/'replay'
PIN=('12f0eb62248fce2a5488dd3640087190dfff76e7c4edceec5235c06a0bfb7aad','7c27a967b7a43f0bf348b8cc4d6cc725')
ANS=['case.json','answer-1.json','answer-2.json','answer-3.json']

def recording(path):
    receipt=verify(read(path/'receipt.json'),*PIN)
    check(not receipt['summative'] and receipt['status']=='PASS','wrong recording')
    for name in ANS:check(sha((path/name).read_bytes())==receipt['files'][name],'recording tampered')
    return read(path/'case.json')

def export():
    source=BASE/'work'/'D10M-C'/'sealed'
    recording(source)
    REPLAY.mkdir(exist_ok=True,parents=True)
    for name in ANS+['receipt.json']:shutil.copyfile(source/name,REPLAY/name)
    recording(REPLAY)
    print('Verified private replay',REPLAY)

def user_case(file):
    d=read(file)
    check(set(d)=={'requirement','ids','cost','rules','penalty'},'fields')
    check(type(d['requirement'])==str and 0<len(d['requirement'])<=4000,'requirement')
    check(type(d['ids'])==list and len(set(d['ids']))==len(d['ids'])==4 and
          all(type(k)==str and k.isalnum() for k in d['ids']),'four IDs')
    check(type(d['cost'])==list and len(d['cost'])==4 and all(type(x) in (int,float) and math.isfinite(x) for x in d['cost']),'cost')
    check(type(d['penalty']) in (int,float) and math.isfinite(d['penalty']) and d['penalty']>sum(map(abs,d['cost'])),'penalty')
    check(type(d['rules'])==list and d['rules'],'rules')
    for rule in d['rules']:
        k,*a=rule
        check(k in ('cover','must','mutex','requires','count') and all(type(i)==int for i in a),'rule')
        check(len(a)==(1 if k in ('count','must') else 2) and len(set(a))==len(a)
              and all(0<=i<=(4 if k=='count' else 3) for i in a),'indices')
    d['case_id']='USER'
    oracle(d)
    return d

def display(folder):
    d=folder/'sealed'
    status=inspect_run(d,*read(folder/'pin.json'))
    print('NON-SUMMATIVE',status,folder)
    for f in ['case.json','request.json','trace.json','error.json','diagnosis.json']:
        if (d/f).exists():print(f,json.dumps(read(d/f),ensure_ascii=False))
    for pattern in ('spec-*.yaml','plan-*.json','try*/model.json'):
        for file in sorted(d.glob(pattern)):print(file.name,json.dumps(read(file),ensure_ascii=False))
    for t in sorted(d.glob('try*')):
        if not (t/'verdict.json').exists():continue
        v=read(t/'verdict.json')
        m=read(t/'manifest.json')['selected']
        p=v['expected_point']
        source=(t/m['files'][p]['file']).read_text()
        print(t.name,'QASM',source)
        print(qasm2.loads(source).draw(output='text',fold=100))
        print('metrics',[(r['metrics'],r['fidelity'],r['tvd']) for r in v['points']])
        sample=read(t/'sample.json')
        print('selected',sample['selected_ids'],'shots',sample['shots'],'gap',v['gap'],v['checks'])
        print('mean per point',[r['mean'] for r in sample['results']])
        print('counts',sample['results'][p]['batches'][0]['counts'])
    return status

def live(c,mode):
    cx=cxpath()
    check_auth(cx)
    folder=BASE/'work'/(mode+'-'+secrets.token_hex(6))
    # Only public material is staged. No guarantee of OS isolation in teaching mode.
    with tempfile.TemporaryDirectory(prefix='QSpecLive-') as temp:
        mail=Path(temp)/'public-C'
        stage(mail,c,'C')
        child=subprocess.Popen([sys.executable,'-IB',HERE/'participant.py','local',mail,cx],cwd=temp)
        relay=Relay(mail,failed=lambda:child.poll() is not None)
        a=options(folder,c,'C',mode,relay)
        a.mail,a.usage=mail,relay.usage
        try:execute(a)
        finally:
            (mail/'done').touch()
            child.wait(timeout=510)
    return display(folder)

def replay():
    c=recording(REPLAY)
    folder=BASE/'work'/('REPLAY-'+secrets.token_hex(5))
    def reply(s,msg):
        n=msg['seq']
        check(n<=3,'unexpected replay turn')
        return (REPLAY/f'answer-{n}.json').read_bytes()
    a=options(folder,c,'C','REPLAY',reply)
    a.model='ARCHIVED D10M-C / NO INFERENCE'
    print(a.model)
    execute(a)
    return display(folder)

def main():
    op=sys.argv[1]
    if op=='check':
        for line in (BASE/'requirements.txt').read_text().splitlines():
            pkg,pin=line.split('==')
            check(version(pkg)==pin,pkg)
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'demo-C'
            stage(root,case('DEMO'),'C')
            check({x.parent.name for x in root.rglob('SKILL.md')}==set(sup.SKILLS.values()),'skills')
        print('CPU, dependencies, data, four staged skills OK')
        try:check_auth(cxpath());print('ChatGPT login OK')
        except (SystemExit,OSError) as e:print('LIVE NOT READY',e)
    elif op=='export':export()
    elif op=='replay':check(replay()=='PASS','replay')
    elif op=='demo':check(live(case('DEMO'),'DEMO')=='PASS','demo')
    elif op=='normal':check(live(user_case(sys.argv[2]),'LOCAL')=='PASS','local')
    elif op=='preview':
        from local import control,evaluate
        c=case('DEMO')
        d=BASE/'work'/('PREVIEW-'+secrets.token_hex(5))
        d.mkdir(parents=True)
        print('DETERMINISTIC CONTROL / NO AGENT',c)
        m,s,v=evaluate(c,control(c),d)
        check(v['status']=='PASS','preview')
        file=d/m['selected']['files'][s['point']]['file']
        print(file,file.read_text(),qasm2.loads(file.read_text()).draw(output='text'),s['selected_ids'],v['checks'])
    else:raise SystemExit('check, export, replay, preview, demo, normal FILE')
if __name__=='__main__':main()
