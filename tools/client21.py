"""Public participant only. 'check' performs no inference, prints no prompts."""
import hashlib, json, os, re, subprocess, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import client16 as mx
import tempfile, secrets
from usage import summary, terminal

# Replace both legacy sandbox selectors with one read-only named profile.
ensure_flags = ['-c','sandbox_mode="read-only"']
if mx.FLAGS[-2:] != ensure_flags:
    raise RuntimeError("Unexpected base sandbox")
mx.FLAGS = mx.FLAGS[:-2] + ["-c","permissions.qspec={extends=':read-only',filesystem={'~/.codex'='deny'}}",
                          "-c","default_permissions='qspec'"]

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


def verify_profile(payload):
    profile=payload.get("permission_profile") or {}
    fs=profile.get("file_system") or {}
    ensure(profile.get("type")=="managed" and fs.get("type")=="restricted"
           and profile.get("network")=="restricted" and payload.get("approval_policy")=="never",
           "STOP: profile mismatch")
    home=Path.home()/".codex"
    denied=False
    for entry in fs.get("entries",[]):
        target=entry.get("path") or {}
        access=entry.get("access")
        ensure(access in ("read","deny"),"STOP: unexpected filesystem permission")
        if target.get("type")=="special":
            ensure(target.get("value")=={"kind":"root"} and access=="read","STOP: unexpected special grant")
            continue
        # CLI 0.174.0 stores literal paths under path.path, special roots under path.value.
        raw=target.get("path",target.get("value"))
        ensure(target.get("type")=="path" and isinstance(raw,str),"STOP: unknown path encoding")
        path=Path(raw.removeprefix("\\\\?\\"))
        ensure(path.is_absolute() and ".." not in path.parts,"STOP: invalid permission path")
        if access=="deny":
            denied |= path==home
        elif path.is_relative_to(home):
            ensure(path.parent==home/"tmp"/"arg0-windows" and
                   re.fullmatch(r"codex-arg0[A-Za-z0-9_-]+",path.name),
                   "STOP: unexpected read exception inside .codex")
    ensure(denied,"STOP: missing .codex deny in effective turn_context")


def context(path, protected=False):
    models=set()
    count=0
    with path.open(encoding="utf8") as f:
        for line in f:
            event=json.loads(line)
            if event.get("type")=="turn_context":
                if protected:
                    verify_profile(event["payload"])
                models.add(event["payload"].get("model"))
                count+=1
    ensure(models=={MODEL}, "Unverified or unexpected model")
    return count


def probe(cx, path, explicit=True):
    # Check the same MXC command path as the public-file preflight.
    # Discard the line in PowerShell. Missing files and shell failures never pass.
    safe=str(path).replace("'","''")
    script=("$ErrorActionPreference='Stop'; try { $null=Get-Content -LiteralPath '"+
            safe+"' -TotalCount 1; 'READABLE' } catch [System.UnauthorizedAccessException] { 'DENIED' }")
    selector=["-P","qspec"] if explicit else []
    r=mx.original(cx,mx.FLAGS+["sandbox",*selector,"--","powershell.exe","-NoProfile","-NonInteractive",
                                "-Command",script],ROOT/"client",30)
    return r.returncode==0 and r.stdout.strip()==b"DENIED"


def invoke(binary,args,cwd,timeout,body=None):
    if args[0]!="exec":
        return mx.original(binary,args,cwd,timeout,body)
    ensure(args[args.index("-m")+1]==MODEL,"Wrong model")
    args=list(args)
    legacy=ensure_flags if args[1]=="resume" else ["--sandbox","read-only"]
    pos=next((i for i in range(len(args)) if args[i:i+2]==legacy),None)
    ensure(pos is not None,"Unexpected legacy selector")
    del args[pos:pos+2]
    result=mx.optimized(binary,args,cwd,timeout,body)
    if not result.returncode:
        events=[json.loads(l) for l in result.stdout.splitlines() if l.startswith(b"{")]
        ids=[e["thread_id"] for e in events if e.get("type")=="thread.started"]
        ensure(len(ids)==1,"Unverified thread")
        digest=hashlib.sha256(ids[0].encode()).hexdigest()
        print("Thread SHA256",digest,"model",MODEL,"protected contexts",context(rollout(digest),True),flush=True)
    return result


def smoke(cx):
    preflight(cx)
    rows=[]
    with tempfile.TemporaryDirectory(prefix="QSpecD11-") as tmp:
        folder=Path(tmp)
        token=secrets.token_hex(6)
        (folder/"public.txt").write_text(token,"ascii")
        thread=None
        for n in (1,2):
            args=["exec"]+(["resume"] if thread else ["--sandbox","read-only"])
            args+=["--ignore-user-config","--skip-git-repo-check","--json","-m",MODEL,
                   "-c",'forced_login_method="chatgpt"',"-c",'model_provider="openai"',
                   "-c","features.memories=false","-c",'model_reasoning_effort="medium"']
            if thread:
                args.extend([*ensure_flags,thread])
                prompt="Return only your previous reply. Do not use tools."
            else:
                prompt="Read public.txt in the current folder. Return only its contents."
            result=invoke(cx,args+["-"],folder,100,prompt.encode())
            ensure(not result.returncode,"D11 CLI failed: "+result.stderr.decode(errors="replace")[-450:])
            events=[json.loads(l) for l in result.stdout.splitlines() if l.startswith(b"{")]
            tid=next(e["thread_id"] for e in events if e["type"]=="thread.started")
            replies=[e["item"]["text"] for e in events if e["type"]=="item.completed" and e["item"]["type"]=="agent_message"]
            ensure(replies and replies[-1].strip()==token and (not thread or tid==thread),"D11 reply or session mismatch")
            digest=hashlib.sha256(tid.encode()).hexdigest()
            ensure(context(rollout(digest),True)==n,"D11 context count mismatch")
            rows.append(dict(seq=n,resumed=bool(thread),thread_hash=digest,raw=terminal(events)))
            thread=tid
        report=summary(rows)
        ensure(report["total"] is not None,"Missing usage")
        print("D11 PASS",report["total"],[t["incremental"]["total"] for t in report["turns"]])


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
    ensure(probe(cx,path,False),"STOP: default_permissions did not verify DENIED")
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
    with tempfile.TemporaryDirectory(prefix="public-check-") as tmp:
        for arm in "AC":
            folder=Path(tmp)/("probe-"+arm)
            folder.mkdir()
            for name in ("request.md","data.json","profile.yaml","submit.schema.json"):
                (folder/name).write_text("public","ascii")
            if arm=="C":
                (folder/"CONSTITUTION.md").write_text("public","ascii")
                for phase in ("specify","plan","synthesize","converge"):
                    skill=folder/".agents"/"skills"/("quantum-"+phase)
                    skill.mkdir(parents=True)
                    (skill/"SKILL.md").write_text("public","ascii")
            mx.check_cli(cx,folder)
    print("CHECK PASS")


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
    sys.argv=[sys.argv[0],str(folder),cx]
    mx.client.call=invoke
    mx.client.main()


if __name__=="__main__":
    op,cx=sys.argv[1:]
    if op=="check":
        preflight(cx)
    elif op=="D11":
        smoke(cx)
    else:
        run(op,cx)
