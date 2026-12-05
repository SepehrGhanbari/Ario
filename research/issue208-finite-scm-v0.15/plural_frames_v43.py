"""v0.43: plural epistemic frames, lossy translation and joint inference."""
from itertools import combinations, permutations
from collections import defaultdict
import json
from unknown_variable_v29 import digest
from frame_revision_v40 import SCHEMA as PARENT
from method_audit_v34 import require

SCHEMA="ARIO_208_PLURAL_FRAMES_V1"
VIEWS=("CAUSAL","SEMANTIC","STRUCTURAL","TEMPORAL")

def text(x):
    return type(x) is str and 0<len(x.strip())<=300

def validate(rows):
    require(type(rows) is list and 4<=len(rows)<=128,"bad cases")
    ids,refs=set(),set()
    for r in rows:
        require(type(r) is dict and set(r)=={"id","source_ref","views","claims","label"},"bad row")
        require(text(r["id"]) and text(r["source_ref"]) and r["id"] not in ids and r["source_ref"] not in refs,"duplicate or missing case")
        ids.add(r["id"]);refs.add(r["source_ref"])
        require(type(r["views"]) is dict and set(r["views"])==set(VIEWS) and all(x is None or text(x) for x in r["views"].values()),"bad view roster")
        require(type(r["claims"]) is dict and set(r["claims"])==set(VIEWS) and all(x is None or type(x) is int and x in (0,1) for x in r["claims"].values()),"bad claims")
        require(type(r["label"]) is int and r["label"] in (0,1),"bad reference label")
    return ids,refs

def translations(rows):
    out=[]
    for a,b in permutations(VIEWS,2):
        table=defaultdict(set)
        for r in rows:
            x,y=r["views"][a],r["views"][b]
            if x is not None and y is not None: table[x].add(y)
        out.append({"from":a,"to":b,"mapping":{x:sorted(v) for x,v in sorted(table.items())}})
    return out

def key(row,views):
    x=tuple(row["views"][v] for v in views)
    return None if None in x else x

def fit(rows,views):
    table=defaultdict(set)
    for r in rows:
        k=key(r,views)
        if k is not None: table[k].add(r["label"])
    return {k:next(iter(v)) for k,v in table.items() if len(v)==1}

def freeze(parent,expected_digest,training,*,query,definitions):
    require(type(parent) is dict and type(parent.get("record")) is dict and parent["record"].get("schema")==PARENT and digest(parent["record"])==expected_digest==parent.get("sha256"),"parent mismatch")
    require(text(query),"missing common query")
    require(type(definitions) is dict and set(definitions)==set(VIEWS) and all(text(x) for x in definitions.values()),"missing view semantics")
    ids,refs=validate(training)
    require(not ids&set(parent["record"]["used_ids"]) and not refs&set(parent["record"]["used_refs"]),"reused prior case")
    rec={"schema":SCHEMA,"parent_sha256":expected_digest,"query":query,"definitions":definitions,
         "training":training,"translations":translations(training),
         "used_ids":sorted(ids|set(parent["record"]["used_ids"])),
         "used_refs":sorted(refs|set(parent["record"]["used_refs"])),
         "action_authorized":False}
    rec=json.loads(json.dumps(rec))
    return {"record":rec,"sha256":digest(rec)}

def evaluate(plan,expected_digest,holdout):
    require(type(plan) is dict and type(plan.get("record")) is dict and plan["record"].get("schema")==SCHEMA and digest(plan["record"])==expected_digest==plan.get("sha256"),"plan mismatch")
    p=plan["record"];ids,refs=validate(holdout)
    require(not ids&set(p["used_ids"]) and not refs&set(p["used_refs"]),"reused reference case")
    translation_checks=[]; conflicts=[]
    for r in holdout:
        for t in p["translations"]:
            a,b=t["from"],t["to"]
            x,y=r["views"][a],r["views"][b]
            candidates=t["mapping"].get(x,[]) if x is not None else []
            status=("UNKNOWN_SOURCE_OR_TARGET" if x is None or y is None else
                    "UNSEEN_SOURCE" if not candidates else
                    "TRANSLATION_CONTRADICTED" if y not in candidates else
                    "AMBIGUOUS_TRANSLATION" if len(candidates)>1 else "EXACT_ON_DECLARED_CASE")
            translation_checks.append({"id":r["id"],"from":a,"to":b,"source":x,"observed_target":y,
                                       "possible_targets":candidates,"status":status})
        asserted={k:v for k,v in r["claims"].items() if v is not None}
        if len(set(asserted.values()))>1:
            conflicts.append({"id":r["id"],"query":p["query"],"claims":asserted,"status":"DECLARED_COMMON_QUERY_CONFLICT"})
    scores=[]
    for n in range(len(VIEWS)+1):
        for views in combinations(VIEWS,n):
            table=fit(p["training"],views)
            preds=[table.get(key(r,views)) for r in holdout]
            scores.append({"views":list(views),"correct":sum(x is not None and x==r["label"] for x,r in zip(preds,holdout)),
                           "wrong":sum(x is not None and x!=r["label"] for x,r in zip(preds,holdout)),
                           "abstained":sum(x is None for x in preds),
                           "predictions":[{"id":r["id"],"prediction":x,"reference":r["label"]} for x,r in zip(preds,holdout)]})
    joint=scores[-1]
    supported=(joint["wrong"]==0 and joint["abstained"]==0 and all(joint["correct"]>s["correct"] for s in scores[:-1]))
    status=("JOINT_FRAME_REFUTED_ON_HOLDOUT" if joint["wrong"] else
            "PLURAL_GAIN_SUPPORTED_ON_DECLARED_HOLDOUT" if supported else "NO_DEMONSTRATED_FULL_PLURAL_GAIN")
    return {"status":status,"plan_sha256":expected_digest,"holdout_sha256":digest(holdout),"query":p["query"],
            "translations":translation_checks,"conflicts":conflicts,"scores":scores,
            "semantic_equivalence":"NOT_ESTABLISHED","evidence_status":"DECLARED_NOT_AUTHENTICATED",
            "causal_status":"NOT_ESTABLISHED","adoption_authorized":False,"action_authorized":False}
