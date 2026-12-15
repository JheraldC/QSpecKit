"""D10F18-C only. Keep all historical receipts verifiable."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from contracts18 import ContractTurns
from fault17 import Rehearsal, BASE, check, config, relay, summary, dump, stage, settings


class Repair18(ContractTurns, Rehearsal):
    def bootstrap(self):
        super().bootstrap()
        for name in ("fault18.py", "client18.py"):
            self.trusted["tools/"+name] = self.v.lock(BASE/"tools"/name)


def main():
    root = Path(r"C:\QSpecExchange")
    for rel in ("tools/client18.py", "tools/client17.py", "tools/client16.py",
                "experiments/client.py", "experiments/usage.py"):
        check((BASE/rel).read_bytes() == (root/"client"/Path(rel).name).read_bytes(), rel)
    name = "D10F18-C"
    box = root/"mail"/name
    a = config(BASE/"work"/name)
    check(not box.exists() and not a.folder.exists(), "fresh mailbox required")
    a.case = dict(case_id="D10", ids=["J","K","P","V"], cost=[4,2,5,3], penalty=20,
                  rules=[["count",2],["requires",3,0],["mutex",1,2]])
    a.arm, a.mode, a.model = "C", "CLI_D10_FAULT", "gpt-6.2-sol"
    rows = []
    a.exchange = relay(box, rows)
    a.usage = lambda: summary(rows)
    supervisor = Repair18(a)
    dump(a.folder/"pin.json", [supervisor.v.public, supervisor.v.run])
    stage(box, a.case, "C", "codex", settings("qiskit", 0))
    try:
        supervisor.run()
    finally:
        (box/"done").touch()
    print("tokens", a.usage()["total"])


if __name__ == "__main__":
    main()
