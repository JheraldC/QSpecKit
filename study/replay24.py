"""Offline regression only. No client, Codex invocation or experimental receipt."""
import sys,json,secrets
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import BASE,audit,s,expand,edit_source,build,qaoa,fingerprint

def replay():
    old=BASE/'Pf3de3b4b'
    b,m=[old/(old.name+'-24-'+phase+'-C') for phase in 'BM']
    assert audit(b)['final']=='PASS' and audit(m)['final']=='INVALID'
    before=s.read(b/'delivery.json')['submission']['source']
    log=s.read(m/'dialog.json')
    first,second=[json.loads(log[i]['answer']['text']) for i in (1,4)]
    assert len(second['source']['rules'])==27
    patch={'patch':{'add_rules':first['source']['rules'][len(before['rules']):]}}
    src=edit_source(before,patch)
    assert src==first['source'] and len(before['rules'])==30 and len(src['rules'])==31
    model=expand(src,before['ids'])
    assert len(model['quadratic'])==276
    qaoa.verify_plan(dict(src,model=first['model']),2)
    root=BASE/('offline-maintenance-'+secrets.token_hex(4))
    root.mkdir()
    s.atomic(root/'patch.json',patch)
    result=build(s.read(m/'case.json'),True,'C',dict(source=src,model=model),None,None,root/'simulation',240)
    s.atomic(root/'result.json',dict(result,offline=True,protocol=fingerprint(),origin=old.name))
    print(root,result)
    assert result['status']=='PASS'

if __name__=='__main__':replay()
