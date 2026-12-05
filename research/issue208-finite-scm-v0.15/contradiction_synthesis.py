"""Discover conditional reconciliations of competing claims, research only."""
from collections import defaultdict
from itertools import combinations
from concept_lineage import seal, require
from unknown_variable_v29 import digest
from plural_frames_v43 import VIEWS, validate, fit, key, evaluate as evaluate_frames
from plural_translation_discovery import derive
from live_concept_v33 import parse
import json

SCHEMA="ARIO_208_CONTRADICTION_SYNTHESIS_V1"
TRIAL="ARIO_208_CONTRADICTION_TRIAL_V1"

def check(obj,h,schema):
    r=obj["record"]
    require(r["schema"]==schema and digest(r)==h==obj["sha256"],"packet mismatch")
    return r

def usable(r,a,b):
    x,y=r["claims"][a],r["claims"][b]
    return x is not None and y is not None

def conflict(r,a,b):
    return usable(r,a,b) and r["claims"][a]!=r["claims"][b]

def cell(r,a,b,c):
    return r["views"][c] if conflict(r,a,b) else None

def fit_selector(rows,a,b,c):
    groups=defaultdict(list)
    for r in rows:
        z=cell(r,a,b,c)
        if z is None:continue
        winner=a if r["claims"][a]==r["label"] else b
        groups[z].append((winner,r["id"]))
    return {z:{"winner":xs[0][0] if len(xs)>=2 and len({x[0] for x in xs})==1 else None,
               "cases":sorted(i for _,i in xs),"winners":sorted({w for w,_ in xs})}
            for z,xs in sorted(groups.items())}

def diagnose(parent,ph,frames,fh,diagnostic):
    previous=derive(parent,ph,frames,fh,diagnostic)
    f=frames["record"]; rows=f["training"]
    questions=[]
    for a,b in combinations(VIEWS,2):
        disputes=[r["id"] for r in diagnostic if conflict(r,a,b)]
        if not disputes:continue
        for c in VIEWS:
            if c in (a,b):continue
            selector=fit_selector(rows,a,b,c)
            winners={x["winner"] for x in selector.values()}
            if not {a,b}<=winners:continue
            spec={"parents":[a,b],"context_view":c,"selector":selector}
            questions.append({"id":digest(spec),**spec,"diagnostic_conflicts":disputes,
                              "interpretation":"CONDITIONAL_SCOPE_HYPOTHESIS_NOT_LATENT_CAUSE"})
    return seal({"schema":SCHEMA,"parent_sha256":ph,"frames_sha256":fh,
                 "diagnostic":diagnostic,"translation_agenda":previous,"questions":questions,
                 "status":"CONDITIONAL_SCOPE_CANDIDATES" if questions else
                          "UNRESOLVED_NEED_ALTERNATE_OBSERVATION_OR_EXPLANATION",
                 "used_ids":previous["record"]["used_ids"],"used_refs":previous["record"]["used_refs"],
                 "action_authorized":False})

def freeze(parent,ph,frames,fh,diagnosis,dh,question_id,*,budget,cost,harm,feasibility):
    d=check(diagnosis,dh,SCHEMA)
    require(diagnose(parent,ph,frames,fh,d["diagnostic"])==diagnosis,"diagnosis replay mismatch")
    q=next((q for q in d["questions"] if q["id"]==question_id),None)
    require(q is not None,"unknown hypothesis")
    require(type(budget) is int and type(cost) is int and 0<=budget<=100 and 1<=cost<=100,
            "invalid cost or budget")
    require(harm is None or type(harm) is int and harm>=0,"invalid harm")
    require(feasibility in ("DECLARED_FEASIBLE","UNKNOWN","UNAVAILABLE"),"bad feasibility")
    eligible=cost<=budget and harm==0 and feasibility=="DECLARED_FEASIBLE"
    return seal({"schema":TRIAL,"diagnosis_sha256":dh,"question":q,"budget":budget,
                 "cost":cost,"harm":harm,"feasibility":feasibility,
                 "status":"SYNTHESIS_FROZEN" if eligible else "NOT_ELIGIBLE",
                 "action_authorized":False})

def predict(r,q):
    a,b=q["parents"]
    if not usable(r,a,b):return None
    x,y=r["claims"][a],r["claims"][b]
    if x==y:return x
    w=q["selector"].get(r["views"][q["context_view"]],{}).get("winner")
    return r["claims"][w] if w in (a,b) else None

def evaluate(parent,ph,frames,fh,diagnosis,dh,trial,th,holdout):
    t=check(trial,th,TRIAL);q=t["question"]
    require(freeze(parent,ph,frames,fh,diagnosis,dh,q["id"],budget=t["budget"],
                   cost=t["cost"],harm=t["harm"],feasibility=t["feasibility"])==trial,
            "trial replay mismatch")
    require(t["status"]=="SYNTHESIS_FROZEN","trial not eligible")
    d=diagnosis["record"]
    ids,refs=validate(holdout)
    require(not ids&set(d["used_ids"]) and not refs&set(d["used_refs"]),"prior evidence reuse")
    a,b=q["parents"];c=q["context_view"]
    train=frames["record"]["training"]
    # Independent declared reference remains fixed for every competitor.
    pooled=fit(train,VIEWS);context_only=fit(train,(c,))
    scores={k:{"correct":0,"wrong":0,"abstained":0} for k in
            ("PARENT_A","PARENT_B","AGREEMENT_ONLY","CONTEXT_ONLY","POOLED_V43","SYNTHESIS")}
    rows=[];witnesses={a:[],b:[]};agreements=[];failures=[]
    for r in holdout:
        x,y=r["claims"][a],r["claims"][b]
        pred={"PARENT_A":x,"PARENT_B":y,"AGREEMENT_ONLY":x if x==y else None,
              "CONTEXT_ONLY":context_only.get(key(r,(c,))),"POOLED_V43":pooled.get(key(r,VIEWS)),
              "SYNTHESIS":predict(r,q)}
        for k,v in pred.items():
            scores[k]["abstained" if v is None else "correct" if v==r["label"] else "wrong"]+=1
        if pred["SYNTHESIS"]==r["label"] and conflict(r,a,b):
            winner=a if x==r["label"] else b
            witnesses[winner].append(r["id"])
        if usable(r,a,b) and x==y==r["label"]:agreements.append(r["id"])
        if pred["SYNTHESIS"] is not None and pred["SYNTHESIS"]!=r["label"]:failures.append(r["id"])
        rows.append({"id":r["id"],"source_ref":r["source_ref"],"context":r["views"][c],
                     "claims":r["claims"],"reference":r["label"],"predictions":pred})
    s=scores["SYNTHESIS"]
    both_scopes=all(len(v)>=2 for v in witnesses.values())
    # Do not claim deeper reconciliation on a test missing agreements or one scope.
    agreement_control=len(agreements)>=2
    primary=all(s["correct"]>scores[k]["correct"] for k in
                ("PARENT_A","PARENT_B","AGREEMENT_ONLY","CONTEXT_ONLY"))
    supported=both_scopes and agreement_control and not s["wrong"] and not s["abstained"] and primary
    status=("SYNTHESIS_REFUTED" if failures else
            "CONDITIONAL_RECONCILIATION_SUPPORTED" if supported else
            "NO_DEMONSTRATED_RECONCILIATION")
    return seal({"trial_sha256":th,"status":status,"scores":scores,"rows":rows,
                 "scope_witnesses":witnesses,"preserved_agreements":agreements,
                 "counterexamples":failures,"fresh":holdout,
                 "strict_advantage_over_pooled_v43":supported and s["correct"]>scores["POOLED_V43"]["correct"],
                 "used_ids":sorted(ids|set(d["used_ids"])),"used_refs":sorted(refs|set(d["used_refs"])),
                 "causal_mechanism":"NOT_ESTABLISHED","semantic_truth":"NOT_ESTABLISHED",
                 "evidence":"DECLARED_NOT_AUTHENTICATED","adoption_authorized":False,"action_authorized":False})

def propose(diagnosis,dh,call,*,model_label):
    d=check(diagnosis,dh,SCHEMA)
    system=("Explain competing conditional scopes as hypotheses, not truth. "
            "Choose one frozen candidate ID or abstain. If no candidate fits, identify a possible "
            "missing measurement, without asserting that it exists. Return JSON only: "
            '{"question_id":"...","explanation":"...","falsifier":"...","missing_measurement":"..."} '
            'or {"abstain":"reason"}. No code or action.')
    context={"questions":d["questions"],"conflicts":d["translation_agenda"]["record"]
             ["prior_evaluation"]["conflicts"],"unexplained":d["translation_agenda"]["record"]["unexplained"]}
    require(len(json.dumps(context).encode())<=200000,"context bound")
    out={"diagnosis_sha256":dh,"model":model_label,"system":system,"context":context,
         "action_authorized":False}
    try:
        raw=call(system,json.loads(json.dumps(context)))
        out["raw_response"]=raw if isinstance(raw,str) and len(raw.encode())<=100000 else None
        p=parse(raw)
        valid=lambda x:type(x) is str and 0<len(x.strip())<=2000
        if type(p) is dict and set(p)=={"abstain"} and valid(p["abstain"]):
            out.update(status="MODEL_ABSTAINED",reason=p["abstain"])
        else:
            require(type(p) is dict and set(p)=={"question_id","explanation","falsifier","missing_measurement"}
                    and all(valid(x) for x in p.values()),"invalid proposal")
            require(p["question_id"] in {q["id"] for q in d["questions"]},"unknown question")
            out.update(status="MODEL_SCOPE_EXPLANATION_PROPOSED",proposal=p,
                       validation="STRUCTURAL_ONLY")
    except (ValueError,TypeError,KeyError,OSError,RecursionError,AttributeError) as e:
        out.update(status="INVALID_OR_CALL_FAILED",error=str(e)[:300])
    return seal(out)
