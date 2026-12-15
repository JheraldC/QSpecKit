"""Offline client protocol fixtures. Keys and replies are owner-only."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scale import OUT,LEVELS

def reply(key,answers):
    return answers.get(key,'No hay información adicional para esa solicitud.')

def test(n):
    d=json.loads((OUT/f'{n}.json').read_bytes())
    ids=[v['id'] for v in d['data']]
    answers={'cantidad':f'Elige exactamente {n//2}.',
             'obligatoria':f'Incluye {ids[0]}.',
             'objetivo':'Minimiza el tiempo total.' if n==8 else
             'Minimiza 0.5 por la fracción del tiempo total menos 0.5 por la fracción de la suma de tasas.'}
    for k,i,j in d['rules']:
        answers[f'regla-{len(answers)}']=(f'No combines {ids[i]} y {ids[j]}.' if k=='mutex'
            else f'Seleccionar {ids[i]} exige seleccionar {ids[j]}.')
    ids_missing=list(answers)[:(n-8)//2]
    visible={k:v for k,v in answers.items() if k not in ids_missing}
    restored=visible|{k:reply(k,answers) for k in ids_missing}
    assert restored==answers and reply('óptimo',answers) not in answers.values()
    # Independently impossible even without the remaining rules.
    must=ids[:n//2+1]
    assert len(set(must))>n//2
    i,j=d['control']['new_mutex']
    assert 0<d['control']['changed_feasible']<d['control']['feasible']
    cases=dict(complete=answers,partial=visible,missing=ids_missing,
               conflict=list(answers.values())+['Incluye '+', '.join(must)+'.'],
               change=f'Conserva las reglas originales y no combines {ids[i]} y {ids[j]}.')
    (OUT/f'client-{n}.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2),encoding='utf8')
    print(n,len(ids_missing),'restored, contradiction and change checked')
if __name__=='__main__':
    for n in LEVELS:test(n)
