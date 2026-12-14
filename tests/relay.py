from pathlib import Path
import sys,json,tempfile,threading,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'experiments'))
from study import *
def respond(path,arm):
    for n,idx in enumerate(([1,2,3] if arm=='C' else [3]),1):
        end=time.monotonic()+25
        while not (path/f'q{n}.json').is_file():
            if time.monotonic()>end:raise TimeoutError
            time.sleep(.1)
        packet=read(path/f'q{n}.json')
        assert bool(packet['skill'])==(arm=='C')
        ans=read(BASE/f'evidence/D2/sealed/answer-{idx}.json')
        assert packet['action']==ans['action']
        dump(path/'reply.tmp',dict(answer=json.dumps(ans),seq=n,model='ND',usage={}))
        (path/'reply.tmp').rename(path/f'a{n}.json')
def main():
    out={}
    with tempfile.TemporaryDirectory(dir=BASE/'work') as tmp:
        for arm in 'AC':
            box=Path(tmp)/arm
            args=config(Path(tmp)/('supervisor'+arm))
            args.mode='CONTROL_REPLAY'
            args.arm=arm
            stage(box,args.case,arm,'codex',settings('qiskit',0))
            rows=[]
            args.exchange=relay(box,rows)
            args.usage=lambda:summary(rows)
            s=Supervisor(args)
            thread=threading.Thread(target=respond,args=(box,arm))
            thread.start()
            s.run()
            thread.join()
            assert s.state.phase=='PASS'
            out[arm]=dict(summative=False,mode=args.mode,source=read(s.log/'try1/manifest.json')['model_hash'],usage=args.usage(),trace=s.events)
    assert out['A']['source']==out['C']['source']
    dump(BASE/'reports/relay.json',out)
if __name__=='__main__':main()
