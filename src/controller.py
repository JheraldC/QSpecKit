"""Especificación ejecutable de transiciones. Los eventos son del controlador confiable."""
from dataclasses import dataclass,replace,asdict
import json
from pathlib import Path
SKILLS={"P1":"quantum-specify","P2":"quantum-plan","P3":"quantum-synthesize","P4":"quantum-converge"}
@dataclass(frozen=True)
class State:
    arm:str
    phase:str
    attempt:int=1
    deliverable:bool=False
    def skill(self):
        return SKILLS.get(self.phase) if self.arm=="C" else None
def start(arm):
    if arm not in ("A","C"):raise ValueError(arm)
    return State(arm,"P1" if arm=="C" else "P3")
def step(s,event,*,origin=None,authority="controller",elapsed=0,synthesis_s=0):
    if s.phase not in SKILLS:raise ValueError("terminal")
    if authority not in ("controller","judge"):raise ValueError("untrusted")
    if elapsed>=480 or (s.phase=="P3" and synthesis_s>=90):return replace(s,phase="TIMEOUT")
    if event in ("BLOCKED","AMBIGUOUS","CONFLICT","INFEASIBLE","TAMPER","NO_FEASIBLE_SAMPLE"):
        if event in ("NO_FEASIBLE_SAMPLE","INFEASIBLE") and authority!="judge":raise ValueError("judge required")
        return replace(s,phase=event)
    if s.phase=="P4":
        if authority!="judge":raise ValueError("judge required")
        if event=="PASS":
            if not s.deliverable:raise ValueError("no sealed artifact")
            return replace(s,phase="PASS")
        if event=="FAIL" or (event=="REPAIR" and s.attempt>=2):return replace(s,phase="FAIL")
        if event=="REPAIR" and origin in ("P1","P2","P3"):
            return State(s.arm,origin if s.arm=="C" else "P3",s.attempt+1)
    transitions={("P1","SPEC_OK"):"P2",("P2","PLAN_OK"):"P3",("P3","SEALED"):"P4",("P3","NO_CANDIDATE"):"P4"}
    if (s.phase,event) not in transitions or authority!="controller":raise ValueError("invalid transition")
    return replace(s,phase=transitions[s.phase,event],deliverable=event=="SEALED")

def tests():
    logs={}
    def run(label,arm,events,expected):
        state=start(arm)
        records=[dict(**asdict(state),skill=state.skill())]
        for ev,kw in events:
            state=step(state,ev,**kw)
            records.append(dict(**asdict(state),skill=state.skill(),event=ev))
        if state.phase!=expected:raise AssertionError(label)
        logs[label]=records
    spec=("SPEC_OK",{})
    plan=("PLAN_OK",{})
    sealed=("SEALED",{})
    accept=("PASS",{"authority":"judge"})
    fix=("REPAIR",{"authority":"judge","origin":"P2"})
    run("C_ok","C",[spec,plan,sealed,accept],"PASS")
    run("A_ok","A",[sealed,accept],"PASS")
    run("C_repair","C",[spec,plan,sealed,fix,plan,sealed,accept],"PASS")
    run("A_repair","A",[sealed,fix,sealed,accept],"PASS")
    run("limit","C",[spec,plan,sealed,fix,plan,sealed,fix],"FAIL")
    run("pool_empty","A",[("NO_CANDIDATE",{}),("FAIL",{"authority":"judge"})],"FAIL")
    run("no_sample","A",[sealed,("NO_FEASIBLE_SAMPLE",{"authority":"judge"})],"NO_FEASIBLE_SAMPLE")
    run("global_timeout","C",[("SPEC_OK",{"elapsed":480})],"TIMEOUT")
    run("compile_timeout","A",[("SEALED",{"synthesis_s":90})],"TIMEOUT")
    run("access","A",[("BLOCKED",{})],"BLOCKED")
    run("question","C",[("AMBIGUOUS",{})],"AMBIGUOUS")
    run("contradiction","C",[("CONFLICT",{})],"CONFLICT")
    run("infeasible","C",[spec,("INFEASIBLE",{"authority":"judge"})],"INFEASIBLE")
    for label,s,e,kw in [("fake_accept",State("C","P4"),"PASS",{"authority":"agent"}),
            ("early",start("C"),"SEALED",{}),("empty_pass",step(start("A"),"NO_CANDIDATE"),"PASS",{"authority":"judge"}),("closed",State("A","PASS"),"PASS",{"authority":"judge"})]:
        try:step(s,e,**kw)
        except ValueError as err:logs[label]={"rejected":str(err)}
        else:raise AssertionError(label)
    return logs
if __name__=="__main__":
    data=tests()
    Path("fsm-tests.json").write_text(json.dumps(data,indent=2))
    print(len(data),"OK")
