"""Console for a trusted operator. Only JSON messages go to/from a separate agent host."""
import sys,os,json,time,tempfile,shutil
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'src'))
import offline
from run import Supervisor,parse_packet
from contract import *
from types import SimpleNamespace
from guard import inspect_run
class Console(Supervisor):
    def bootstrap(self):
        super().bootstrap()
        # Runtime metadata already recorded by the trusted bootstrap.
    def ask(self,action,feedback=None):
        # Keep one controller, with a synchronous packet transport in place of the drop folder.
        index=len(self.messages)+1
        s=self.state
        schema='find' if action=='diagnose' else action
        packet=dict(seq=index,run=self.v.run,phase=s.phase,skill=s.skill(),action=action,
                    feedback=feedback,ids=self.refs,schema=read(self.box/(schema+'.schema.json')),
                    stop=read(self.box/'stop.schema.json'))
        if index==1:
            packet.update(request=request_text(self.box),data=self.c,profile=self.profile)
        if s.skill():
            packet.update(constitution=(self.box/'CONSTITUTION.md').read_text('utf8'),
                          guide=next(self.box.rglob(s.skill()+'/SKILL.md')).read_text('utf8'))
        if action=='diagnose':packet['guidance']=self.guide
        print('PUBLIC '+json.dumps(packet,ensure_ascii=True),flush=True)
        # Read at most one small line. Keep the total deadline even if input never arrives.
        import threading,queue
        q=queue.Queue()
        threading.Thread(target=lambda:q.put(sys.stdin.buffer.readline(40001)),daemon=True).start()
        try:raw=q.get(timeout=max(0,480-self.elapsed()))
        except queue.Empty:raise TimeoutError
        check(raw and len(raw)<=40000,'packet')
        (self.box/f'{index}.json').write_bytes(raw)
        return super().ask(action,feedback)
def request_text(box):return (box/'request.md').read_text('utf8')
def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('--host',choices=['codex','claude'],default='codex')
    p.add_argument('--direct',action='store_true')
    p.add_argument('--transport-test',action='store_true')
    a=p.parse_args()
    s=Console(SimpleNamespace(folder=a.folder,arm='A' if a.direct else 'C',host=a.host,engine='qiskit',bq=0,replay=None))
    s.tag='OPERATOR'
    if a.transport_test:
        # Replay disposable prompts for a transport test only. This is not a new agent.
        s.c=read(BASE/'evidence/D1/sealed/case.json')
        s.tag='TRANSPORT_TEST'
    sys.exit(0 if s.run()=='PASS' else 2)
if __name__=='__main__':main()
