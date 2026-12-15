"""Temporary signed fixtures. No participant, CLI, network or experiment."""
import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import official as o,run
from pilot import s,summary
from functools import lru_cache

def test():
    fp,data=o.candidate.prepare()
    o.case=lru_cache(None)(o.case)
    sent=[]
    def fake(path,label,d,a,prior,seen,code,official):
        assert label not in sent and bool(prior)==('-M-' in label)
        sent.append(label)
        path.mkdir()
        v=run.Vault()
        try:
            h=s.sha(label.encode())
            s.atomic(path/'pin.json',[v.public,v.run])
            s.atomic(path/'delivery.json',dict(submission={'python':'fixture','source':{'fixture':True}}))
            (path/'try1').mkdir()
            s.atomic(path/'try1/evaluation.json',{})
            s.atomic(path/'usage.json',summary([dict(seq=1,thread_hash=h,resumed=False,raw=dict(input_tokens=1,output_tokens=1))]))
            run.seal(path,v,dict(name=label,protocol=official,thread=h,model=s.MODEL,arm=a,summative=True,
                            acl='DENIED',tokens=2,initial='FIXTURE',final='FIXTURE',repair=0,recovered=None,gap=None,seconds=0))
        finally:v.close()
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)
        def interrupt(*args,**kw):
            if len(sent)==3:raise InterruptedError
            fake(*args,**kw)
        try:o.process('B1',base,fp,data,interrupt)
        except InterruptedError:pass
        assert len(sent)==3
        for i in (1,2,3):
            o.process('B'+str(i),base,fp,data,fake)
            assert len(sent)==20*i
        assert len(run.review_rows(base,sent))==60
        (base/sent[-1]/'delivery.json').write_text('{}')
        try:o.inspect(base,fp,data['schedule'])
        except ValueError:pass
        else:raise AssertionError('tampering')
        print('OFFLINE OK')
if __name__=='__main__':test()
