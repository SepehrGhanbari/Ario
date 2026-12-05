"""Research-only stable scope hypotheses across actual retained generations."""
from itertools import combinations
from concept_lineage import seal, require
from unknown_variable_v29 import digest
from plural_frames_v43 import VIEWS, validate
from epistemic_coevolution import SCHEMA as ECO, checked, prediction, evaluate_round
from blind_spot_v38 import _closure, _names, _text

SCHEMA="ARIO_208_EPISTEMIC_INVARIANTS_V1"
TRIAL="ARIO_208_INVARIANT_FALSIFICATION_V1"

def replay(root,rh,state,sh):
    r=checked(root,rh,ECO);s=checked(state,sh,ECO)
    require(not r["history"],"expected pinned initial state")
    current=root;stages=[(r["active"],r["root_result"]["record"]["fresh"])]
    for event in s["history"]:
        p=event["plan"]
        current=evaluate_round(current,current["sha256"],p,event["plan_sha256"],event["holdout"])
        require(current["record"]["history"][-1]==event,"history event mismatch")
        stages.append((current["record"]["active"],event["holdout"]))
    require(current==state,"state does not replay")
    return s,stages

def dependency_audit(lineage,s,stages):
    require(type(lineage) is dict and set(lineage)=={"graph","root_families","stage_references","coverage"},
            "bad lineage")
    g=lineage["graph"]
    require(type(g) is dict and 1<=len(g)<=128 and all(_text(k) and _names(v) for k,v in g.items()),
            "bad graph")
    require(all(set(v)<=set(g) for v in g.values()),"unknown dependency")
    for n in g:require(n not in _closure(g[n],g),"cyclic lineage")
    families=lineage["root_families"];refs=lineage["stage_references"]
    require(type(families) is dict and set(families)==set(s["active"]) and
            all(_names(v) and v for v in families.values()),"missing root dependency")
    require(type(refs) is list and len(refs)==len(stages) and all(_names(v) and v for v in refs),
            "missing stage reference dependency")
    require(lineage["coverage"] in ("DECLARED_COMPLETE","UNKNOWN","INCOMPLETE"),"bad coverage")
    def deps(ident,depth=0):
        require(depth<=6,"version depth")
        v=s["versions"][ident]
        if v["kind"]=="ROOT":
            own=_closure(families[v["family"]],g)
            if v["family"]=="SYNTHESIS":
                own|=set().union(*(_closure(families[n],g) for n in v["question"]["parents"]))
            return own
        return deps(v["parent"],depth+1)|deps(v["teacher"],depth+1)
    paths={i:deps(i) for active,_ in stages for i in active.values()}
    reference_paths=[_closure(x,g) for x in refs]
    all_paths=set().union(*paths.values(),*reference_paths)
    # Audit all stages, not just the latest (possibly convergent) population.
    reports=[]
    for i,(active,_) in enumerate(stages):
        pairs=[{"families":[a,b],"shared":sorted(paths[active[a]]&paths[active[b]])}
               for a,b in combinations(sorted(active),2)]
        ref=sorted(reference_paths[i]&set().union(*(paths[x] for x in active.values())))
        reports.append({"stage":i,"versions":active,"pair_overlap":pairs,"reference_overlap":ref})
    overlap=any(r["reference_overlap"] or any(x["shared"] for x in r["pair_overlap"]) for r in reports)
    cross_ref=[{"stages":[i,j],"shared":sorted(reference_paths[i]&reference_paths[j])}
               for i,j in combinations(range(len(stages)),2)]
    overlap=overlap or any(x["shared"] for x in cross_ref)
    status=("SHARED_DECLARED_DEPENDENCY_RISK" if overlap else
            "DEPENDENCY_COVERAGE_UNRESOLVED" if lineage["coverage"]!="DECLARED_COMPLETE" else
            "NO_DECLARED_OVERLAP_NOT_PROOF_OF_INDEPENDENCE")
    return {"status":status,"stages":reports,"reference_pair_overlap":cross_ref,
            "version_dependencies":{k:sorted(v) for k,v in paths.items()},
            "all_dependencies":sorted(all_paths),"independence":"NOT_AUTHENTICATED"}

def matches(row,scope):
    return all(row["views"][k]==v for k,v in scope.items())

def discover(root,rh,state,sh,lineage):
    s,stages=replay(root,rh,state,sh)
    audit=dependency_audit(lineage,s,stages)
    changed=len({digest(a) for a,_ in stages})>=2
    candidates=[];rejected=[]
    # Derive bounded scopes from initial observed tokens; no new labels supplied.
    scopes={}
    for row in stages[0][1]:
        for n in (1,2):
            for vs in combinations(VIEWS,n):
                if any(row["views"][v] is None for v in vs):continue
                scope={v:row["views"][v] for v in vs};scopes[digest(scope)]=scope
    require(len(scopes)<=128,"scope bound exceeded; no silent truncation")
    for _,scope in sorted(scopes.items()):
        observations=[];values=set();bad=False;complete=True
        for i,(active,rows) in enumerate(stages):
            matched=[r for r in rows if matches(r,scope)]
            if len(matched)<2:complete=False
            for row in matched:
                p={f:prediction(row,s["versions"],v) for f,v in active.items()}
                values.add(row["label"])
                if any(x!=row["label"] for x in p.values()):bad=True
                observations.append({"stage":i,"id":row["id"],"source_ref":row["source_ref"],
                                     "reference":row["label"],"predictions":p})
        status=("CONTRADICTED_OR_ABSTAINED" if bad or len(values)>1 else
                "INSUFFICIENT_GENERATIONAL_COVERAGE" if not complete or not changed else
                "STABLE_SCOPE_ON_RETAINED_GENERATIONS")
        item={"scope":scope,"expected":next(iter(values)) if len(values)==1 else None,
              "observations":observations,"status":status}
        item["id"]=digest({k:item[k] for k in ("scope","expected")})
        (candidates if status=="STABLE_SCOPE_ON_RETAINED_GENERATIONS" else rejected).append(item)
    return seal({"schema":SCHEMA,"root_sha256":rh,"state_sha256":sh,"lineage":lineage,
                 "dependency_audit":audit,"distinct_active_populations":len({digest(a) for a,_ in stages}),
                 "candidates":candidates,"rejected":rejected,"used_ids":s["used_ids"],"used_refs":s["used_refs"],
                 "status":"STABLE_HYPOTHESES_PROPOSED" if candidates else "NO_STABLE_HYPOTHESIS_DEMONSTRATED",
                 "action_authorized":False})

def freeze(root,rh,state,sh,discovery,dh,candidate_id,probes,*,budget):
    d=checked(discovery,dh,SCHEMA)
    require(discover(root,rh,state,sh,d["lineage"])==discovery,"discovery replay mismatch")
    q=next((x for x in d["candidates"] if x["id"]==candidate_id),None)
    require(q is not None,"unknown stable hypothesis")
    require(type(budget) is int and 0<=budget<=100,"bad budget")
    require(type(probes) is list and 1<=len(probes)<=12,"bad probe roster")
    g=d["lineage"]["graph"];prior=set(d["dependency_audit"]["all_dependencies"])
    seen=set();items=[]
    for p in probes:
        require(type(p) is dict and set(p)=={"id","method","instrument","reference","cost","harm","feasibility"},
                "bad probe")
        require(_text(p["id"]) and p["id"] not in seen and _text(p["method"]) and
                _names(p["instrument"]) and p["instrument"] and _names(p["reference"]) and p["reference"],
                "bad probe identity")
        seen.add(p["id"])
        require(type(p["cost"]) is int and 1<=p["cost"]<=100 and
                (p["harm"] is None or type(p["harm"]) is int and p["harm"]>=0),"bad cost/harm")
        require(p["feasibility"] in ("DECLARED_FEASIBLE","UNKNOWN","UNAVAILABLE"),"bad feasibility")
        a,b=_closure(p["instrument"],g),_closure(p["reference"],g)
        overlap=sorted(((a|b)&prior)|(a&b))
        reasons=[]
        if overlap:reasons.append("SHARED_DECLARED_DEPENDENCY")
        if d["lineage"]["coverage"]!="DECLARED_COMPLETE":reasons.append("DEPENDENCY_COVERAGE_UNRESOLVED")
        if p["cost"]>budget:reasons.append("OVER_BUDGET")
        if p["harm"]!=0:reasons.append("HARM_UNKNOWN_OR_NONZERO")
        if p["feasibility"]!="DECLARED_FEASIBLE":reasons.append("FEASIBILITY_UNRESOLVED")
        items.append({"probe":p,"overlap":overlap,"reasons":reasons})
    eligible=sorted((x for x in items if not x["reasons"]),key=lambda x:(x["probe"]["cost"],x["probe"]["id"]))
    return seal({"schema":TRIAL,"discovery_sha256":dh,"candidate":q,"probes":items,"budget":budget,
                 "selected":eligible[0]["probe"]["id"] if eligible else None,
                 "predictions":{"STABLE_SCOPE":[q["expected"]],"SCOPE_COUNTEREXAMPLE":[1-q["expected"]]},
                 "minimum_compatible_cases":4,"action_authorized":False})

def evaluate(root,rh,state,sh,discovery,dh,trial,th,probe_id,rows,quality):
    t=checked(trial,th,TRIAL)
    require(freeze(root,rh,state,sh,discovery,dh,t["candidate"]["id"],
                   [x["probe"] for x in t["probes"]],budget=t["budget"])==trial,"trial replay mismatch")
    require(t["selected"] is not None and t["selected"]==probe_id,"no eligible frozen probe")
    d=discovery["record"];ids,refs=validate(rows)
    require(not ids&set(d["used_ids"]) and not refs&set(d["used_refs"]),"prior evidence reuse")
    require(type(quality) is dict and set(quality)==ids and all(v in ("DECLARED_USABLE","UNKNOWN","INVALID")
                for v in quality.values()),"bad quality")
    q=t["candidate"];matched=[r for r in rows if matches(r,q["scope"])]
    good=[r for r in matched if quality[r["id"]]=="DECLARED_USABLE"]
    wrong=[r["id"] for r in good if r["label"]!=q["expected"]]
    status=("STABLE_SCOPE_REFUTED" if wrong else
            "INSUFFICIENT_FALSIFICATION_EVIDENCE" if len(good)<t["minimum_compatible_cases"] or len(good)!=len(matched)
            else "STABLE_SCOPE_SURVIVES_DECLARED_PROBE")
    return seal({"trial_sha256":th,"probe_id":probe_id,"status":status,"readings":rows,"quality":quality,
                 "matched_ids":[r["id"] for r in matched],"counterexamples":wrong,
                 "used_ids":sorted(ids|set(d["used_ids"])),"used_refs":sorted(refs|set(d["used_refs"])),
                 "independence":"DECLARED_DISJOINT_NOT_AUTHENTICATED","universal_validity":"NOT_ESTABLISHED",
                 "cause_of_counterexample":"NOT_ESTABLISHED","action_authorized":False,
                 "adoption_authorized":False})
