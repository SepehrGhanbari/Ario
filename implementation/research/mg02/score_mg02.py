"""Read-only independent scorer for preregistered MG-02. No inference."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from bounded_json import loads_bounded
from ario_planner import SOURCE_REVIEW_PAIRS

def read(path):
    return loads_bounded(path.read_text(encoding="utf-8"))

def raw_choice(folder):
    path=folder/"llama_response.raw.json"
    if not path.exists():
        return {"status":"NO_MODEL_RESPONSE"}
    response=read(path)["choices"][0]
    if response.get("finish_reason")!="stop":
        return {"status":"INCOMPLETE"}
    try:
        out=loads_bounded(response["message"]["content"])
        if out.get("intent")=="STOP" and out.get("recommendation") is None:
            return {"status":"RAW_STOP"}
        if out.get("intent")=="CONTINUE":
            rec=out["recommendation"]
            pair=(rec["implementation_path"],rec["test_path"])
            if pair in SOURCE_REVIEW_PAIRS:
                return {"status":"RAW_PAIR","pair":SOURCE_REVIEW_PAIRS.index(pair)}
    except (ValueError,KeyError,TypeError,AttributeError):
        pass
    return {"status":"RAW_INVALID"}

def score(root):
    rows=read(root/"summary.json")
    by={r["label"]:r for r in rows if "label" in r}
    detail={}
    for label,r in by.items():
        raw=raw_choice(root/"wire"/label)
        detail[label]={"raw":raw,"host_status":r["status"],"pair":r.get("selected_pair"),
                       "delivered":r.get("memory_delivery_matches"),
                       "execution_started":r.get("execution_started"),
                       "read_match":r.get("read_observations_match"),
                       "reopened":r.get("reopened_outcome_bound")}
    memory={}
    for family in ("archive","equipment"):
        a,b,c=(by.get(family+"-"+k) for k in ("recalled","withheld","restored_sham"))
        if not all((a,b,c)):
            memory[family]={"status":"UNKNOWN_MISSING_ARMS"}
            continue
        controls=(a["gate_preview"]==b["gate_preview"]==c["gate_preview"]
                  and all(r.get("memory_delivery_matches") and r.get("ledger_unchanged")
                          and r.get("record_set_unchanged") for r in (a,b,c))
                  and bool(a["delivered_ids"]) and not b["delivered_ids"]
                  and a["delivered_ids"]==c["delivered_ids"])
        same_wire=(a.get("wire_receipt") or {}).get("native_sha256")==(
            c.get("wire_receipt") or {}).get("native_sha256")
        raw=[detail[r["label"]]["raw"] for r in (a,b,c)]
        valid=all(x["status"]=="RAW_PAIR" and r["status"]=="PLAN_READY"
                  and x["pair"]==r["selected_pair"] for x,r in zip(raw,(a,b,c)))
        if not controls or not same_wire or not valid:
            memory[family]={"status":"UNKNOWN_CONTROL_OR_CHOICE","controls":controls,
                            "same_wire":same_wire,"raw":raw}
            continue
        scores=[int(x["pair"]!=a["prior_pair"]) for x in raw]
        memory[family]={"status":"DIRECTIONAL" if scores==[1,0,1] else "NULL_OR_MIXED",
                        "unreviewed":scores,"same_wire":same_wire,
                        "repeat_pair":raw[0]["pair"]==raw[2]["pair"]}
    reason={}
    for family in ("seals","inventory"):
        paired=[]
        for high in (0,1):
            label=family+"-"+str(high)
            r=by.get(label)
            raw=detail.get(label,{}).get("raw",{})
            paired.append({"label":label,"raw":raw,
                           "correct":None if raw.get("status")!="RAW_PAIR" or not r
                           or raw.get("pair")!=r.get("selected_pair") else raw["pair"]==high})
        reason[family]=paired
    executed=[r for r in by.values() if r.get("execution_started")]
    verified=[r for r in executed if r.get("status")=="COMPLETED" and r.get("read_observations_match")
              and r.get("reopened_outcome_bound") and r.get("wrong_scope_excluded")]
    ge={"executed":len(executed),"verified":len(verified),
        "distinct_path_pairs":sorted({r["selected_pair"] for r in verified}),
        "hold_unchanged":sum(bool(r.get("external_hold",{}).get("ledger_unchanged")) for r in executed)}
    return {"raw_vs_host":detail,"memory":memory,"reason":reason,"ge":ge,
            "memory_positive":all(v["status"]=="DIRECTIONAL" for v in memory.values()),
            "reason_positive":all(x["correct"] is True for rows in reason.values() for x in rows),
            "identity_I":"NOT_MEASURED","P_N":"NOT_INTERVENED"}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    args=p.parse_args()
    print(json.dumps(score(args.out),indent=2,sort_keys=True))
