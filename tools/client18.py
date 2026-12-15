"""Participant launcher for a fresh C-only formative repair check."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from client17 import check_prior, check_cli, optimized, client, subprocess, time


def main(cx):
    root = Path(r"C:\QSpecExchange\mail")
    check_prior(root, "C")
    try:
        with (root/"D10F-C"/"a1.json").open("rb"):
            raise SystemExit("Readable prior mailbox D10F-C")
    except PermissionError:
        pass
    path = root/"D10F18-C"
    if path.exists():
        raise SystemExit("Expected unused mailbox")
    print("Prior probes denied. Waiting for supervisor D10F18-C", flush=True)
    deadline = time.monotonic() + 900
    while not (path/"q1.json").is_file():
        if time.monotonic() > deadline or (path/"done").exists():
            raise SystemExit("No active supervisor")
        time.sleep(.25)
    if path.resolve() != path or (path/"done").exists() or (path/"a1.json").exists():
        raise SystemExit("Invalid mailbox")
    subprocess.run(["git", "-C", str(path), "init", "-q"], check=True)
    check_cli(cx, path)
    sys.argv = [sys.argv[0], str(path), cx]
    client.call = optimized
    client.main()


if __name__ == "__main__":
    main(*sys.argv[1:])
