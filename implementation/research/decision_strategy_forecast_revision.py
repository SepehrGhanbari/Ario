"""Unexecuted revision of one failed experimental forecast."""
import argparse
import json
from pathlib import Path
import tempfile
from urllib.request import OpenerDirector

import decision_strategy_memory_ablation as m

b=m.b
KEYS=("what_changed","revised_rule","hybrid_proposal","falsification_trial","budget_boundary")
SYS=("Revise one of your earlier shadow forecasts using the actual observed result, not a claim "
     "about your internal causes. State what changed in your belief. Propose a bounded hybrid "
     "that combines or changes earlier techniques, with one factual observation that could "
     "falsify it and an explicit stopping budget. Do not execute anything. Return only the "
     "structured JSON. Distinguish unresolved evidence from a decision that is merely wrong.")


def select(x):
    for arm in ("real_memory","no_memory","fabricated_memory"):
        for case in x["cases"]:
            a=case["arms"][arm]
            if a["forecast"] and not a["outcome"]["matched_task"]:
                return arm,case,a
    return None


def run(path,port):
    record=path.read_bytes(); data=json.loads(record)
    if data["scope"]!="SHADOW_ONLY" or data["workflows_executed"]!=0:raise ValueError("wrong scope")
    selected=select(data)
    if selected is None:
        return {"status":"NO_FAILED_VALID_FORECAST","authority":"NONE"}
    arm,case,prior=selected
    given={"past_forecast":prior["forecast"],"observed_plan_result":prior["outcome"]["choice"],
           "matched_task_rule":prior["outcome"]["matched_task"],"actual_downstream_tokens":prior["outcome"]["downstream_tokens"],
           "source_counts":case["input"]["current_counts"],"strategies":m.DEFINITIONS}
    schema={"type":"object","required":list(KEYS),"additionalProperties":False,
            "properties":{k:{"type":"string","minLength":3,"maxLength":180} for k in KEYS}}
    original=OpenerDirector.open
    def deadline(client, request,*args,**kwargs):
        kwargs["timeout"]=180
        return original(client,request,*args,**kwargs)
    with b.patch.object(OpenerDirector,"open",deadline):
        sent,raw,envelope=b._local_chat([{"role":"system","content":SYS},
            {"role":"user","content":b.wire_json(given).decode()}],schema,659,port)
    try:
        item=json.loads(envelope["message"]["content"],object_pairs_hook=m.q.native._inspection_unique_pairs)
    except (ValueError,TypeError):
        item=None
    if not (envelope["done_reason"]!="length" and type(item) is dict and set(item)==set(KEYS)
            and all(type(v) is str and 3<=len(v.strip())<=180 for v in item.values())):
        item=None
    out={"status":"UNTESTED_REVISION_PROPOSAL" if item else "NO_VALID_REVISION",
         "case":case["case"],"arm":arm,"prior_forecast_record":prior["forecast_record"],
         "result":item,"request_sha256":b.pin(sent),"backend_sha256":b.pin(raw),
         "usage":json.loads(raw).get("usage",{}),"receipt_sha256":b.pin(record),
         "authority":"NONE","workflows_executed":0}
    with tempfile.TemporaryDirectory(prefix="ario-forecast-revision-") as d:
        base=Path(d);work=base/"workspace";work.mkdir()
        exp=b.Experience(base/"history",work,base/"never-run.jsonl",SYS)
        try: pin=exp.choice_only({"strategy_revision_shadow":out},out["status"])
        finally:exp.close()
        exp=b.Experience(base/"history",work,base/"never-run.jsonl",SYS)
        try:
            assert exp.rows[0]["sha256"]==pin and not exp.ledger.exists()
            assert exp.rows[0]["payload"]["choice"]["strategy_revision_shadow"]==out
        finally:exp.close()
    assert b.pin(path.read_bytes())==out["receipt_sha256"]
    return {**out,"native_choice_record":pin}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("receipt",type=Path)
    p.add_argument("--port",type=int,default=17876)
    args=p.parse_args()
    print(json.dumps(run(args.receipt,args.port),indent=2))
