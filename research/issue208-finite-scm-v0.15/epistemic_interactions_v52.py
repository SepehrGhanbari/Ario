"""Bounded interaction laws over v0.51 axes; no runtime adoption."""
from collections import defaultdict
from itertools import product
import json
from epistemic_dimensions_v51 import AXES, SCHEMA as PARENT, axis, rows_check, score
from unknown_geography_v48 import check
from method_audit_v34 import require
from unknown_variable_v29 import digest

SCHEMA="ARIO_208_AXIS_INTERACTIONS_V1"
GRID=tuple(product((0,1),repeat=2))
RULES={"AND":(0,0,0,1),"OR":(0,1,1,1),"XOR":(0,1,1,0),"XNOR":(1,0,0,1),
       "NAND":(1,1,1,0),"NOR":(1,0,0,0),"A_AND_NOT_B":(0,0,1,0),
       "NOT_A_AND_B":(0,1,0,0),"A_IMPLIES_B":(1,1,0,1),"B_IMPLIES_A":(1,0,1,1)}

def coords(row,axes):
    if row["quality"]!="DECLARED_USABLE" or None in row["trace"]:return None
    return tuple(axis(row["trace"],a) for a in axes)

def complete(rows,axes):
    cells=defaultdict(set)
    for row in rows:
        c=coords(row,axes)
        if c is not None:cells[row["domain"]].add(c)
    return all(cells[d]==set(GRID) for d in {r["domain"] for r in rows})

def measure(rows,predictor):
    pred=[predictor(r) for r in rows]
    return {"correct":sum(p is not None and p==r["label"] for p,r in zip(pred,rows)),
            "wrong":sum(p is not None and p!=r["label"] for p,r in zip(pred,rows)),
            "abstained":sum(p is None for p in pred)}

def predict(row,axes,rule):
    c=coords(row,axes)
    return None if c is None else RULES[rule][GRID.index(c)]

def freeze(parent,parent_digest,axes,training):
    check(parent,parent_digest,PARENT)
    p=parent["record"]
    require(p["status"]=="AXIS_CANDIDATES_PROPOSED","no parent axis discovery")
    require(type(axes) is list and len(axes)==2 and all(a in AXES for a in axes)
            and len(set(axes))==2,"bad axes")
    require(bool(set(axes)&set(p["survivors"])),"need at least one parent candidate")
    ids,refs=rows_check(training,p["domains"],p["used_ids"],p["used_refs"])
    domains=sorted({r["domain"] for r in training})
    require(len(domains)>=2 and set(domains)<=set(p["source_domains"]),"need parent source domains")
    require(all(coords(r,axes) is not None for r in training),"incomplete source evidence")
    require(complete(training,axes),"need full factorial source coverage per domain")
    results={n:measure(training,lambda r,n=n:predict(r,axes,n)) for n in RULES}
    survivors=sorted(n for n,x in results.items() if x["correct"]==len(training))
    rec={"schema":SCHEMA,"parent_sha256":parent_digest,"axes":axes,"training":training,
         "source_domains":domains,"used_ids":sorted(ids|set(p["used_ids"])),
         "used_refs":sorted(refs|set(p["used_refs"])),"candidates":results,"survivors":survivors,
         "status":"INTERACTION_FROZEN" if survivors else "NO_LAW_IN_GRAMMAR",
         "action_authorized":False}
    rec=json.loads(json.dumps(rec))
    return {"record":rec,"sha256":digest(rec)}

def evaluate(parent,parent_digest,plan,plan_digest,holdout):
    check(plan,plan_digest,SCHEMA)
    p=plan["record"]
    require(freeze(parent,parent_digest,p["axes"],p["training"])==plan,"plan replay mismatch")
    rows_check(holdout,parent["record"]["domains"],p["used_ids"],p["used_refs"])
    require(not {r["domain"] for r in holdout}&set(parent["record"]["source_domains"]),
            "need reserved target domains")
    axes,train=p["axes"],p["training"]
    baselines={n:score(holdout,train,n) for n in ("OLD","UNORDERED_COUNTS",*AXES)}
    groups=defaultdict(set)
    for r in train:groups[coords(r,axes)].add(r["label"])
    table={k:next(iter(v)) for k,v in groups.items() if len(v)==1}
    pooled=measure(holdout,lambda r:table.get(coords(r,axes)))
    full=complete(holdout,axes)
    results={n:measure(holdout,lambda r,n=n:predict(r,axes,n)) for n in p["survivors"]}
    best=max(x["correct"] for x in baselines.values())
    supported=sorted(n for n,x in results.items() if full and x["correct"]==len(holdout) and x["correct"]>best)
    return {"plan_sha256":plan_digest,"holdout_sha256":digest(holdout),"results":results,
            "baselines":baselines,"pair_lookup":pooled,"full_target_grid":full,"supported":supported,
            "status":"COMPOSITION_TRANSFER_SUPPORTED" if supported else "COMPOSITION_NOT_SUPPORTED",
            "beats_pair_lookup":any(results[n]["correct"]>pooled["correct"] for n in supported),
            "scope":"DECLARED_BOOLEAN_GRAMMAR_ONLY","independence":"NOT_ESTABLISHED",
            "causality":"NOT_ESTABLISHED","adoption_authorized":False,"action_authorized":False}
