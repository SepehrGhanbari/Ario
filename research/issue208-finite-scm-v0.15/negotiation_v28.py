"""v0.28: evidence-linked decomposition and synthesis of shared third options.

The engine evaluates declared, finite design spaces. It never infers private
mental states or authenticates evidence, agreement, or consent.
"""
from itertools import product
from predictive_revision import digest

SCHEMA="ARIO_208_NEGOTIATION_PROBLEM_V1"
RESULT_SCHEMA="ARIO_208_NEGOTIATION_RESULT_V1"
REVISION_SCHEMA="ARIO_208_NEGOTIATION_REVISION_V1"
KINDS=("means","end","boundary")
OPS=("eq","ne","in","gte","lte")
MAX_CANDIDATES=4096

def _wrap(record):
    return {"record":record,"sha256":digest(record)}

def _read(result,sha,schema):
    if not isinstance(result,dict) or set(result)!={"record","sha256"}:
        raise ValueError("Invalid result envelope")
    r=result["record"]
    if r.get("schema")!=schema or digest(r)!=sha or result["sha256"]!=sha:
        raise ValueError("Result digest mismatch")
    return r

def _scalar(x):
    return type(x) in (str,int) and (type(x) is int or bool(x))

def _condition(rule,dimensions,*,global_rule=False):
    if not isinstance(rule,dict):raise ValueError("Condition must be an object")
    op=rule.get("op")
    if op in OPS:
        expected={"feature","op","value"} if op!="in" else {"feature","op","values"}
        if set(rule)!=expected or type(rule["feature"]) is not str or rule["feature"] not in dimensions:
            raise ValueError("Invalid feature condition")
        domain=dimensions[rule["feature"]]
        if op=="in":
            vals=rule["values"]
            if (not isinstance(vals,list) or not vals or any(not _scalar(v) for v in vals)
                    or len(set(vals))!=len(vals) or any(v not in domain for v in vals)):
                raise ValueError("Invalid membership condition")
        elif op in ("eq","ne"):
            if rule["value"] not in domain:raise ValueError("Condition value outside domain")
        elif type(rule["value"]) is not int or any(type(v) is not int for v in domain):
            raise ValueError("Ordered comparisons require integer domains")
        return
    if global_rule and op in ("sum_lte","sum_gte"):
        if set(rule)!={"op","features","value"} or not isinstance(rule["features"],list) or len(rule["features"])<2:
            raise ValueError("Invalid sum condition")
        if (any(type(f) is not str for f in rule["features"])
                or len(set(rule["features"]))!=len(rule["features"])
                or any(f not in dimensions for f in rule["features"])):
            raise ValueError("Invalid sum features")
        if type(rule["value"]) is not int or any(type(v) is not int for f in rule["features"] for v in dimensions[f]):
            raise ValueError("Sum conditions require integer domains")
        return
    raise ValueError("Unsupported condition operator")

def _matches(rule,config):
    op=rule["op"]
    if op=="sum_lte":return sum(config[f] for f in rule["features"])<=rule["value"]
    if op=="sum_gte":return sum(config[f] for f in rule["features"])>=rule["value"]
    x=config[rule["feature"]]
    if op=="eq":return x==rule["value"]
    if op=="ne":return x!=rule["value"]
    if op=="in":return x in rule["values"]
    if op=="gte":return x>=rule["value"]
    if op=="lte":return x<=rule["value"]
    raise ValueError("Unsupported condition")

def _validate(problem):
    required={"schema","dimensions","cost_feature","budget","global_rules","parties","evidence","unrepresented"}
    if not isinstance(problem,dict) or set(problem)!=required or problem["schema"]!=SCHEMA:
        raise ValueError("Invalid negotiation problem schema")
    dims=problem["dimensions"]
    if not isinstance(dims,dict) or not 2<=len(dims)<=8:
        raise ValueError("Two to eight design dimensions required")
    for name,values in dims.items():
        if type(name) is not str or not name or not isinstance(values,list) or not 1<=len(values)<=5:
            raise ValueError("Invalid design dimension")
        if any(not _scalar(v) for v in values) or len(set(values))!=len(values):
            raise ValueError("Dimension values must be unique strings or integers")
    combinations=1
    for values in dims.values():combinations*=len(values)
    if combinations>MAX_CANDIDATES:raise ValueError("Finite design space exceeds candidate bound")
    cost_feature=problem["cost_feature"]
    if cost_feature not in dims or any(type(v) is not int or v<0 for v in dims[cost_feature]):
        raise ValueError("Cost feature must have nonnegative integer values")
    if type(problem["budget"]) is not int or not 0<=problem["budget"]<=10000:
        raise ValueError("Invalid global budget")
    if not isinstance(problem["global_rules"],list):raise ValueError("Global rules must be a list")
    for rule in problem["global_rules"]:_condition(rule,dims,global_rule=True)
    parties=problem["parties"]
    if not isinstance(parties,dict) or not 2<=len(parties)<=8:
        raise ValueError("Two to eight explicit parties required")
    unrepresented=problem["unrepresented"]
    if (not isinstance(unrepresented,list) or any(type(x) is not str or not x for x in unrepresented)
            or len(set(unrepresented))!=len(unrepresented)):
        raise ValueError("Invalid unrepresented-party list")
    evidence=problem["evidence"]
    if not isinstance(evidence,list):raise ValueError("Evidence must be a list")
    evidence_by_id={}
    for e in evidence:
        if not isinstance(e,dict) or set(e)!={"id","party","statement","source_ref","supports_need_ids"}:
            raise ValueError("Invalid evidence record")
        if any(type(e[k]) is not str or not e[k] for k in ("id","party","statement","source_ref")):
            raise ValueError("Evidence requires an ID, party, statement and source reference")
        ids=e["supports_need_ids"]
        if (not isinstance(ids,list) or not ids or any(type(x) is not str or not x for x in ids)
                or len(set(ids))!=len(ids)):
            raise ValueError("Evidence must explicitly identify supported needs")
        if e["id"] in evidence_by_id:raise ValueError("Duplicate evidence ID")
        evidence_by_id[e["id"]]=e
    all_component_ids={}
    all_need_ids={}
    for name,p in parties.items():
        if type(name) is not str or not name or not isinstance(p,dict) or set(p)!={"proposal","position_components","needs","hard_boundaries","minimum_satisfaction"}:
            raise ValueError("Invalid party declaration")
        proposal=p["proposal"]
        if not isinstance(proposal,dict) or set(proposal)!=set(dims) or any(proposal[f] not in dims[f] for f in dims):
            raise ValueError("Each proposal must assign every design dimension")
        comps=p["position_components"]
        if not isinstance(comps,list):raise ValueError("Position components must be a list")
        component_ids=set()
        for c in comps:
            if not isinstance(c,dict) or set(c)!={"id","kind","statement","feature","value"}:
                raise ValueError("Invalid position component")
            if type(c["id"]) is not str or not c["id"] or c["id"] in component_ids:
                raise ValueError("Duplicate or empty component ID")
            if c["kind"] not in KINDS or type(c["statement"]) is not str or not c["statement"]:
                raise ValueError("Invalid component kind or statement")
            if (type(c["feature"]) is not str or c["feature"] not in dims
                    or c["value"] not in dims[c["feature"]] or proposal[c["feature"]]!=c["value"]):
                raise ValueError("Position component must match the party's proposal")
            component_ids.add(c["id"])
        all_component_ids[name]=component_ids
        needs=p["needs"]
        if not isinstance(needs,list) or not needs:raise ValueError("Each party must declare at least one evidenced need")
        need_ids=set()
        for need in needs:
            if not isinstance(need,dict) or set(need)!={"id","statement","weight","requirements","evidence_ids","derived_from_components"}:
                raise ValueError("Invalid need declaration")
            if type(need["id"]) is not str or not need["id"] or need["id"] in need_ids:
                raise ValueError("Duplicate or empty need ID")
            if type(need["statement"]) is not str or not need["statement"]:
                raise ValueError("Need statement required")
            if type(need["weight"]) is not int or not 1<=need["weight"]<=1000:
                raise ValueError("Need weight must be a positive declared integer")
            if not isinstance(need["requirements"],list) or not need["requirements"]:
                raise ValueError("Each need requires at least one operational condition")
            for rule in need["requirements"]:_condition(rule,dims)
            ev=need["evidence_ids"]
            if not isinstance(ev,list) or not ev or any(type(x) is not str or not x for x in ev) or len(set(ev))!=len(ev):
                raise ValueError("Each need requires explicit evidence references")
            derived=need["derived_from_components"]
            if (not isinstance(derived,list) or any(type(x) is not str for x in derived)
                    or len(set(derived))!=len(derived) or any(x not in component_ids for x in derived)):
                raise ValueError("Need references unknown position components")
            required_features={rule["feature"] for rule in need["requirements"]}
            if any(next(c for c in comps if c["id"]==cid)["feature"] not in required_features for cid in derived):
                raise ValueError("A linked position component must support a declared need dimension")
            need_ids.add(need["id"])
        all_need_ids[name]=need_ids
        if type(p["minimum_satisfaction"]) is not int or not 0<=p["minimum_satisfaction"]<=1000:
            raise ValueError("Invalid minimum satisfaction")
        if not isinstance(p["hard_boundaries"],list):raise ValueError("Hard boundaries must be a list")
        for rule in p["hard_boundaries"]:_condition(rule,dims)
    if any(e["party"] not in parties or any(n not in all_need_ids[e["party"]] for n in e["supports_need_ids"]) for e in evidence):
        raise ValueError("Evidence references an unknown party or need")
    for name,p in parties.items():
        for need in p["needs"]:
            for eid in need["evidence_ids"]:
                e=evidence_by_id.get(eid)
                if not e or e["party"]!=name or need["id"] not in e["supports_need_ids"]:
                    raise ValueError("Need evidence must be party-specific and explicitly linked")
    return dims,evidence_by_id

def _decompose(problem,evidence_by_id):
    out={}
    for name,p in sorted(problem["parties"].items()):
        groups={kind:[] for kind in KINDS}
        for c in p["position_components"]:
            groups[c["kind"]].append(dict(c))
        effective_boundaries=list(p["hard_boundaries"])+[
            {"feature":c["feature"],"op":"eq","value":c["value"]}
            for c in p["position_components"] if c["kind"]=="boundary"]
        needs=[]
        for n in p["needs"]:
            needs.append({"id":n["id"],"statement":n["statement"],"weight":n["weight"],
                          "requirements":n["requirements"],
                          "derived_from_components":n["derived_from_components"],
                          "evidence":[{"id":eid,"statement":evidence_by_id[eid]["statement"],
                                       "source_ref":evidence_by_id[eid]["source_ref"],
                                       "status":"PARTY_DECLARED_NOT_AUTHENTICATED"} for eid in n["evidence_ids"]]})
        out[name]={"original_proposal":p["proposal"],"position_decomposition":groups,
                   "underlying_needs":needs,"hard_boundaries":effective_boundaries,
                   "minimum_satisfaction":p["minimum_satisfaction"]}
    return out

def _position_conflicts(problem):
    names=sorted(problem["parties"]);out=[]
    for feature in problem["dimensions"]:
        values={name:problem["parties"][name]["proposal"][feature] for name in names}
        if len(set(values.values()))>1:
            out.append({"feature":feature,"proposed_values":values,
                        "component_statements":{name:[c["statement"] for c in problem["parties"][name]["position_components"] if c["feature"]==feature] for name in names},
                        "interpretation":"DECLARED_POSITION_CONFLICT_NOT_PROOF_OF_INCOMPATIBLE_NEEDS"})
    return out

def _evaluate(problem,config,evidence_by_id,proposal_configs):
    cost=config[problem["cost_feature"]]
    global_results=[{"rule":rule,"satisfied":_matches(rule,config)} for rule in problem["global_rules"]]
    global_violations=[{"rule":x["rule"],"reason":"GLOBAL_RULE"} for x in global_results if not x["satisfied"]]
    if cost>problem["budget"]:global_violations.append({"feature":problem["cost_feature"],"value":cost,"reason":"GLOBAL_BUDGET"})
    party_results={}
    for name,p in sorted(problem["parties"].items()):
        total=sum(n["weight"] for n in p["needs"]);earned=0;need_results=[]
        for n in p["needs"]:
            tests=[_matches(rule,config) for rule in n["requirements"]]
            satisfied=all(tests)
            if satisfied:earned+=n["weight"]
            need_results.append({"id":n["id"],"statement":n["statement"],"satisfied":satisfied,
                                 "weight":n["weight"],"requirements":n["requirements"],
                                 "requirement_results":tests,"derived_from_components":n["derived_from_components"],
                                 "evidence_ids":n["evidence_ids"],
                                 "evidence_status":"PARTY_DECLARED_NOT_AUTHENTICATED"})
        score=earned*1000//total
        boundary_rules=list(p["hard_boundaries"])+[
            {"feature":c["feature"],"op":"eq","value":c["value"]}
            for c in p["position_components"] if c["kind"]=="boundary"]
        boundaries=[{"rule":rule,"satisfied":_matches(rule,config)} for rule in boundary_rules]
        violations=[x["rule"] for x in boundaries if not x["satisfied"]]
        eligible=not violations and score>=p["minimum_satisfaction"]
        party_results[name]={"need_results":need_results,"satisfaction":score,
                             "minimum_satisfaction":p["minimum_satisfaction"],
                             "hard_boundary_results":boundaries,"hard_boundary_violations":violations,
                             "proposal_distance":sum(config[f]!=p["proposal"][f] for f in config),
                             "eligible_under_declared_criteria":eligible,
                             "actual_acceptance_or_consent":"NOT_AUTHENTICATED"}
    matches=sorted(name for name,cfg in proposal_configs.items() if cfg==config)
    novel=[{"feature":f,"value":config[f]} for f in config
           if config[f] not in {p["proposal"][f] for p in problem["parties"].values()}]
    composition=[]
    for f,value in config.items():
        sources=sorted(name for name,p in problem["parties"].items() if p["proposal"][f]==value)
        composition.append({"feature":f,"value":value,"source_parties":sources,
                            "origin":"NEW_VALUE_IN_DECLARED_DOMAIN" if not sources else
                                     "SHARED_POSITION_VALUE" if len(sources)>1 else "BORROWED_FROM_POSITION"})
    cid=digest({"config":config})
    return {"id":cid,"config":dict(config),"kind":"EXISTING_PROPOSAL" if matches else "SYNTHESIZED_THIRD_OPTION",
            "matches_original_proposals":matches,"novel_feature_assignments":novel,
            "composition_trace":composition,"cost":cost,"global_rule_results":global_results,"global_violations":global_violations,
            "parties":party_results,
            "feasible_for_all":not global_violations and all(x["eligible_under_declared_criteria"] for x in party_results.values())}

def _dominates(a,b,names):
    av=[a["parties"][n]["satisfaction"] for n in names]
    bv=[b["parties"][n]["satisfaction"] for n in names]
    no_worse=all(x>=y for x,y in zip(av,bv)) and a["cost"]<=b["cost"]
    strictly_better=any(x>y for x,y in zip(av,bv)) or a["cost"]<b["cost"]
    return no_worse and strictly_better

def negotiate(problem):
    dims,evidence_by_id=_validate(problem)
    proposal_configs={name:p["proposal"] for name,p in problem["parties"].items()}
    names=sorted(problem["parties"])
    assessments=[]
    for values in product(*(dims[f] for f in dims)):
        config=dict(zip(dims,values))
        assessments.append(_evaluate(problem,config,evidence_by_id,proposal_configs))
    feasible=[x for x in assessments if x["feasible_for_all"]]
    frontier=[x for x in feasible if not any(_dominates(y,x,names) for y in feasible)]
    selected=min(frontier,key=lambda x:(-min(x["parties"][n]["satisfaction"] for n in names),
                                        -sum(x["parties"][n]["satisfaction"] for n in names),
                                        x["cost"],x["id"])) if frontier else None
    rankings={}
    for name in names:
        rankings[name]=[{"candidate_id":x["id"],"satisfaction":x["parties"][name]["satisfaction"],
                         "eligible":x["parties"][name]["eligible_under_declared_criteria"],
                         "proposal_distance":x["parties"][name]["proposal_distance"],
                         "kind":x["kind"]}
                        for x in sorted(assessments,key=lambda x:(-x["parties"][name]["satisfaction"],
                                                                   x["parties"][name]["proposal_distance"],
                                                                   x["cost"],x["id"]))[:10]]
    conflicts=_position_conflicts(problem)
    rejected={}
    for x in assessments:
        if x["feasible_for_all"]:continue
        reasons=[v["reason"] for v in x["global_violations"]]
        for name,p in x["parties"].items():
            if not p["eligible_under_declared_criteria"]:
                reasons.extend("PARTY_BOUNDARY:"+name for _ in p["hard_boundary_violations"])
                if p["satisfaction"]<p["minimum_satisfaction"]:reasons.append("PARTY_NEED_THRESHOLD:"+name)
        for reason in reasons:rejected[reason]=rejected.get(reason,0)+1
    if selected is None:status="NO_SHARED_SOLUTION_IN_DECLARED_SEARCH_SPACE"
    elif selected["kind"]=="SYNTHESIZED_THIRD_OPTION":
        status="PROVISIONAL_THIRD_OPTION_INCOMPLETE_COVERAGE" if problem["unrepresented"] else "SHARED_THIRD_OPTION_WITHIN_DECLARED_SCOPE"
    else:
        status="PROVISIONAL_EXISTING_PROPOSAL_INCOMPLETE_COVERAGE" if problem["unrepresented"] else "SHARED_EXISTING_PROPOSAL_WITHIN_DECLARED_SCOPE"
    record={"schema":RESULT_SCHEMA,"problem_sha256":digest(problem),"problem":problem,
            "position_decomposition":_decompose(problem,evidence_by_id),
            "position_conflicts":conflicts,"party_rankings":rankings,
            "assessments":assessments,"candidate_count":len(assessments),
            "feasible_count":len(feasible),"feasible_third_option_count":sum(x["kind"]=="SYNTHESIZED_THIRD_OPTION" for x in feasible),
            "pareto_frontier_ids":sorted(x["id"] for x in frontier),"selected":selected,
            "rejected_reason_counts":dict(sorted(rejected.items())),
            "status":status,
            "no_agreement_explanation":None if selected else
              "No candidate satisfied every represented party's declared needs and hard boundaries together with the global rules and budget within the exhaustively searched finite design space.",
            "search":{"exhaustive":True,"candidate_bound":MAX_CANDIDATES,
                      "dimensions":list(dims),"declared_scope_only":True},
            "coverage":{"represented":names,"unrepresented":list(problem["unrepresented"]),
                        "declared_scope_complete":not bool(problem["unrepresented"]),
                        "universal_representation_claim":False},
            "evidence":"PARTY_DECLARED_NOT_AUTHENTICATED",
            "agreement_or_consent":"NOT_AUTHENTICATED",
            "action_authorized":False}
    return _wrap(record)

def revise(previous,previous_sha256,new_problem,*,evidence_id):
    old=_read(previous,previous_sha256,RESULT_SCHEMA)
    if negotiate(old["problem"])!=previous:raise ValueError("Prior negotiation does not reproduce")
    if type(evidence_id) is not str or not evidence_id:raise ValueError("Evidence reference required")
    new=negotiate(new_problem);nr=new["record"]
    old_future=old["selected"]
    old_config=old_future["config"] if old_future else None
    prior_under_new=next((x for x in nr["assessments"] if x["config"]==old_config),None) if old_config else None
    if old_future is None:status="NO_PRIOR_AGREEMENT"
    elif prior_under_new is None:status="PRIOR_FUTURE_OUTSIDE_NEW_SEARCH_SPACE"
    elif not prior_under_new["feasible_for_all"]:
        status="AGREEMENT_WITHDRAWN" if nr["selected"] is None else "AGREEMENT_REVISED"
    elif nr["selected"] and nr["selected"]["config"]==old_config:status="AGREEMENT_RETAINED"
    else:status="AGREEMENT_REVISED"
    return _wrap({"schema":REVISION_SCHEMA,"prior_result_sha256":previous_sha256,
                  "new_result_sha256":new["sha256"],"evidence_id":evidence_id,
                  "evidence_status":"DECLARED_NOT_AUTHENTICATED",
                  "prior_future":old_future,"prior_future_under_new_conditions":prior_under_new,
                  "new_future":nr["selected"],"status":status,"new_negotiation":new,
                  "agreement_or_consent":"NOT_AUTHENTICATED","action_authorized":False})
