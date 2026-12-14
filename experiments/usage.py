"""One terminal usage object per turn. Never sum streaming deltas."""
def parse(events,provider='codex'):
    target='turn.completed' if provider=='codex' else 'result'
    usage=[e.get('usage') or {} for e in events if e.get('type')==target]
    if len(usage)!=1:return {}
    u=usage[0]
    if not isinstance(u,dict):return {}
    fields=['input_tokens','output_tokens','reasoning_output_tokens']
    fields+=['cached_input_tokens','cache_write_input_tokens'] if provider=='codex' else ['cache_creation_input_tokens','cache_read_input_tokens']
    row={k:u.get(k) if type(u.get(k))==int and u[k]>=0 else None for k in fields}
    keys=fields[:2]+([] if provider=='codex' else fields[3:])
    row['total']=sum(row[k] for k in keys) if all(row[k]!=None for k in keys) else None
    return row

FIELDS=('input_tokens','output_tokens','cached_input_tokens','reasoning_output_tokens','cache_write_input_tokens')

def terminal(events):
    # Preserve exactly the counters reported at the end, not prompts or stdout.
    items=[e.get('usage') for e in events if e.get('type')=='turn.completed']
    return items[0] if len(items)==1 and isinstance(items[0],dict) else None

def summary(rows):
    """Codex CLI 0.174.0. Input in acquisition order, one row per request."""
    previous={}
    turns=[]
    for index,r in enumerate(rows,1):
        h=r.get('thread_hash')
        old=previous.get(h) if isinstance(h,str) else None
        valid_id=isinstance(h,str) and len(h)==64 and all(x in '0123456789abcdef' for x in h)
        raw=r.get('raw')
        current=parse([dict(type='turn.completed',usage=raw)])
        issues=[]
        if not valid_id:issues.append('missing_session')
        if r.get('resumed') is not (old is not None):issues.append('continuity')
        if type(r.get('seq')) is not int or r.get('seq')!=index:issues.append('sequence')
        if not isinstance(raw,dict) or current.get('total') is None:issues.append('missing_usage')
        diff={}
        for key in FIELDS:
            v=current.get(key)
            base=old.get(key) if old is not None else 0
            diff[key]=None if v is None or base is None else v-base
            if diff[key] is not None and diff[key]<0:issues.append('decreasing_'+key)
            if isinstance(raw,dict) and key in raw and v is None:issues.append('invalid_'+key)
        for sub,parent in [('cached_input_tokens','input_tokens'),('reasoning_output_tokens','output_tokens')]:
            if None not in (diff[sub],diff[parent]) and diff[sub]>diff[parent]:issues.append('invalid_'+sub)
        if None in (diff['input_tokens'],diff['output_tokens']):issues.append('missing_baseline')
        if valid_id:previous[h]=current
        if issues:diff=dict.fromkeys(FIELDS)
        diff['total']=None if issues else diff['input_tokens']+diff['output_tokens']
        turns.append(dict(r,cumulative=current,incremental=diff,issues=issues))
    out={}
    for k in (*FIELDS,'total'):
        vals=[t['incremental'][k] for t in turns]
        out[k]=sum(vals) if vals and None not in vals else None
    return dict(**out,turns=turns,method='codex-cumulative-v14',sessions=len(previous))
