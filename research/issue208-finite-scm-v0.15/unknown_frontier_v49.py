"""v0.49-frontier: detect patterned blanks in a declared question map."""
from itertools import product
from collections import defaultdict,Counter
import json
from unknown_variable_v29 import digest
from unknown_geography_v48 import SCHEMA as PARENT,check
from method_audit_v34 import require

SCHEMA="ARIO_208_UNKNOWN_FRONTIER_V1"

def text(x):
    return type(x) is str and 0<len(x.strip())<=1000

def freeze(parent,expected_digest,*,roles,alignment,coverage):
    check(parent,expected_digest,PARENT)
    p=parent["record"];nodes={n["id"]:n for n in p["nodes"]}
    domains=sorted({n["domain"] for n in nodes.values()})
    require(3<=len(domains)<=32,"need at least three declared domains")
    require(type(roles) is dict and 2<=len(roles)<=16 and all(text(k) and text(v) for k,v in roles.items()),"bad role definitions")
    require(type(alignment) is dict and set(alignment)==set(nodes) and all(type(v) is str and v in roles for v in alignment.values()),"unmapped question")
    occupied=defaultdict(list)
    for n,role in alignment.items():occupied[(nodes[n]["domain"],role)].append(n)
    grid=set(product(domains,roles));manifest={}
    require(type(coverage) is list and len(coverage)==len(grid),"need explicit coverage for every cell")
    for c in coverage:
        require(type(c) is dict and set(c)=={"domain","role","status","source_ref"},"bad coverage")
        k=(c["domain"],c["role"])
        require(k in grid and k not in manifest and text(c["source_ref"]),"bad cell identity")
        require(c["status"] in ("DECLARED_SEARCHED","NOT_SEARCHED","UNKNOWN","DECLARED_NOT_APPLICABLE"),"bad coverage status")
        require(not (occupied.get(k) and c["status"]=="DECLARED_NOT_APPLICABLE"),"occupied cell marked inapplicable")
        manifest[k]=c
    require(set(manifest)==grid,"incomplete grid")
    gaps=[]
    for domain,role in sorted(grid):
        if occupied.get((domain,role)):continue
        # Rectangle completion: two other domains possess both this role
        # and a role represented locally. This is analogy, not proof.
        patterns=[]
        for anchor in sorted(roles):
            if anchor==role or not occupied.get((domain,anchor)):continue
            donors=[d for d in domains if d!=domain and occupied.get((d,anchor)) and occupied.get((d,role))]
            if len(donors)>=2:
                patterns.append({"anchor_role":anchor,"local_questions":sorted(occupied[(domain,anchor)]),
                    "donors":[{"domain":d,"anchor_questions":sorted(occupied[(d,anchor)]),
                               "analogous_questions":sorted(occupied[(d,role)])} for d in donors]})
        c=manifest[(domain,role)]
        status=("DECLARED_NOT_APPLICABLE" if c["status"]=="DECLARED_NOT_APPLICABLE" else
                "PATTERNED_BLANK" if patterns else "BLANK_WITHOUT_ANALOGICAL_SUPPORT")
        spec={"domain":domain,"role":role,"coverage":c,"patterns":patterns,"status":status,
              "question":"Can "+roles[role]+" be operationally distinguished in "+domain+"?",
              "concept_candidate":{"name":"Unresolved "+role+" in "+domain,
                  "definition":"A candidate distinction within the old representation; definition requires new observations.",
                  "status":"HYPOTHETICAL_SLOT_NOT_ESTABLISHED"},
              "method":["Audit existing question inventory within declared scope",
                        "Compare matched cases with the same old representation",
                        "Seek a usable alternative readout; replicate both outcomes"],
              "rivals":["INVENTORY_OMISSION","NOT_APPLICABLE_IN_SCOPE","REPRESENTATION_LIMIT","NEW_DISTINCTION","INSUFFICIENT_COVERAGE"]}
        gaps.append({"id":digest(spec),"spec":spec})
    gaps.sort(key=lambda g:(g["spec"]["status"]!="PATTERNED_BLANK",-len(g["spec"]["patterns"]),g["spec"]["domain"],g["spec"]["role"]))
    rec={"schema":SCHEMA,"parent_sha256":expected_digest,"roles":roles,"alignment":alignment,"coverage":coverage,
         "occupied":[{"domain":d,"role":r,"questions":sorted(ns)} for (d,r),ns in sorted(occupied.items())],
         "gaps":gaps,"status":"FRONTIER_CANDIDATES_PROPOSED" if any(g["spec"]["status"]=="PATTERNED_BLANK" for g in gaps) else "NO_PATTERNED_FRONTIER",
         "used_refs":sorted({x["source_ref"] for x in p["nodes"]+p["rules"]+coverage}),
         "novelty":"NOT_ESTABLISHED","action_authorized":False}
    rec=json.loads(json.dumps(rec))
    return {"record":rec,"sha256":digest(rec)}

def review(plan,expected_digest,gap_id,observations,*,inventory_status):
    check(plan,expected_digest,SCHEMA);p=plan["record"]
    g=next((x["spec"] for x in p["gaps"] if x["id"]==gap_id),None)
    require(g is not None and g["status"]=="PATTERNED_BLANK","unknown or unsupported gap")
    require(inventory_status in ("DECLARED_REVIEWED","INCOMPLETE","UNKNOWN"),"bad inventory review")
    require(type(observations) is list and 4<=len(observations)<=128,"bad observation count")
    ids=set();refs=set(p["used_refs"]);cells=defaultdict(list);existing=[];blocked=[];unknown=[]
    for o in observations:
        require(type(o) is dict and set(o)=={"id","source_ref","gap_id","quality","old_signature","new_readout","representation","existing_question_ref"},"bad observation")
        require(text(o["id"]) and o["id"] not in ids and text(o["source_ref"]) and o["source_ref"] not in refs,"reused evidence")
        ids.add(o["id"]);refs.add(o["source_ref"])
        require(o["gap_id"]==gap_id,"wrong gap")
        require(o["quality"] in ("DECLARED_USABLE","UNKNOWN","INVALID") and o["representation"] in ("AVAILABLE","MISSING","UNKNOWN"),"bad observation state")
        require(all(o[k] is None or text(o[k]) for k in ("old_signature","new_readout","existing_question_ref")),"bad readout")
        if o["quality"]!="DECLARED_USABLE":unknown.append(o["id"]);continue
        if o["existing_question_ref"] is not None:existing.append(o["existing_question_ref"])
        if o["representation"]=="MISSING":blocked.append(o["id"]);continue
        if o["representation"]!="AVAILABLE" or o["old_signature"] is None or o["new_readout"] is None:unknown.append(o["id"]);continue
        cells[o["old_signature"]].append(o)
    witnesses=[]
    for sig,rs in sorted(cells.items()):
        counts=Counter(o["new_readout"] for o in rs)
        replicated=sorted(v for v,n in counts.items() if n>=2)
        if len(replicated)>=2:witnesses.append({"old_signature":sig,"replicated_readouts":replicated,"case_ids":[o["id"] for o in rs]})
    status=("EXISTING_QUESTION_FOUND" if existing else
            "NEW_DISTINCTION_ON_DECLARED_CASES" if witnesses else
            "REPRESENTATION_LIMIT_REPORTED" if blocked else
            "INCOMPLETE_FRONTIER_EVIDENCE" if unknown or inventory_status!="DECLARED_REVIEWED" else
            "NO_REPLICATED_DISTINCTION_ON_DECLARED_SAMPLE")
    return {"status":status,"plan_sha256":expected_digest,"gap_id":gap_id,"evidence_sha256":digest(observations),
            "inventory_status":inventory_status,"existing_question_refs":sorted(set(existing)),"witnesses":witnesses,
            "representation_blocked_cases":blocked,"unknown_cases":unknown,"novelty":"NOT_ESTABLISHED",
            "independence":"NOT_ESTABLISHED","causal_status":"NOT_ESTABLISHED","action_authorized":False}
