import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'experiments'))
from study import *
class Controls(Supervisor):
    def execute(self,source):
        if self.state.attempt==1 and self.a.fault=='P3':
            self.reject(['V4'])
        else:super().execute(source)
def control(s,m):
    a=m['action']
    if a=='diagnose':
        obj=dict(action='diagnose',rule='Q',bug_type='other',location=s.a.fault,symptom='fixture',evidence=m['diagnostic']['failed'],cause='test',change='restore',regression='all')
    else:
        obj=read(BASE/'evidence/D2/sealed'/('answer-'+str(dict(spec=1,plan=2,submit=3)[a])+'.json'))
        if s.state.attempt==1:
            if s.a.fault=='P1' and a=='spec':obj['order'].reverse()
            if s.a.fault=='P2' and a in ('plan','submit'):obj['model']['constant']+=1
    return json.dumps(obj).encode()
def main():
    out={}
    with tempfile.TemporaryDirectory(dir=BASE/'work') as tmp:
        for origin in ('P1','P2','P3'):
            args=config(Path(tmp)/origin)
            args.exchange=control
            args.mode='INJECTED_CONTROL'
            args.fault=origin
            x=Controls(args)
            check(x.run()=='PASS','control')
            check(any(e['event']=='REPAIR' and e['after']['phase']==origin for e in x.events),'route')
            out[origin]=x.events
    dump(BASE/'reports/routes.json',out)
if __name__=='__main__':main()
