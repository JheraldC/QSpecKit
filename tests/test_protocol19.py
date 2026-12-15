"""OFFLINE D2 only. No account, network, or official case execution."""
import json, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import protocol19 as p
import client20 as c


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=p.proposal()

    def test_gate(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(p.s,"freeze",Path(tmp)/"gate"):
            with self.assertRaisesRegex(ValueError,"approval"):
                p.require_frozen(self.data)
            p.dump(p.s.freeze,p.approval(self.data))
            p.require_frozen(self.data)
            with self.assertRaisesRegex(ValueError,"approval"):
                p.require_frozen(dict(self.data,model="changed"))
            with self.assertRaisesRegex(ValueError,"approval"):
                p.require_frozen(dict(self.data,files={}))

    def test_probe(self):
        for code,out,expected in [(0,b"DENIED",True),(1,b"DENIED",False),(0,b"READABLE",False),(0,b"",False)]:
            with patch.object(c.mx,"original",return_value=SimpleNamespace(returncode=code,stdout=out)):
                self.assertEqual(c.probe("fixture",Path("test")),expected)

    def test_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/"log"
            line=lambda x:json.dumps(dict(type="turn_context",payload=dict(model=x)))+"\n"
            file.write_text(line(p.MODEL)*2)
            self.assertEqual(c.context(file),2)
            with self.assertRaises(SystemExit):
                c.context(file,True)
            file.write_text(line(p.MODEL)+line("wrong"))
            with self.assertRaises(SystemExit):
                c.context(file)

    def test_profile(self):
        for extra in (["--sandbox","read-only"], ["resume",*c.ensure_flags,"thread"]):
            with patch.object(c.mx,"original",return_value=SimpleNamespace(returncode=1)) as run:
                c.invoke("cx",["exec",*extra,"-m",p.MODEL],Path.cwd(),1)
                flags=run.call_args.args[1]
                self.assertIn("default_permissions='qspec'",flags)
                self.assertTrue(any("'~/.codex'='deny'" in k for k in flags))
                self.assertNotIn("--sandbox",flags)
                self.assertNotIn(c.ensure_flags[1],flags)

    def test_offline_pair(self):
        source=p.BASE/"evidence/D2/sealed"
        hashes=[]
        for arm in "AC":
            with tempfile.TemporaryDirectory(dir=p.BASE/"work") as t:
                a=p.s.config(Path(t)/("fixture-"+arm))
                a.mode="CONTROL_REPLAY"
                a.arm=arm
                a.protocol=self.data
                a.mail=Path(t)/"public"
                p.s.stage(a.mail,a.case,arm,"codex",p.s.settings("qiskit",0))
                rows=[]
                send=p.s.relay(a.mail,rows)
                def respond(supervisor,msg):
                    self.assertEqual(bool(msg["skill"]),arm=="C")
                    i={"spec":1,"plan":2,"submit":3}[msg["action"]]
                    self.assertEqual("response_constraints" in msg,i==1)
                    n=msg["seq"]
                    p.dump(a.mail/f"a{n}.json",dict(seq=n,model=a.model,
                          answer=(source/f"answer-{i}.json").read_text("utf8"),usage=None))
                    return send(supervisor,msg)
                a.exchange=respond
                a.usage=lambda:p.s.summary(rows)
                runner=p.Runner(a)
                self.assertEqual(runner.run(),"PASS")
                self.assertFalse(p.read(runner.log/"receipt.json")["payload"]["summative"])
                self.assertIsNone(a.usage()["total"])
                hashes.append(p.read(runner.log/"try1/manifest.json")["model_hash"])
        self.assertEqual(*hashes)


if __name__=="__main__":
    unittest.main(verbosity=2)
