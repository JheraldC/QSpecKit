"""Local replay only. No CLI, API, or scheduled case."""
import sys, tempfile, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from fault18 import Repair18, BASE, config
from fault17 import read, inspect_run, dump, parse_packet
from contracts18 import spec_errors


def historical(name, expected):
    p = BASE/"work"/name
    assert inspect_run(p/"sealed", *read(p/"pin.json")) == expected
    return p/"sealed"


def test(mode):
    bad = historical("D10F-C", "FAIL")
    good = historical("D10M-C", "PASS")
    folder = Path(tempfile.mkdtemp(dir=BASE/"work", prefix="fixture18-"+mode))
    a = config(folder)
    a.case = read(good/"case.json")
    a.arm, a.mode, a.model, a.replay = "C", "CLI_D10_FAULT", "OFFLINE_FIXTURE", True
    actions = []

    def respond(s, msg):
        action = msg["action"]
        actions.append(action)
        if action == "spec":
            order = msg["response_constraints"]["properties"]["order"]["const"]
            assert order == a.case["ids"] and order != msg["ids"]
            if mode != "fault" and msg["attempt"] == 1:
                return (bad/"answer-1.json").read_bytes()
        if action == "diagnose":
            d = msg["diagnostic"]
            props = msg["response_constraints"]["properties"]
            assert props["evidence"]["items"]["enum"] == d["failed"]
            assert props["rule"]["enum"] == msg["ids"]
            if mode == "fault":
                assert "V2" in d["failed"] and "evaluated_source" in d
                code = "V2"
            else:
                assert d["failed"] == ["SPEC"] and len(d["fields"]) == 1
                assert "order" in d["fields"][0] and "evaluated_source" not in d
                if mode == "invalid":
                    return (bad/"answer-2.json").read_bytes()
                code = "SPEC"
            return json.dumps(dict(action=action, bug_type="other", rule="OBJ",
                location="fixture", symptom="fixture", evidence=[code], cause="fixture",
                change="restore", regression="recheck")).encode()
        n = {"spec":1, "plan":2, "submit":3}[action]
        return (good/f"answer-{n}.json").read_bytes()

    a.exchange = respond
    s = Repair18(a)
    dump(folder/"pin.json", [s.v.public, s.v.run])
    result = s.run()
    assert result == ("FAIL" if mode == "invalid" else "PASS")
    if mode == "invalid":
        assert "evidence" in read(s.log/"error.json")["reason"]
    elif mode == "fault":
        assert actions == ["spec","plan","submit","diagnose","plan","submit"]
        assert read(s.log/"repair.json")["after"] == read(s.log/"injection.json")["submitted"]
    else:
        assert actions == ["spec","diagnose","spec","plan","submit"]
        assert not (s.log/"injection.json").exists()
    assert read(s.log/"profile17.json")["replay"]
    print("OFFLINE", mode, actions)


if __name__ == "__main__":
    historical("D10F-A","PASS")
    historical("D10M-A","PASS")
    spec = parse_packet((historical("D10M-C","PASS")/"answer-1.json").read_bytes())
    ids = [r.id for r in spec.rules]
    spec.rules[-1] = spec.rules[0]
    assert spec_errors(spec, spec.order, ids)[0].startswith("rules")
    for mode in ("invalid","order","fault"):
        test(mode)
