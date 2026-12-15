"""Offline adaptive control with a deterministic public-input fixture. No A/C agents."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check import case,control,build,s,BASE,secrets
if __name__=='__main__':
    root=BASE/('offline-'+secrets.token_hex(4))
    root.mkdir(parents=True)
    print(root,flush=True)
    for n in (8,16,24):
        d=case(n,True)
        for change in (False,True):
            path=root/(str(n)+('-change' if change else '-base'))
            source=control({k:d[k] for k in ('rows','answers','change')},change)
            result=build(d,change,'C',source,None,None,path,240)
            s.atomic(path/'check.json',result)
            print(path.name,result['status'],result.get('valid'),result.get('gap'),flush=True)

