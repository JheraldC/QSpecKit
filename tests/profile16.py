import sys,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import client16 as c
class Profile(unittest.TestCase):
    def test_common(self):
        for sub in (['exec'],['exec','resume']):
            with patch.object(c,'original') as call:
                c.optimized('cx',sub,Path.cwd(),20,b'fixed')
                args=call.call_args.args
                self.assertEqual(args[1],c.FLAGS+sub)
                self.assertEqual(c.FLAGS[:2],['--enable','prefer_mxc'])
                self.assertIn('sandbox_mode="read-only"',c.FLAGS)
                self.assertEqual(args[-1],b'fixed')
    def test_probe(self):
        def fake(cx,args,cwd,timeout):
            out=b''
            if '--version' in args:out=b'codex-cli 0.174.0'
            if 'features' in args:out=b'prefer_mxc under development true\napps stable false\nplugins stable false\nshell_tool stable true'
            if 'sandbox' in args:
                cmd=args[args.index('--')+1:]
                cmd[-1]=("$ExecutionContext.SessionState.LanguageMode='ConstrainedLanguage'; "
                         "if ($ExecutionContext.SessionState.LanguageMode -ne 'ConstrainedLanguage'){exit 2}; "
                         +cmd[-1])
                return subprocess.run(cmd,cwd=cwd,capture_output=True)
            return subprocess.CompletedProcess(args,0,out,b'')
        import tempfile
        with tempfile.TemporaryDirectory() as tmp,patch.object(c,'original',fake):
            for arm in 'AC':
                d=Path(tmp)/('fixture-'+arm)
                d.mkdir()
                for f in ('request.md','data.json','profile.yaml','submit.schema.json'):(d/f).touch()
                if arm=='C':
                    (d/'CONSTITUTION.md').touch()
                    for i in ('specify','plan','synthesize','converge'):
                        p=d/'.agents'/'skills'/('quantum-'+i)
                        p.mkdir(parents=True)
                        (p/'SKILL.md').touch()
                c.check_cli('fixture',d)
                (d/'data.json').unlink()
                with self.assertRaises(SystemExit):c.check_cli('fixture',d)
if __name__=='__main__':unittest.main()
