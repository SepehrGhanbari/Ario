"""Compose replayed experience fragments into a missing future capability.

Target fragment effects are declared adaptation hypotheses, not source
measurements. Search two-fragment orders, replay and diagnose failures.
"""
from dataclasses import dataclass, replace
from itertools import permutations
from research import ethical_future_capability as future
from research import ethical_constructive_imagination as imagination
from research import recurrence_prevention as prevention
from research import action_omission_review as paired

PROFILE = "ARIO-CAPABILITY-COMPOSITION-0.1"
MAX_FRAGMENTS = 8


@dataclass(frozen=True)
class Fragment:
    domain: str
    source_principles: tuple
    source_inputs: dict
    source_report_sha256: str
    source_action_id: str
    target: imagination.Transition
    adaptation_ref: str


def _check(sequence, contract, world, start, *, check_blocked=True):
    """Replay every internal step, preserving failures and cumulative budgets."""
    state = start
    states = [list(state)]
    cost = 0
    collateral = (0,) * len(start)
    for i, f in enumerate(sequence):
        a = f.target
        if a.feasibility == "NO" or a.permission == "NO":
            return {"result": "EXCLUDED_FRAGMENT", "failed_step": i, "states": states}
        nxt = imagination._forward(state, a, world.intermediate_ceiling)
        if nxt is None:
            reason = ("PRECONDITION_NOT_MET" if not all(lo <= x <= hi for x,(lo,hi)
                      in zip(state,a.requires)) else "INTERMEDIATE_LIMIT")
            return {"result": reason, "failed_step": i, "states": states}
        if check_blocked and any((b.permission == "NO" or b.feasibility == "NO")
                and imagination._forward(state,b,world.intermediate_ceiling)==nxt
                for b in world.transitions):
            return {"result": "KNOWN_EXCLUDED_EDGE", "failed_step": i, "states": states}
        cost += a.cost
        collateral = tuple(x+y for x,y in zip(collateral,a.collateral))
        states.append(list(nxt))
        state = nxt
        if cost > contract["max_cost"]:
            return {"result": "COST_BUDGET_EXCEEDED", "failed_step": i,
                    "states": states, "cost": cost, "collateral": list(collateral)}
        if not imagination._inside(collateral, contract["max_collateral"]):
            return {"result": "COLLATERAL_BUDGET_EXCEEDED", "failed_step": i,
                    "states": states, "cost": cost, "collateral": list(collateral)}
    return {"result": "MODEL_CONTRACT_MET" if list(state)==contract["required_post_state"]
            else "POST_STATE_MISMATCH", "states": states, "cost": cost,
            "collateral": list(collateral)}


def assess(principles, fragments, *, expected_future_sha256, candidate_id,
           expected_imagination_sha256, **kwargs):
    """Replay the missing contract and donor paths; propose conditional designs.

    Donor paths must actually contain the source action. Caller declares the
    destination adaptation model; no automatic semantic role discovery.
    A failed ordering can motivate a different order, never an invented
    observation or an automatic relaxation of cost/harm constraints.
    """
    r = {"profile": PROFILE, "status": "UNKNOWN", "parent_sha256": None,
         "contract_id": candidate_id if paired._id(candidate_id) else None,
         "fragments": [], "attempts": [], "design_ids": [], "redesigns": [],
         "unresolved": [], "actual_capability_exists": "NOT_ESTABLISHED",
         "actual_goal_achieved": False, "action_authorization": "NONE",
         "historical_mutation": "NONE", "runtime_rule_installed": False}

    def finish():
        r["record_sha256"] = prevention._digest(r)
        return r

    p = future.assess(principles, expected_imagination_sha256=expected_imagination_sha256,
                      **kwargs)
    r["parent_sha256"] = p["record_sha256"]
    selected = [x for x in p["candidates"] if x["candidate_id"]==candidate_id]
    if (p["record_sha256"]!=expected_future_sha256
            or p["status"]!="MISSING_CAPABILITY_CONTRACTS_PROPOSED" or len(selected)!=1):
        r["unresolved"].append("MISSING_CONTRACT_REPLAY_NOT_ESTABLISHED")
        return finish()
    gap = selected[0]
    contract = gap["contract"]
    world = kwargs["world"]
    if (type(fragments) is not tuple or not 2<=len(fragments)<=MAX_FRAGMENTS
            or not all(type(f) is Fragment and paired._id(f.domain)
                and paired._id(f.source_action_id) and paired._id(f.adaptation_ref)
                and type(f.target) is imagination.Transition for f in fragments)
            or len({f.target.action_id for f in fragments})!=len(fragments)):
        r["unresolved"].append("INVALID_FRAGMENT_COLLECTION")
        return finish()
    fragments = sorted(fragments, key=lambda f:f.target.action_id)
    for f in fragments:
        try:
            source = imagination.assess(f.source_principles, **f.source_inputs)
            sw = f.source_inputs["world"]
            source_actions = [a for a in sw.transitions if a.action_id==f.source_action_id]
            donor_paths = [x["path_id"] for x in source["paths"]
                           if f.source_action_id in x["actions"]
                           and x["disposition"]=="MODEL_COMPATIBLE_PATH"]
            if (source["record_sha256"]!=f.source_report_sha256
                    or source["status"]!="MODEL_COMPATIBLE_FUTURE_PATHS"
                    or not donor_paths or len(source_actions)!=1
                    or not imagination._valid(replace(world,transitions=(f.target,)),
                                              world.interests)):
                raise ValueError("DONOR_OR_ADAPTATION_NOT_ESTABLISHED")
        except (TypeError, ValueError, KeyError, AttributeError):
            r["unresolved"].append("DONOR_OR_ADAPTATION_NOT_ESTABLISHED:"+f.target.action_id)
            return finish()
        from dataclasses import asdict
        r["fragments"].append({"domain": f.domain, "source_sha256": source["record_sha256"],
                               "source_action": asdict(source_actions[0]),
                               "source_path_ids": donor_paths,
                               "target_hypothesis": asdict(f.target),
                               "adaptation_ref": f.adaptation_ref})
    start = tuple(x[0] for x in contract["requires"])
    by_order = {}
    for a,b in permutations(fragments,2):
        if a.domain==b.domain or a.source_report_sha256==b.source_report_sha256:
            continue
        order = (a.target.action_id,b.target.action_id)
        full = _check((a,b),contract,world,start)
        single_a = _check((a,),contract,world,start)
        single_b = _check((b,),contract,world,start)
        enough_steps = len(gap["prefix"])+2+len(gap["suffix"])<=kwargs["max_steps"]
        # Replay the original prefix/suffix with the composed bridge.
        trace = gap["conditional_trace"]
        i = len(gap["prefix"])
        combined = trace[:i]+full["states"]+trace[i+2:] if full["result"]=="MODEL_CONTRACT_MET" else None
        if combined is not None and len({tuple(s) for s in combined})!=len(combined):
            full["result"] = "REPEATED_STATE_IN_FULL_PATH"
        necessary = all(x["result"]!="MODEL_CONTRACT_MET" for x in (single_a,single_b))
        supported = full["result"]=="MODEL_CONTRACT_MET" and enough_steps and necessary
        entry = {"order": list(order), "full": full, "without_first": single_b,
                 "without_second": single_a, "both_fragments_necessary_in_model": necessary,
                 "step_budget_met": enough_steps, "conditional_full_trace": combined,
                 "disposition": "CONDITIONAL_COMPOSED_DESIGN" if supported else "REJECTED_DESIGN",
                 "test_plan": {"measure_each_intermediate_state": True,
                               "retest_each_fragment_alone": True,
                               "verify_actual_cost_collateral_and_permissions": True,
                               "execute": "PROPOSED_ONLY"}}
        entry["design_id"] = prevention._digest(entry)
        r["attempts"].append(entry)
        by_order[order] = entry
        if supported:
            r["design_ids"].append(entry["design_id"])
    for order, entry in by_order.items():
        other = by_order.get(tuple(reversed(order)))
        if (entry["disposition"]=="REJECTED_DESIGN" and other
                and other["disposition"]=="CONDITIONAL_COMPOSED_DESIGN"):
            r["redesigns"].append({"failed_design_id":entry["design_id"],
                "diagnosis":entry["full"]["result"], "change":"REVERSE_FRAGMENT_ORDER",
                "replacement_design_id":other["design_id"]})
    r["status"] = ("COMPOSED_CAPABILITY_DESIGNS_PROPOSED" if r["design_ids"]
                   else "NO_COMPOSED_DESIGN_WITHIN_BOUNDED_GRAMMAR")
    return finish()
