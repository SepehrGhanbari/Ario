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


def audit_limits(plan,ph,calibration,ch,holdout,lineage):
    """Audit residual joint ambiguity and declared provenance, without a truth vote.

    The plan is digest-bound; the calibration is replayed against it.
    Reference labels and dependency graph are supplied, not authenticated.
    """
    from blind_spot_v38 import _closure,_names
    _check(plan,ph,SCHEMA)
    _check(calibration,ch,SCHEMA+"_CALIBRATION")
    c=calibration["record"]
    require(calibrate(plan,ph,c["proposal_id"],c["training"])==calibration,"calibration replay mismatch")
    result=evaluate(calibration,ch,holdout)
    require(type(lineage) is dict and set(lineage)=={"graph","bindings","coverage"},"bad lineage")
    graph=lineage["graph"];bindings=lineage["bindings"]
    require(type(graph) is dict and 1<=len(graph)<=128 and all(text(k) and _names(v) for k,v in graph.items()),"bad graph")
    require(all(set(v)<=set(graph) for v in graph.values()),"unknown dependency")
    for n in graph:require(n not in _closure(graph[n],graph),"cyclic lineage")
    names=set(READOUTS)|{"EXCHANGE","REFERENCE"}
    require(type(bindings) is dict and set(bindings)==names and all(_names(v) and v for v in bindings.values()),"bad bindings")
    require(lineage["coverage"] in ("DECLARED_COMPLETE","UNKNOWN","INCOMPLETE"),"bad lineage coverage")
    paths={n:_closure(v,graph) for n,v in bindings.items()}
    paths["POOLED_CONTROLS"]=set.union(*(paths[n] for n in ("EXCHANGE",*READOUTS[:-1])))
    # All modes use the exchange signature; do not omit that ancestry.
    for n in READOUTS:paths[n]|=paths["EXCHANGE"]
    overlap={n:sorted(paths[n]&paths["REFERENCE"]) for n in MODES}
    train=defaultdict(set);fresh=defaultdict(set)
    for row in c["training"]:
        k=_key(row,"JOINT")
        if k is not None:train[k].add(row["label"])
    for row in holdout:
        k=_key(row,"JOINT")
        if k is not None:fresh[k].add(row["label"])
    predictions={x["mode"]:{z["id"]:z["prediction"] for z in x["predictions"]} for x in result["scores"]}
    rows=[]
    for row in holdout:
        k=_key(row,"JOINT");y=predictions["JOINT"][row["id"]]
        prior=train.get(k,set());now=fresh.get(k,set())
        status=("JOINT_READOUT_UNUSABLE" if k is None else
                "JOINT_REFERENCE_COLLISION" if len(now)>1 else
                "CALIBRATION_COLLISION" if len(prior)>1 else
                "UNSEEN_JOINT_SIGNATURE" if not prior else
                "JOINT_REFERENCE_DISAGREEMENT" if y!=row["label"] else "REFERENCE_MATCH")
        rows.append({"id":row["id"],"reference":row["label"],"predictions":{m:predictions[m][row["id"]] for m in MODES},
            "status":status,"calibration_labels":sorted(prior),"fresh_labels":sorted(now)})
    status=("DECLARED_JOINT_REFERENCE_COLLISION" if any(x["status"]=="JOINT_REFERENCE_COLLISION" for x in rows) else
            "JOINT_LIMIT_OR_CONFLICT_RETAINED" if any(x["status"]!="REFERENCE_MATCH" for x in rows) else
            "REFERENCE_DEPENDENCY_REVIEW" if overlap["JOINT"] else
            "DECLARED_LINEAGE_COVERAGE_UNRESOLVED" if lineage["coverage"]!="DECLARED_COMPLETE" else
            "NO_JOINT_LIMIT_WITNESS_IN_DECLARED_CASES")
    r={"schema":"ARIO_208_JOINT_LIMITS_V1","plan_sha256":ph,"calibration_sha256":ch,
       "holdout_sha256":digest(holdout),"lineage":lineage,"joint_result":result,"rows":rows,"status":status,
       "reference_overlap":overlap,"standalone_overlap":sorted(paths["ARIO_ONLY"]&paths["OTHER_ONLY"]),
       "dependency_paths":{k:sorted(v) for k,v in paths.items()},
       "coverage":"FINITE_DECLARED_CASES_ONLY","reference_truth":"NOT_AUTHENTICATED",
       "independence":"NOT_AUTHENTICATED","causal_origin":"NOT_ESTABLISHED",
       "adoption_authorized":False,"action_authorized":False}
    return {"record":r,"sha256":digest(r)}
