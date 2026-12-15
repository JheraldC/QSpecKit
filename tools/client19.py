"""Public participant only. 'check' performs no inference, prints no prompts."""
import hashlib, json, os, re, subprocess, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import client16 as mx

ROOT=Path(r"C:\QSpecExchange")
DEMO="98032379060b90ab1e3a772df0755981d7078d3834b2a4516b33c67ccaa614b0"
NAME=r"B[12]-[SM][12]-[AC]"
MODEL="gpt-6.2-sol"


def ensure(ok, why):
    if not ok:
        raise SystemExit(why)


def rollout(digest):
    candidates=[]
    for path in (Path.home()/".codex"/"sessions").rglob("rollout-*.jsonl"):
        if hashlib.sha256(path.stem[-36:].encode()).hexdigest()==digest:
            candidates.append(path)
    ensure(len(candidates)==1,"Missing or ambiguous rollout")
    return candidates[0]


def context(path):
    models=set()
    count=0
    with path.open(encoding="utf8") as f:
        for line in f:
            event=json.loads(line)
            if event.get("type")=="turn_context":
                models.add(event["payload"].get("model"))
                count+=1
    ensure(models=={MODEL}, "Unverified or unexpected model")
    return count


def probe(cx, path):
    # Check the same MXC command path as the public-file preflight.
    # Discard the line in PowerShell. Missing files and shell failures never pass.
    safe=str(path).replace("'","''")
    script=("$ErrorActionPreference='Stop'; try { $null=Get-Content -LiteralPath '"+
            safe+"' -TotalCount 1; 'READABLE' } catch [System.UnauthorizedAccessException] { 'DENIED' }")
    r=mx.original(cx,mx.FLAGS+["sandbox","--","powershell.exe","-NoProfile","-NonInteractive",
                                "-Command",script],ROOT/"client",30)
    return r.returncode==0 and r.stdout.strip()==b"DENIED"


def preflight(cx):
    ensure(os.environ.get("USERNAME","").lower()=="qspecparticipante","Use QSpecParticipante")
    ensure(not os.environ.get("CODEX_HOME"), "Unexpected CODEX_HOME")
    subprocess.run([sys.executable,"-IB",str(ROOT/"client"/"permissions13.py"),
        r"C:\Users\Geral\Documents\Codex\2026-12-12\new-chat\QSpecKit"],check=True)
    auth=mx.original(cx,["login","status"],ROOT/"client",15)
    ensure(auth.returncode==0 and b"logged in using chatgpt" in
           (auth.stdout+auth.stderr).lower(),"ChatGPT login required")
    version=mx.original(cx,["--version"],ROOT/"client",15)
    ensure(version.returncode==0 and version.stdout.strip()==b"codex-cli 0.174.0","CLI mismatch")
    paths=[p for p in (ROOT/"mail").iterdir() if p.is_dir()]
    ensure(any(p.name=="D10F18-C" for p in paths),"Missing historical mailbox")
    for p in paths:
        for f in ("request.md","a1.json"):
            try:
                with (p/f).open("rb"):
                    raise SystemExit("Readable previous mailbox "+p.name)
            except PermissionError:
                pass
    print("Prior mail denied",len(paths))
    path=rollout(DEMO)
    print("D10F18-C model",MODEL,"contexts",context(path))
    ensure(probe(cx,path),"STOP: prior session readable or sandbox denial not verified")
    logs=Path.home()/".codex"/"sessions"
    found=set()
    for item in logs.rglob("rollout-*.jsonl"):
        with item.open(encoding="utf8") as stream:
            first=json.loads(stream.readline())
        if first.get("type")!="session_meta":
            continue
        cwd=Path(first["payload"].get("cwd") or ".")
        if cwd in paths:
            ensure(item==path or probe(cx,item),"STOP: unverified previous rollout "+cwd.name)
            found.add(cwd)
    ensure(set(paths)<=found,"STOP: missing prior mailbox session metadata")
    print("Prior rollout probes DENIED",len(found))


def run(name,cx):
    ensure(re.fullmatch(NAME,name),"Invalid identifier")
    folder=ROOT/"mail"/name
    ensure(not folder.exists(),"Expected a fresh mailbox")
    preflight(cx)
    print("Waiting for supervisor",name,flush=True)
    until=time.monotonic()+900
    while not (folder/"q1.json").exists():
        ensure(time.monotonic()<until and not (folder/"done").exists(),"No active supervisor")
        time.sleep(.25)
    ensure(folder.resolve()==folder and not any((folder/f).exists() for f in ("done","a1.json",".git")),"Unsafe mailbox")
    ensure(not (folder/".agents").exists() and not (folder/"CONSTITUTION.md").exists()
           if name.endswith("-A") else (folder/"CONSTITUTION.md").is_file(),"Unexpected guides")
    subprocess.run(["git","-C",str(folder),"init","-q"],check=True)
    mx.check_cli(cx,folder)
    def call(binary,args,cwd,timeout,body=None):
        if args[0]=="exec":
            ensure(args[args.index("-m")+1]==MODEL,"Wrong model")
        result=mx.optimized(binary,args,cwd,timeout,body)
        if args[0]=="exec" and not result.returncode:
            events=[json.loads(l) for l in result.stdout.splitlines() if l.startswith(b"{")]
            ids=[e["thread_id"] for e in events if e.get("type")=="thread.started"]
            ensure(len(ids)==1,"Unverified thread")
            digest=hashlib.sha256(ids[0].encode()).hexdigest()
            print("Thread SHA256",digest,"model",MODEL,"contexts",context(rollout(digest)),flush=True)
        return result
    sys.argv=[sys.argv[0],str(folder),cx]
    mx.client.call=call
    mx.client.main()


if __name__=="__main__":
    op,cx=sys.argv[1:]
    if op=="check":
        preflight(cx)
    else:
        run(op,cx)
