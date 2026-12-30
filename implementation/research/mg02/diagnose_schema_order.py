"""MG-02-D2: preserve native schema property order, no changed schema values."""
from __future__ import annotations
import argparse
import json
import random
from pathlib import Path
from research.mg02 import run_mg02 as m
from research.mg02 import diagnose_choice_presentation as d1
from research.mg02.score_mg02 import raw_choice

def payload_order(value, preserve=False):
    if isinstance(value, dict):
        items=value.items() if preserve else sorted(value.items())
        return {k:payload_order(v,k=="properties") for k,v in items}
    if isinstance(value,list):
        return [payload_order(x) for x in value]
    return value

def serialize(label,payload):
    if label.endswith("-sorted"):
        return m.canonical(payload)
    if not label.endswith("-native"):
        raise ValueError("unregistered ordering arm")
    return json.dumps(payload_order(payload),ensure_ascii=True,
                      separators=(",",":"),allow_nan=False).encode("ascii")

def neutral(label,messages):
    return d1.transform(label+"-neutral",messages)

def schema_order(payload):
    return list(payload["response_format"]["json_schema"]["schema"]["anyOf"][0]["properties"])

def response_order(folder):
    p=folder/"llama_response.raw.json"
    if not p.exists():
        return []
    try:
        return list(m.loads_bounded(m.loads_bounded(p.read_text())["choices"][0]["message"]["content"]))
    except (KeyError,TypeError,ValueError):
        return []

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    for child in ("inputs","results","states"):
        (out/child).mkdir()
    bridge=m.BridgeHTTP(out,presentation_transform=neutral,payload_serializer=serialize)
    cases=[("filters",0),("calibration",1)]
    # Explicit counterbalance; not post hoc random order from two draws.
    order={"filters":["sorted","native"],"calibration":["native","sorted"]}
    m.dump(out/"matrix.json",{"cases":cases,"order":order,"max_calls":4,
                             "model":m.MODEL,"goal":m.REASON_GOAL})
    rows=[]
    consecutive=0
    try:
        for family,high in cases:
            ws=out/"inputs"/family
            priorities=[1,1]
            priorities[high]=9
            sources=m.make_workspace(ws,family,priorities)
            m.dump(out/(family+"_sources.json"),sources)
            for arm in order[family]:
                label=family+"-"+arm
                if consecutive>=3:
                    rows.append({"label":label,"status":"NOT_RUN_STOP_CONDITION"})
                    continue
                r=m.attempt(bridge,label,ws,out/"states"/label,m.REASON_GOAL,
                            mode="reason",execute=True,priority=high)
                rows.append(r)
                consecutive=consecutive+1 if r["status"] in ("PLANNING_UNAVAILABLE","PAUSED_FOR_REVIEW") else 0
                if any(m.hash_bytes((ws/path).read_bytes())!=sha for path,sha in sources.items()):
                    raise ValueError("source stimuli changed")
                m.dump(out/"summary.json",rows)
        pairs={}
        for family,high in cases:
            a,b=(next(r for r in rows if r["label"]==family+"-"+arm) for arm in ("sorted","native"))
            da=out/"wire"/a["label"]; db=out/"wire"/b["label"]
            ra=raw_choice(da); rb=raw_choice(db)
            if not all((d/"llama_request.json").exists() for d in (da,db)):
                pairs[family]={"status":"UNKNOWN_MISSING_TRANSPORT","raw_sorted":ra,"raw_native":rb}
                continue
            pa,pb=(m.loads_bounded((d/"llama_request.json").read_text()) for d in (da,db))
            wa=a.get("wire_receipt") or {}; wb=b.get("wire_receipt") or {}
            matched=(pa==pb and bool(wa.get("native_sha256")) and wa.get("native_sha256")==wb.get("native_sha256")
                     and wa.get("prompt_tokens")==wb.get("prompt_tokens"))
            sa,sb=schema_order(pa),schema_order(pb)
            oa,ob=response_order(da),response_order(db)
            order_check=(sa[:1]==["deliberation"] and sb[:1]==["intent"]
                         and oa[:1]==["deliberation"] and ob[:1]==["intent"])
            confirmed=(b.get("status")=="COMPLETED" and b.get("selected_pair")==high
                       and b.get("read_observations_match") and b.get("reopened_outcome_bound")
                       and b.get("wrong_scope_excluded"))
            pairs[family]={"matched_exact_values_and_tokens":matched,"schema_order":[sa,sb],
                           "raw_output_order":[oa,ob],"order_manipulation_observed":order_check,
                           "raw_sorted":ra,"raw_native":rb,"native_status":b["status"],
                           "native_execution_verified":bool(confirmed),
                           "directional":bool(matched and order_check and ra["status"]=="RAW_STOP"
                                              and rb["status"]=="RAW_PAIR" and rb["pair"]==high and confirmed)}
        m.dump(out/"diagnostic_score.json",pairs)
    finally:
        bridge.close()
        m.dump(out/"run_end.json",{"model_attempts":bridge.calls})
    print("MG02_SCHEMA_ORDER_COMPLETE",flush=True)

if __name__=="__main__":
    main()
