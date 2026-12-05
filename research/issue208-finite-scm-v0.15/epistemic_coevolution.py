"""Bounded reciprocal repair of retained epistemic frames, not a runtime policy."""
from collections import defaultdict
from concept_lineage import seal, require, copy
from unknown_variable_v29 import digest
from plural_frames_v43 import VIEWS, validate
from contradiction_synthesis import evaluate as evaluate_root, predict as predict_root

SCHEMA="ARIO_208_EPISTEMIC_COEVOLUTION_V1"
ROUND="ARIO_208_EPISTEMIC_COEVOLUTION_ROUND_V1"
MAX_ROUNDS=6

def checked(packet,h,schema):
    r=packet["record"]
    require(r["schema"]==schema and digest(r)==h==packet["sha256"],"packet mismatch")
    return r

def start(parent,ph,frames,fh,diagnosis,dh,trial,th,holdout):
    result=evaluate_root(parent,ph,frames,fh,diagnosis,dh,trial,th,holdout)
    r=result["record"]
    require(r["status"]=="CONDITIONAL_RECONCILIATION_SUPPORTED","root synthesis not supported")
    q=trial["record"]["question"]
    versions={}
    active={}
    for name in (*q["parents"],"SYNTHESIS"):
        v={"family":name,"kind":"ROOT","question":q if name=="SYNTHESIS" else None}
        ident=digest(v);versions[ident]=v;active[name]=ident
    return seal({"schema":SCHEMA,"root_trial_sha256":th,"root_result":result,
                 "query":frames["record"]["query"],"versions":versions,"active":active,
                 "history":[],"used_ids":r["used_ids"],"used_refs":r["used_refs"],
                 "scope":"RESEARCH_SANDBOX_ONLY","action_authorized":False})

def prediction(r,versions,ident,depth=0):
    require(depth<=MAX_ROUNDS,"version depth")
    v=versions[ident]
    if v["kind"]=="ROOT":
        return predict_root(r,v["question"]) if v["family"]=="SYNTHESIS" else r["claims"][v["family"]]
    old=prediction(r,versions,v["parent"],depth+1)
    if r["views"][v["view"]]!=v["token"]:return old
    other=prediction(r,versions,v["teacher"],depth+1)
    return old if other is None else other

def fresh(state,rows,extra_ids=(),extra_refs=()):
    ids,refs=validate(rows)
    require(not ids&(set(state["used_ids"])|set(extra_ids)) and
            not refs&(set(state["used_refs"])|set(extra_refs)),"prior evidence reuse")
    return ids,refs

def historic(state):
    return state["root_result"]["record"]["fresh"]+[row for event in state["history"]
           for row in event["diagnostic"]+event["holdout"]]

def comparison(rows,versions,before,after):
    items=[];gains=[];regressions=[];wrong_before=wrong_after=0
    for r in rows:
        x=prediction(r,versions,before);y=prediction(r,versions,after);label=r["label"]
        if x!=label and y==label:gains.append(r["id"])
        if x==label and y!=label:regressions.append(r["id"])
        wrong_before+=int(x is not None and x!=label)
        wrong_after+=int(y is not None and y!=label)
        items.append({"id":r["id"],"source_ref":r["source_ref"],"reference":label,"before":x,"after":y})
    return {"gains":gains,"regressions":regressions,"wrong_before":wrong_before,
            "wrong_after":wrong_after,"rows":items}

def freeze_round(state,h,diagnostic):
    s=checked(state,h,SCHEMA)
    require(len(s["history"])<MAX_ROUNDS,"round bound")
    ids,refs=fresh(s,diagnostic)
    versions=s["versions"];active=s["active"];old=historic(s)
    candidates=[];selected={}
    # Teachers are frozen prior-generation versions. No cyclic same-round calls.
    for family,base in sorted(active.items()):
        choices=[]
        for teacher,tid in sorted(active.items()):
            if family==teacher:continue
            for view in VIEWS:
                for token in sorted({r["views"][view] for r in diagnostic if r["views"][view] is not None}):
                    v={"family":family,"kind":"SCOPED_REPAIR","parent":base,"teacher":tid,
                       "teacher_family":teacher,"view":view,"token":token}
                    ident=digest(v);vs={**versions,ident:v}
                    d=comparison(diagnostic,vs,base,ident)
                    if not d["gains"] and not d["regressions"]:continue
                    hist=comparison(old,vs,base,ident)
                    eligible=(len(d["gains"])>=2 and not d["regressions"] and
                              d["wrong_after"]<=d["wrong_before"] and not hist["regressions"] and
                              hist["wrong_after"]<=hist["wrong_before"])
                    teacher_errors=sum(prediction(r,versions,tid) not in (None,r["label"]) for r in diagnostic)
                    item={"id":ident,"version":v,"diagnostic":d,"retrospective":hist,
                          "teacher_diagnostic_errors":teacher_errors,
                          "eligible":eligible}
                    candidates.append(item)
                    if eligible:choices.append(item)
        if choices:
            selected[family]=min(choices,key=lambda x:(-len(x["diagnostic"]["gains"]),x["teacher_diagnostic_errors"],x["id"]))["id"]
    return seal({"schema":ROUND,"state_sha256":h,"diagnostic":diagnostic,
                 "candidates":candidates,"selected":selected,"diagnostic_ids":sorted(ids),
                 "diagnostic_refs":sorted(refs),"status":"REPAIRS_FROZEN" if selected else
                 "NO_SUPPORTED_REPAIR","action_authorized":False})

def evaluate_round(state,h,plan,ph,holdout):
    s=checked(state,h,SCHEMA);p=checked(plan,ph,ROUND)
    require(freeze_round(state,h,p["diagnostic"])==plan,"round does not replay")
    ids,refs=fresh(s,holdout,p["diagnostic_ids"],p["diagnostic_refs"])
    versions=copy(s["versions"]);active=copy(s["active"]);reports={}
    for family,ident in p["selected"].items():
        c=next(x for x in p["candidates"] if x["id"]==ident)
        v=c["version"];versions[ident]=v
        result=comparison(holdout,versions,s["active"][family],ident)
        teacher_result=comparison(holdout,versions,s["active"][family],v["teacher"])
        supported=(len(result["gains"])>=2 and not result["regressions"] and
                   result["wrong_after"]<=result["wrong_before"])
        # A successful patch is a sandbox version, not a policy deployment.
        if supported:active[family]=ident
        reports[family]={"version":ident,"teacher":v["teacher_family"],"comparison":result,
                         "teacher_only_control":teacher_result,"status":"REPAIR_SUPPORTED" if supported
                         else "REPAIR_NOT_SUPPORTED"}
    # Both directions must be supported; simultaneous proposals alone do not count.
    edges={(family,x["teacher"]) for family,x in reports.items() if x["status"]=="REPAIR_SUPPORTED"}
    mutual=sorted([list(edge) for edge in edges if tuple(reversed(edge)) in edges])
    event={"plan_sha256":ph,"plan":plan,"diagnostic":p["diagnostic"],"holdout":holdout,
           "reports":reports,"mutual_edges":mutual,
           "status":"RECIPROCAL_REPAIR_SUPPORTED" if mutual else "ONE_OR_MORE_REPAIRS_SUPPORTED" if edges
                     else "NO_SUPPORTED_REPAIR","adoption_authorized":False}
    return seal({**s,"versions":versions,"active":active,"history":s["history"]+[event],
                 "used_ids":sorted(set(s["used_ids"])|set(p["diagnostic_ids"])|ids),
                 "used_refs":sorted(set(s["used_refs"])|set(p["diagnostic_refs"])|refs),
                 "action_authorized":False})

def inspect(state,h,rows):
    s=checked(state,h,SCHEMA);validate(rows)
    # Retrospective review only. Failed and superseded versions remain accessible.
    return seal({"state_sha256":h,"versions":[{"id":ident,"family":v["family"],
                   "active":s["active"].get(v["family"])==ident,
                   "predictions":[{"id":r["id"],"value":prediction(r,s["versions"],ident)}
                                  for r in rows]} for ident,v in sorted(s["versions"].items())],
                 "use":"REVIEW_NOT_FRESH_VALIDATION","action_authorized":False})
