"""One terminal usage object per turn. Never sum streaming deltas."""
def parse(events,provider='codex'):
    target='turn.completed' if provider=='codex' else 'result'
    usage=[e.get('usage') or {} for e in events if e.get('type')==target]
    if len(usage)!=1:return {}
    u=usage[0]
    fields=['input_tokens','output_tokens','reasoning_output_tokens']
    fields+=['cached_input_tokens'] if provider=='codex' else ['cache_creation_input_tokens','cache_read_input_tokens']
    row={k:u.get(k) if type(u.get(k))==int and u[k]>=0 else None for k in fields}
    keys=fields[:2]+([] if provider=='codex' else fields[3:])
    row['total']=sum(row[k] for k in keys) if all(row[k]!=None for k in keys) else None
    return row
def summary(rows):
    fields={'total','input_tokens','output_tokens','cached_input_tokens','reasoning_output_tokens'}
    out={k:sum(r[k] for r in rows) if rows and all(type(r.get(k))==int and r[k]>=0 for r in rows) else None for k in fields}
    return dict(**out,turns=rows)
if __name__=='__main__':
    a=parse([dict(type='turn.completed',usage=dict(input_tokens=10,output_tokens=3,cached_input_tokens=8,reasoning_output_tokens=1))])
    assert summary([a,a])['total']==26 and summary([a,{}])['total']==None
    assert parse([dict(type='result',usage=dict(input_tokens=5,cache_creation_input_tokens=2,cache_read_input_tokens=4,output_tokens=2))],'claude')['total']==13
    print('Parser fixtures OK. No measured usage.')
