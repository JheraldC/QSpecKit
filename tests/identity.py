"""Temporary anonymous access check on test fixtures. No account or ACL changes."""
import os,ctypes,json,sys
from pathlib import Path
a=ctypes.WinDLL('advapi32',use_last_error=True)
k=ctypes.WinDLL('kernel32',use_last_error=True)
k.GetCurrentThread.restype=ctypes.c_void_p
a.ImpersonateAnonymousToken.argtypes=[ctypes.c_void_p]
paths=[Path(p).resolve() for p in sys.argv[1:]]
assert all(p.is_file() for p in paths)
def inspect():
 out={}
 for p in paths:
  for mode in ['rb','r+b']:
   try:
    with p.open(mode):v='allowed'
   except PermissionError:v='denied'
   out[p.name+' '+mode]=v
 return out
result={'caller':inspect()}
if a.ImpersonateAnonymousToken(k.GetCurrentThread()):
 try:result['anonymous']=inspect()
 finally:
  if not a.RevertToSelf():os._exit(2)
else:result['blocked']=ctypes.get_last_error()
print(json.dumps(result))
