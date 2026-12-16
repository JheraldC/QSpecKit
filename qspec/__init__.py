"""Local QSpecKit CLI."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys

ASSETS = Path(__file__).with_name("assets")
VERSION = "1.0.0"


def initialize(path):
    spec = importlib.util.spec_from_file_location("stage", ASSETS / "adaptive/stage.py")
    stage = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(stage)
    stage.stage(path)
    shutil.copytree(ASSETS / "examples", path / "examples")
    shutil.copyfile(ASSETS / "requirements.txt", path / "requirements.txt")
    shutil.copytree(path / ".agents/skills", path / ".claude/skills")
    shutil.copyfile(path / "AGENTS.md", path / "CLAUDE.md")
    print(path)


def replay(folder):
    from qiskit import qasm2
    from qiskit_aer import AerSimulator
    circuit_bytes = (folder / "kernel.qasm").read_bytes()
    report = json.loads((folder / "report.json").read_text(encoding="utf8"))
    final = report["final"]
    if hashlib.sha256(circuit_bytes).hexdigest() != final["sha256"]:
        raise ValueError("OpenQASM hash mismatch")
    circuit = qasm2.loads(circuit_bytes.decode(), custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS)
    measured = circuit.copy()
    measured.measure_all()
    actual = AerSimulator(method="statevector", max_memory_mb=2048, max_parallel_threads=1).run(
        measured, shots=final["shots"], seed_simulator=final["seed"]
    ).result().get_counts()
    expected = json.loads((folder / f"counts-{len(report['trials'])}.json").read_text(encoding="utf8"))
    if actual != expected:
        raise ValueError("Sample counts differ")
    from .validation import validate
    source = load_json(folder / "public-input.json")
    result = validate(circuit, actual, source, report)
    print("PASS", json.dumps(result, ensure_ascii=False))
    return result


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def synthesize(source_path, plan_path, profile_path, output):
    sys.path.insert(0, str(ASSETS / "adaptive"))
    import qaoa
    source = load_json(source_path)
    model = load_json(plan_path)["model"]
    if "model" in source and source["model"] != model:
        raise ValueError("Source and plan supply different models")
    report = qaoa.search(dict(source, model=model), output, **options(profile_path))
    if report["status"] != "FEASIBLE":
        raise ValueError(report["status"])
    (output / "public-input.json").write_text(json.dumps(source, indent=2), encoding="utf8")
    result = replay(output)
    (output / "validation.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    return result


def options(profile_path):
    profile = load_json(profile_path)
    keys = ("width", "depth", "two")
    caps = {key: profile.pop(key) for key in keys}
    return dict(profile, caps=caps)


def main():
    parser = argparse.ArgumentParser(prog="qspec", description="QSpecKit local synthesis")
    parser.add_argument("--version", action="version", version=VERSION)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init").add_argument("directory", type=Path)
    commands.add_parser("check")
    commands.add_parser("demo").add_argument("output", type=Path)
    commands.add_parser("replay").add_argument("evidence", type=Path)
    run = commands.add_parser("synthesize", help="Validate a plan and synthesize its circuit")
    for name in ("source", "plan", "profile", "output"):
        run.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.command == "init":
        initialize(args.directory.resolve())
    elif args.command == "check":
        from importlib.metadata import version
        for package, expected in [("qiskit", "2.6.3"), ("qiskit-aer", "0.18.4")]:
            actual = version(package)
            print(package, actual)
            if actual != expected:
                raise ValueError(f"Expected {package}=={expected}")
        print("Python", sys.version.split()[0])
    elif args.command == "demo":
        examples = ASSETS / "examples"
        result = synthesize(examples / "input.json", examples / "plan.json",
                            examples / "profile.json", args.output.resolve())
        if result["selected"] != ["Alfa", "Gamma"] or result["cost"] != 4:
            raise ValueError("Unexpected answer for the four-variable example")
    elif args.command == "synthesize":
        synthesize(args.source, args.plan, args.profile, args.output.resolve())
    else:
        replay(args.evidence)


if __name__ == "__main__":
    main()


