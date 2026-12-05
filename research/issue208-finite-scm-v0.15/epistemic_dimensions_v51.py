"""v0.51-dimensions: relational axes from failures of a frozen question map."""
from itertools import combinations
from collections import defaultdict
import json
from unknown_variable_v29 import digest
from unknown_frontier_v49 import SCHEMA as PARENT,review
from unknown_geography_v48 import check
from method_audit_v34 import require

SCHEMA="ARIO_208_EPISTEMIC_DIMENSIONS_V1"
PAIRS=tuple(combinations(range(4),2))
AXES=tuple("EQ_%d_%d"%p for p in PAIRS)+("CROSSING_RECURRENCE","NESTED_RECURRENCE","ADJACENT_PAIRS")

def text(x):
    return type(x) is str and 0<len(x.strip())<=1000

def trace_ok(t):
    return type(t) is list and len(t)==4 and all(v is None or text(v) for v in t)

def axis(t,name):
    if None in t:return None
    a,b,c,d=t
    if name=="CROSSING_RECURRENCE":return int(a==c and b==d and a!=b)
    if name=="NESTED_RECURRENCE":return int(a==d and b==c and a!=b)
    if name=="ADJACENT_PAIRS":return int(a==b and c==d and a!=c)
    if name in AXES[:len(PAIRS)]:
        i,j=PAIRS[AXES.index(name)];return int(t[i]==t[j])
    raise ValueError("unknown axis")

def rows_check(rows,domains,used_ids,used_refs):
    require(type(rows) is list and 4<=len(rows)<=256,"bad cases")
    ids,refs=set(),set()
    for r in rows:
        require(type(r) is dict and set(r)=={"id","source_ref","domain","old","trace","label","quality"},"bad case")
        require(all(text(r[k]) for k in ("id","source_ref","old")) and r["id"] not in ids and r["source_ref"] not in refs,"bad identity")
        ids.add(r["id"]);refs.add(r["source_ref"])
        require(r["domain"] in domains and trace_ok(r["trace"]),"bad domain or trace")
        require(type(r["label"]) is int and r["label"] in (0,1),"bad reference")
        require(r["quality"] in ("DECLARED_USABLE","UNKNOWN","INVALID"),"bad quality")
    require(not ids&set(used_ids) and not refs&set(used_refs),"reused case")
    return ids,refs

def key(r,name):
    if r["quality"]!="DECLARED_USABLE":return None
    if name=="OLD":return (r["old"],)
    if None in r["trace"]:return None
    if name=="UNORDERED_COUNTS":
        return (r["old"],tuple(sorted(r["trace"].count(v) for v in set(r["trace"]))))
    return (r["old"],axis(r["trace"],name))

def fit(rows,name):
    groups=defaultdict(set)
    for r in rows:
        k=key(r,name)
        if k is not None:groups[k].add(r["label"])
    return {k:next(iter(v)) for k,v in groups.items() if len(v)==1}

def score(rows,train,name):
    table=fit(train,name);pred=[table.get(key(r,name)) for r in rows]
    return {"correct":sum(p is not None and p==r["label"] for p,r in zip(pred,rows)),
            "wrong":sum(p is not None and p!=r["label"] for p,r in zip(pred,rows)),
            "abstained":sum(p is None for p in pred),
            "predictions":[{"id":r["id"],"prediction":p,"reference":r["label"]} for p,r in zip(pred,rows)]}

def freeze(parent,expected_digest,gap_id,frontier_readings,training,*,inventory_status):
    check(parent,expected_digest,PARENT)
    rr=review(parent,expected_digest,gap_id,frontier_readings,inventory_status=inventory_status)
    require(rr["status"]=="NEW_DISTINCTION_ON_DECLARED_CASES" and inventory_status=="DECLARED_REVIEWED","no reviewed frontier distinction")
    p=parent["record"];domains=sorted({x["domain"] for x in p["coverage"]})
    ids0={x["id"] for x in frontier_readings};refs0=set(p["used_refs"])|{x["source_ref"] for x in frontier_readings}
    ids,refs=rows_check(training,domains,ids0,refs0)
    require(len({r["domain"] for r in training})>=2,"need two source domains")
    require(all(r["quality"]=="DECLARED_USABLE" and None not in r["trace"] for r in training),"incomplete discovery coverage")
    groups=defaultdict(list)
    for r in training:groups[(r["domain"],r["old"])].append(r)
    collisions=[{"domain":d,"old":o,"ids":[r["id"] for r in rs]}
                for (d,o),rs in sorted(groups.items()) if {r["label"] for r in rs}=={0,1}]
    candidates=[]
    if len({x["domain"] for x in collisions})>=2:
        for n in AXES:
            # Leave one domain out: prevent a purely domain-local separator.
            folds=[score([r for r in training if r["domain"]==d],
                         [r for r in training if r["domain"]!=d],n) for d in sorted({r["domain"] for r in training})]
            correct=sum(x["correct"] for x in folds);wrong=sum(x["wrong"] for x in folds)
            candidates.append({"axis":n,"cross_domain_correct":correct,"cross_domain_wrong":wrong,
                               "cross_domain_abstained":len(training)-correct-wrong})
    survivors=[x["axis"] for x in candidates if x["cross_domain_correct"]==len(training) and x["cross_domain_wrong"]==0]
    question_ids=sorted({n for x in p["occupied"] for n in x["questions"]})
    rec={"schema":SCHEMA,"parent_sha256":expected_digest,"gap_id":gap_id,"frontier_review":rr,
         "domains":domains,"question_ids":question_ids,"training":training,
         "source_domains":sorted({r["domain"] for r in training}),"old_collisions":collisions,
         "candidates":candidates,"survivors":survivors,
         "used_ids":sorted(ids0|ids),"used_refs":sorted(refs0|refs),
         "status":"AXIS_CANDIDATES_PROPOSED" if survivors else "NO_SUPPORTED_AXIS_IN_GRAMMAR",
         "action_authorized":False}
    rec=json.loads(json.dumps(rec))
    return {"record":rec,"sha256":digest(rec)}

def evaluate(plan,expected_digest,holdout):
    check(plan,expected_digest,SCHEMA);p=plan["record"]
    rows_check(holdout,p["domains"],p["used_ids"],p["used_refs"])
    require(not {r["domain"] for r in holdout}&set(p["source_domains"]),"target must be a reserved domain")
    baseline=score(holdout,p["training"],"OLD")
    counts=score(holdout,p["training"],"UNORDERED_COUNTS")
    results=[{"axis":n,**score(holdout,p["training"],n)} for n in p["survivors"]]
    target_cells=defaultdict(set)
    for r in holdout:
        if r["quality"]=="DECLARED_USABLE" and None not in r["trace"]:
            target_cells[(r["domain"],r["old"])].add(r["label"])
    witnessed_domains={d for (d,o),values in target_cells.items() if values=={0,1}}
    complete_distinctions=witnessed_domains=={r["domain"] for r in holdout}
    supported=[x["axis"] for x in results if complete_distinctions and x["wrong"]==0 and x["abstained"]==0 and x["correct"]>max(baseline["correct"],counts["correct"])]
    status=("NO_FROZEN_AXIS" if not results else
            "AXIS_TRANSFER_SUPPORTED" if supported else "AXIS_TRANSFER_NOT_SUPPORTED")
    return {"status":status,"plan_sha256":expected_digest,"holdout_sha256":digest(holdout),
            "old":baseline,"unordered_counts":counts,"results":results,"supported":supported,
            "target_distinction_domains":sorted(witnessed_domains),
            "novelty":"RELATIVE_TO_DECLARED_REPRESENTATION_ONLY","causal_status":"NOT_ESTABLISHED",
            "adoption_authorized":False,"action_authorized":False}

def reproject(plan,expected_digest,archive):
    """Review the whole declared question roster without fabricating coordinates."""
    check(plan,expected_digest,SCHEMA);p=plan["record"]
    require(type(archive) is dict and set(archive)<=set(p["question_ids"]),"unknown archive question")
    out=[];refs=set()
    for n in p["question_ids"]:
        items=archive.get(n,[])
        require(type(items) is list and len(items)<=32,"bad archive readings")
        values={a:set() for a in p["survivors"]};missing=0;source_refs=[]
        for x in items:
            require(type(x) is dict and set(x)=={"source_ref","trace","quality"} and text(x["source_ref"]) and x["source_ref"] not in refs and trace_ok(x["trace"]),"bad archive evidence")
            refs.add(x["source_ref"]);source_refs.append(x["source_ref"])
            require(x["quality"] in ("DECLARED_USABLE","UNKNOWN","INVALID"),"bad archive quality")
            if x["quality"]!="DECLARED_USABLE" or None in x["trace"]:missing+=1;continue
            for a in values:values[a].add(axis(x["trace"],a))
        out.append({"question_id":n,"source_refs":source_refs,"unknown_readings":missing,
                    "status":"NO_ARCHIVE_EVIDENCE" if not items else "NO_USABLE_ARCHIVE_EVIDENCE" if missing==len(items) else "PARTIAL_COVERAGE" if missing else "DECLARED_READOUTS_AVAILABLE",
                    "possible_coordinates":{a:sorted(v) for a,v in values.items()}})
    return {"plan_sha256":expected_digest,"archive_sha256":digest(archive),"questions":out,
            "scope":"DECLARED_QUESTION_ROSTER_ONLY","axis_status":"PROVISIONAL_FROZEN_CANDIDATES",
            "use":"RETROSPECTIVE_NOT_FRESH_VALIDATION",
            "adoption_authorized":False,"action_authorized":False}
