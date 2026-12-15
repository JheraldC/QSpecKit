import re,subprocess,zipfile,io,json
from pathlib import Path
def git(*a):return subprocess.check_output(['git',*a])
names=git('rev-list','--objects','--all').splitlines()
ids=[x.split()[0] for x in names]
data=subprocess.check_output(['git','cat-file','--batch'],input=b'\n'.join(ids)+b'\n')
f=io.BytesIO(data)
patterns=[rb"-----BEGIN (?:RSA |OPENSSH |EC |ENCRYPTED )?PRIVATE KEY-----",rb"sk-(?:proj-|ant-)?[a-zA-Z0-9_-]{34,}",rb"gh[pousr]_[a-zA-Z0-9]{30,}",rb'(?i)"(?:access_token|refresh_token|api_key|private_key)"\s*:\s*"[^"]{12,}"']
hits=[]
counts=[0,0]
def scan(name,b):
 if b[:4]==b'PK\x03\x04':
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   for k in z.namelist():
    counts[1]+=1
    scan(k,z.read(k))
 elif any(re.search(p,b) for p in patterns) or Path(name).name.lower() in ('auth.json','.env','id_rsa','credentials.json'):hits.append(name)
for line in names:
 h,t,n=f.readline().split()
 body=f.read(int(n));f.read(1)
 if t==b'blob':
  counts[0]+=1
  scan(line.decode(errors='replace'),body)
print(json.dumps(dict(head=git('rev-parse','HEAD').decode().strip(),blobs=counts[0],nested=counts[1],matches=hits)))
if hits:raise SystemExit(1)
