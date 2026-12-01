"""v0.39: complementarity of distinct declared contributions, not forced consensus.

Replay v0.30; keep ALL parties' needs, boundaries and costs fixed while
restricting which new contributions are available. No inferred mental states
or causal claim about what diversity itself produces in the real world.
"""
from copy import deepcopy
from predictive_revision import digest
from collective_discovery_v30 import discover,apply_responses,_read,AGENDA_SCHEMA
from shared_principles_v37 import _current

SCHEMA="ARIO_208_PLURAL_COMPLEMENTARITY_V1"
def _wrap(r):return {"record":r,"sha256":digest(r)}

def _needs(row,parties):
    return tuple(frozenset(n["id"] for n in row["parties"][p]["need_results"] if n["satisfied"]) for p in parties)

def _summary(row,parties):
    return {"id":row["id"],"config":deepcopy(row["config"]),"cost":row["cost"],
            "selected_capabilities":list(row["selected_capabilities"]),
            "satisfied_needs":{p:sorted(s) for p,s in zip(parties,_needs(row,parties))},
            "unsatisfied_needs":{p:sorted(n["id"] for n in row["parties"][p]["need_results"] if not n["satisfied"]) for p in parties},
            "satisfaction":{p:row["parties"][p]["satisfaction"] for p in parties}}

def analyze(agenda,h,responses):
    a=_read(agenda,h,AGENDA_SCHEMA)
    if discover(a["problem"],question_budget=a["question_budget"])!=agenda:raise ValueError("Agenda does not reproduce")
    revision=apply_responses(agenda,h,responses)
    rr=revision["record"];n=rr["new_negotiation"]["record"];problem=n["problem"]
    parties=sorted(problem["parties"])
    caps={c["id"]:c for c in rr["capability_registry"]}
    # Previously available capabilities remain common to every control.
    owners={cid:c["proposed_by"] for cid,c in caps.items()}
    pools={p:{cid for cid,owner in owners.items() if owner==p} for p in parties}
    contributors=[p for p in parties if pools[p]]
    feasible=[x for x in n["assessments"] if x["feasible_for_all"]]
    entries=[(x,_needs(x,parties),frozenset(x["selected_capabilities"])&caps.keys()) for x in feasible]
    def available(allowed):
        return [e for e in entries if e[2]<=allowed]
    def covers(a,b):
        return a[0]["cost"]<=b[0]["cost"] and all(x>=y for x,y in zip(a[1],b[1]))
    def dominates(a,b):
        return covers(a,b) and (a[0]["cost"]<b[0]["cost"] or a[1]!=b[1])
    common=available(set())
    solos={p:available(pools[p]) for p in contributors}
    removed={p:available(set(caps)-pools[p]) for p in contributors}
    # Preserve each participant's satisfied need IDs, not a summed utility.
    # Equal satisfaction scores with different fulfilled needs are not equivalent.
    frontier=[e for e in entries if not any(dominates(x,e) for x in entries)]
    certificates=[]
    for e in frontier:
        row,needs,used=e
        sources=sorted({owners[cid] for cid in used})
        if len(sources)<2:continue
        losses=[]
        for p in sources:
            alternatives=removed[p]
            substitutes=[x[0]["id"] for x in alternatives if covers(x,e)]
            losses.append({"removed_contributor":p,"disabled_capability_ids":sorted(pools[p]),
                           "feasible_alternatives":len(alternatives),"no_worse_substitute_ids":sorted(substitutes),
                           "necessary_for_this_need_cost_profile":not substitutes})
        if not all(x["necessary_for_this_need_cost_profile"] for x in losses):continue
        if any(covers(x,e) for p in contributors for x in solos[p]) or any(covers(x,e) for x in common):
            continue
        # Every single-source control is reoptimized, not merely the same
        # configuration with an ingredient removed.
        kind="FEASIBILITY_COMPLEMENTARITY" if all(not x["feasible_alternatives"] for x in losses) else "NEED_COST_FRONTIER_COMPLEMENTARITY"
        proposal=_summary(row,parties)
        certificates.append({"option":proposal,"contributors":sources,"kind":kind,
                             "ablation":losses,"status":"CONDITIONAL_DESIGN_SPACE_WITNESS",
                             "capability_need_routes":[{"capability_id":cid,"party":owners[cid],
                                "need_ids":sorted({x["need_id"] for x in caps[cid]["need_routes"]})}
                                for cid in sorted(used)]})
    certificates.sort(key=lambda x:(x["option"]["cost"],x["option"]["id"]))
    missing=problem["unrepresented"]
    status=("NO_COMPLEMENTARITY_WITNESS" if not certificates else
            "PROVISIONAL_COMPLEMENTARITY_INCOMPLETE_COVERAGE" if missing else
            "COMPLEMENTARITY_WITHIN_DECLARED_SCOPE")
    record={"schema":SCHEMA,"agenda_sha256":h,"responses":deepcopy(responses),
            "revision_sha256":revision["sha256"],"revised_problem_sha256":rr["new_problem_sha256"],
            "parties":parties,"unrepresented":list(missing),"candidate_count":n["candidate_count"],
            "feasible_count":len(entries),"frontier_count":len(frontier),
            "contribution_pools":{p:sorted(pools[p]) for p in parties},
            "controls":{"common_only_feasible":len(common),
                        "single_source_feasible":{p:len(solos[p]) for p in contributors},
                        "leave_one_source_out_feasible":{p:len(removed[p]) for p in contributors},
                        "needs_boundaries_costs":"IDENTICAL_IN_ALL_CONTROLS"},
            "certificates":certificates,"suggested_option":certificates[0]["option"]["id"] if certificates else None,
            "status":status,"semantics":"CONTRIBUTION_AVAILABILITY_ABLATION_NOT_HOMOGENEOUS_PEOPLE",
            "normative_diversity_causality":"NOT_IDENTIFIED","agreement_or_consent":"NOT_AUTHENTICATED",
            "action_authorized":False}
    return _wrap(record)

def review(agenda,h,analysis,ah,option_id,histories):
    rec=analysis["record"]
    if analysis["sha256"]!=ah or digest(rec)!=ah or rec["schema"]!=SCHEMA or analyze(agenda,h,rec["responses"])!=analysis:
        raise ValueError("Analysis does not reproduce")
    cert=next((x for x in rec["certificates"] if x["option"]["id"]==option_id),None)
    if cert is None:raise ValueError("Unknown certified option")
    prop={"analysis_sha256":ah,"option_id":option_id,"scope":"DECLARED_OPTION_NOT_SHARED_VALUE"}
    ph=digest(prop)
    states=_current(histories,rec["parties"],"plural-option:"+option_id,ph)
    values={s["state"] for s in states.values()}
    status=("DISSENT_RETAINED" if "DISSENT" in values else
            "DECLARED_OPTION_ENDORSEMENT_WITHIN_SCOPE" if values=={"DECLARED_ENDORSEMENT"} and not rec["unrepresented"] else
            "OPTION_REVIEW_UNRESOLVED")
    return _wrap({"schema":"ARIO_208_PLURAL_OPTION_REVIEW_V1","proposition":prop,"proposition_sha256":ph,
                  "participants":states,"unrepresented":rec["unrepresented"],"status":status,
                  "shared_values_required":False,"consent":"NOT_AUTHENTICATED","action_authorized":False})
