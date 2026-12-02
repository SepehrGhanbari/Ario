"""v0.44-perspective: reciprocal learning from separately declared viewpoints."""
from collections import defaultdict
import json
from unknown_variable_v29 import digest
from plural_frames_v43 import SCHEMA as PARENT
from method_audit_v34 import require

SCHEMA="ARIO_208_RECIPROCAL_PERSPECTIVE_V1"
PARTIES=("ARIO","OTHER")

def text(x):
    return type(x) is str and 0<len(x.strip())<=1000

def validate(rows):
    require(type(rows) is list and 4<=len(rows)<=128,"bad case count")
    ids,refs=set(),set()
    for r in rows:
        require(type(r) is dict and set(r)=={"id","source_ref","context","label","perspectives"},"bad case")
        require(all(text(r[k]) for k in ("id","source_ref","context")) and r["id"] not in ids and r["source_ref"] not in refs,"duplicate or missing case")
        ids.add(r["id"]);refs.add(r["source_ref"])
        require(type(r["label"]) is int and r["label"] in (0,1),"bad reference label")
        ps=r["perspectives"]
        require(type(ps) is dict and set(ps)==set(PARTIES),"bad perspective roster")
        for p in ps.values():
            require(type(p) is dict and set(p)=={"token","claim","basis","share"},"bad perspective")
            require(p["token"] is None or text(p["token"]),"bad token")
            require(p["claim"] is None or type(p["claim"]) is int and p["claim"] in (0,1),"bad claim")
            require(text(p["basis"]),"missing declared basis")
            require(type(p["share"]) is bool,"bad sharing flag")
    return ids,refs

def key(row,recipient,exchange):
    other=next(p for p in PARTIES if p!=recipient)
    local=row["perspectives"][recipient]["token"]
    peer=row["perspectives"][other]
    if local is None: return None
    if exchange:
        if peer["share"] is not True or peer["token"] is None: return None
        return (row["context"],local,peer["token"])
    return (row["context"],local)

def fit(rows,recipient,exchange):
    cells=defaultdict(set)
    for r in rows:
        k=key(r,recipient,exchange)
        if k is not None: cells[k].add(r["label"])
    return {k:next(iter(v)) for k,v in cells.items() if len(v)==1}

def predict(row,recipient,local,joint,exchange):
    a=local.get(key(row,recipient,False))
    if not exchange: return a
    b=joint.get(key(row,recipient,True))
    # Keep the local baseline when new evidence is absent. A disagreement
    # between a resolved local and joint inference is not resolved by force.
    if a is not None and b is not None and a!=b: return None
    return b if b is not None else a

def score(rows,preds):
    return {"correct":sum(p is not None and p==r["label"] for r,p in zip(rows,preds)),
            "wrong":sum(p is not None and p!=r["label"] for r,p in zip(rows,preds)),
            "abstained":sum(p is None for p in preds)}

def _project(rows):
    # Only store exchangeable tokens, claims and reasons in the common packet.
    # This shared research evaluator does not model private local inference.
    return [{"id":r["id"],"source_ref":r["source_ref"],"context":r["context"],
             "label":r["label"],"perspectives":{
                 n:(p if p["share"] else {"token":None,"claim":None,"basis":"WITHHELD","share":False})
                 for n,p in r["perspectives"].items()}} for r in rows]

def freeze(parent,expected_digest,training):
    require(type(parent) is dict and type(parent.get("record")) is dict and parent["record"].get("schema")==PARENT and digest(parent["record"])==expected_digest==parent.get("sha256"),"parent mismatch")
    ids,refs=validate(training)
    require(not ids&set(parent["record"]["used_ids"]) and not refs&set(parent["record"]["used_refs"]),"reused prior case")
    # Common analysis uses only explicitly shareable evidence for BOTH sides.
    # This is not a private local agent evaluator or a confidentiality boundary.
    public=_project(training)
    rec={"schema":SCHEMA,"parent_sha256":expected_digest,"query":parent["record"]["query"],
         "training":public,"used_ids":sorted(ids|set(parent["record"]["used_ids"])),
         "used_refs":sorted(refs|set(parent["record"]["used_refs"])),
         "action_authorized":False}
    rec=json.loads(json.dumps(rec))
    return {"record":rec,"sha256":digest(rec)}

def evaluate(plan,expected_digest,holdout):
    require(type(plan) is dict and type(plan.get("record")) is dict and plan["record"].get("schema")==SCHEMA and digest(plan["record"])==expected_digest==plan.get("sha256"),"plan mismatch")
    r=plan["record"];ids,refs=validate(holdout)
    require(not ids&set(r["used_ids"]) and not refs&set(r["used_refs"]),"reused evaluation case")
    public=_project(holdout)
    result={}; both_unknown=[]; shared_failures=[]; disagreements=[]; strengths={n:[] for n in PARTIES}
    for party in PARTIES:
        local=fit(r["training"],party,False);joint=fit(r["training"],party,True)
        before=[predict(x,party,local,joint,False) for x in public]
        after=[predict(x,party,local,joint,True) for x in public]
        gains=[x["id"] for x,b,a in zip(public,before,after) if b!=x["label"] and a==x["label"]]
        regressions=[x["id"] for x,b,a in zip(public,before,after) if b==x["label"] and a!=x["label"]]
        bscore,ascore=score(public,before),score(public,after)
        result[party]={"before":bscore,"after":ascore,"gains":gains,"regressions":regressions,
                       "supported_gain":bool(gains) and not regressions and ascore["wrong"]<=bscore["wrong"],
                       "predictions":[{"id":x["id"],"before":b,"after":a} for x,b,a in zip(public,before,after)]}
    for i,x in enumerate(public):
        a,b=(result[n]["predictions"][i] for n in PARTIES)
        if a["after"] is None and b["after"] is None: both_unknown.append(x["id"])
        if a["after"]!=x["label"] and b["after"]!=x["label"]: shared_failures.append(x["id"])
        for n,own,peer in (("ARIO",a,b),("OTHER",b,a)):
            if own["before"]==x["label"] and peer["before"]!=x["label"]:
                strengths[n].append({"id":x["id"],"context":x["context"],"declared_basis":x["perspectives"][n]["basis"]})
        ps=x["perspectives"]
        claims={n:p["claim"] for n,p in ps.items() if p["claim"] is not None}
        if len(set(claims.values()))>1:
            disagreements.append({"id":x["id"],"claims":claims,"declared_bases":{n:ps[n]["basis"] for n in claims}})
    gains=sum(result[n]["supported_gain"] for n in PARTIES)
    status="RECIPROCAL_GAIN_ON_DECLARED_CASES" if gains==2 else "ONE_WAY_GAIN_ON_DECLARED_CASES" if gains==1 else "NO_DEMONSTRATED_RECIPROCAL_GAIN"
    return {"status":status,"plan_sha256":expected_digest,"public_holdout_sha256":digest(public),
            "participants":result,"comparative_strengths":strengths,"shared_unknowns":both_unknown,
            "shared_unresolved_or_wrong":shared_failures,"disagreements":disagreements,
            "perspective_basis_status":"SELF_DECLARED_NOT_VERIFIED",
            "independence":"NOT_ESTABLISHED","adoption_authorized":False,"action_authorized":False}
