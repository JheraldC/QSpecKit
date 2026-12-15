"""Protocol fixtures, never real inference or an experimental observation."""
import json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'experiments'))
import client
from usage import summary
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from controller import SKILLS

class Fixture(unittest.TestCase):
    def simulate(self,arm):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'PROMPT.md').write_text('fixture')
            phases=[3,3] if arm=='A' else [1,2,3,4,2,3]
            for i,p in enumerate(phases,1):
                q=dict(skill=SKILLS[f'P{p}'] if arm=='C' else None,
                       action=['spec','plan','submit','diagnose'][p-1],model='fixture',remaining_s=30)
                (root/f'q{i}.json').write_text(json.dumps(q))
            (root/'done').touch()
            turns=[]
            def fake(cx,args,cwd,timeout,body=None):
                if args==['login','status']:
                    return SimpleNamespace(returncode=0,stdout=b'Logged in using ChatGPT',stderr=b'')
                i=len(turns)+1
                self.assertEqual('resume' in args,i>1)
                if i>1:self.assertEqual(args[-2],arm)
                self.assertIn('--json',args)
                self.assertIn('forced_login_method="chatgpt"',args)
                self.assertEqual(b'SKILL.md' in body,arm=='C')
                turns.append(i)
                events=[dict(type='thread.started',thread_id=arm)]
                if arm=='C':
                    skill=SKILLS['P'+str(phases[i-1])]
                    events.append(dict(type='item.completed',item=dict(type='command_execution',
                        exit_code=0,command='read '+skill+'/SKILL.md')))
                events.extend([dict(type='item.completed',item=dict(type='agent_message',text='{}')),
                               dict(type='turn.completed',usage=dict(input_tokens=i*10,output_tokens=i))])
                return SimpleNamespace(returncode=0,stdout='\n'.join(map(json.dumps,events)).encode())
            with patch.object(client,'call',fake),patch.object(sys,'argv',['client',d,'fixture']):
                client.main()
            rows=[]
            for i in turns:
                a=json.loads((root/f'a{i}.json').read_bytes())
                self.assertEqual(a['meta']['guide_command'],True if arm=='C' else None)
                rows.append(dict(seq=i,raw=a['usage'],**a['meta']))
            self.assertEqual(len(turns),len(phases))
            self.assertEqual(summary(rows)['total'],11*len(phases))
    def test_A(self):self.simulate('A')
    def test_C(self):self.simulate('C')
if __name__=='__main__':unittest.main(verbosity=2)
