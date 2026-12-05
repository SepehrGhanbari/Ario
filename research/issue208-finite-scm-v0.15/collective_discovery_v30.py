"""v0.30 collective discovery: neutral elicitation and evidence-linked model revision.

This module stores party answers as declarations, never infers a hidden need
from silence or free text, and only changes the solver model from explicit
structured declarations. New capabilities are hypothetical contracts.
"""
from copy import deepcopy
from predictive_revision import digest
from negotiation_v30 import (
    _validate, _condition, negotiate, SCHEMA as PROBLEM_SCHEMA
)

AGENDA_SCHEMA="ARIO_208_COLLECTIVE_DISCOVERY_AGENDA_V2"
REVISION_SCHEMA="ARIO_208_COLLECTIVE_DISCOVERY_REVISION_V2"
ASSESSMENTS={"SUPPORTED","REJECTED","UNRESOLVED"}
MAX_QUESTIONS=32
MAX_RESPONSES=32

def _wrap(record):
    return {"record":record,"sha256":digest(record)}

def _read(obj,expected,schema):
    if not isinstance(obj,dict) or set(obj)!={"record","sha256"}:
        raise ValueError("Invalid discovery envelope")
    record=obj["record"]
    if not isinstance(record,dict) or record.get("schema")!=schema or digest(record)!=expected or obj["sha256"]!=expected:
        raise ValueError("Discovery digest mismatch")
    return record

def _scalar(value):
    return type(value) in (str,int) and (type(value) is int or bool(value))

def _add_assumption(items,party,kind,target,claim,basis):
    key={"party":party,"kind":kind,"target":target}
    aid=digest({"schema":"ARIO_208_DISCOVERY_ASSUMPTION_V2",**key})
    items.append({**key,"id":aid,"claim":claim,"basis":basis,
                  "status":"UNTESTED_NOT_A_FACT"})

def _question(party,kind,target,prompt,assumption_ids,priority):
    key={"party":party,"kind":kind,"target":target,"template":"v1"}
    return {**key,"id":digest({"schema":"ARIO_208_DISCOVERY_QUESTION_V2",**key}),
            "prompt":prompt,"assumption_ids":sorted(set(assumption_ids)),
            "priority":priority,
            "answer_contract":{"modes":["free_text","none","unsure","other"],
                               "none_is_valid":True,"unsure_is_valid":True,
                               "leading":False,"preferred_answer":None}}

def discover(problem,*,question_budget=16):
    """Create a bounded, non-leading agenda from declared model gaps."""
    if type(question_budget) is not int or not 1<=question_budget<=MAX_QUESTIONS:
        raise ValueError("Question budget must be 1..32")
    _validate(problem)
    baseline=negotiate(problem)
    assumptions=[]
    for party,p in sorted(problem["parties"].items()):
        _add_assumption(assumptions,party,"NEED_LIST_COMPLETENESS","party",
                        "The listed needs and boundaries may not cover every outcome or risk important to this party.",
                        "Only declared needs and boundaries enter the current negotiation model.")
        for component in p["position_components"]:
            if component["kind"]=="boundary":continue
            _add_assumption(assumptions,party,"MEANS_EXHAUSTIVENESS",component["id"],
                            "The stated feature/value may be one means among several that could serve the intended outcome.",
                            "The current position names a feature/value; no alternative route is recorded for this component.")
    for feature,values in sorted(problem["dimensions"].items()):
        _add_assumption(assumptions,None,"OPTION_DOMAIN_COMPLETENESS",feature,
                        "A feasible value, tool, resource, or arrangement may be absent from the declared finite domain.",
                        "Search is exhaustive only over the values currently declared for this feature.")
    _add_assumption(assumptions,None,"SIDE_EFFECT_COVERAGE","global",
                    "A consequence or prerequisite may be absent from the current global rules.",
                    "Only explicit global rules, need predicates, and hard boundaries are simulated.")
    _add_assumption(assumptions,None,"STAKEHOLDER_ROSTER_COMPLETENESS","stakeholders",
                    "A materially affected person or group may not be represented.",
                    "The supplied roster cannot establish that every affected stakeholder is represented.")
    by_key={(a["party"],a["kind"],a["target"]):a["id"] for a in assumptions}
    domain_ids=[a["id"] for a in assumptions if a["kind"]=="OPTION_DOMAIN_COMPLETENESS"]
    side_id=by_key[(None,"SIDE_EFFECT_COVERAGE","global")]
    roster_id=by_key[(None,"STAKEHOLDER_ROSTER_COMPLETENESS","stakeholders")]
    questions=[]
    for party,p in sorted(problem["parties"].items()):
        need_id=by_key[(party,"NEED_LIST_COMPLETENESS","party")]
        questions.append(_question(party,"NEED_COMPLETENESS","party",
            "What important outcome, concern, risk, or condition, if any, is missing from the needs and boundaries currently recorded for you? 'None' and 'unsure' are valid answers.",
            [need_id],0))
        for component in p["position_components"]:
            if component["kind"]=="boundary":continue
            aid=by_key[(party,"MEANS_EXHAUSTIVENESS",component["id"])]
            questions.append(_question(party,"MEANS_ALTERNATIVES",component["id"],
                "What outcome is this element of your proposal intended to protect or achieve, and what other approaches, if any, could achieve that outcome? 'No alternative known' and 'unsure' are valid answers.",
                [aid],1))
        questions.append(_question(party,"CAPABILITY_DISCOVERY","design-space",
            "What tool, resource, service, process, or combination not listed could change the available trade-offs? If any, describe what it enables, what it requires, its costs or risks, and who would operate it. 'None known' and 'unsure' are valid answers.",
            domain_ids+[side_id],2))
        questions.append(_question(party,"CONDITION_CHANGE","acceptability",
            "What change in circumstances, timing, responsibilities, or available resources, if any, would change whether an option is acceptable to you? 'No change' and 'unsure' are valid answers.",
            [need_id,side_id],3))
        questions.append(_question(party,"STAKEHOLDER_COVERAGE","affected-others",
            "Who else, if anyone, could be materially affected by a new arrangement and should be represented before conclusions are drawn? 'No one known' and 'unsure' are valid answers.",
            [roster_id],4))
    questions.sort(key=lambda q:(q["priority"],q["party"],q["kind"],q["target"],q["id"]))
    selected=questions[:question_budget]
    linked={aid for q in selected for aid in q["assumption_ids"]}
    hypotheses=[]
    for a in assumptions:
        statement={
            "NEED_LIST_COMPLETENESS":"An additional need or boundary may be material.",
            "MEANS_EXHAUSTIVENESS":"Another means may satisfy the same underlying outcome.",
            "OPTION_DOMAIN_COMPLETENESS":"An unlisted capability or option value may change the feasible set.",
            "SIDE_EFFECT_COVERAGE":"An unmodelled prerequisite or side effect may alter acceptability.",
            "STAKEHOLDER_ROSTER_COMPLETENESS":"An affected stakeholder may be missing from the represented roster."
        }[a["kind"]]
        hypotheses.append({"id":digest({"assumption_id":a["id"],"statement":statement}),
                            "assumption_id":a["id"],"statement":statement,
                            "status":"UNTESTED_HYPOTHESIS_NOT_A_CLAIM"})
    record={"schema":AGENDA_SCHEMA,"problem_schema":PROBLEM_SCHEMA,
            "problem":deepcopy(problem),"problem_sha256":digest(problem),
            "baseline_negotiation":baseline,"assumptions":assumptions,
            "hypotheses":hypotheses,"questions":selected,
            "question_budget":question_budget,
            "coverage":{"represented_parties":sorted(problem["parties"]),
                        "known_unrepresented_parties":list(problem["unrepresented"]),
                        "questions_generated":len(questions),"questions_selected":len(selected),
                        "unasked_assumption_ids":sorted(a["id"] for a in assumptions if a["id"] not in linked),
                        "roster_completeness":"UNVERIFIED"},
            "semantics":"PARTY_DECLARATIONS_AND_BOUNDED_HYPOTHESES_ONLY",
            "action_authorized":False}
    return _wrap(record)

def _validate_responses(agenda,responses):
    if not isinstance(responses,list) or len(responses)>MAX_RESPONSES:
        raise ValueError("Responses must be a list of at most 32 items")
    questions={q["id"]:q for q in agenda["questions"]}
    seen=set();out=[]
    for response in responses:
        required={"question_id","party","answer"}
        optional={"evidence_refs","assumption_assessments","new_needs","need_updates","capability_proposals","new_stakeholders"}
        if not isinstance(response,dict) or not required<=set(response) or not set(response)<=required|optional:
            raise ValueError("Invalid response schema")
        qid=response["question_id"];party=response["party"];answer=response["answer"]
        if type(qid) is not str or type(party) is not str:
            raise ValueError("Question ID and party must be strings")
        q=questions.get(qid)
        if q is None or qid in seen or party!=q["party"] or type(answer) is not str or not answer.strip() or len(answer)>4000:
            raise ValueError("Unknown, duplicate, misattributed, or empty response")
        seen.add(qid)
        refs=response.get("evidence_refs",[])
        if not isinstance(refs,list) or len(refs)>8 or any(type(x) is not str or not x for x in refs) or len(set(refs))!=len(refs):
            raise ValueError("Invalid response evidence references")
        assessments=response.get("assumption_assessments",[])
        if not isinstance(assessments,list) or len(assessments)>8:
            raise ValueError("Invalid assumption assessments")
        assessed=set()
        for item in assessments:
            if not isinstance(item,dict) or set(item)!={"assumption_id","assessment","rationale"}:
                raise ValueError("Invalid assumption assessment")
            if (type(item["assumption_id"]) is not str or type(item["assessment"]) is not str
                    or item["assumption_id"] not in q["assumption_ids"] or item["assumption_id"] in assessed
                    or item["assessment"] not in ASSESSMENTS or type(item["rationale"]) is not str or not item["rationale"].strip()):
                raise ValueError("Assessment is not linked to this question")
            assessed.add(item["assumption_id"])
        new_needs=response.get("new_needs",[])
        if not isinstance(new_needs,list) or len(new_needs)>4:
            raise ValueError("Invalid new-needs list")
        for n in new_needs:
            if not isinstance(n,dict) or set(n)!={"id","statement","weight","requirements","alternative_requirements","derived_from_components"}:
                raise ValueError("Invalid new need")
            if (type(n["id"]) is not str or not n["id"] or type(n["statement"]) is not str or not n["statement"]
                    or type(n["weight"]) is not int or not 1<=n["weight"]<=1000
                    or not isinstance(n["requirements"],list) or not n["requirements"]
                    or not isinstance(n["alternative_requirements"],list)
                    or not isinstance(n["derived_from_components"],list)
                    or any(type(x) is not str for x in n["derived_from_components"])):
                raise ValueError("Malformed new need")
        updates=response.get("need_updates",[])
        if not isinstance(updates,list) or len(updates)>4:
            raise ValueError("Invalid need-updates list")
        for u in updates:
            if not isinstance(u,dict) or set(u)!={"need_id","statement","weight","requirements","alternative_requirements"}:
                raise ValueError("Invalid need update")
            if (type(u["need_id"]) is not str or not u["need_id"] or type(u["statement"]) is not str or not u["statement"]
                    or type(u["weight"]) is not int or not 1<=u["weight"]<=1000
                    or not isinstance(u["requirements"],list) or not u["requirements"]
                    or not isinstance(u["alternative_requirements"],list)):
                raise ValueError("Malformed need update")
        caps=response.get("capability_proposals",[])
        if not isinstance(caps,list) or len(caps)>4:
            raise ValueError("Invalid capability proposal list")
        for cap in caps:
            if not isinstance(cap,dict) or set(cap)!={"id","statement","feature","value","defaults","need_routes","constraints","cost"}:
                raise ValueError("Invalid capability proposal")
            if (type(cap["id"]) is not str or not cap["id"] or type(cap["statement"]) is not str or not cap["statement"]
                    or type(cap["feature"]) is not str or not cap["feature"] or not _scalar(cap["value"])
                    or not isinstance(cap["defaults"],dict)
                    or any(type(k) is not str or not k for k in cap["defaults"])
                    or any(not _scalar(v) for v in cap["defaults"].values())
                    or not isinstance(cap["need_routes"],list)
                    or not 1<=len(cap["need_routes"])<=4 or not isinstance(cap["constraints"],list)
                    or len(cap["constraints"])>8 or type(cap["cost"]) is not int or not 0<=cap["cost"]<=10000):
                raise ValueError("Malformed capability proposal")
            for route in cap["need_routes"]:
                if not isinstance(route,dict) or set(route)!={"need_id","requirements"}:
                    raise ValueError("Invalid capability need route")
                if (type(route["need_id"]) is not str or not route["need_id"]
                        or not isinstance(route["requirements"],list) or not route["requirements"] or len(route["requirements"])>8):
                    raise ValueError("Malformed capability need route")
        stakeholders=response.get("new_stakeholders",[])
        if not isinstance(stakeholders,list) or len(stakeholders)>8 or any(type(x) is not str or not x for x in stakeholders) or len(set(stakeholders))!=len(stakeholders):
            raise ValueError("Invalid newly identified stakeholders")
        out.append(deepcopy(response))
    return sorted(out,key=lambda x:x["question_id"])

def apply_responses(agenda,expected_digest,responses):
    """Apply explicit structured declarations; retain raw text without inferring needs."""
    old=_read(agenda,expected_digest,AGENDA_SCHEMA)
    if discover(old["problem"],question_budget=old["question_budget"])!=agenda:
        raise ValueError("Prior discovery agenda does not reproduce")
    responses=_validate_responses(old,responses)
    problem=deepcopy(old["problem"])
    original_dimensions=set(problem["dimensions"])
    created_defaults={}
    capability_meta=[]
    capability_by_id={}
    response_for_capability={}
    for response in responses:
        for cap in response.get("capability_proposals",[]):
            cid=cap["id"];feature=cap["feature"];value=cap["value"];defaults=cap["defaults"]
            if cid in capability_by_id:raise ValueError("Duplicate capability ID")
            if feature==problem["cost_feature"]:raise ValueError("Capability cannot replace the cost dimension")
            if feature in created_defaults:
                if defaults!=created_defaults[feature]:raise ValueError("Conflicting defaults for a newly created feature")
                if value in problem["dimensions"][feature]:raise ValueError("Capability value already exists")
                if len(problem["dimensions"][feature])>=5:raise ValueError("Feature domain exceeds five values")
                problem["dimensions"][feature].append(value)
            elif feature in original_dimensions:
                if defaults!={}:raise ValueError("Existing features must not supply new-dimension defaults")
                if value in problem["dimensions"][feature]:raise ValueError("Capability must add a genuinely new feature value")
                if len(problem["dimensions"][feature])>=5:raise ValueError("Feature domain exceeds five values")
                problem["dimensions"][feature].append(value)
            else:
                if len(problem["dimensions"])>=8:raise ValueError("Design space exceeds eight dimensions")
                if set(defaults)!=set(problem["parties"]) or any(not _scalar(v) for v in defaults.values()):
                    raise ValueError("A new feature requires an explicit default for every party")
                vals=list(defaults.values())
                if len(set(vals))!=1 or value in vals:
                    raise ValueError("A new capability requires one shared inactive default and a distinct active value")
                problem["dimensions"][feature]=[vals[0],value]
                for name in problem["parties"]:problem["parties"][name]["proposal"][feature]=defaults[name]
                created_defaults[feature]=deepcopy(defaults)
            if len(problem["dimensions"][feature])>5:raise ValueError("Feature domain exceeds five values")
            for rule in cap["constraints"]:_condition(rule,problem["dimensions"])
            if cap["constraints"]:
                consequent=cap["constraints"][0] if len(cap["constraints"])==1 else {"op":"all","conditions":cap["constraints"]}
                problem["global_rules"].append({"op":"implies",
                    "if":{"feature":feature,"op":"eq","value":value},"then":consequent})
            meta={**deepcopy(cap),"proposed_by":response["party"],"question_id":response["question_id"],
                  "evidence_refs":list(response.get("evidence_refs",[])),
                  "status":"PARTY_PROPOSED_NOT_VERIFIED"}
            capability_by_id[cid]=meta;response_for_capability[cid]=response["question_id"]
            capability_meta.append(meta)
    if capability_meta:
        if "capability_costs" not in problem:problem["capability_costs"]=[]
        for cap in capability_meta:
            problem["capability_costs"].append({"feature":cap["feature"],"value":cap["value"],
                                                "amount":cap["cost"],"capability_id":cap["id"]})
    response_evidence={}
    affected_by_response={}
    need_history=[]
    for response in responses:
        party=response["party"]
        affected=[]
        has_structured=bool(response.get("new_needs") or response.get("need_updates") or response.get("capability_proposals"))
        if has_structured:
            eid="dialogue-"+digest({"question_id":response["question_id"],"party":party,
                                    "answer":response["answer"],"evidence_refs":response.get("evidence_refs",[])})[:24]
            response_evidence[response["question_id"]]=eid
        else:eid=None
        for n in response.get("new_needs",[]):
            if any(x["id"]==n["id"] for x in problem["parties"][party]["needs"]):
                raise ValueError("New need ID already exists")
            need={**deepcopy(n),"evidence_ids":[eid]}
            problem["parties"][party]["needs"].append(need)
            affected.append(n["id"]);need_history.append({"party":party,"need_id":n["id"],"before":None,"after":deepcopy(need)})
        for u in response.get("need_updates",[]):
            needs=problem["parties"][party]["needs"]
            prior=next((x for x in needs if x["id"]==u["need_id"]),None)
            if prior is None:raise ValueError("Need update must refer to the respondent's own existing need")
            before=deepcopy(prior)
            prior.update({"statement":u["statement"],"weight":u["weight"],
                          "requirements":deepcopy(u["requirements"]),
                          "alternative_requirements":deepcopy(u["alternative_requirements"])})
            prior["evidence_ids"]=list(dict.fromkeys(prior["evidence_ids"]+[eid]))
            affected.append(u["need_id"]);need_history.append({"party":party,"need_id":u["need_id"],"before":before,"after":deepcopy(prior)})
        for cap in response.get("capability_proposals",[]):
            for route in cap["need_routes"]:
                if not any(x["id"]==route["need_id"] for x in problem["parties"][party]["needs"]):
                    raise ValueError("A respondent may only link a capability to their own declared need")
                need=next(x for x in problem["parties"][party]["needs"] if x["id"]==route["need_id"])
                group=[{"feature":cap["feature"],"op":"eq","value":cap["value"]}]+deepcopy(route["requirements"])
                need.setdefault("alternative_requirements",[]).append(group)
                if len(need["alternative_requirements"])>8:raise ValueError("Too many alternative need routes")
                need["evidence_ids"]=list(dict.fromkeys(need["evidence_ids"]+[eid]))
                affected.append(route["need_id"])
        affected=sorted(set(affected))
        affected_by_response[response["question_id"]]=affected
        if affected:
            response_evidence.setdefault(response["question_id"],eid)
            problem["evidence"].append({"id":eid,"party":party,"statement":response["answer"],
                "source_ref":(response.get("evidence_refs") or ["party-response:"+response["question_id"]])[0],
                "supports_need_ids":affected})
    new_stakeholders=[]
    for response in responses:
        for name in response.get("new_stakeholders",[]):
            if name in problem["parties"] or name in problem["unrepresented"] or name in new_stakeholders:
                raise ValueError("Duplicate or already represented stakeholder")
            new_stakeholders.append(name)
    problem["unrepresented"].extend(new_stakeholders)
    for cap in capability_meta:
        for route in cap["need_routes"]:
            _condition({"op":"all","conditions":[{"feature":cap["feature"],"op":"eq","value":cap["value"]}]+route["requirements"]},
                       problem["dimensions"])
    revised=negotiate(problem)
    old_future=old["baseline_negotiation"]["record"]["selected"]
    prior_under_new=None
    if old_future is not None:
        old_config=deepcopy(old_future["config"])
        for feature,defaults in created_defaults.items():
            old_config[feature]=next(iter(defaults.values()))
        prior_under_new=next((x for x in revised["record"]["assessments"] if x["config"]==old_config),None)
    selected=revised["record"]["selected"]
    structured_change=bool(capability_meta or need_history or new_stakeholders)
    if not structured_change:status="RESPONSES_RECORDED_NO_STRUCTURED_MODEL_CHANGE"
    elif selected is None:status="NO_SHARED_FUTURE_AFTER_DISCOVERY"
    elif old_future is not None and prior_under_new and prior_under_new["feasible_for_all"] and selected["config"]==prior_under_new["config"]:
        status="PRIOR_FUTURE_RETAINED"
    elif old_future is not None and (prior_under_new is None or not prior_under_new["feasible_for_all"]):
        status="NEW_FUTURE_DISCOVERED"
    else:status="NEGOTIATION_REVISED_AFTER_DISCOVERY"
    selected_caps=selected["selected_capabilities"] if selected else []
    cap_groups={}
    for cap in capability_meta:cap_groups.setdefault(cap["question_id"],set()).add(cap["id"])
    combination_not_preproposed=(len(selected_caps)>1 and not any(set(selected_caps)<=ids for ids in cap_groups.values()))
    assessments=[]
    for response in responses:
        for item in response.get("assumption_assessments",[]):
            assessments.append({"party":response["party"],"question_id":response["question_id"],
                                **deepcopy(item),"status":"PARTY_ASSESSMENT_NOT_VERIFIED"})
    response_records=[]
    for response in responses:
        q=next(q for q in old["questions"] if q["id"]==response["question_id"])
        structured=bool(response.get("new_needs") or response.get("need_updates") or response.get("capability_proposals") or response.get("new_stakeholders"))
        response_records.append({"question_id":response["question_id"],"party":response["party"],
            "kind":q["kind"],"answer":response["answer"],"evidence_refs":list(response.get("evidence_refs",[])),
            "evidence_id":response_evidence.get(response["question_id"]),
            "structured_model_change":structured,
            "status":"STRUCTURED_DECLARATION_RECORDED" if structured else "UNSTRUCTURED_TEXT_RETAINED_NO_AUTOMATIC_NEED_INFERENCE"})
    answered={x["question_id"] for x in responses}
    record={"schema":REVISION_SCHEMA,"agenda_sha256":expected_digest,
        "prior_problem_sha256":old["problem_sha256"],"new_problem_sha256":digest(problem),
        "prior_negotiation_sha256":old["baseline_negotiation"]["sha256"],
        "new_negotiation":revised,"prior_future":old_future,
        "prior_future_under_new_conditions":prior_under_new,"new_future":selected,
        "status":status,"responses":response_records,"assumption_assessments":assessments,
        "assumptions_remain":"UNTESTED_UNLESS_INDEPENDENTLY_VALIDATED",
        "need_history":need_history,"capability_registry":capability_meta,
        "new_features":sorted(created_defaults),"new_stakeholders":new_stakeholders,
        "selected_capability_ids":selected_caps,
        "selected_capability_combination_not_preproposed":combination_not_preproposed,
        "question_coverage":{"answered_ids":sorted(answered),
                             "unanswered_ids":sorted(q["id"] for q in old["questions"] if q["id"] not in answered)},
        "evidence_status":"PARTY_DECLARED_NOT_AUTHENTICATED",
        "agreement_or_consent":"NOT_AUTHENTICATED","action_authorized":False}
    return _wrap(record)
