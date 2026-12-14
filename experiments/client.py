"""Run as participant only. Point to a fresh exchange directory with no access to the study repository."""
from pathlib import Path
import hashlib,sys,os,subprocess,json,time,shutil
sys.path.insert(0,str(Path(__file__).resolve().parent))
from usage import terminal
def call(cx,args,cwd,timeout,body=None):
    env={k:v for k,v in os.environ.items() if k not in ('OPENAI_API_KEY','CODEX_API_KEY','OPENAI_BASE_URL')}
    return subprocess.run([cx,*args],cwd=cwd,env=env,capture_output=True,input=body,timeout=timeout)
def main():
    folder=Path(sys.argv[1]).resolve()
    cx=sys.argv[2] if len(sys.argv)>2 else shutil.which('codex')
    if not cx:raise SystemExit('Codex CLI missing')
    auth=call(cx,['login','status'],folder,15)
    if auth.returncode or b'logged in using chatgpt' not in (auth.stdout+auth.stderr).lower():raise SystemExit('ChatGPT login required')
    thread=None
    start=time.monotonic()
    for n in range(1,9):
        file=folder/f'q{n}.json'
        while not file.exists():
            if (folder/'done').exists() or time.monotonic()-start>480:return
            time.sleep(.2)
        p=json.loads(file.read_bytes())
        action=p['action']
        schema='find' if action=='diagnose' else action
        prompt=(folder/'PROMPT.md').read_text('utf8')+' Return ONLY one JSON object conforming to '+schema+'.schema.json. '+json.dumps(p)
        if p['skill']:prompt+=' Use $'+p['skill']+'. Read its SKILL.md.'
        args=['exec']+(['resume'] if thread else ['--sandbox','read-only'])+['--ignore-user-config','--skip-git-repo-check','--json','-m',p['model'],'-c','forced_login_method="chatgpt"','-c','model_provider="openai"','-c','features.memories=false','-c','model_reasoning_effort="medium"']
        resumed=bool(thread)
        if thread:args.extend(['-c','sandbox_mode="read-only"',thread])
        r=call(cx,args+['-'],folder,max(1,p['remaining_s']),prompt.encode())
        events=[json.loads(l) for l in r.stdout.splitlines() if l.strip().startswith(b'{')]
        ids=[e['thread_id'] for e in events if e.get('type')=='thread.started']
        if ids and thread and ids[-1]!=thread:raise RuntimeError('thread changed')
        if len(ids)!=1 or not ids[0]:raise SystemExit('missing or ambiguous session')
        thread=ids[0]
        answers=[e['item']['text'] for e in events if e.get('type')=='item.completed' and e.get('item',{}).get('type')=='agent_message']
        if r.returncode or not answers or not thread:raise SystemExit('Codex blocked')
        commands=[e['item'].get('command','') for e in events if e.get('type')=='item.completed' and e.get('item',{}).get('type')=='command_execution' and e['item'].get('exit_code')==0]
        meta=dict(thread_hash=hashlib.sha256(thread.encode()).hexdigest(),resumed=resumed,
                  reported_model=next((e['model'] for e in events if isinstance(e.get('model'),str)),None),
                  guide_command=any(p['skill'] in c and 'SKILL.md' in c for c in commands) if p['skill'] else None)
        row=dict(seq=n,meta=meta,answer=answers[-1],usage=terminal(events),model=p['model'])
        tmp=folder/f'a{n}.part'
        tmp.write_text(json.dumps(row),'utf8')
        tmp.rename(folder/f'a{n}.json')
if __name__=='__main__':main()
