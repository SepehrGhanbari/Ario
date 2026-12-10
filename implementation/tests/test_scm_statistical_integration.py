"""Actual Planner CLI through native workflow, no mocked engine or transport."""
import json
import subprocess
import sys
from fractions import Fraction as F
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"implementation"))
from research import ario_scm_planner_bridge as bridge
from research import ario_scm_adaptive_record as adaptive
from research import ario_scm_statistical as statistical
from research import ario_scm_advanced_record as advanced
from core.planner_experience import Experience

# Construct a declared finite synthetic world. Both incumbents give positive
# probability to every observed sample; only statistical mismatch triggers.
def world(engine,name,p):
    Eq=engine.StructuralEquation
    return engine.FiniteSCM(name,{"X":(0,1),"Y":(0,1),"D":(0,1)},
        {"U":(0,1),"V":(0,1)},
        {(u,v):F(1,2)*(p if v else 1-p) for u in (0,1) for v in (0,1)},
        {"X":Eq("X",("U",),{(0,):0,(1,):1}),
         "Y":Eq("Y",("X",),{(0,):0,(1,):1}),
         "D":Eq("D",("V",),{(0,):0,(1,):1})})


def declaration(bits):
    engine,modules=bridge._load_lab(statistical=True)
    ms=[world(engine,"a",F(1,20)),world(engine,"b",F(1,10))]
    d=modules["experiment_design"].Design("read",("D",),cost=F(1,32),harm=F(1),
                                           feasibility="SYNTHETIC_FEASIBLE")
    law=ms[0].distribution(("X","Y"))
    return {"profile":statistical.PROFILE,"models":[adaptive._model(engine,m) for m in ms],
        "variables":["X","Y"],"observed":[[list(r),str(p)] for r,p in sorted(law.items()) if p],
        "designs":[adaptive._design(modules["experiment_design"],d)],
        "prior":{"a":"1/2","b":"1/2"},"training_designs":["read"]*3,"holdout_designs":["read"]*4,
        "cost_budget":"1","harm_budget":"8","alpha_total":"1/20","threshold":"1/2",
        "adaptive_overhead":"0","assumptions":["declared synthetic fresh units; not authenticated IID"],
        "evidence_refs":["synthetic factual law"],"world":adaptive._model(engine,world(engine,"fixture",F(1,2))),
        "quantiles":["3/4" if b else "0" for b in bits]}


def run(root,study,*extra,expected=0):
    root.mkdir(exist_ok=True)
    req=root/"study.json"
    req.write_text(json.dumps(study),encoding="utf-8")
    result=subprocess.run([sys.executable,"-B",str(ROOT/"implementation/ario_planner.py"),
        "--scm-simulation",str(req),"--workspace",str(root),"--ledger",str(root/"native.jsonl"),
        "--experience-dir",str(root/"experience"),"--execute",*extra],
        capture_output=True,text=True,encoding="utf-8",timeout=120)
    assert result.returncode==expected,result.stderr+result.stdout[-2000:]
    return json.loads(result.stdout) if result.stdout else None


def test_statistical_native_cli_branches_freeze_and_replay(tmp_path):
    accepted=declaration([1]*7)
    failed=declaration([1,1,1,0,0,0,0])
    simple=declaration([0]*7)
    starts=[]; proposals=[]; finals=[]
    for name,study in (("supported",accepted),("failed",failed),("simple",simple)):
        root=tmp_path/name
        initial=run(root,study,"--scm-max-new-steps","0")
        starts.append(initial["planner"])
        assert initial["new_workflows_executed"]==0
        first=run(root,study,"--scm-max-new-steps","3")
        p=first["planner"]
        assert all(step["source"]=="EXECUTED_NATIVE_WORKFLOW" for step in first["steps"])
        assert first["new_workflows_executed"]==3
        assert p["alpha_monitor"]==p["alpha_validation"]=="1/40"
        raw=(root/"native.jsonl").read_bytes()
        retained={f.name:f.read_bytes() for f in (root/"experience").glob("*.experience.json")}
        if name=="simple":
            assert p["task"]["kind"]=="USE_SIMPLE_BOUNDS"
            assert p["monitor"]["status"]=="CLASS_NOT_REJECTED"
            assert p["proposal"] is None
        else:
            assert p["monitor"]["status"]=="MODEL_CLASS_REVIEW_REQUIRED"
            assert all(F(l)>0 for l in p["monitor"]["steps"][-1]["null_likelihoods"].values())
            assert p["phase"]=="HOLDOUT" and not p["holdout"]
            assert p["proposal"]["status"]=="CANDIDATE_FROZEN_AWAITING_FRESH_EVIDENCE"
            proposals.append(p["proposal"])
            # The original full freeze is present before any holdout execution.
            frozen_outcome=json.loads((root/"experience"/(first["steps"][-1]["outcome_sha256"]+".experience.json")).read_text())
            assert frozen_outcome["payload"]["feedback"]["statistical_evidence"]["proposal"]==p["proposal"]
        final=run(root,study)
        finals.append(final)
        assert final["status"]=="SCM_STUDY_TERMINAL"
        assert final["new_workflows_executed"]==(0 if name=="simple" else 4)
        assert (root/"native.jsonl").read_bytes().startswith(raw)
        for f in (root/"experience").glob("*.experience.json"):
            if f.name in retained:
                assert f.read_bytes()==retained[f.name]
        if name!="simple":
            assert final["planner"]["proposal"]==p["proposal"]
            assert len(final["planner"]["training"])==3 and len(final["planner"]["holdout"])==4
            assert final["planner"]["remaining_cost"]=="25/32"
            assert final["planner"]["remaining_harm"]=="1"
            terminal=json.loads((root/"experience"/(final["steps"][-1]["outcome_sha256"]+".experience.json")).read_text())
            assert terminal["payload"]["feedback"]["statistical_evidence"]["validation"]==final["planner"]["validation"]
            ids=[x[0] for x in final["planner"]["training"]+final["planner"]["holdout"]]
            assert len(set(ids))==7
            assert final["planner"]["validation"]["selected_model"] is not None if name=="supported" else final["planner"]["validation"]["selected_model"] is None
        ledger=(root/"native.jsonl").read_bytes()
        samples=[json.loads(line) for line in ledger.splitlines() if json.loads(line).get("event")=="STEP_OBSERVED"]
        assert len(samples)==(3 if name=="simple" else 7)
        assert all(x["tool"]=="scm_simulate" and x["status"]=="SUCCEEDED" for x in samples)
        replay=run(root,study)
        assert replay["planner"]==final["planner"]
        assert replay["new_workflows_executed"]==0
        assert (root/"native.jsonl").read_bytes()==ledger
        exp=Experience(root/"experience",root,root/"native.jsonl","SCM statistical study "+final["study_sha256"])
        try:
            assert len(exp.relevant)==len(samples)
            assert any(r["scm"]["statistical_summary"]["monitor_status"]==p["monitor"]["status"] for r in exp.relevant)
        finally:
            exp.close()
        import importlib.util
        from core.memory_consolidation import ConsolidationEngine
        from core.source_monitoring import SourceMonitoringGuard
        spec=importlib.util.spec_from_file_location("scm_stat_live_projection",ROOT/"implementation/local_live_memory/ario_live_v09_1.py")
        live=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(live)
        memory=live.PlannerMemory(root/"experience",root/"native.jsonl",ConsolidationEngine,SourceMonitoringGuard)
        assert memory.refresh()==len(samples)
        final_key="planner:"+final["steps"][-1]["outcome_sha256"]
        matches=[r for r in memory.records.values() if r["record_id"]==final_key]
        assert len(matches)==1
        event=live.planner_event_view(matches[0]["planner_experience"])
        projection=event["scm_observation"]["statistical_summary"]
        assert projection["status"]=="REPORTED_NOT_INDEPENDENTLY_REPLAYED"
        assert projection["validation_status"]==(final["planner"]["validation"] or {}).get("status")
        assert projection["selected_model"]==(final["planner"]["validation"] or {}).get("selected_model")
    assert starts[0]==starts[1]==starts[2]
    # Sample IDs are study-specific; compare the actual frozen forecasts and
    # candidate, not the digest of the two different provenance lineages.
    assert proposals[0]["record"]["candidate"]==proposals[1]["record"]["candidate"]
    assert proposals[0]["record"]["candidate_forecast"]==proposals[1]["record"]["candidate_forecast"]
    assert [f["planner"]["task"]["kind"] for f in finals]==[
        "USE_CONDITIONALLY_SUPPORTED_MODEL","REVIEW_MODEL_SET_USE_BOUNDS","USE_SIMPLE_BOUNDS"]
    assert finals[1]["planner"]["not_promoted_ids"]
    assert all(f["planner"]["claim_truth"]=="UNKNOWN" for f in finals)



def test_method_choice_requires_positive_remaining_budget_advantage(tmp_path):
    engine,modules=bridge._load_lab(statistical=True)
    sys.path.insert(0,str(ROOT/"research/issue208-finite-scm-v0.6"))
    try:
        from adaptive_fixtures import routing_case
        ms,prior,variables,law,ds=routing_case()
    finally:
        sys.path.pop(0)
    d=modules["experiment_design"].Design("common",("X",),cost=F(1,128),harm=F(0),
                                           feasibility="SYNTHETIC_FEASIBLE")
    study={"profile":statistical.PROFILE,"models":[adaptive._model(engine,m) for m in ms],
        "prior":{i:str(p) for i,p in prior.items()},"variables":list(variables),
        "observed":[[list(row),str(p)] for row,p in sorted(law.items()) if p],
        "designs":[adaptive._design(modules["experiment_design"],x) for x in (*ds,d)],
        "training_designs":["common"],"holdout_designs":["common"],
        "cost_budget":"1/8","harm_budget":"2","alpha_total":"1/20","threshold":"1/2",
        "adaptive_overhead":"0","assumptions":["declared synthetic fresh units"],
        "evidence_refs":["synthetic population"],"world":adaptive._model(engine,ms[0]),
        "quantiles":["0","0"]}
    preferred=run(tmp_path/"benefit",study)["planner"]
    assert preferred["task"]["kind"]=="PROPOSE_ADAPTIVE_RESEARCH"
    assert F(preferred["remaining_method_comparison"]["advantage_after_overhead"])>0
    costly=run(tmp_path/"overhead",{**study,"adaptive_overhead":"1"})["planner"]
    assert costly["task"]["kind"]=="USE_SIMPLE_BOUNDS"
    assert costly["remaining_method_comparison"]["selected"]=="fixed"
