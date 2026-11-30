"""Infer missing capability contracts by connecting two bounded reachability frontiers.

A contract is a desired effect, not an implementation or empirical capability.
"""
from itertools import product
from research import ethical_constructive_imagination as imagination
from research import recurrence_prevention as prevention

PROFILE = "ARIO-FUTURE-CAPABILITY-INVENTION-0.1"
MAX_FRONTIER = 4096
MAX_PAIRS = 50000
MAX_CANDIDATES = 512


def _frontier(seeds, actions, world, depth, cost_budget, collateral_budget, reverse):
    zero = (0,) * len(world.initial)
    stack = [(s, (s,), (), 0, zero) for s in reversed(seeds)]
    rows = []
    while stack:
        state, states, path, cost, harms = stack.pop()
        rows.append((state, states, path, cost, harms))
        if len(rows) + len(stack) > MAX_FRONTIER:
            raise ValueError("FRONTIER_BUDGET_EXCEEDED")
        if len(path) == depth:
            continue
        for a in reversed(actions):
            if reverse:
                nxt = tuple(x-d for x,d in zip(state,a.delta))
                if imagination._forward(nxt,a,world.intermediate_ceiling) != state:
                    continue
            else:
                nxt = imagination._forward(state,a,world.intermediate_ceiling)
            if (nxt is None or nxt in states
                    or not imagination._inside(nxt,world.intermediate_ceiling)):
                continue
            nc = cost+a.cost
            nh = tuple(x+y for x,y in zip(harms,a.collateral))
            if nc <= cost_budget and imagination._inside(nh,collateral_budget):
                stack.append((nxt,states+(nxt,),path+(a,),nc,nh))
    return rows


def assess(principles, *, expected_imagination_sha256, **kwargs):
    """Replay the existing no-path result; hypothesize one missing transition.

    Existing permitted/feasible transitions are reused; unknown ones retain
    their dependencies. No new effect is inferred to be physically achievable.
    """
    r = {"profile": PROFILE, "status": "UNKNOWN", "parent_sha256": None,
         "forward_frontier_size": 0, "backward_frontier_size": 0,
         "pairs_examined": 0, "excluded_existing_edges": 0, "candidates": [],
         "minimal_effect_candidate_ids": [], "unresolved": [],
         "actual_capability_exists": "NOT_ESTABLISHED", "actual_goal_achieved": False,
         "action_authorization": "NONE", "historical_mutation": "NONE",
         "runtime_rule_installed": False}

    def finish():
        r["record_sha256"] = prevention._digest(r)
        return r

    try:
        p = imagination.assess(principles, **kwargs)
    except (TypeError, ValueError, KeyError, AttributeError):
        r["unresolved"].append("INVALID_IMAGINATION_INPUT")
        return finish()
    r["parent_sha256"] = p["record_sha256"]
    if p["record_sha256"] != expected_imagination_sha256 or p["status"] == "UNKNOWN":
        r["unresolved"].append("IMAGINATION_REPLAY_NOT_ESTABLISHED")
        return finish()
    if p["paths"]:
        r["status"] = "EXISTING_PATH_OR_HYPOTHESIS_AVAILABLE"
        return finish()
    w = kwargs["world"]
    if not p["imagined_goals"]:
        r["status"] = "NO_GOAL_IN_DECLARED_STATE_SPACE"
        return finish()
    depth = kwargs["max_steps"]-1
    cb, hb = kwargs["cost_budget"], kwargs["collateral_budget"]
    actions = sorted((a for a in w.transitions
                      if a.feasibility != "NO" and a.permission != "NO"),
                     key=lambda a:a.action_id)
    try:
        front = _frontier([w.initial], actions, w, depth, cb, hb, False)
        back = _frontier([tuple(g) for g in p["imagined_goals"]],
                         actions, w, depth, cb, hb, True)
    except ValueError as e:
        r["unresolved"].append(str(e))
        return finish()
    r["forward_frontier_size"],r["backward_frontier_size"] = len(front),len(back)
    if len(front)*len(back)>MAX_PAIRS:
        r["unresolved"].append("PAIR_BUDGET_EXCEEDED")
        return finish()
    for f,b in product(front,back):
        r["pairs_examined"] += 1
        src,fs,fa,fc,fh = f
        dst,bs,ba,bc,bh = b
        if (src==dst or len(fa)+len(ba)+1>kwargs["max_steps"]
                or set(fs)&set(bs)):
            continue
        cost = cb-fc-bc
        harms = tuple(h-x-y for h,x,y in zip(hb,fh,bh))
        if cost<0 or any(x<0 for x in harms):
            continue
        # A known exact edge is not a missing capability. In particular,
        # do not rename prohibited or infeasible actions into an invention.
        if any(imagination._forward(src,a,w.intermediate_ceiling)==dst
               for a in w.transitions):
            r["excluded_existing_edges"] += 1
            continue
        delta = tuple(y-x for x,y in zip(src,dst))
        # Hypothetical exact-state contract; the cost and collateral fields
        # are maximum acceptable budgets, not asserted performance.
        contract = {"requires": [[x,x] for x in src], "required_effect": list(delta),
                    "required_post_state": list(dst), "max_cost": cost,
                    "max_collateral": list(harms),
                    "feasibility": "UNKNOWN", "permission": "UNKNOWN",
                    "implementation": "NOT_DESIGNED",
                    "basis_ref": w.basis_ref}
        trace = [list(s) for s in fs+tuple(reversed(bs))]
        # Recheck the whole witness, including the hypothetical bridge,
        # without representing its effect as an observed intervention.
        ordered = fa+tuple(reversed(ba))
        if any(imagination._forward(x,a,w.intermediate_ceiling)!=y
               for x,y,a in zip(fs,fs[1:],fa)):
            r["unresolved"].append("PREFIX_REPLAY_MISMATCH")
            return finish()
        suffix = tuple(reversed(bs))
        if any(imagination._forward(x,a,w.intermediate_ceiling)!=y
               for x,y,a in zip(suffix,suffix[1:],reversed(ba))):
            r["unresolved"].append("SUFFIX_REPLAY_MISMATCH")
            return finish()
        unknown = [a.action_id for a in ordered
                   if a.feasibility=="UNKNOWN" or a.permission=="UNKNOWN"]
        entry = {"contract": contract, "prefix": [a.action_id for a in fa],
                 "suffix": [a.action_id for a in reversed(ba)], "conditional_trace": trace,
                 "existing_action_dependencies": unknown,
                 "goal": list(bs[0]), "known_cost": fc+bc,
                 "known_collateral": [x+y for x,y in zip(fh,bh)],
                 "effect_magnitude": sum(abs(x) for x in delta),
                 "effect_dimensions": sum(x!=0 for x in delta),
                 "test_plan": {"control": "REPLAY_PREFIX_WITHOUT_NEW_CAPABILITY",
                    "prototype": "TEST_EXACT_PRECONDITION_AND_REQUIRED_POST_STATE",
                    "measure_interests": [list(k) for k in w.interests],
                    "measure_cost_and_collateral": True,
                    "reject_on_budget_violation_or_new_unaccounted_harm": True,
                    "test_outside_precondition": "NO_GENERALIZATION_ASSUMED",
                    "verify_suffix_after_measured_effect": True,
                    "execution": "PROPOSED_ONLY"},
                 "disposition": "REQUIRED_EFFECT_HYPOTHESIS"}
        entry["candidate_id"] = prevention._digest(entry)
        r["candidates"].append(entry)
        if len(r["candidates"])>MAX_CANDIDATES:
            r["unresolved"].append("CANDIDATE_BUDGET_EXCEEDED")
            return finish()
    r["candidates"].sort(key=lambda x:(x["effect_magnitude"],x["effect_dimensions"],
                                      x["candidate_id"]))
    if r["candidates"]:
        best = r["candidates"][0]["effect_magnitude"]
        r["minimal_effect_candidate_ids"] = [x["candidate_id"] for x in r["candidates"]
                                              if x["effect_magnitude"]==best]
        r["status"] = "MISSING_CAPABILITY_CONTRACTS_PROPOSED"
    else:
        r["status"] = "NO_NEW_SINGLE_BRIDGE_WITHIN_DECLARED_GRAMMAR"
    return finish()
