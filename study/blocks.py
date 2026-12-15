"""Participant for one block. Reuses the protected listener."""
import sys,time,json,ctypes,os,msvcrt,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from listener import one,p,ensure

def serve():
    ensure(os.environ['USERNAME'].lower()=='qspecparticipante' and not ctypes.windll.shell32.IsUserAnAdmin(),'standard participant only')
    cmd=HERE/'blocks.json'
    with (Path.home()/'qspec-r22.lock').open('a+b') as f:
        msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        cx=p.cxpath()
        block=None
        print('LISTENING BLOCK',flush=True)
        until=time.monotonic()+660
        while time.monotonic()<until:
            time.sleep(.4)
            if not cmd.exists():continue
            req=json.loads(cmd.read_bytes())
            name,nonce=req['name'],req['nonce']
            ensure(re.fullmatch('[0-9a-f]{32}',nonce),'nonce')
            if name=='END':
                if block and req['block']==block:
                    print('STOP',block,flush=True)
                    return
                continue
            if req['expires']<time.time() or (p.MAIL/f'ack-{nonce}.json').exists():continue
            ensure(re.fullmatch('S[0-9a-f]{8}-B[123]-(8|12|16|20|24)-[BM]-[AC]',name),'study only')
            label=name.split('-')[1]
            if block and block!=label:return
            block=label
            try:one(cx,name,nonce)
            except BaseException:
                p.signal(nonce,'INCIDENT')
                raise
            until=time.monotonic()+660
            if req.get('last'):
                print('BLOCK COMPLETE',block,flush=True)
                return

if __name__=='__main__':serve()
