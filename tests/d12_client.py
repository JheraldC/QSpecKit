"""One-shot public companion. Never touches r22.json."""
import sys,os,time,subprocess,ctypes,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import participant as p

def wait(path):
    end=time.monotonic()+600
    while not path.exists():
        if time.monotonic()>end:raise TimeoutError(path)
        time.sleep(.3)

def main():
    p.ensure(os.environ['USERNAME'].lower()=='qspecparticipante' and not ctypes.windll.shell32.IsUserAnAdmin(),'standard participant')
    cx=p.cxpath()
    p.c.preflight(cx)
    for arm in 'AC':
        name='D12-'+arm
        box=p.MAIL/name
        p.ensure(not box.exists(),'stale box')
        print('READY',name,flush=True)
        wait(p.HERE/(name+'.go'))
        nonce=json.loads((p.HERE/(name+'.go')).read_bytes())['nonce']
        p.signal(nonce,'READY')
        wait(box/'q1.json')
        try:
            subprocess.run([sys.executable,'-IB',p.__file__,'local',box,cx],check=True,timeout=510)
            p.ensure((box/'done').exists(),'missing closure')
            p.signal(nonce,'CLOSED')
        except BaseException:
            p.signal(nonce,'INCIDENT')
            raise
        wait(p.HERE/(name+'.acl'))
        p.c.preflight(cx)
        p.signal(nonce,'DENIED')
        print(name,'ACL and rollout checks passed',flush=True)

if __name__=='__main__':main()
