import sys,subprocess,json,os,threading,queue
from pathlib import Path
root=Path(sys.argv[2]).resolve()
p=subprocess.Popen([sys.argv[1],'app-server'],cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=dict(os.environ,CODEX_HOME=str(root/'home')),stderr=subprocess.DEVNULL)
q=queue.Queue()
threading.Thread(target=lambda:[q.put(json.loads(line)) for line in p.stdout],daemon=True).start()
def rpc(method,params,i=None):
 msg=dict(method=method,params=params)
 if i:msg['id']=i
 p.stdin.write(json.dumps(msg).encode()+b'\n');p.stdin.flush()
 if i:
  while True:
   r=q.get(timeout=10)
   if r.get('id')==i:return r['result']
try:
 rpc('initialize',dict(clientInfo=dict(name='qspeckit',version='12',title='QSpecKit')),1)
 rpc('initialized',{})
 data=rpc('skills/list',dict(cwds=[str(root)],forceReload=True),2)['data']
 out=[dict(name=s['name'],enabled=s.get('enabled'),scope=s.get('scope')) for d in data for s in d['skills'] if s['name'].startswith('quantum-')]
 print(json.dumps(out))
finally:p.terminate()
