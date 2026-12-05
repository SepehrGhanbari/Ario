"""v0.64: residual-based revision of a descriptive valuation method."""
from copy import deepcopy
from itertools import product
from method_synthesis_v20 import _mask,_basis,_span,_degree_two
from value_formation_v63 import evaluate as formation
from preference_evolution_v35 import assess as history_assess
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_VALUE_METHOD_V1"
ROLES=("old","candidate","context")
GRID=list(product((0,1),repeat=3))
METHODS=("parent","child","degree_two","lookup","unrestricted")
def wrap(r):return {"record":r,"sha256":digest(r)}
def text(x):return type(x) is str and 0<len(x.strip())<=180
def proposal(plan,who,case):
    return {"plan_sha256":plan["sha256"],"reader":who,"case":case,
            "meaning":"DESCRIPTIVE_ENDORSEMENT_NOT_VALUE_ADOPTION"}

def protocol(args,parent,pin,result,rh,cases,probes):
    p=parent["record"];r=result["record"]
    require(rh==result["sha256"]==digest(r) and formation(*args,parent,pin,r["histories"])==result,"formation replay mismatch")
    require(type(probes) is list and 2<=len(probes)<=6 and len(set(probes))==len(probes)
            and all(type(i) is int and 0<=i<8 for i in probes),"bad common probes")
    require(type(cases) is list and 24<=len(cases)<=64,"case bound")
    refs=set(p["used_refs"]);ids=set();tasks={}
    for hs in r["histories"].values():
        for h in hs.values():refs.update(e["event"]["source_ref"] for e in h["record"]["events"])
    for c in cases:
        require(type(c) is dict and set(c)=={"id","task","bits","source_ref","comparison","admissibility"}
            and text(c["id"]) and c["id"] not in ids and text(c["task"]) and text(c["source_ref"]) and c["source_ref"] not in refs
            and text(c["comparison"]) and c["admissibility"] in ("allowed","denied","unknown"),"bad case")
        require(type(c["bits"]) is list and len(c["bits"])==3 and all(type(b) is int and b in (0,1) for b in c["bits"]),"bad bits")
        i=GRID.index(tuple(c["bits"]));t=tasks.setdefault(c["task"],set())
        require(i not in t,"duplicate cell");t.add(i);ids.add(c["id"]);refs.add(c["source_ref"])
    require("training" in tasks and 3<=len(tasks)<=8 and all(v==set(range(8)) for v in tasks.values()),"full training and fresh task grids")
    return wrap({"schema":SCHEMA,"parent_sha256":pin,"parent_result_sha256":rh,"readers":p["readers"],
        "unrepresented":p["unrepresented"],"formation_status":{k:v["status"] for k,v in r["reports"].items()},
        "cases":deepcopy(cases),"probes":list(probes),"tasks":sorted(tasks),"used_refs":sorted(refs),"action_authorized":False})

def read(plan,hs,tasks,refs):
    p=plan["record"];cs=[c for c in p["cases"] if c["task"] in tasks];ids={c["id"] for c in cs}
    require(type(hs) is dict and set(hs)<=set(p["readers"]),"bad roster")
    rows={}
    for who in p["readers"]:
        hset=hs.get(who,{})
        require(type(hset) is dict and set(hset)<=ids,"bad case scope")
        out={t:[None]*8 for t in tasks}
        for c in cs:
            if c["id"] not in hset:continue
            h=hset[c["id"]];a=history_assess(h,h["sha256"])["record"]
            require(a["party"]==who and a["subject"]=="value-method:"+c["id"] and
                a["proposition_sha256"]==digest(proposal(plan,who,c)),"history mismatch")
            for e in h["record"]["events"]:
                ref=e["event"]["source_ref"];require(ref not in refs,"reused evidence");refs.add(ref)
            last=a["latest_declaration"]
            if c["admissibility"]=="allowed" and last and a["fresh_declaration"] and last["setting"]=="private" and a["pressure_status"]=="NO_CURRENT_PRESSURE_REPORTED" and not a["pressure_report_ids"]:
                if last["endorsement"] in ("endorsed","not_endorsed"):
                    out[c["task"]][GRID.index(tuple(c["bits"]))]=int(last["endorsement"]=="endorsed")
        rows[who]=out
    return rows

def freeze(args,parent,pin,result,rh,plan,ph,training):
    p=plan["record"]
    require(ph==plan["sha256"]==digest(p) and protocol(args,parent,pin,result,rh,p["cases"],p["probes"])==plan,"protocol replay mismatch")
    refs=set(p["used_refs"]);rows=read(plan,training,["training"],refs)
    basis=_basis([255]+[_mask([b[j] for b in GRID]) for j in range(3)])
    old=_span(basis);reports={}
    for who,t in rows.items():
        v=t["training"];y=None if None in v else _mask(v)
        nearest=[] if y is None else [x for x in old if (x^y).bit_count()==min((z^y).bit_count() for z in old)]
        residual=None if y is None or y in old else y^nearest[0]
        child=basis if residual is None else _basis((*basis,residual))
        reports[who]={"training_labels":v,"parent_basis":list(basis),"nearest_parent_masks":nearest,
            "residual":residual,"child_basis":list(child),"candidate_counts":[len(old),len(_span(child))],
            "status":"UNRESOLVED_TRAINING" if y is None or p["unrepresented"] else
                "PARENT_NOT_FALSIFIED" if residual is None else "CHILD_FROZEN"}
    return wrap({"schema":"ARIO_208_VALUE_METHOD_FROZEN_V1","protocol_sha256":ph,
        "training":deepcopy(training),"reports":reports,"used_refs":sorted(refs),"action_authorized":False})

def evaluate(args,parent,pin,result,rh,plan,ph,frozen,fh,holdout):
    f=frozen["record"];p=plan["record"]
    require(fh==frozen["sha256"]==digest(f) and freeze(args,parent,pin,result,rh,plan,ph,f["training"])==frozen,"frozen replay mismatch")
    targets=[t for t in p["tasks"] if t!="training"]
    rows=read(plan,holdout,targets,set(f["used_refs"]));reports={};probes=p["probes"]
    for who,tasks in rows.items():
        x=f["reports"][who];training=x["training_labels"]
        classes={"parent":_span(x["parent_basis"]),"child":_span(x["child_basis"]),
                 "degree_two":_degree_two(ROLES),"unrestricted":tuple(range(256)),
                 "lookup":() if None in training else (_mask(training),)}
        totals={k:{"correct":0,"wrong":0,"unknown":0} for k in METHODS};details={}
        complete=all(None not in v for v in tasks.values())
        for t,labels in tasks.items():
            preds={}
            for k,vs in classes.items():
                # Training lookup is frozen and subjected to the same probes.
                vs=[v for v in vs if all(labels[i] is not None and (v>>i)&1==labels[i] for i in probes)]
                pred=[None]*8
                for i in range(8):
                    if i in probes:continue
                    bits={(v>>i)&1 for v in vs}
                    pred[i]=next(iter(bits)) if len(bits)==1 else None
                    if pred[i] is None or labels[i] is None:totals[k]["unknown"]+=1
                    elif pred[i]==labels[i]:totals[k]["correct"]+=1
                    else:totals[k]["wrong"]+=1
                preds[k]={"predictions":pred,"survivors":len(vs)}
            details[t]={"labels":labels,"methods":preds}
        z=totals["child"]
        better=not z["wrong"] and not z["unknown"] and all(z["correct"]>totals[k]["correct"] for k in METHODS if k!="child")
        status=("UNRESOLVED_COVERAGE" if not complete or x["status"]=="UNRESOLVED_TRAINING" else
                "PARENT_NOT_FALSIFIED" if x["status"]=="PARENT_NOT_FALSIFIED" else
                "CHILD_REFUTED_OR_INCOMPLETE" if z["wrong"] or z["unknown"] else
                "CONDITIONAL_METHOD_GAIN" if better else "NO_STRICT_GAIN_OVER_CONTROLS")
        reports[who]={"status":status,"totals":totals,"tasks":details}
    return wrap({"schema":"ARIO_208_VALUE_METHOD_RESULT_V1","frozen_sha256":fh,"holdout":deepcopy(holdout),
        "reports":reports,"scope":"PREDICTION_OF_DECLARED_ENDORSEMENTS_NOT_NORMATIVE_AUTHORITY",
        "normative_validity":"NOT_ESTABLISHED","adoption":"NONE","action_authorized":False})
