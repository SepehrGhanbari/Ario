"""v0.40: structural representation revision from repeated contradictions.
Bounded graph grammar; not unrestricted ontology invention.
"""
import json
from collections import defaultdict
from unknown_variable_v29 import digest
from blind_spot_v38 import SCHEMA as BLIND_SCHEMA
from method_audit_v34 import require

SCHEMA="ARIO_208_FRAME_REVISION_V1"
FRAMES=("INVENTORY","DIRECTED_PATH","RECIPROCITY","DIRECTED_CYCLE")

def _text(x):
    return type(x) is str and 0<len(x.strip())<=200

def validate(rows):
    require(type(rows) is list and 4<=len(rows)<=128,"bad case count")
    ids,refs=set(),set()
    for r in rows:
        require(type(r) is dict and set(r)=={"id","source_ref","context","nodes","edges","source","target","label"},"bad case")
        require(all(_text(r[k]) for k in ("id","source_ref","context","source","target")),"bad case identifiers")
        require(r["id"] not in ids and r["source_ref"] not in refs,"duplicate case")
        ids.add(r["id"]);refs.add(r["source_ref"])
        nodes=r["nodes"]
        require(type(nodes) is list and 2<=len(nodes)<=16 and all(_text(x) for x in nodes) and len(set(nodes))==len(nodes),"bad nodes")
        require(r["source"] in nodes and r["target"] in nodes and r["source"]!=r["target"],"bad endpoints")
        edges=r["edges"]
        require(type(edges) is list and len(edges)<=64 and all(type(e) is list and len(e)==2 and all(type(x) is str and x in nodes for x in e) for e in edges),"bad edges")
        require(len(set(map(tuple,edges)))==len(edges),"duplicate edge")
        require(type(r["label"]) is int and r["label"] in (0,1),"bad label")
    return ids,refs

def reach(edges,start):
    seen=set(); todo=[b for a,b in edges if a==start]
    while todo:
        n=todo.pop()
        if n in seen: continue
        seen.add(n);todo.extend(b for a,b in edges if a==n)
    return seen

def represent(r,frame):
    edges=set(map(tuple,r["edges"]))
    inventory=(r["context"],len(r["nodes"]),len(edges))
    if frame=="INVENTORY": return inventory
    if frame=="DIRECTED_PATH": extra=r["target"] in reach(edges,r["source"])
    elif frame=="RECIPROCITY": extra=any(a!=b and (b,a) in edges for a,b in edges)
    elif frame=="DIRECTED_CYCLE": extra=any(n in reach(edges,n) for n in r["nodes"])
    else: raise ValueError("unknown frame")
    return inventory+(extra,)

def fit(rows,frame):
    groups=defaultdict(set)
    for r in rows: groups[represent(r,frame)].add(r["label"])
    return {k:next(iter(v)) for k,v in groups.items() if len(v)==1}

def collisions(rows,frame):
    groups=defaultdict(list)
    for r in rows: groups[represent(r,frame)].append(r)
    return [{"representation":list(k),"case_ids":[r["id"] for r in rs],
             "context":rs[0]["context"]} for k,rs in sorted(groups.items())
            if {r["label"] for r in rs}=={0,1}]

def score(rows,frame,training):
    table=fit(training,frame)
    predictions=[table.get(represent(r,frame)) for r in rows]
    return {"correct":sum(p is not None and p==r["label"] for p,r in zip(predictions,rows)),
            "wrong":sum(p is not None and p!=r["label"] for p,r in zip(predictions,rows)),
            "abstained":sum(p is None for p in predictions),
            "predictions":[{"id":r["id"],"prediction":p,"label":r["label"]} for p,r in zip(predictions,rows)]}

def freeze(blind,expected_digest,training):
    require(type(blind) is dict and type(blind.get("record")) is dict and blind["record"].get("schema")==BLIND_SCHEMA and digest(blind["record"])==expected_digest==blind.get("sha256"),"blind audit mismatch")
    ids,refs=validate(training)
    previous=blind["record"]
    require(not ids&set(previous["used_ids"]) and not refs&set(previous["used_refs"]),"reused prior case")
    old=collisions(training,"INVENTORY")
    repeated=len({c["context"] for c in old})>=2
    candidates=[]
    if repeated:
        for frame in FRAMES[1:]:
            c=collisions(training,frame)
            loo=[fit(training[:i]+training[i+1:],frame).get(represent(r,frame)) for i,r in enumerate(training)]
            wrong=sum(p is not None and p!=r["label"] for p,r in zip(loo,training))
            correct=sum(p is not None and p==r["label"] for p,r in zip(loo,training))
            candidates.append({"frame":frame,"collisions":c,"loo_correct":correct,"loo_wrong":wrong})
    survivors=[c["frame"] for c in candidates if not c["collisions"] and c["loo_wrong"]==0 and c["loo_correct"]==len(training)]
    status=("NO_REPEATED_STRUCTURAL_CONTRADICTION" if not repeated else
            "NO_SUPPORTED_EXPANSION_IN_DECLARED_GRAMMAR" if not survivors else
            "COMPETING_FRAME_EXPANSIONS" if len(survivors)>1 else "CANDIDATE_FRAME_EXPANSION")
    rec={"schema":SCHEMA,"blind_audit_sha256":expected_digest,"training":training,
         "used_ids":sorted(ids|set(previous["used_ids"])),"used_refs":sorted(refs|set(previous["used_refs"])),
         "old_collisions":old,"candidates":candidates,"survivors":survivors,"status":status,
         "cause":"NOT_ESTABLISHED","action_authorized":False}
    rec=json.loads(json.dumps(rec))
    return {"record":rec,"sha256":digest(rec)}

def evaluate(plan,expected_digest,holdout):
    require(type(plan) is dict and type(plan.get("record")) is dict and plan["record"].get("schema")==SCHEMA and digest(plan["record"])==expected_digest==plan.get("sha256"),"frame plan mismatch")
    r=plan["record"];ids,refs=validate(holdout)
    require(not ids&set(r["used_ids"]) and not refs&set(r["used_refs"]),"reused reference case")
    old=score(holdout,"INVENTORY",r["training"])
    results=[{"frame":f,**score(holdout,f,r["training"])} for f in r["survivors"]]
    supported=[x["frame"] for x in results if x["wrong"]==0 and x["abstained"]==0 and x["correct"]>old["correct"]]
    status=("NO_FROZEN_EXPANSION" if not results else "EXPANSIONS_NOT_SUPPORTED_ON_HOLDOUT" if not supported else
            "MULTIPLE_EXPANSIONS_SUPPORTED_ON_HOLDOUT" if len(supported)>1 else "EXPANSION_SUPPORTED_ON_DECLARED_HOLDOUT")
    return {"status":status,"plan_sha256":expected_digest,"holdout_sha256":digest(holdout),"old_frame":old,
            "results":results,"supported":supported,"cause":"NOT_ESTABLISHED",
            "evidence_status":"DECLARED_NOT_AUTHENTICATED","adoption_authorized":False,"action_authorized":False}
