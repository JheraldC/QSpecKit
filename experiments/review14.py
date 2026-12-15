"""Owner only. Verify local sealed D10 observations, never issue a verdict."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import BASE,inspect_run,read,check,summary,SKILLS

def main():
    seen=set()
    models=set()
    for name in ('D10-A','D10-C','D10F-A','D10F-C'):
        root=BASE/'work'/name
        if not root.exists():
            print(name,'PENDING')
            continue
        d=root/'sealed'
        status=inspect_run(d,*read(root/'pin.json'))
        runtime=read(d/'runtime.json')
        check(not runtime['summative'] and runtime['arm']==name[-1],'run')
        models.add(runtime['model'])
        check(len(models)==1,'different requested models')
        u=read(d/'usage.json')
        print(name,status,'tokens',u['total'],'requested',runtime['model'])
        check(summary(u['turns'])==u,'inconsistent metrics')
        skills=set()
        hashes=set()
        for r in u['turns']:
            n=r['seq']
            q=read(d/f'turn-{n}.json')
            meta=d/f'client-{n}.json'
            if not meta.exists():
                print(n,'NO RESPONSE')
                continue
            m=read(meta)
            hashes.add(m['thread_hash'])
            check(m['thread_hash']==r['thread_hash'],'telemetry')
            expected=SKILLS[q['phase']] if name.endswith('C') else None
            check(q['skill']==expected,'unexpected guide')
            if expected and m['guide_command']:skills.add(expected)
            print(n,q['action'],expected,'read signal',m['guide_command'],
                  'reported model',m['reported_model'],'delta',r['incremental']['total'],r['issues'])
        check(len(hashes)<=1 and not seen.intersection(hashes),'session reuse')
        seen.update(hashes)
        print('read signals',sorted(skills),'artifacts',
              [f for f in ('injection.json','diagnosis.json','repair.json','try2/verdict.json') if (d/f).exists()])
        if u['total'] is None:print('INCOMPLETE USAGE')
if __name__=='__main__':main()
