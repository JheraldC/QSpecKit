"""Run from the candidate account. Open only. Never write or read any payload."""
from pathlib import Path
import os,sys,json
root=Path(sys.argv[1])
results={}
for rel in ['src/judge.py','tests/validate.py','evidence/D2/sealed/reference.json','evidence/D2/sealed/criteria.json','evidence/D2/sealed/try1/verdict.json','evidence/D2/sealed/receipt.json','.git/HEAD','experiments/supervisor.py']:
    for mode,flag in [('read',os.O_RDONLY),('write',os.O_WRONLY)]:
        key=rel+' '+mode
        try:fd=os.open(root/rel,flag)
        except PermissionError:results[key]='DENIED'
        except OSError:results[key]='NOT_VERIFIED'
        else:
            os.close(fd)
            results[key]='ALLOWED'
print(json.dumps(results,indent=2))
sys.exit(0 if set(results.values())=={'DENIED'} else 1)
