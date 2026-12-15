"""Owner-only formative pilot. Never dispatch a study block."""
import sys,shutil,subprocess,secrets,time,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from design import *
import qaoa
from usage import summary

BASE=ROOT/'private'/'adaptive-pilot'
PUBLIC=['Start.ps1','bridge.py','listener.py']
def fingerprint():
    return s.hashobj(dict(profile=PROFILE,source=bench.DIGEST,schedule=schedule(True),
        core=s.code_hashes(),files={str(f.relative_to(ROOT)):s.sha(f.read_bytes()) for f in
        [*HERE.glob('*.py'),*HERE.glob('*.ps1'),ROOT/'internal/scale.py',ROOT/'adaptive/qaoa.py',
         *(ROOT/'adaptive').glob('*/SKILL.md')]}))

def put(box,name,value):
    path=box/name
    s.check(path.parent.resolve()==box and not path.exists(),'unsafe write')
    if isinstance(value,str):
        with path.open('x',encoding='utf8',newline='') as f:f.write(value)
    else:s.atomic(path,value)

def stage(box,d,arm,prior):
    box.mkdir()
    put(box,'request.md',d['draft'] if prior is None else d['complete']+'\n'+d['change'])
    put(box,'data.json',d['rows'])
    put(box,'profile.yaml',PROFILE)
    put(box,'submit.schema.json',{'type':'object','description':'JSON según el mensaje de cada turno'})
    if prior is not None:
        if arm=='C':
            prior=dict(prior,submission={k:v for k,v in prior['submission'].items() if k!='model'})
        put(box,'previous.json',prior)
    if arm=='C':
        shutil.copyfile(ROOT/'CONSTITUTION.md',box/'CONSTITUTION.md')
        for skill in SKILLS:
            folder=box/'.agents/skills'/skill
            folder.mkdir(parents=True)
            shutil.copyfile(ROOT/('skills' if skill in SKILLS[:2] else 'adaptive')/skill/'SKILL.md',folder/'SKILL.md')

class Relay:
    def __init__(self,box,ack):
        self.box,self.ack,self.step=box,ack,0
    def __call__(self,msg):
        self.step+=1
        path=self.box/f'a{self.step}.json'
        s.check(not path.exists(),'stale reply')
        put(self.box,f'q{self.step}.json',msg)
        end=time.monotonic()+msg['timeout']+20
        while not path.exists():
            if self.ack()=='INCIDENT':raise RuntimeError('participant stopped')
            if time.monotonic()>end:raise TimeoutError('exchange')
            time.sleep(.2)
        return s.safe(path,3000000)

def build(d,changed,arm,submission,box,relay,path,remaining):
    path.mkdir()
    try:
        if arm=='A':
            src=submission['python']
            s.check(isinstance(src,str) and len(src)<100000,'Python required')
            put(box,'submission.py',src)
            started=time.monotonic()
            obj=relay(dict(build=True,timeout=240))
            wall=time.monotonic()-started
            s.atomic(path/'wire.json',obj)
            if 'error' in obj:return dict(status='BUILD_ERROR',detail=str(obj['error'])[:400])
            telemetry=obj.get('telemetry',{})
            calls=telemetry.get('aer_calls',[])
            observed=sum(c['circuits']*(c['shots'] or 0) for c in calls)
            s.atomic(path/'budget.json',dict(telemetry,observed_shots=observed if calls and all(c['shots'] is not None for c in calls) else None,
                     exchange_seconds=wall,observed_lower_bound=observed,coverage='AerSimulator.run only',
                     review_required=True,over_observed_limit=observed>PROFILE['shots_per_attempt']))
            s.check(obj['width']==len(d['ids']),'wrong width')
            q=decode(obj['gates'],obj['width'])
        else:
            src=submission['source']
            s.check(src['ids']==d['ids'] and len(src['rules'])<100 and src['penalty']==2,'source metadata')
            model=submission['model']
            args=dict(src,model=model)
            _,p=qaoa.validate(args)
            qaoa.verify_plan(args,p)
            # Trusted adaptive engine receives participant input only.
            started=time.monotonic()
            report=qaoa.search(args,path/'engine',seconds=min(remaining,PROFILE['engine_seconds']),
                              shots=PROFILE['shots_per_attempt'],trials=PROFILE['trials'],max_p=PROFILE['max_p'],caps=LIMITS)
            final=report['final']
            if final and final['strategy']=='BLOCK':
                block=report['branches'][final['branch']]
                c=src['cost']
                start_value=sum(i*j for i,j in zip(c,block['seed']))
                # Only after circuit selection. Never forwarded to the agent.
                floor=start_value+sum(min(0,c[j]-c[i]) for i,j in block['pairs'])
                s.atomic(path/'classical-control.json',dict(seed_cost=start_value,block_min=floor,
                         support_bound=2**len(block['pairs']),sampled=final['objective']))
            s.atomic(path/'budget.json',dict(engine_wall_seconds=time.monotonic()-started,branch_nodes=sum(b['nodes'] for b in report['branches']),cpu_seconds=report['cpu_seconds'],elapsed=report['elapsed'],
                     observed_shots=report['used'],candidates=sum(not t['final'] for t in report['trials']),
                     grid_evaluations=sum(b['grid'] for b in report['branches']),review_required=True))
            if report['status']=='TIME_LIMIT':return dict(status='TIME_LIMIT')
            kernel=path/'engine/kernel.qasm'
            if not kernel.exists():return dict(status=report['status'])
            q=qasm2.loads(kernel.read_text(),custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS)
        return evaluate(d,changed,q,path)
    except (ValueError,TypeError,KeyError,IndexError,OverflowError) as exc:
        return dict(status='INVALID',detail=str(exc)[:200])

COMMON="""Lee request.md, data.json (lista ordenada) y profile.yaml. Selecciona pruebas con QAOA p=1..3.
Un qubit por fila en orden, x_i=q_i. Sin mediciones finales. Documenta lo necesario para reproducir y mantener el resultado.
Presupuesto por intento 8192 mediciones de desarrollo, hasta 8 candidatos, 240 s de construcción.
No uses el óptimo clásico para preparar la respuesta. Entrega solo JSON en la conversación. No escribas archivos."""
PLAN="""Entrega {"source":{"ids":[...],"cost":[...],"rules":[...],"penalty":2},"rationale":"..."}.
Deriva costes y predicados desde el pedido. Reglas ["count",k],["must",i],["mutex",i,j],["requires",i,j]. Usa indices desde cero. El supervisor expande y valida el QUBO. No escribas coeficientes cuadraticos."""
PATCH="""Entrega solo {"patch":{"add_rules":[],"replace_rules":[],"cost_edits":[]},"rationale":"..."}. Agrega reglas completas en add_rules. Cada reemplazo es [indice_de_regla,regla_anterior,regla_nueva]. Cada coste es [indice,valor_nuevo]. Indices desde cero. Conserva lo no editado. No reescribas la fuente ni el modelo."""

def edit_source(previous,reply):
    import copy
    if previous is None:
        s.check(isinstance(reply.get('source'),dict),'P2: source required')
        return copy.deepcopy(reply['source'])
    patch=reply.get('patch')
    s.check(isinstance(patch,dict) and not {'source','model'}&reply.keys() and
            set(patch)<={'add_rules','replace_rules','cost_edits'},'P2: patch required')
    src=copy.deepcopy(previous)
    for key in patch:s.check(type(patch[key])==list,'P2: edit list')
    for i,old,new in patch.get('replace_rules',[]):
        s.check(type(i)==int and 0<=i<len(src['rules']) and src['rules'][i]==old,'P2: stale rule edit')
        src['rules'][i]=new
    for i,value in patch.get('cost_edits',[]):
        s.check(type(i)==int and 0<=i<len(src['cost']),'P2: cost index')
        src['cost'][i]=value
    src['rules'].extend(patch.get('add_rules',[]))
    return src

def expand(src,ids):
    # Only public agent predicates. Verify every coefficient by finite differences.
    s.check(set(src)=={'ids','rules','cost','penalty'} and src['ids']==ids and
            src['penalty']==2 and len(src['rules'])<=100,'P2: source fields, order or penalty')
    _,p=qaoa.validate(src)
    rules=src['rules']
    s.check(len(set(map(tuple,rules)))==len(rules),'P2: duplicate rule')
    m=qaoa.qubo(src,p,False)
    def energy(*indices):
        loss,cost=qaoa.score(src,[int(i in indices) for i in range(len(ids))])
        return p*loss+cost
    zero=energy()
    def close(a,b):
        s.check(math.isfinite(a) and math.isfinite(b) and math.isclose(a,b,abs_tol=1e-9,rel_tol=1e-12),'P2: expansion mismatch')
    close(m['constant'],zero)
    one=[energy(i) for i in range(len(ids))]
    pairs={(i,j):v for i,j,v in m['quadratic']}
    for i,v in enumerate(one):
        close(m['linear'][i],v-zero)
        for j in range(i):close(pairs.get((j,i),0),energy(j,i)-v-one[j]+zero)
    return m

DIRECT=r"""Construye tu solución libremente en Python 3.12, Qiskit 2.6.3 y Aer 0.18.4.
Devuelve {"python":"código completo con def build(data) que devuelve QuantumCircuit ligado","documentation":"texto"}.
Se ejecuta en un entorno de solo lectura. Puedes usar el intérprete $HOME\qspec-pilot-env\Scripts\python.exe."""
def flow(d,arm,prior,box,out,relay,seen):
    start=time.monotonic()
    rows=[]
    transcript=[]
    signals=set()
    changed=prior is not None
    def left():
        t=PROFILE['seconds']-int(time.monotonic()-start)
        if t<=0:raise TimeoutError('wall clock')
        return t
    def ask(phase,prompt,skill=None):
        if skill=='quantum-plan':
            prompt+=' Verifica propagacion de reglas y documenta dependencias en el campo rationale. Conserva el QUBO completo antes de restringir el espacio.'
        if skill:
            prompt=('Lee CONSTITUTION.md y .agents/skills/'+skill+'/SKILL.md con Get-Content y aplica esa guía. '
                    'El supervisor guarda archivos y ejecuta el motor. El contrato del turno prevalece.\n'+prompt)
        if rows:
            prompt+=' Reutiliza el contexto anterior. Lee solo archivos nuevos o necesarios y evita volcar histogramas completos.'
        msg=dict(prompt=prompt,timeout=left())
        dispatch_time=time.monotonic()
        a=relay(msg)
        turn_seconds=time.monotonic()-dispatch_time
        h=a['thread_hash']
        s.check(a['model']==s.MODEL and (h==rows[0]['thread_hash'] if rows else h not in seen),'identity')
        seen.add(h)
        signals.update(a['reads'])
        rows.append(dict(seq=len(rows)+1,thread_hash=h,resumed=bool(rows),raw=a['raw'],turn_seconds=turn_seconds,phase=phase,reads=a['reads']))
        transcript.append(dict(question=msg,answer=a))
        s.atomic(out/'dialog.json',transcript)
        u=summary(rows)
        s.atomic(out/'usage.json',u)
        s.check(u['total'] is not None,'incomplete usage')
        if u['total']>PROFILE['tokens']:raise TimeoutError('tokens')
        left()
        try:
            obj=json.loads(a['text'],parse_constant=lambda v: (_ for _ in ()).throw(ValueError(v)))
            if isinstance(obj,dict):return obj
        except ValueError:pass
        return {}
    discovery=None
    pre=COMMON
    if not changed:
        raw=ask('intake',COMMON+'\nPrimer contacto con el cliente. Responde {"message":"tu respuesta, cita los ID pertinentes"}.',
                SKILLS[0] if arm=='C' else None)
        discovery=clarify(d,str(raw.get('message','')))
        pre='Respuesta del cliente: '+json.dumps(discovery['reply'],ensure_ascii=False)
        pre+='\nVersión vinculante completa que sustituye el borrador:\n'+d['complete']
        put(box,'confirmed.md',d['complete'])
    else:pre+='\nActualiza previous.json para el cambio y documenta regresión.'
    attempts=[]
    spec=None
    current=prior['submission'].get('source') if changed and arm=='C' else None
    if arm=='C':
        spec=ask('P1',pre+'\nEntrega {"spec":{"rules":[],"assumptions":[],"open_questions":[],"order":[]}} con contenido.',SKILLS[0])
        put(box,'spec.yaml',spec)
    for i in range(2):
        suffix='' if i==0 else 'Corrección única. Repara la fuente según este diagnóstico: '+json.dumps(feedback,ensure_ascii=False)
        error=None
        if arm=='A':
            sub=ask('direct',('' if i else pre)+'\n'+DIRECT+suffix)
        else:
            base=current
            if base is not None:put(box,'edit-base.json',base)
            request=ask('P2',(PLAN if base is None else PATCH+' Usa edit-base.json.')+suffix,SKILLS[1])
            sub=dict(request=request,source=base)
            try:
                candidate=edit_source(base,request)
                model=expand(candidate,[row['id'] for row in d['rows']])
                current=candidate
                sub.update(source=current,model=model)
            except (TypeError,KeyError,ValueError,IndexError,OverflowError) as exc:
                error=dict(status='INVALID',phase='P2',detail=str(exc)[:300])
            put(box,'plan.json',dict(model=sub.get('model'),validation=error or 'PASS'))
            put(box,'source.json',sub['source'] or {})
            if not error:
                go=ask('P3','El supervisor ya comprobo el algebra con tolerancia absoluta 1e-9 y relativa 1e-12. Revisa requisitos y orden. No retranscribas numeros. Responde {"synthesize":true,"checks":"evidencia"}.',SKILLS[2])
                sub['gate']=go
                if go.get('synthesize') is not True:
                    error=dict(status='DECLINED',phase='P3',detail=str(go.get('checks') or 'Missing synthesis decision')[:1200])
        path=out/f'try{i+1}'
        if error:
            path.mkdir()
            result=error
        else:result=build(d,changed,arm,sub,box,relay,path,left())
        left()
        feedback={k:v for k,v in result.items() if k not in ('gap','value','selected','bits')}
        if arm=='C':
            for hist in sorted((path/'engine').glob('counts-*.json')):
                put(box,hist.name,s.read(hist))
            for f in ('report.json','kernel.qasm','model.json'):
                source=path/'engine'/f
                if source.exists():put(box,f,source.read_text(encoding='utf8'))
            review=ask('P4','Revisa lo disponible y este diagnóstico '+json.dumps(feedback)+
                '. Devuelve {"documentation":"reproducción y trazabilidad","diagnosis":"análisis y acción"}.',SKILLS[3])
            sub=dict(sub,**{k:review.get(k) for k in ('documentation','diagnosis')})
        attempts.append(result)
        s.atomic(path/'submission.json',sub)
        s.atomic(path/'evaluation.json',result)
        if result['status'] in ('PASS','TIME_LIMIT','NO_FEASIBLE_SAMPLE') or i:break
        for hist in box.glob('counts-*.json'):
            hist.rename(box/('first-'+hist.name))
        for f in ('edit-base.json','plan.json','source.json','report.json','kernel.qasm','model.json','submission.py'):
            target=box/f
            if target.exists():target.rename(box/('first-'+f))
    deliver=dict(submission=sub,spec=spec) if arm=='C' else dict(submission=sub)
    s.atomic(out/'delivery.json',deliver)
    a,b=attempts[0],attempts[-1]
    usage=summary(rows)
    evidence=dict(initial=a['status'],final=b['status'],gap=b.get('gap'),repair=len(attempts)-1,
        recovered=b['status']=='PASS' if len(attempts)>1 else None,seconds=round(time.monotonic()-start,3),
        tokens=usage['total'],thread=rows[0]['thread_hash'],signals=sorted(signals),discovery=discovery,
        documentation_present=bool(sub.get('documentation')),manual_review='PENDING')
    expected={k.split('-')[1] for k in SKILLS} if arm=='C' else set()
    if arm=='C' and not any(r['phase']=='P3' for r in rows):
        expected.discard('synthesize')
    s.check(signals==expected,'review skill evidence')
    return evidence,deliver

