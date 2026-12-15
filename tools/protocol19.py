"""Owner CLI. Check is read-only except temporary public input comparisons."""
import argparse, json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from contracts18 import ContractTurns
from fault17 import BASE
import study as s
from guard import check, read, dump, sha, hashobj, inspect_run

MODEL = "gpt-6.2-sol"
ROOT = Path(r"C:\QSpecExchange")
CLIENT = ("tools/client21.py", "tools/client16.py", "experiments/client.py",
          "experiments/usage.py", "tests/permissions13.py")
EXTRA = ("tools/protocol19.py", "tools/contracts18.py", "tools/fault17.py",
         "tools/Install-Client21.ps1", "tools/Close-Mail19.ps1", *CLIENT)
IDS = [row["id"] for row in s.schedule]


def tree(root):
    manifest = {}
    for p in root.rglob("*"):
        check(not p.is_symlink() and not p.is_junction(), "linked input")
        if p.is_file():
            manifest[p.relative_to(root).as_posix()] = sha(p.read_bytes())
    return manifest


def proposal():
    s.validate()
    order = ["S1","S2","M1","M2"]
    expected = [f"B{b}-{k}-{arm}" for b in (1,2)
                for k in (order if b == 1 else order[::-1])
                for arm in ("AC" if (k in ("S1","M2")) == (b == 1) else "CA")]
    check(IDS == expected, "counterbalance")
    with tempfile.TemporaryDirectory() as tmp:
        for name in IDS:
            d = Path(tmp)/name
            s.stage(d, s.make(name.split("-")[1]), name[-1], "codex", s.settings("qiskit",0))
            check(tree(d) == tree(s.plan/name), "unexpected public content "+name)
    return dict(version=21, model=MODEL, base=s.fingerprint(), order=IDS,
                files={k:sha((BASE/k).read_bytes()) for k in EXTRA},
                cli="0.174.0", profile=s.settings("qiskit",0), effort="medium",
                prefer_mxc=True, apps=False, plugins=False, sandbox="qspec:read-only deny ~/.codex")


def deployed():
    for rel in CLIENT:
        target = ROOT/"client"/Path(rel).name
        check(target.resolve()==target and target.read_bytes()==(BASE/rel).read_bytes(), rel)


def approval(data):
    return dict(version=data["version"], model=MODEL, sha256=hashobj(data), approved=True)


def require_frozen(data):
    check(s.freeze.is_file() and read(s.freeze)==approval(data), "missing or different approval")


def history(data):
    seen = set()
    completed = []
    for name in IDS:
        folder = s.results/name
        if not folder.exists():
            continue
        check(name==IDS[len(completed)], "nonconsecutive results")
        d = folder/"sealed"
        status = inspect_run(d,*read(folder/"pin.json"))
        receipt = read(d/"receipt.json")["payload"]
        check(receipt["summative"] and receipt["arm"]==name[-1] and
              read(d/"protocol19.json")==dict(id=name,sha256=hashobj(data)) and
              read(d/"case.json")==s.make(name.split("-")[1]), "wrong run")
        usage = read(d/"usage.json")
        check(s.summary(usage["turns"])==usage, "usage mismatch")
        threads = {r.get("thread_hash") for r in usage["turns"]} - {None}
        check(len(threads)<=1 and not threads.intersection(seen), "thread reuse")
        seen.update(threads)
        completed.append(name)
        print(name,status,"tokens",usage["total"])
    return completed, seen


class Runner(ContractTurns, s.Supervisor):
    def bootstrap(self):
        super().bootstrap()
        for rel in EXTRA:
            if rel not in self.trusted:
                self.trusted[rel]=self.v.lock(BASE/rel)
            check(self.trusted[rel]==self.a.protocol["files"][rel],"runner changed")
        self.record("protocol19.json",dict(id=self.a.folder.name,sha256=hashobj(self.a.protocol)))
        check(self.public==tree(self.a.mail), "mail inputs differ")


def run_one(data, name):
    require_frozen(data)
    deployed()
    done, seen = history(data)
    check(len(done)<len(IDS) and name==IDS[len(done)], "out of order")
    mail = ROOT/"mail"/name
    check(mail.resolve()==mail and not mail.exists(), "mailbox must be fresh")
    a = s.config(s.results/name)
    a.approved, a.mode, a.arm, a.model = True, "CLI", name[-1], MODEL
    a.case, a.mail, a.protocol = s.make(name.split("-")[1]), mail, data
    rows = []
    send = s.relay(mail,rows)
    def exchange(supervisor, msg):
        answer = send(supervisor,msg)
        check(supervisor.thread_hash not in seen, "reused thread")
        return answer
    a.exchange, a.usage = exchange, lambda:s.summary(rows)
    s.shutil.copytree(s.plan/name,mail)
    runner = Runner(a)
    dump(a.folder/"pin.json",[runner.v.public,runner.v.run])
    try:
        runner.run()
    finally:
        (mail/"done").touch(exist_ok=False)
    history(data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action",choices=["check","installed","freeze","run","audit"])
    parser.add_argument("value",nargs="?")
    args = parser.parse_args()
    data=proposal()
    print("SHA256",hashobj(data))
    print("Frozen:",s.freeze.exists(),"Results:",sum((s.results/i).exists() for i in IDS))
    if args.action=="installed":
        deployed()
        print("Client hashes OK")
    elif args.action=="freeze":
        deployed()
        check(args.value=="APPROVED-"+hashobj(data) and not any((s.results/i).exists() for i in IDS),"approval required")
        with s.freeze.open("x",encoding="utf8") as f:
            json.dump(approval(data),f)
    elif args.action=="run":
        run_one(data,args.value)
    elif args.action=="audit":
        history(data)


if __name__=="__main__":
    main()
