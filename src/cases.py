"""Public inputs. No solved QUBOs, truth tables or best solutions."""
from contract import *
def make(name):
    if name=='D1':
        import secrets
        w=secrets.SystemRandom().sample([1,2,3,4,5,6],4)
        pair=sorted(secrets.SystemRandom().sample(range(4),2))
        return dict(case_id=name,ids=['L','N','R','T'],cost=w,penalty=20,rules=[['count',2],['mutex',*pair]])
    shared=[['cover',0,1],['cover',1,2],['cover',2,3]]
    cases={'S1':shared,'S2':shared+[['requires',0,1],['mutex',1,2]],
           'M1':[['count',2]],'M2':[['count',2],['must',3],['mutex',0,3]]}
    return dict(case_id=name,ids=['P1','P2','P3','P4'],cost=[2,3,4,6] if name[0]=='S' else [-6,-5,-4,-3],penalty=20,rules=cases[name])
def obligations(case):
    return ['OBJ']+['F'+str(i+1) for i in range(len(case['rules']))]+['Q','INT']
def request(c):
    ids=c['ids']
    lines=[f"{c['case_id']} | Minimiza el coste total aditivo de las pruebas elegidas. OBJ en unidades de coste.",
           ', '.join(f"{v} = {n}" for v,n in zip(ids,c['cost']))+". Un coste negativo representa utilidad con signo invertido."]
    for k,(typ,a,*b) in enumerate(c['rules']):
        if typ=='count':text=f'Elige exactamente {a} pruebas'
        elif typ=='must':text=f'Incluye {ids[a]}'
        else:
            x,y=ids[a],ids[b[0]]
            text={'mutex':f'No elijas juntas {x} y {y}','requires':f'Elegir {x} exige {y}','cover':f'Incluye al menos una entre {x} y {y}'}[typ]
        lines.append(f"F{k+1}. {text}.")
    lines+=['Usa penalización 20 por regla incumplida. En tamaño usa el cuadrado del desvío. Variables binarias en el orden dado, índice desde cero. Conserva constante y cada par i<j una vez. Deriva por tu cuenta los coeficientes.',
    'Q. QAOA p=1 vía adaptador común, mapa identidad. Cumplir R1 en todos los puntos y registrar R0. INT. Entregar un kernel consumible sin edición. El consumidor elige la menor media penalizada y la mejor selección válida observada del punto ganador. Desempata por índice y luego cadena lógica.',
    'Envía solo el objeto JSON que permite el turno. Puedes parar por incertidumbre, contradicción o bloqueo. Una única corrección, sin reinicio del reloj.']
    return '\n'.join(lines)
def settings(engine,bq):
    return dict(engine=engine,bq=bq,R1=R1,R0=R0,points=POINTS,seeds=SEEDS,shots=SHOTS,basis=BASIS,
                level=1,seed=17,fidelity_min=1-1e-8,tvd_max=1e-6,seconds=480,compile_s=90,attempts=2)
