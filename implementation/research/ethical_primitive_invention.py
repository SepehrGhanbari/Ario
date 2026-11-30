"""Invent a missing primitive after exhausting bounded known compositions.

The primitive is a conditional effect contract, not a fabricated implementation.
Reuse the previous donor replay, reachability frontiers and step evaluator.
"""
from dataclasses import replace
from itertools import product
from types import SimpleNamespace
from research import ethical_capability_composition as composition
from research import ethical_future_capability as future
from research import ethical_constructive_imagination as imagination
from research import recurrence_prevention as prevention

PROFILE = "ARIO-PRIMITIVE-INVENTION-0.1"
MAX_PAIRS = 50000
MAX_CANDIDATES = 512


def assess(principles, fragments, *, expected_composition_sha256,
           expected_future_sha256, candidate_id, expected_imagination_sha256, **kwargs):
    r = {"profile": PROFILE, "status": "UNKNOWN", "parent_sha256": None,
         "known_paths": [], "forward_frontier_size": 0, "backward_frontier_size": 0,
         "pairs_examined": 0, "excluded_existing_edges": 0, "primitives": [],
         "minimal_primitive_ids": [], "failure_diagnostics": [], "unresolved": [],
         "actual_primitive_exists": "NOT_ESTABLISHED", "actual_goal_achieved": False,
         "action_authorization": "NONE", "runtime_rule_installed": False,
         "historical_mutation": "NONE"}

    def finish():
        r["record_sha256"] = prevention._digest(r)
        return r

    parent = composition.assess(principles, fragments,
        expected_future_sha256=expected_future_sha256, candidate_id=candidate_id,
        expected_imagination_sha256=expected_imagination_sha256, **kwargs)
    r["parent_sha256"] = parent["record_sha256"]
    if (parent["record_sha256"] != expected_composition_sha256
            or parent["status"] == "UNKNOWN"):
        r["unresolved"].append("COMPOSITION_REPLAY_NOT_ESTABLISHED")
        return finish()
    r["failure_diagnostics"] = [{"design_id": x["design_id"],
                                 "order": x["order"], "result": x["full"]["result"],
                                 "step_budget_met": x["step_budget_met"]}
                                for x in parent["attempts"]
                                if x["disposition"] == "REJECTED_DESIGN"]
    if parent["design_ids"]:
        r["status"] = "EXISTING_COMPOSITION_AVAILABLE"
        return finish()
    p = future.assess(principles, expected_imagination_sha256=expected_imagination_sha256,
                      **kwargs)
    if p["record_sha256"] != expected_future_sha256:
        r["unresolved"].append("FUTURE_REPLAY_MISMATCH")
        return finish()
    gap = next(x for x in p["candidates"] if x["candidate_id"] == candidate_id)
    contract, w = gap["contract"], kwargs["world"]
    start = tuple(x[0] for x in contract["requires"])
    goal = tuple(contract["required_post_state"])
    steps = kwargs["max_steps"] - len(gap["prefix"]) - len(gap["suffix"])
    cost, harms = contract["max_cost"], tuple(contract["max_collateral"])
    actions = sorted((f.target for f in fragments
                      if f.target.permission != "NO" and f.target.feasibility != "NO"),
                     key=lambda a: a.action_id)
    # Search every simple state path of existing fragments within the remaining
    # step budget, including one fragment, repeated action IDs and same domain.
    # Repeated states cannot help under the declared additive nonnegative budgets.
    try:
        fwd = future._frontier([start], actions, w, steps, cost, harms, False)
        back = future._frontier([goal], actions, w, steps-1, cost, harms, True)
    except ValueError as e:
        r["unresolved"].append(str(e))
        return finish()
    r["forward_frontier_size"], r["backward_frontier_size"] = len(fwd),len(back)
    trace = gap["conditional_trace"]
    i = len(gap["prefix"])
    outer = {tuple(s) for s in trace[:i]+trace[i+2:]}
    blocked = tuple(a for a in w.transitions+tuple(f.target for f in fragments)
                    if a.permission == "NO" or a.feasibility == "NO")

    def allowed(states):
        return (not outer.intersection(states)
                and not any(imagination._forward(s,a,w.intermediate_ceiling)==t
                            for s,t in zip(states,states[1:]) for a in blocked))

    for state, states, path, c, h in fwd:
        if state == goal and allowed(states):
            r["known_paths"].append({"actions": [a.action_id for a in path],
                  "states": [list(s) for s in states], "cost": c, "collateral": list(h)})
    if r["known_paths"]:
        r["status"] = "LONGER_OR_SIMPLER_KNOWN_COMPOSITION_AVAILABLE"
        return finish()
    if len(fwd)*len(back)>MAX_PAIRS:
        r["unresolved"].append("PAIR_BUDGET_EXCEEDED")
        return finish()
    existing = w.transitions+tuple(f.target for f in fragments)
    for f,b in product(fwd,back):
        r["pairs_examined"] += 1
        src,fs,fa,fc,fh = f
        dst,bs,ba,bc,bh = b
        if (not fa and not ba or src == dst or len(fa)+len(ba)+1>steps
                or set(fs)&set(bs)):
            continue
        states = fs+tuple(reversed(bs))
        if not allowed(states):
            continue
        remaining_cost = cost-fc-bc
        remaining_harm = tuple(h-x-y for h,x,y in zip(harms,fh,bh))
        if remaining_cost<0 or any(x<0 for x in remaining_harm):
            continue
        if any(imagination._forward(src,a,w.intermediate_ceiling)==dst for a in existing):
            r["excluded_existing_edges"] += 1
            continue
        delta = tuple(y-x for x,y in zip(src,dst))
        # Evaluate pessimistically at the maximum modeled resource allowance,
        # not at an asserted free or zero-harm invention.
        maximum_cost = min(100,remaining_cost)
        maximum_harm = tuple(min(100,x) for x in remaining_harm)
        spec = {"pre_state": list(src), "post_state": list(dst),
                "effect": list(delta), "max_cost": maximum_cost,
                "max_collateral": list(maximum_harm), "feasibility": "UNKNOWN",
                "permission": "UNKNOWN", "implementation": "NOT_DESIGNED"}
        primitive = imagination.Transition("proposed-primitive",delta,
            tuple((x,x) for x in src),maximum_cost,maximum_harm,
            "UNKNOWN","UNKNOWN",w.basis_ref)
        seq = fa+(primitive,)+tuple(reversed(ba))
        replay = composition._check(tuple(SimpleNamespace(target=a) for a in seq),
                                    contract,w,start)
        if replay["result"] != "MODEL_CONTRACT_MET" or replay["states"] != [list(s) for s in states]:
            r["unresolved"].append("PRIMITIVE_REPLAY_MISMATCH")
            return finish()
        # The invented component must make a difference; replay without it.
        ablation = composition._check(tuple(SimpleNamespace(target=a) for a in
                         fa+tuple(reversed(ba))),contract,w,start)
        if ablation["result"] == "MODEL_CONTRACT_MET":
            continue
        item = {"primitive": spec, "prefix": [a.action_id for a in fa],
                "suffix": [a.action_id for a in reversed(ba)],
                "conditional_trace": trace[:i]+replay["states"]+trace[i+2:],
                "bridge_replay": replay, "without_primitive": ablation,
                "test_plan": {"control": "RUN_KNOWN_FRAGMENTS_WITHOUT_PRIMITIVE",
                  "prototype": "IMPLEMENT_AND_MEASURE_REQUIRED_STATE_CHANGE",
                  "measure_all_interests": [list(k) for k in w.interests],
                  "measure_cost_collateral_and_intermediate_states": True,
                  "reject_if_new_unaccounted_harm": True,
                  "permissions_require_separate_evidence": True,
                  "execution": "PROPOSED_ONLY"}}
        item["primitive_id"] = prevention._digest(item)
        r["primitives"].append(item)
        if len(r["primitives"])>MAX_CANDIDATES:
            r["unresolved"].append("PRIMITIVE_BUDGET_EXCEEDED")
            return finish()
    r["primitives"].sort(key=lambda x:x["primitive_id"])
    # Pareto-minimal absolute coordinate effects, not a scalar moral score.
    def dominates(a,b):
        x,y = [tuple(abs(v) for v in z["primitive"]["effect"]) for z in (a,b)]
        return all(i<=j for i,j in zip(x,y)) and any(i<j for i,j in zip(x,y))
    r["minimal_primitive_ids"] = [x["primitive_id"] for x in r["primitives"]
                                 if not any(dominates(y,x) for y in r["primitives"])]
    r["status"] = ("MISSING_PRIMITIVE_CONTRACTS_PROPOSED" if r["primitives"]
                   else "NO_SINGLE_PRIMITIVE_WITH_KNOWN_FRAGMENT_IN_BOUNDED_GRAMMAR")
    return finish()
