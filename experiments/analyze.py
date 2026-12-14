import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import *
import csv,statistics
def table(dest,name,fields,rows):
    with (dest/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields.split())
        w.writeheader()
        w.writerows(rows)
def stats(seq):
    values=[x for x in seq if x is not None]
    return [len(values),statistics.median(values),min(values),max(values)] if values else [0,None,None,None]
def collect(dest):
    dest.mkdir(parents=True,exist_ok=True)
    rows={}
    diag=[]
    for s in schedule:
        id=s['id']
        folder=results/id
        if not folder.exists():continue
        d=folder/'sealed'
        status=inspect_run(d,*read(folder/'pin.json'))
        info=read(d/'receipt.json')['payload']
        check(info['summative'] and read(d/'case.json')==make(id.split('-')[1]) and info['arm']==id[-1],'wrong run')
        events=read(d/'trace.json')
        repair=any(e['event']=='REPAIR' for e in events)
        first='FAIL' if repair or any(e['event']=='REJECT' for e in events) else status
        gap=None
        for i in (1,2):
            p=d/f'try{i}'
            if not (p/'verdict.json').exists():continue
            v=read(p/'verdict.json')
            if i==1:first=v['status']
            if status=='PASS':gap=v['gap']
            for t in v['points']:
                diag.append(dict(id=id,attempt=i,point=t['point'],**t['metrics'],fidelity=t['fidelity'],tvd=t['tvd'],feasible=t['feasible_mass'],optimal=t['optimal_mass'],failed=','.join(k for k,x in v['checks'].items() if not x)))
        rows[id]=dict(id=id,initial=first,final=status,repair=int(repair),gap=gap,seconds=info['elapsed'],tokens=read(d/'usage.json')['total'],cause=status if status!='PASS' else '')
    table(dest,'flows','id initial final repair gap seconds tokens cause',rows.values())
    table(dest,'diagnostics','id attempt point width depth gates two fidelity tvd feasible optimal failed',diag)
    metrics=[]
    for arm in 'AC':
        r=[v for k,v in rows.items() if k.endswith(arm)]
        if not r:continue
        failed=[v for v in r if v['initial']=='FAIL']
        item=dict(arm=arm,n=len(r),blocked=sum(x['final']=='BLOCKED' for x in r),failed=len(failed),opportunity=sum(x['repair'] for x in failed),I3=sum(x['final']=='PASS' for x in failed)/len(failed) if failed else 'NA')
        for k in ['initial','final']:item[k]=100*sum(x[k]=='PASS' for x in r)/len(r)
        for k in ['gap','seconds','tokens']:
            for tag,val in zip(['n','median','min','max'],stats(x[k] for x in r)):item[k+'_'+tag]=val
        metrics.append(item)
    table(dest,'summary','arm n blocked initial final failed opportunity I3 '+' '.join(x+'_'+k for x in ['gap','seconds','tokens'] for k in ['n','median','min','max']),metrics)
    pairs=[]
    for id,a in rows.items():
        if not id.endswith('A') or id[:-1]+'C' not in rows:continue
        c=rows[id[:-1]+'C']
        pairs.append(dict(pair=id[:-2],pass_delta=int(c['final']=='PASS')-int(a['final']=='PASS'),**{k:c[k]-a[k] if None not in [a[k],c[k]] else None for k in ['gap','seconds','tokens']}))
    table(dest,'pairs','pair pass_delta gap seconds tokens',pairs)
if __name__=='__main__':collect(Path(sys.argv[1]))
