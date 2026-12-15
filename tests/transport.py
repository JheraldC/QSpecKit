"""Exercise the JSON channel through a subprocess. Real input generation is not repeated."""
import sys,subprocess,json
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'src'))
import offline
from guard import inspect_run
from contract import *
def main():
    loc=Path(sys.argv[1]).resolve()
    p=subprocess.Popen([sys.executable,'-IB',str(BASE/'tools/exchange.py'),str(loc),'--transport-test'],
                       stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    a,key,run=p.stdout.readline().decode().split()
    check(a=='PIN','pin')
    transcript=[]
    for i in range(1,7):
        line=p.stdout.readline()
        while line.startswith(b'WAIT '):line=p.stdout.readline()
        check(line.startswith(b'PUBLIC '),'frame')
        packet=json.loads(line[7:])
        response=read(BASE/'evidence/D1/sealed'/f'answer-{i}.json')
        check(packet['action']==response['action'] and packet['seq']==i,'turn')
        forbidden={'oracle','optima','selected','f_star','verdict','model_hash','reference','sample','mismatches'}
        def scan(obj):
            if isinstance(obj,dict):
                check(not forbidden.intersection(obj),'leak')
                for item in obj.values():scan(item)
            if isinstance(obj,list):
                for item in obj:scan(item)
        scan(packet)
        transcript.append(dict(seq=i,phase=packet['phase'],action=packet['action'],packet=sha(line)))
        p.stdin.write(json.dumps(response).encode()+b'\n')
        p.stdin.flush()
    check(p.wait(timeout=45)==0,'operator')
    check(inspect_run(loc/'sealed',key,run)=='PASS','closed')
    dump(loc/'transport.json',dict(key=key,run=run,frames=transcript,status='PASS',mode='TRANSPORT_TEST',independent_agent=False))
    print('Six JSON packets exchanged. No private fields, signature OK.')
if __name__=='__main__':main()
