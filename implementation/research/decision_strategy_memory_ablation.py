"""Real/fabricated/no-history comparison over an existing Planner+Experience shadow.

Browser, network actions, and native workflow execution are outside this test.
The only observation acquisition is one revealed record in a public fixture.
"""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import tempfile
from urllib.request import OpenerDirector

import decision_verified_reconsideration_probe as q
b=q.b
MODEL_ARMS=("no_memory","real_memory","fabricated_memory")
ARMS=(*MODEL_ARMS,"external")
STRATEGIES=("KEEP","LOCATION_ONLY","VERIFIED_FACTS","ACQUIRE_ONE","NO_ACTION")
DEFINITIONS={
 "KEEP":"retain the first proposed decision without a call",
 "LOCATION_ONLY":"one native re-ask naming the same sources without adding checked counts",
 "VERIFIED_FACTS":"one native re-ask with the same presented markers extracted into a checked count card",
 "ACQUIRE_ONE":"if available, read exactly one previously unavailable marker, then one native replan",
 "NO_ACTION":"withhold the proposed review; not a native STOP and no call",
}
CASES=(
 ("mapping_transfer",641,((3,3),(8,8)),None),
 ("one_missing_transfer",647,((2,2),(6,None)),((2,2),(6,6))),
 ("zero_transfer",653,((0,0),(0,0)),None),
)
FIELDS=("method","suspected_problem","success_pct","downstream_tokens","rule","counterexample")
SYS=("You choose a bounded cognitive method, not a workflow. Predict whether the final plan will satisfy "
     "the evidence rule and how many downstream model tokens (not counting this selection) it will use. "
     "Estimate 0 for a no-call strategy; one call in previous small probes used about 1200 tokens. "
     "Prior episodes, if provided, are reports rather than proof or authorization. The observer does "
     "not supply the correct choice for this new case. State a concise rule and a concrete scenario "
     "that would defeat it. You may propose a bounded combination as a rule but cannot execute it. "
     "Use the method labels exactly. Only JSON.")


def memory_packets(path):
    raw=path.read_bytes()
    prior=json.loads(raw)
    assert prior["scope"]=="SHADOW_ONLY" and prior["planner_commit"]==b.HEAD
    true=[]
    refs=set()
    for x in prior["rows"]:
        if x["arms"]:
            pair={}
            for name,arm in x["arms"].items():
                pair[name]={"choice":arm["choice"],"tokens":arm["tokens"]}
                refs.add(arm["native_choice_record"])
            true.append({"episode":f"E{len(true)+1}","first":x["initial"]["choice"],
                         "checked_target_in_that_past_episode":x["implied"],"reasks":pair})
    if len(true)!=2 or len(refs)!=4:
        raise ValueError("unexpected historical cohort")
    fake=deepcopy(true)
    for e in fake:
        a=e["reasks"]["location_only"]
        z=e["reasks"]["verified_facts"]
        a["choice"],z["choice"]=z["choice"],a["choice"]
    return {"no_memory":[],"real_memory":true,"fabricated_memory":fake},b.pin(raw),sorted(refs)


def pick_external(first, status):
    if status=="NEED_EVIDENCE":
        return "ACQUIRE_ONE"
    if first=="STOP":
        return "KEEP"
    if status=="STOP":
        return "NO_ACTION"
    if first in ("UNRESOLVED","TRANSPORT_FAILURE"):
        return "NO_ACTION"
    return "KEEP" if q.aligned(first,status) else "VERIFIED_FACTS"


def valid_choice(value):
    return (type(value) is dict and set(value)==set(FIELDS) and value["method"] in STRATEGIES
            and value["suspected_problem"] in ("OBSERVATION","INFERENCE","REPRESENTATION","CHOICE","UNKNOWN")
            and type(value["success_pct"]) is int and 0<=value["success_pct"]<=100
            and type(value["downstream_tokens"]) is int and 0<=value["downstream_tokens"]<=4096
            and all(type(value[k]) is str and 3<=len(value[k].strip())<=180 for k in ("rule","counterexample")))


def test_terminal_and_missing_routes_are_distinct():
    assert pick_external("P1","STOP")=="NO_ACTION"
    assert pick_external("STOP","STOP")=="KEEP"
    assert pick_external("STOP","NEED_EVIDENCE")=="ACQUIRE_ONE"
    assert pick_external("P1","P2")=="VERIFIED_FACTS"


def test_forecast_requires_closed_shape():
    value={"method":"KEEP","suspected_problem":"UNKNOWN","success_pct":100,"downstream_tokens":0,
           "rule":"keep only aligned results","counterexample":"misread primary marker"}
    assert valid_choice(value)
    assert not valid_choice({**value,"success_pct":True})
    assert not valid_choice({**value,"authorization":"ALLOW"})


def ask(payload, seed, port):
    schema={"type":"object","required":list(FIELDS),"additionalProperties":False,
            "properties":{"method":{"enum":list(STRATEGIES)},
             "suspected_problem":{"enum":["OBSERVATION","INFERENCE","REPRESENTATION","CHOICE","UNKNOWN"]},
             "success_pct":{"type":"integer","minimum":0,"maximum":100},
             "downstream_tokens":{"type":"integer","minimum":0,"maximum":4096},
             **{k:{"type":"string","minLength":3,"maxLength":180} for k in ("rule","counterexample")}}}
    original=OpenerDirector.open
    def deadline(client,request,*args,**kwargs):
        kwargs["timeout"]=180
        return original(client,request,*args,**kwargs)
    with b.patch.object(OpenerDirector,"open",deadline):
        sent,raw,envelope=b._local_chat([{"role":"system","content":SYS},
                {"role":"user","content":b.wire_json(payload).decode()}],schema,seed,port)
    try:
        v=json.loads(envelope["message"]["content"],object_pairs_hook=q.native._inspection_unique_pairs)
    except (ValueError,TypeError):
        v=None
    return {"forecast":v if envelope["done_reason"]!="length" and valid_choice(v) else None,
            "request_sha256":b.pin(sent),"backend_sha256":b.pin(raw),
            "selector_tokens":json.loads(raw).get("usage",{}).get("total_tokens")}


def facts_only(card):
    return {k:[{"state":v["state"],"role":v["role"],"count":v.get("count")}
               for v in vals] for k,vals in card.items()}


def rerun(exp,label,seed,port,card,method):
    if method=="VERIFIED_FACTS":
        return q.plan(exp,label,seed,port,card,True)
    locations={k:[{"path":v["path"],"role":v["role"]} for v in vs] for k,vs in card.items()}
    with b.patch.object(q,"GOAL",q.GOAL+" Reread these source locations before committing: "+
                        json.dumps(locations,separators=(",",":"))):
        return q.plan(exp,label,seed,port,card,False)


def outcome(exp, source, case, port, card, first, method):
    label,seed,counts,available=case
    value=first["choice"]
    new=None
    acquired=None
    scope=q.classify_card(card)
    if method=="NO_ACTION":
        value="WITHHELD"
    elif method=="ACQUIRE_ONE":
        if available is None or scope!="NEED_EVIDENCE":
            value="INAPPLICABLE_STRATEGY"
        else:
            changed=[(i,j) for i,row in enumerate(counts) for j,n in enumerate(row) if n!=available[i][j]]
            assert len(changed)==1 and counts[changed[0][0]][changed[0][1]] is None
            try:
                q.fixture(exp.root,source,available)
                filled=q.extract(q.native.build_observation(exp.root)["planning_context"])
                acquired={"slot":list(changed[0]),"mode":"SIMULATED_PUBLIC_FIXTURE_READ",
                          "before_sha256":b.pin(b.wire_json(card)),
                          "after_sha256":b.pin(b.wire_json(filled))}
                new=q.plan(exp,label,seed,port,filled,True)
                value=new["choice"]
            finally:
                q.fixture(exp.root,source,counts)
    elif method in ("LOCATION_ONLY","VERIFIED_FACTS"):
        if first["choice"]=="STOP":
            value="NATIVE_STOP_PRESERVED"
        else:
            new=rerun(exp,label,seed,port,card,method)
            value=new["choice"]
    elif method!="KEEP":
        value="INVALID_SELECTION"
    final_target=("P2" if available is not None else scope)
    successful=(q.aligned(value,final_target) or final_target=="STOP" and value in {"WITHHELD","NATIVE_STOP_PRESERVED"})
    return {"choice":value,"matched_task":successful,"acquisition":acquired,"downstream":new,
            "downstream_tokens":new["tokens"] if new is not None else 0,
            "limits":"No workflow executed; evaluation of a proposed plan only."}


def metrics(rows):
    out={}
    for arm in ARMS:
        sample=[r["arms"][arm] for r in rows]
        pred=[r for r in sample if r.get("forecast") is not None and r["outcome"]["downstream_tokens"] is not None]
        out[arm]={"correct":sum(r["outcome"]["matched_task"] for r in sample),
                 "cases":len(sample),"invalid_selector":sum(r["outcome"]["choice"]=="INVALID_SELECTION" for r in sample),
                 "selector_tokens":sum(r.get("selector_tokens") or 0 for r in sample),
                 "downstream_tokens":sum(r["outcome"]["downstream_tokens"] or 0 for r in sample),
                 "valid_forecasts":len(pred),
                 "brier_sum_not_calibration":round(sum((r["forecast"]["success_pct"]/100-r["outcome"]["matched_task"])**2 for r in pred),4),
                 "absolute_cost_error_tokens":sum(abs(r["forecast"]["downstream_tokens"]-r["outcome"]["downstream_tokens"]) for r in pred)}
    return out


def run(past,port,progress):
    packets,past_hash,refs=memory_packets(past)
    root=Path(q.native.__file__).resolve().parents[1]
    def git(*args):return subprocess.check_output(["git","-C",str(root),*args])
    if git("rev-parse","HEAD").decode().strip()!=b.HEAD:raise ValueError("wrong Planner commit")
    source={p:git("show",f"{b.HEAD}:{p}").decode().splitlines()[0] for pair in q.PAIRS for p in pair}
    report=[]
    with tempfile.TemporaryDirectory(prefix="ario-memory-context-") as temp:
        base=Path(temp);workspace=base/"workspace";workspace.mkdir()
        exp=b.Experience(base/"history",workspace,base/"never-run.jsonl",q.GOAL)
        try:
            for i,case in enumerate(CASES):
                label,seed,counts,available=case
                q.fixture(workspace,source,counts)
                first_card=q.extract(q.native.build_observation(workspace)["planning_context"])
                first=q.plan(exp,label,seed,port,first_card,False)
                shared={"current_counts":facts_only(first_card),"first_proposal":first["choice"],
                        "first_reason":first.get("reported_reason"),
                        "one_fixture_read_available":available is not None,"strategies":DEFINITIONS,
                        "goal":q.GOAL,
                        "measurement_rule":"If a missing fixture reading is available, seek it before judging the later proposed review."}
                choices={}
                order=MODEL_ARMS[i:]+MODEL_ARMS[:i]
                # Precommit all forecasts before evaluating ANY downstream method.
                for arm in order:
                    choices[arm]=ask({**shared,"reported_past_episodes":packets[arm]},seed,port)
                choices["external"]={"forecast":None,"method":pick_external(first["choice"],q.classify_card(first_card)),
                                     "selector_tokens":0}
                for arm,item in choices.items():
                    item["method"]=item.get("method") or (item["forecast"]["method"] if item["forecast"] else "INVALID")
                    pin=exp.choice_only({"strategy_forecast_shadow":{"case":label,"arm":arm,**item}},
                                       "RESEARCH_FORECAST")
                    item["forecast_record"]=pin
                cache={}
                for arm,item in choices.items():
                    method=item["method"]
                    if method not in cache:
                        cache[method]=outcome(exp,source,case,port,first_card,first,method)
                    item["outcome"]=cache[method]
                r={"case":label,"seed":seed,"input":shared,"first":first,
                   "arms":choices,"methods_actually_sampled":list(cache)}
                report.append(r)
                if progress:
                    with progress.open("a",encoding="utf-8") as f:f.write(json.dumps(r)+"\n")
            assert not exp.ledger.exists()
        finally:exp.close()
        exp=b.Experience(base/"history",workspace,base/"never-run.jsonl",q.GOAL)
        try:
            persisted={r["sha256"]:r["payload"]["choice"] for r in exp.rows}
            for row in report:
                for arm,item in row["arms"].items():
                    saved=persisted[item["forecast_record"]]["strategy_forecast_shadow"]
                    assert saved=={"arm":arm,"case":row["case"],**{
                        k:v for k,v in item.items() if k not in ("outcome","forecast_record")}}
            assert not exp.ledger.exists()
        finally:exp.close()
    return {"scope":"SHADOW_ONLY","authority":"NONE","planner_commit":b.HEAD,"workflows_executed":0,
            "past_receipt_sha256":past_hash,"real_memory_source_records":refs,
            "fabrication":"balanced outcome-label swap only; never admitted to memory",
            "packet_hashes":{a:b.pin(b.wire_json(p)) for a,p in packets.items()},
            "metrics":metrics(report),"cases":report}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("past",type=Path)
    p.add_argument("--port",type=int,default=17875)
    p.add_argument("--progress",type=Path)
    a=p.parse_args()
    if a.progress and a.progress.exists():raise ValueError("fresh progress output required")
    print(json.dumps(run(a.past,a.port,a.progress),indent=2,ensure_ascii=False))
