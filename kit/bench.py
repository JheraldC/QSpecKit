"""Public input construction. No solver or answer key here."""
from pathlib import Path
import hashlib,json,math,sys
BASE=Path(__file__).resolve().parents[1]
DATA=BASE/'private'/'data'
REV='9458114c1d7e0f9b3559292136c3bb38a13471a9'
DIGEST={'sampled_paintcontrol':'c65ff12a8dde7f93e68d7695d5cf0c04c5b82639e4492dc2775999ef21c112cb',
        'gzip':'8a8618da3a5a3aa6e17a4cb60e765d1c23036755bf2c3ac745d7e1c883824e32'}
def url(key):
    return f'https://raw.githubusercontent.com/marvintao/QSE_workflow_artifact/{REV}/use_cases/benchmark/json/{key}.json'

def rows(key,fetch=False):
    file=DATA/(key+'.json')
    if fetch and not file.exists():
        import urllib.request
        with urllib.request.urlopen(url(key),timeout=30) as r:
            buf=r.read(1000000)
        if hashlib.sha256(buf).hexdigest()!=DIGEST[key]:raise ValueError('unexpected download')
        DATA.mkdir(exist_ok=True,parents=True)
        with file.open('xb') as f:f.write(buf)
    buf=file.read_bytes()
    if hashlib.sha256(buf).hexdigest()!=DIGEST[key]:raise ValueError('dataset changed')
    data=json.loads(buf)
    paint=key=='sampled_paintcontrol'
    fields={'time','rate'} if paint else {'statement_cov','execution_cost','faults_cov'}
    if len(data)!=(46 if paint else 214) or len({r['id'] for r in data})!=len(data):
        raise ValueError('rows')
    for r in data:
        if set(r)!=fields|{'id'} or not all(math.isfinite(r[k]) and r[k]>=0 for k in fields) or r.get('rate',0)>1:
            raise ValueError('attributes')
    return sorted(data,key=lambda r:int(r['id'][1:]))

def case(name):
    if name not in ('S1','S2','M1','M2','DEMO'):raise ValueError('case')
    paint=not name.startswith('M')
    key='sampled_paintcontrol' if paint else 'gzip'
    data=rows(key)
    if paint:
        chosen=data[4:8] if name=='DEMO' else data[:4]
        field='rate'
        description='Maximiza la suma de tasas históricas de fallo (fracciones, no cobertura).'
        method='ID numérico ascendente, posiciones 4–7' if name=='DEMO' else 'ID numérico ascendente, posiciones 0–3'
    else:
        field='execution_cost'
        costs=sorted({r[field] for r in data if r[field]>0})[:4]
        chosen=[next(r for r in data if r[field]==c) for c in costs]
        description='Minimiza la suma de costes de ejecución en unidades del archivo.'
        method='Cuatro costes positivos distintos más bajos, desempate por menor ID numérico'
    total=sum(r[field] for r in chosen)
    scale=2.0**(2-math.floor(math.log2(total)))
    costs=[(-1 if paint else 1)*scale*r[field] for r in chosen]
    # The sum of absolute normalized costs is in [4,8).
    rules=[['count',2]]
    if name=='S2':rules += [['mutex',0,3],['requires',3,1]]
    if name=='M2':rules += [['must',3],['mutex',0,3]]
    if name=='DEMO':rules += [['mutex',1,2]]
    return dict(case_id=name,ids=[r['id'] for r in chosen],cost=costs,penalty=9,rules=rules,
                source=dict(dataset=key,url=url(key),commit=REV,sha256=DIGEST[key],selection=method,
                            rows=chosen,field=field,scale=scale,objective=description,
                            units='rate fracción; time y execution_cost en unidades del archivo; demás campos sin transformar',
                            constraints='Todas son adaptaciones experimentales de QSpecKit.'))
if __name__=='__main__':
    for key in DIGEST:print(key,len(rows(key,'fetch' in sys.argv)),DIGEST[key])
