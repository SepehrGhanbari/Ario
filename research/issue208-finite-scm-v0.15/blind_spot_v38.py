"""v0.38: common-mode blind spots in frozen v0.36 instrument competition."""
from itertools import combinations
import json
from unknown_variable_v29 import digest
from instrument_fusion_v36 import VERSION, evaluate_competition
from method_audit_v34 import require

SCHEMA="ARIO_208_BLIND_SPOT_V1"

def _text(x):
    return type(x) is str and 0<len(x.strip())<=2000

def _names(xs):
    return type(xs) is list and len(xs)<=32 and all(_text(x) for x in xs) and len(set(xs))==len(xs)

def _closure(nodes,graph):
    seen=set(); todo=list(nodes)
    while todo:
        n=todo.pop()
        require(n in graph,"unknown dependency")
        if n in seen: continue
        seen.add(n); todo.extend(graph[n])
    return seen

def audit(frozen, expected_digest, holdout, lineage, probes, *, budget):
    """Audit unanimous individual predictions, not agreement of raw sensor values.

    Edges point to upstream dependencies; completeness is caller-declared.
    New probes are specifications only, and must predict both competing explanations.
    """
    report=evaluate_competition(frozen,expected_digest,holdout)
    require(type(budget) is int and 0<=budget<=100,"bad budget")
    require(type(lineage) is dict and set(lineage)=={"graph","instruments","reference","coverage"},"bad lineage")
    graph=lineage["graph"]
    require(type(graph) is dict and 1<=len(graph)<=128 and all(_text(k) and _names(v) for k,v in graph.items()),"bad graph")
    require(all(set(v)<=set(graph) for v in graph.values()),"unknown dependency")
    # Reject cycles rather than interpreting circular support as independent.
    for n in graph:
        require(n not in _closure(graph[n],graph),"cyclic lineage")
    names={x["id"] for x in frozen["record"]["instruments"]}
    bindings=lineage["instruments"]
    require(type(bindings) is dict and set(bindings)==names and all(_names(v) and v for v in bindings.values()),"bad bindings")
    require(_names(lineage["reference"]) and lineage["reference"],"bad reference")
    require(lineage["coverage"] in ("DECLARED_COMPLETE","INCOMPLETE","UNKNOWN"),"bad coverage")
    paths={n:_closure(v,graph) for n,v in bindings.items()}
    ref=_closure(lineage["reference"],graph)
    singles=[x for x in report["results"] if len(x["instruments"])==1]
    active=[x["instruments"][0] for x in singles]
    require(len(active)>=2,"need two eligible individual instruments")
    common=set.intersection(*(paths[n] for n in active))
    union=set.union(*(paths[n] for n in active))
    ref_overlap=ref & union
    by={x["instruments"][0]:{p["id"]:p["prediction"] for p in x["predictions"]} for x in singles}
    unanimous=[]; contradicted=[]; unresolved=[]
    for row in holdout:
        vals=[by[n][row["id"]] for n in active]
        if None in vals: unresolved.append(row["id"]); continue
        if len(set(vals))!=1: continue
        unanimous.append(row["id"])
        if vals[0]!=row["label"]: contradicted.append(row["id"])
    pair_overlap=[{"instruments":[a,b],"shared":sorted(paths[a]&paths[b])} for a,b in combinations(sorted(active),2)]
    require(type(probes) is list and len(probes)<=12,"bad probes")
    eligible=[]; rejected=[]; ids=set()
    for p in probes:
        require(type(p) is dict and set(p)=={"id","method","dependencies","cost","harm","feasibility","predictions"},"bad probe")
        require(_text(p["id"]) and _text(p["method"]) and p["id"] not in ids and _names(p["dependencies"]) and p["dependencies"],"bad probe metadata")
        ids.add(p["id"])
        require(type(p["cost"]) is int and 1<=p["cost"]<=100 and (p["harm"] is None or type(p["harm"]) is int and p["harm"]>=0),"bad cost/harm")
        require(p["feasibility"] in ("DECLARED_FEASIBLE","UNKNOWN","UNAVAILABLE"),"bad feasibility")
        pred=p["predictions"]
        require(type(pred) is dict and set(pred)=={"CONSENSUS_VALID","COMMON_ERROR","REFERENCE_ERROR"} and all(_names(v) and v for v in pred.values()),"bad rival predictions")
        roots=_closure(p["dependencies"],graph)
        overlap=roots & (union|ref)
        pairs=[list(pair) for pair in combinations(sorted(pred),2) if not set(pred[pair[0]])&set(pred[pair[1]])]
        reasons=[]
        if overlap: reasons.append("SHARED_DECLARED_DEPENDENCY")
        if p["cost"]>budget: reasons.append("OVER_BUDGET")
        if p["harm"]!=0: reasons.append("HARM_UNKNOWN_OR_NONZERO")
        if p["feasibility"]!="DECLARED_FEASIBLE": reasons.append("FEASIBILITY_NOT_DECLARED")
        if not pairs: reasons.append("NO_DISCRIMINATION")
        item={"probe":p,"overlap":sorted(overlap),"separated_pairs":pairs,"reasons":reasons}
        (rejected if reasons else eligible).append(item)
    eligible.sort(key=lambda x:(-len(x["separated_pairs"]),x["probe"]["cost"],x["probe"]["id"]))
    status=("UNANIMOUS_REFERENCE_CONTRADICTION" if contradicted else
            "COMMON_DEPENDENCY_RISK" if common else
            "PAIRWISE_DEPENDENCY_RISK" if any(x["shared"] for x in pair_overlap) else "NO_OBSERVED_COMMON_MODE_SIGNAL")
    if not contradicted and not common and not any(x["shared"] for x in pair_overlap) and lineage["coverage"]!="DECLARED_COMPLETE":
        status="DEPENDENCY_COVERAGE_UNKNOWN"
    rec={"schema":SCHEMA,"fusion_sha256":expected_digest,"fusion_report":report,
         "lineage":lineage,"lineage_coverage":lineage["coverage"],"common_dependencies":sorted(common),
         "pairwise_overlap":pair_overlap,"reference_overlap":sorted(ref_overlap),
         "unanimous_cases":unanimous,"contradicted_cases":contradicted,"unresolved_cases":unresolved,
         "used_ids":sorted(set(frozen["record"]["training_ids"])|set(frozen["record"]["concept_training_ids"])|{r["id"] for r in holdout}),
         "used_refs":sorted(set(frozen["record"]["training_refs"])|{r["source_ref"] for r in holdout}),
         "status":status,"probes":eligible,"rejected_probes":rejected,
         "selected_probe":eligible[0]["probe"]["id"] if eligible else None,
         "independence":"NOT_ESTABLISHED","cause":"NOT_ESTABLISHED","action_authorized":False}
    rec=json.loads(json.dumps(rec))
    return {"record":rec,"sha256":digest(rec)}

def read_probe(plan, expected_digest, reading):
    require(type(plan) is dict and type(plan.get("record")) is dict and plan["record"].get("schema")==SCHEMA and digest(plan["record"])==expected_digest==plan.get("sha256"),"plan mismatch")
    r=plan["record"]
    require(type(reading) is dict and set(reading)=={"probe_id","evidence_id","source_ref","outcome","quality"},"bad reading")
    require(r["selected_probe"] is not None and reading["probe_id"]==r["selected_probe"],"unexpected probe")
    require(all(_text(reading[k]) for k in ("evidence_id","source_ref","outcome")) and reading["evidence_id"] not in r["used_ids"] and reading["source_ref"] not in r["used_refs"],"reused or missing evidence")
    require(reading["quality"] in ("DECLARED_USABLE","UNKNOWN","INVALID"),"bad quality")
    p=next(x["probe"] for x in r["probes"] if x["probe"]["id"]==r["selected_probe"])
    pred=p["predictions"]
    require(reading["outcome"] in set().union(*(set(v) for v in pred.values()))|{"OTHER"},"undeclared outcome")
    usable=reading["quality"]=="DECLARED_USABLE"
    survivors=sorted(k for k,v in pred.items() if not usable or reading["outcome"] in v)
    return {"status":"UNUSABLE_READOUT" if not usable else "ALL_DECLARED_RIVALS_CONTRADICTED" if not survivors else "ONE_DECLARED_RIVAL_REMAINS" if len(survivors)==1 else "RIVALS_UNRESOLVED",
            "survivors":survivors,"reading":dict(reading),"plan_sha256":expected_digest,
            "independence":"NOT_ESTABLISHED","cause":"NOT_ESTABLISHED","action_authorized":False}
