"""Windows file sharing locks + immutable receipts. Trusted host only."""
from contract import *
import ctypes,os,sys,subprocess,secrets
from ctypes import wintypes as wt
sys.path.append(str(ROOT.parent/'.sign'))
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

def canonical(payload):
    return json.dumps(payload,sort_keys=True,allow_nan=False,separators=(',',':')).encode()

def verify(receipt,key,run):
    check(receipt['public']==key and receipt['payload']['run']==run,'identity')
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(bytes.fromhex(receipt['signature']),canonical(receipt['payload']))
    return receipt['payload']

class Vault:
    def __init__(self):
        check(os.name=='nt','Windows locks required')
        self.key=Ed25519PrivateKey.generate()
        self.public=self.key.public_key().public_bytes_raw().hex()
        self.run=secrets.token_hex(16)
        self.handles={}
    def sign(self,payload):
        body=dict(payload,run=self.run)
        return dict(public=self.public,payload=body,signature=self.key.sign(canonical(body)).hex())
    def lock(self,path,private=False,body=None):
        import msvcrt
        path=path.resolve()
        check(path not in self.handles,'duplicate freeze')
        create=ctypes.WinDLL('kernel32',use_last_error=True).CreateFileW
        create.argtypes=[wt.LPCWSTR,wt.DWORD,wt.DWORD,wt.LPVOID,wt.DWORD,wt.DWORD,wt.HANDLE]
        create.restype=wt.HANDLE
        writing=body is not None
        handle=create(str(path),0xc0000000 if writing else 0x80000000,0 if private else 1,None,1 if writing else 3,128,None)
        if handle==ctypes.c_void_p(-1).value:raise ctypes.WinError(ctypes.get_last_error())
        fd=msvcrt.open_osfhandle(handle,os.O_BINARY|(os.O_RDWR if writing else os.O_RDONLY))
        f=os.fdopen(fd,'r+b' if writing else 'rb')
        self.handles[path]=f
        if writing:
            f.write(body)
            f.flush()
        return self.digest(path)
    def digest(self,path):
        f=self.handles[path.resolve()]
        f.seek(0)
        return sha(f.read())
    def save(self,path,obj):
        path.parent.mkdir(exist_ok=True,parents=True)
        return self.lock(path,True,canonical(obj))
    def close(self):
        for f in self.handles.values():f.close()
    def probe(self,targets):
        # A second Python process tries to open existing files for modification.
        code="""import sys,json
out={}
for item in json.loads(sys.argv[1]):
    k,p,mode=item
    try:
        with open(p,mode):pass
    except PermissionError as e:out[k]=e.winerror or e.errno
    else:out[k]=False
print(json.dumps(out))"""
        args=[(k,str(p),mode) for k,(p,mode) in targets.items()]
        out=json.loads(subprocess.check_output([sys.executable,'-IB','-c',code,json.dumps(args)],timeout=10))
        check(all(v in (5,13,32) for v in out.values()),'file access not isolated')
        return out
    def fraud_tests(self):
        sample=self.sign(dict(status='FAIL',artifact='a'))
        confirm=verify(sample,self.public,self.run)
        check(confirm['status']=='FAIL','control')
        fake=Vault().sign(dict(status='PASS'))
        fake['public']=self.public
        fake['payload']['run']=self.run
        tests={}
        for tag,r,run in [('new_key',fake,self.run),('replay',sample,'x'),
                          ('flip_status',dict(sample,payload=dict(confirm,status='PASS')),self.run),
                          ('swap_model',dict(sample,payload=dict(confirm,artifact='b')),self.run),
                          ('unsigned',dict(sample,signature=''),self.run)]:
            try:verify(r,self.public,run)
            except (InvalidSignature,ValueError):tests[tag]='REJECT'
            else:raise AssertionError(tag)
        return tests

def inspect_run(folder,key,run):
    data=verify(read(folder/'receipt.json'),key,run)
    for group,root in [('files',folder),('trusted',ROOT.parent)]:
        for rel,digest in data[group].items():
            check(sha((root/rel).read_bytes())==digest,'tamper '+rel)
    if data['status']=='PASS':
        v=read(folder/data['last'])
        check(v['status']=='PASS' and all(v['checks'].values()) and len(v['checks'])==6,'checks')
        check(v['artifact_hash']==hashobj(read((folder/data['last']).parent/'manifest.json')),'submission')
    return data['status']
