"""Participant side of D10F only. Reuse the same runner and MXC profile."""
import sys,time,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from client16 import check_cli,client,optimized

def check_prior(root,arm):
    for name in ['D10-A','D10R-A','D10M-A','D10M-C']+(['D10F-A'] if arm=='C' else []):
        try:
            with (root/name/'a1.json').open('rb'):pass
        except PermissionError:continue
        raise SystemExit('Readable prior mailbox: '+name)

def main(arm,cx):
    if arm not in ('A','C'):raise SystemExit('Expected A or C')
    root=Path(r'C:\QSpecExchange\mail')
    check_prior(root,arm)
    path=root/('D10F-'+arm)
    if path.exists():raise SystemExit('Expected unused mailbox')
    print('Prior mailbox probes denied. Waiting for supervisor',path.name,flush=True)
    deadline=time.monotonic()+900
    while not (path/'q1.json').is_file():
        if time.monotonic()>deadline or (path/'done').exists():raise SystemExit('No active supervisor')
        time.sleep(.25)
    if path.resolve()!=path or (path/'done').exists() or (path/'a1.json').exists():
        raise SystemExit('Invalid mailbox')
    subprocess.run(['git','-C',str(path),'init','-q'],check=True)
    check_cli(cx,path)
    sys.argv=[sys.argv[0],str(path),cx]
    client.call=optimized
    client.main()
if __name__=='__main__':main(*sys.argv[1:])
