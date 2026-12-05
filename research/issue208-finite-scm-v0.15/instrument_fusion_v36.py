"""v0.36: bounded instrument competition and compositional measurement.
Research only; learns a joint categorical readout, not a new physical sensor.
"""
from itertools import combinations
import json
from unknown_variable_v29 import digest
from concept_proposal_v31 import SCHEMA
from method_audit_v34 import require

VERSION = "ARIO_208_INSTRUMENT_FUSION_V1"

def _text(x):
    return type(x) is str and 0 < len(x.strip()) <= 2000

def _rows(rows, names):
    require(type(rows) is list and 4 <= len(rows) <= 256, "bad row count")
    ids, refs = set(), set()
    for r in rows:
        require(type(r) is dict and set(r)=={"id","source_ref","label","readings"}, "bad row")
        require(_text(r["id"]) and _text(r["source_ref"]) and r["id"] not in ids and r["source_ref"] not in refs, "duplicate or missing case")
        ids.add(r["id"]); refs.add(r["source_ref"])
        require(type(r["label"]) is int and r["label"] in (0,1), "bad reference label")
        require(type(r["readings"]) is dict and set(r["readings"])==set(names), "unmatched instrument roster")
        require(all(v is None or _text(v) for v in r["readings"].values()), "bad reading")
    return ids, refs

def _key(row, names):
    values=tuple(row["readings"][n] for n in names)
    return None if None in values else values

def _fit(rows, names):
    seen={}
    for r in rows:
        k=_key(r,names)
        if k is not None: seen.setdefault(k,set()).add(r["label"])
    # Conflicting or unseen patterns abstain; no forced majority.
    return {k:next(iter(v)) for k,v in seen.items() if len(v)==1}

def _predict(table,row,names):
    return table.get(_key(row,names))

def _score(rows,predictions):
    return {"correct":sum(p is not None and p==r["label"] for r,p in zip(rows,predictions)),
            "wrong":sum(p is not None and p!=r["label"] for r,p in zip(rows,predictions)),
            "abstained":sum(p is None for p in predictions)}

def _loo(rows,names):
    return _score(rows,[_predict(_fit(rows[:i]+rows[i+1:],names),r,names)
                        for i,r in enumerate(rows)])

def freeze_competition(plan, expected_digest, instruments, training, *, budget):
    require(type(plan) is dict and type(plan.get("record")) is dict and
            plan["record"].get("schema")==SCHEMA and
            digest(plan["record"])==expected_digest==plan.get("sha256"),"concept plan mismatch")
    require(type(budget) is int and 1<=budget<=100,"bad budget")
    require(type(instruments) is list and 2<=len(instruments)<=8,"bad instrument count")
    by={}
    for x in instruments:
        require(type(x) is dict and set(x)=={"id","definition","cost","calibration","harm"},"bad instrument")
        require(_text(x["id"]) and _text(x["definition"]) and x["id"] not in by,"duplicate instrument")
        require(type(x["cost"]) is int and 1<=x["cost"]<=100,"bad cost")
        require(x["calibration"] in ("DECLARED_PASS","FAIL","UNKNOWN"),"bad calibration")
        require(x["harm"] is None or type(x["harm"]) is int and x["harm"]>=0,"bad harm")
        by[x["id"]]=x
    names=sorted(by)
    ids,refs=_rows(training,names)
    require(not ids & set(plan["record"]["prior_v29"]["record"]["training_ids"]),"reused concept training ID")
    eligible=[n for n in names if by[n]["calibration"]=="DECLARED_PASS" and by[n]["harm"]==0 and by[n]["cost"]<=budget]
    singles=[(n,) for n in eligible]
    pairs=[p for p in combinations(eligible,2) if sum(by[n]["cost"] for n in p)<=budget]
    # Include no-instrument control: constant prediction only if reference labels agree.
    candidates=[()]+singles+pairs
    scores=[{"instruments":list(p),"cost":sum(by[n]["cost"] for n in p),
             "training_loo":_loo(training,p)} for p in candidates]
    ranked=sorted((s for s in scores if len(s["instruments"])==2),
                  key=lambda s:(s["training_loo"]["wrong"],-s["training_loo"]["correct"],s["cost"],s["instruments"]))
    rec={"schema":VERSION,"concept_plan_sha256":expected_digest,"budget":budget,
         "instruments":instruments,"training":training,"training_ids":sorted(ids),
         "training_refs":sorted(refs),"concept_training_ids":plan["record"]["prior_v29"]["record"]["training_ids"],
         "candidates":scores,"selected_pair":ranked[0]["instruments"] if ranked else None,
         "selection":"TRAINING_ONLY_LEAVE_ONE_OUT","action_authorized":False}
    rec=json.loads(json.dumps(rec))
    return {"record":rec,"sha256":digest(rec)}

def evaluate_competition(frozen, expected_digest, holdout):
    require(type(frozen) is dict and type(frozen.get("record")) is dict and
            frozen["record"].get("schema")==VERSION and
            digest(frozen["record"])==expected_digest==frozen.get("sha256"),"competition mismatch")
    r=frozen["record"]; names=sorted(x["id"] for x in r["instruments"])
    ids,refs=_rows(holdout,names)
    require(not ids & (set(r["training_ids"])|set(r["concept_training_ids"])) and
            not refs & set(r["training_refs"]),"reused reference case")
    results=[]
    for c in r["candidates"]:
        ns=c["instruments"]
        table=_fit(r["training"],ns)
        predictions=[_predict(table,row,ns) for row in holdout]
        results.append({"instruments":ns,"cost":c["cost"],**_score(holdout,predictions),
                        "predictions":[{"id":row["id"],"reference_label":row["label"],"prediction":p}
                                       for row,p in zip(holdout,predictions)]})
    pair=r["selected_pair"]
    chosen=next((x for x in results if x["instruments"]==pair),None)
    baselines=[x for x in results if len(x["instruments"])<=1]
    # Require no errors and strictly more correct cases than every simpler
    # competitor; no claiming improvement merely from increased complexity.
    if chosen is None: status="NO_AFFORDABLE_PAIR"
    elif chosen["wrong"]: status="COMPOSITE_REFUTED_ON_HOLDOUT"
    elif all(chosen["correct"]>x["correct"] for x in baselines):
        status="COMPLEMENTARITY_SUPPORTED_ON_DECLARED_HOLDOUT"
    else: status="NO_DEMONSTRATED_COMPLEMENTARITY"
    return {"status":status,"plan_sha256":expected_digest,"holdout_sha256":digest(holdout),
            "selected_pair":pair,"results":results,"evidence_status":"DECLARED_NOT_AUTHENTICATED",
            "causal_status":"NOT_ESTABLISHED","action_authorized":False,"adoption_authorized":False}
