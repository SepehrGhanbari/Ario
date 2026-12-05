"""v0.45-joint: new measurement protocols beyond exchange of existing views."""
from collections import defaultdict
import json
from unknown_variable_v29 import digest
from reciprocal_perspective_v44 import SCHEMA as PARENT,PARTIES,validate as validate_parent,evaluate as replay_parent,_project
from method_audit_v34 import require

SCHEMA="ARIO_208_JOINT_EPISTEMIC_INVENTION_V1"
READOUTS=("ARIO_ONLY","OTHER_ONLY","SHAM","JOINT")
MODES=("EXCHANGE","ARIO_ONLY","OTHER_ONLY","SHAM","POOLED_CONTROLS","JOINT")

def text(x):
    return type(x) is str and 0<len(x.strip())<=1000

def synthesize(parent,expected_digest,unresolved,primitives,*,budget):
    require(type(parent) is dict and type(parent.get("record")) is dict and parent["record"].get("schema")==PARENT and digest(parent["record"])==expected_digest==parent.get("sha256"),"parent mismatch")
    ids,refs=validate_parent(unresolved)
    report=replay_parent(parent,expected_digest,unresolved)
    shared=set(report["shared_unknowns"])
    require(len(shared)>=2,"no shared unresolved cases")
    # A collision in the fully shared old information, rather than simply
    # lack of training coverage, is necessary for structural invention here.
    cells=defaultdict(set)
    for r in _project(unresolved):
        ps=r["perspectives"]
        if r["id"] in shared and all(ps[n]["share"] and ps[n]["token"] is not None for n in PARTIES):
            cells[(r["context"],ps["ARIO"]["token"],ps["OTHER"]["token"])].add(r["label"])
    collisions=[list(k) for k,v in sorted(cells.items()) if v=={0,1}]
    require(collisions,"no contradiction in shared old representation")
    require(type(budget) is int and 1<=budget<=100,"bad budget")
    require(type(primitives) is list and 2<=len(primitives)<=16,"bad primitive roster")
    seen=set(); eligible=[]
    for p in primitives:
        require(type(p) is dict and set(p)=={"id","owner","kind","interface","description","source_ref","cost","harm","availability","share"},"bad primitive")
        require(all(text(p[k]) for k in ("id","interface","description","source_ref")) and p["id"] not in seen,"bad primitive identity")
        seen.add(p["id"])
        require(p["owner"] in PARTIES and p["kind"] in ("PREPARE","READ"),"bad primitive role")
        require(type(p["cost"]) is int and 1<=p["cost"]<=100 and (p["harm"] is None or type(p["harm"]) is int and p["harm"]>=0),"bad cost or harm")
        require(type(p["share"]) is bool and p["availability"] in ("DECLARED_AVAILABLE","UNKNOWN","UNAVAILABLE"),"bad declaration")
        if p["share"] and p["harm"]==0 and p["availability"]=="DECLARED_AVAILABLE":eligible.append(p)
    proposals=[]
    for a in eligible:
        for b in eligible:
            if a["kind"]!="PREPARE" or b["kind"]!="READ" or a["owner"]==b["owner"] or a["interface"]!=b["interface"] or a["source_ref"]==b["source_ref"]:continue
            cost=a["cost"]+b["cost"]
            if cost>budget:continue
            spec={"prepare":a,"read":b,"cost":cost,"interface":a["interface"],
                  "controls":list(MODES),"reference_role":"SEPARATE_DECLARED_LABEL"}
            proposals.append({"id":digest(spec),"spec":spec})
    proposals.sort(key=lambda p:(p["spec"]["cost"],p["id"]))
    rec={"schema":SCHEMA,"parent_sha256":expected_digest,"query":parent["record"]["query"],
         "parent_report":report,"old_collisions":collisions,"budget":budget,"proposals":proposals,
         "used_ids":sorted(ids|set(parent["record"]["used_ids"])),
         "used_refs":sorted(refs|set(parent["record"]["used_refs"])),
         "status":"JOINT_PROTOCOLS_PROPOSED" if proposals else "NO_ELIGIBLE_COMPOSITION",
         "action_authorized":False}
    rec=json.loads(json.dumps(rec))
    return {"record":rec,"sha256":digest(rec)}

def _check(packet,expected,schema):
    require(type(packet) is dict and type(packet.get("record")) is dict and packet["record"].get("schema")==schema and digest(packet["record"])==expected==packet.get("sha256"),"packet mismatch")

def _rows(rows,plan,proposal_id):
    require(type(rows) is list and 4<=len(rows)<=128,"bad case count")
    ids,refs=set(),set()
    for r in rows:
        require(type(r) is dict and set(r)=={"id","source_ref","proposal_id","context","old","label","readings","quality"},"bad readout")
        require(all(text(r[k]) for k in ("id","source_ref","context")) and r["id"] not in ids and r["source_ref"] not in refs,"duplicate case")
        require(r["proposal_id"]==proposal_id,"wrong protocol")
        ids.add(r["id"]);refs.add(r["source_ref"])
        require(type(r["old"]) is dict and set(r["old"])==set(PARTIES) and all(text(v) for v in r["old"].values()),"need shared old tokens")
        require([r["context"],r["old"]["ARIO"],r["old"]["OTHER"]] in plan["old_collisions"],"outside frozen unresolved signatures")
        require(type(r["label"]) is int and r["label"] in (0,1),"bad reference")
        require(type(r["readings"]) is dict and set(r["readings"])==set(READOUTS) and all(v is None or text(v) for v in r["readings"].values()),"bad control readouts")
        require(type(r["quality"]) is dict and set(r["quality"])==set(READOUTS) and all(v in ("DECLARED_USABLE","UNKNOWN","INVALID") for v in r["quality"].values()),"bad readout quality")
    require(not ids&set(plan["used_ids"]) and not refs&set(plan["used_refs"]),"reused prior case")
    return ids,refs

def _key(r,mode):
    k=(r["context"],r["old"]["ARIO"],r["old"]["OTHER"])
    if mode=="EXCHANGE":return k
    if mode=="POOLED_CONTROLS":
        ms=READOUTS[:-1]
        if any(r["quality"][m]!="DECLARED_USABLE" or r["readings"][m] is None for m in ms):return None
        return k+tuple(r["readings"][m] for m in ms)
    v=r["readings"][mode]
    return k+(v,) if v is not None and r["quality"][mode]=="DECLARED_USABLE" else None

def _fit(rows,mode):
    cells=defaultdict(set)
    for r in rows:
        k=_key(r,mode)
        if k is not None:cells[k].add(r["label"])
    return {k:next(iter(v)) for k,v in cells.items() if len(v)==1}

def calibrate(plan,expected_digest,proposal_id,training):
    _check(plan,expected_digest,SCHEMA)
    p=plan["record"]
    require(any(x["id"]==proposal_id for x in p["proposals"]),"unknown proposal")
    ids,refs=_rows(training,p,proposal_id)
    r={"schema":SCHEMA+"_CALIBRATION","plan_sha256":expected_digest,"proposal_id":proposal_id,
       "training":training,"old_collisions":p["old_collisions"],"used_ids":sorted(ids|set(p["used_ids"])),"used_refs":sorted(refs|set(p["used_refs"])),
       "action_authorized":False}
    r=json.loads(json.dumps(r))
    return {"record":r,"sha256":digest(r)}

def evaluate(calibration,expected_digest,holdout):
    _check(calibration,expected_digest,SCHEMA+"_CALIBRATION")
    p=calibration["record"]
    _rows(holdout,p,p["proposal_id"])
    scores=[]
    for mode in MODES:
        table=_fit(p["training"],mode)
        preds=[table.get(_key(r,mode)) for r in holdout]
        scores.append({"mode":mode,"correct":sum(x is not None and x==r["label"] for x,r in zip(preds,holdout)),
                       "wrong":sum(x is not None and x!=r["label"] for x,r in zip(preds,holdout)),
                       "abstained":sum(x is None for x in preds),
                       "predictions":[{"id":r["id"],"prediction":x,"reference":r["label"]} for x,r in zip(preds,holdout)]})
    joint=scores[-1]
    # Require new empirical distinction within an old equivalence class on
    # fresh cases; greater aggregate accuracy alone is not sufficient.
    cells=defaultdict(list)
    for r,x in zip(holdout,joint["predictions"]):cells[_key(r,"EXCHANGE")].append((r,x))
    witnesses=[]
    for k,rs in sorted(cells.items()):
        if {r["label"] for r,x in rs}=={0,1} and all(x["prediction"]==r["label"] for r,x in rs):
            witnesses.append({"old_signature":list(k),"case_ids":[r["id"] for r,x in rs]})
    complete_controls=all(r["quality"][m]=="DECLARED_USABLE" and r["readings"][m] is not None for r in holdout+p["training"] for m in READOUTS)
    # Every control gets the full old information and its own new readout.
    # A winning control (including all pooled standalone/sham readings)
    # defeats the claim of indispensability.
    gain=complete_controls and bool(witnesses) and joint["wrong"]==0 and joint["abstained"]==0 and all(joint["correct"]>x["correct"] for x in scores[:-1])
    status=("JOINT_PROTOCOL_REFUTED" if joint["wrong"] else
            "INCOMPLETE_CONTROL_EVIDENCE" if not complete_controls else
            "JOINT_EPISTEMIC_GAIN_ON_DECLARED_CASES" if gain else "NO_DEMONSTRATED_JOINT_INVENTION")
    return {"status":status,"calibration_sha256":expected_digest,"holdout_sha256":digest(holdout),
            "scores":scores,"old_equivalence_class_witnesses":witnesses,
            "evidence_status":"DECLARED_NOT_AUTHENTICATED","causal_status":"NOT_ESTABLISHED",
            "adoption_authorized":False,"action_authorized":False}
