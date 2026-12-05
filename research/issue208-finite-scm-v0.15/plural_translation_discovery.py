"""Turn ambiguity between existing epistemic frames into prospective questions."""
from itertools import permutations
from collections import defaultdict
from concept_lineage import seal, require
from unknown_variable_v29 import digest
from plural_frames_v43 import VIEWS, freeze as freeze_frames, evaluate as evaluate_frames, validate, text

SCHEMA="ARIO_208_TRANSLATION_DISCOVERY_V1"
PLAN="ARIO_208_TRANSLATION_QUESTION_V1"

def derive(parent,parent_digest,frames,frame_digest,diagnostic):
    """Replay the existing plural-frame evaluation; do not relabel its conflicts."""
    f=frames["record"]
    require(frames["sha256"]==frame_digest and
            freeze_frames(parent,parent_digest,f["training"],query=f["query"],
                          definitions=f["definitions"])==frames,"frame replay mismatch")
    result=evaluate_frames(frames,frame_digest,diagnostic)
    ids,refs=validate(diagnostic)
    questions=[]; unexplained=[]
    # Each question compares predictions of a direct translation and a
    # contextual translation conditioned on a third observed frame.
    for a,b,c in permutations(VIEWS,3):
        direct=next(t["mapping"] for t in f["translations"] if t["from"]==a and t["to"]==b)
        cells=defaultdict(list)
        for r in f["training"]:
            x,y,z=(r["views"][v] for v in (a,b,c))
            if None not in (x,y,z):cells[(x,z)].append((y,r["id"]))
        observed=defaultdict(list)
        for r in diagnostic:
            x,y,z=(r["views"][v] for v in (a,b,c))
            if None not in (x,y,z):observed[(x,z)].append(r)
        for (x,z),rows in sorted(observed.items()):
            d=direct.get(x,[])
            support=cells.get((x,z),[])
            contextual=sorted({y for y,_ in support})
            if not d or not contextual:continue
            require(set(contextual)<=set(d),"translation support inconsistency")
            for r in rows:
                if r["views"][b] not in d:
                    unexplained.append({"id":r["id"],"from":a,"to":b,"context_view":c,
                                       "source":x,"context":z,"observed":r["views"][b],
                                       "status":"BOTH_TRANSLATIONS_CONTRADICTED"})
            if len(support)<2 or set(contextual)==set(d):continue
            question={"from":a,"to":b,"context_view":c,"source":x,"context":z,
                      "direct_targets":d,"contextual_targets":contextual}
            questions.append({**question,"id":digest(question),
                "training_ids":sorted(i for _,i in support),
                "diagnostics":[{"id":r["id"],"source_ref":r["source_ref"],
                    "observed_target":r["views"][b],
                    "status":"BOTH_CONTRADICTED" if r["views"][b] not in d else
                             "CONTEXTUAL_CONTRADICTED" if r["views"][b] not in contextual else
                             "CONTEXTUAL_COMPATIBLE_DIRECT_AMBIGUOUS"} for r in rows],
                "question":"Does conditioning on the third view narrow translation on fresh cases?"})
    questions.sort(key=lambda q:(not any(r["status"]=="CONTEXTUAL_CONTRADICTED"
                                            for r in q["diagnostics"]),
                                -(len(q["direct_targets"])-len(q["contextual_targets"])),q["id"]))
    return seal({"schema":SCHEMA,"frame_sha256":frame_digest,"parent_sha256":parent_digest,
                 "diagnostic":diagnostic,"prior_evaluation":result,"questions":questions,
                 "unexplained":unexplained,"used_ids":sorted(set(f["used_ids"])|ids),
                 "used_refs":sorted(set(f["used_refs"])|refs),
                 "semantics":"EMPIRICAL_SET_VALUED_TRANSLATION_NOT_CAUSAL_OR_SEMANTIC_ENTAILMENT",
                 "action_authorized":False})

def freeze(parent,parent_digest,frames,frame_digest,agenda,expected,*,question_id,
           cost,budget,harm,feasibility):
    a=agenda["record"]
    require(a["schema"]==SCHEMA and agenda["sha256"]==expected and
            derive(parent,parent_digest,frames,frame_digest,a["diagnostic"])==agenda,
            "agenda replay mismatch")
    require(type(cost) is int and type(budget) is int and 1<=cost<=100 and 0<=budget<=100,
            "invalid cost or budget")
    require(harm is None or type(harm) is int and harm>=0,"invalid harm")
    require(feasibility in ("DECLARED_FEASIBLE","UNKNOWN","UNAVAILABLE"),"invalid feasibility")
    q=next((x for x in a["questions"] if x["id"]==question_id),None)
    require(q is not None,"unknown question")
    eligible=cost<=budget and harm==0 and feasibility=="DECLARED_FEASIBLE"
    return seal({"schema":PLAN,"agenda_sha256":expected,"question":q,"cost":cost,
                 "budget":budget,"harm":harm,"feasibility":feasibility,
                 "status":"QUESTION_FROZEN" if eligible else "QUESTION_NOT_ELIGIBLE",
                 "minimum_matching_cases":4,"action_authorized":False})

def evaluate(parent,parent_digest,frames,frame_digest,agenda,expected,plan,plan_digest,fresh):
    p=plan["record"]
    require(plan["sha256"]==plan_digest and
            freeze(parent,parent_digest,frames,frame_digest,agenda,expected,
                   question_id=p["question"]["id"],cost=p["cost"],budget=p["budget"],
                   harm=p["harm"],feasibility=p["feasibility"])==plan,"question replay mismatch")
    require(p["status"]=="QUESTION_FROZEN","question not eligible")
    ids,refs=validate(fresh);a=agenda["record"]
    require(not ids&set(a["used_ids"]) and not refs&set(a["used_refs"]),"prior evidence reuse")
    q=p["question"];reports=[]
    for r in fresh:
        v=r["views"]
        if v[q["from"]]!=q["source"] or v[q["context_view"]]!=q["context"]:continue
        y=v[q["to"]]
        reports.append({"id":r["id"],"source_ref":r["source_ref"],"observed_target":y,
                        "direct_match":None if y is None else y in q["direct_targets"],
                        "contextual_match":None if y is None else y in q["contextual_targets"],
                        "claims":r["claims"]})
    complete=[r for r in reports if r["observed_target"] is not None]
    direct_wrong=sum(not r["direct_match"] for r in complete)
    contextual_wrong=sum(not r["contextual_match"] for r in complete)
    status=("BOTH_TRANSLATIONS_REFUTED" if direct_wrong else
            "CONTEXTUAL_TRANSLATION_REFUTED" if contextual_wrong else
            "INSUFFICIENT_MATCHED_OBSERVATIONS" if len(complete)<p["minimum_matching_cases"] or
            len(complete)!=len(reports) else "NARROWER_TRANSLATION_COMPATIBLE_ON_DECLARED_CASES")
    # Retain complete fresh evidence and both predictions, never force semantic identity.
    return seal({"plan_sha256":plan_digest,"status":status,"fresh":fresh,
                 "fresh_sha256":digest(fresh),"matched":reports,"complete_count":len(complete),
                 "direct_wrong":direct_wrong,"contextual_wrong":contextual_wrong,
                 "direct_set_size":len(q["direct_targets"]),
                 "contextual_set_size":len(q["contextual_targets"]),
                 "used_ids":sorted(ids|set(a["used_ids"])),"used_refs":sorted(refs|set(a["used_refs"])),
                 "semantic_equivalence":"NOT_ESTABLISHED","causality":"NOT_ESTABLISHED",
                 "evidence":"DECLARED_NOT_AUTHENTICATED","adoption_authorized":False,
                 "action_authorized":False})
