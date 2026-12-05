"""Construct desirable future states, regress to the present, replay forward.

Bounded deterministic research model; not the operational Ario Planner.
State coordinates are predicted residual harms, not observed outcomes.
"""
from dataclasses import dataclass, asdict
from itertools import product
from math import prod
from research import principle_conflict as conflict
from research import recurrence_prevention as prevention
from research import action_omission_review as paired

PROFILE = "ARIO-CONSTRUCTIVE-IMAGINATION-0.1"
MAX_STATES = 4096
MAX_EXPANSIONS = 50000
MAX_PATHS = 2048


@dataclass(frozen=True)
class Transition:
    action_id: str
    delta: tuple[int, ...]
    requires: tuple[tuple[int, int], ...]  # inclusive precondition per coordinate
    cost: int
    collateral: tuple[int, ...]  # accumulated additional harm per coordinate
    feasibility: str
    permission: str
    basis_ref: str


@dataclass(frozen=True)
class World:
    interests: tuple[tuple[str, str, str], ...]
    maximum: tuple[int, ...]
    initial: tuple[int, ...]
    intermediate_ceiling: tuple[int, ...]
    transitions: tuple[Transition, ...]
    basis_ref: str


def _ints(v, n, lo=0, hi=20):
    return type(v) is tuple and len(v) == n and all(
        type(x) is int and lo <= x <= hi for x in v)


def _inside(state, maximum):
    return all(0 <= x <= m for x, m in zip(state, maximum))


def _valid(w, keys):
    n = len(keys)
    if (type(w) is not World or not 2 <= n <= 4 or w.interests != tuple(sorted(keys))
            or not paired._id(w.basis_ref) or not _ints(w.maximum, n, 1)
            or not _ints(w.initial, n) or not _ints(w.intermediate_ceiling, n)
            or not _inside(w.initial, w.intermediate_ceiling)
            or not _inside(w.intermediate_ceiling, w.maximum)
            or prod(m+1 for m in w.maximum) > MAX_STATES
            or type(w.transitions) is not tuple or not 1 <= len(w.transitions) <= 16):
        return False
    ids = set()
    for a in w.transitions:
        if (type(a) is not Transition or not paired._id(a.action_id)
                or a.action_id in ids or not paired._id(a.basis_ref)
                or not _ints(a.delta, n, -20, 20) or not any(a.delta)
                or type(a.requires) is not tuple or len(a.requires) != n
                or not all(_ints(x, 2) and x[0] <= x[1] <= w.maximum[i]
                           for i, x in enumerate(a.requires))
                or type(a.cost) is not int or not 0 <= a.cost <= 100
                or not _ints(a.collateral, n, 0, 100)
                or a.feasibility not in ("YES", "NO", "UNKNOWN")
                or a.permission not in ("YES", "NO", "UNKNOWN")):
            return False
        ids.add(a.action_id)
    return True


def _forward(s, a, ceiling):
    if not all(lo <= x <= hi for x, (lo, hi) in zip(s, a.requires)):
        return None
    t = tuple(x+d for x,d in zip(s,a.delta))
    return t if _inside(t, ceiling) else None


def assess(principles, *, conflict_inputs, expected_conflict_sha256, world,
           max_steps, cost_budget, collateral_budget):
    """Invent a goal region from competing interests, then regress transitions.

    Terminal bounds and pathwise collateral are separate constraints.
    UNKNOWN feasibility/permission remains a conditional dependency; explicit
    NO is excluded. No path is an actual authorization.
    """
    r = {"profile": PROFILE, "status": "UNKNOWN", "parent_sha256": None,
         "goal_bounds": [], "imagined_goals": [], "world": None,
         "paths": [], "pareto_path_ids": [], "reverse_expansions": 0,
         "direct_path_count": 0, "unresolved": [],
         "actual_goal_achieved": False, "action_authorization": "NONE",
         "runtime_rule_installed": False, "historical_mutation": "NONE",
         "empirical_effect": "NOT_ESTABLISHED"}

    def finish():
        r["record_sha256"] = prevention._digest(r)
        return r

    try:
        parent = conflict.assess(principles, **conflict_inputs)
    except (TypeError, ValueError, AttributeError, KeyError):
        r["unresolved"].append("INVALID_CONFLICT_INPUT")
        return finish()
    r["parent_sha256"] = parent["record_sha256"]
    if (parent["record_sha256"] != expected_conflict_sha256
            or parent["status"] not in ("CONTEXTUAL_CONFLICT", "THIRD_WAY_REVIEW_CANDIDATES")
            or parent["unresolved"] or not parent["coverage_complete_declared"]):
        r["unresolved"].append("COMPLETE_CONFLICT_REPLAY_REQUIRED")
        return finish()
    primary = conflict_inputs["primary_options"]
    if any(o.feasible != "YES" or o.permitted != "YES" for o in primary):
        r["unresolved"].append("PRIMARY_CONTEXT_NOT_ESTABLISHED")
        return finish()
    targets = {tuple(x["interest"]): x["maximum_candidate_upper_bound"]
               for x in parent["search_constraints"]}
    keys = tuple(sorted(targets))
    n = len(keys)
    if (not _valid(world, keys) or type(max_steps) is not int or not 1 <= max_steps <= 5
            or type(cost_budget) is not int or not 0 <= cost_budget <= 500
            or not _ints(collateral_budget, n, 0, 500)
            or any(type(targets[k]) is not int for k in keys)):
        r["unresolved"].append("INVALID_OR_OUT_OF_SCOPE_WORLD")
        return finish()
    r["world"] = asdict(world)
    r["budgets"] = {"steps": max_steps, "cost": cost_budget,
                    "collateral": list(collateral_budget)}
    bounds = tuple(targets[k] for k in keys)
    r["goal_bounds"] = [{"interest": list(k), "maximum_residual_harm": targets[k]}
                        for k in keys]
    # The exact goal state is not supplied. Imagine every bounded state
    # preserving each party's best declared lower harm bound, with a strict
    # improvement over each original option in at least one dimension.
    primary_lower = [tuple(conflict._map(o)[k].lower for k in keys) for o in primary]
    goals = [s for s in product(*(range(min(b,m)+1) for b,m in
                                 zip(bounds,world.intermediate_ceiling)))
             if all(any(x < y for x,y in zip(s,p)) for p in primary_lower)]
    r["imagined_goals"] = [list(s) for s in goals]
    actions = sorted((a for a in world.transitions
                      if a.feasibility != "NO" and a.permission != "NO"),
                     key=lambda a:a.action_id)
    zero = (0,)*n
    # Backward search derives predecessor states by inverting declared effects.
    # Recheck preconditions at each predecessor; replay the entire path forward.
    # Repeated states cannot improve a path with nonnegative additive budgets.
    stack = [(g, (), (g,), 0, zero) for g in reversed(goals)]
    while stack:
        state, reverse_actions, reverse_states, cost, collateral = stack.pop()
        if state == world.initial:
            ordered = tuple(reversed(reverse_actions))
            trace = [world.initial]
            for a in ordered:
                t = _forward(trace[-1], a, world.intermediate_ceiling)
                if t is None:
                    r["unresolved"].append("FORWARD_REPLAY_MISMATCH")
                    return finish()
                trace.append(t)
            if tuple(trace) != tuple(reversed(reverse_states)):
                r["unresolved"].append("FORWARD_REPLAY_MISMATCH")
                return finish()
            unknown = [{"action_id": a.action_id,
                        "feasibility": a.feasibility, "permission": a.permission,
                        "basis_ref": a.basis_ref} for a in ordered
                       if a.feasibility == "UNKNOWN" or a.permission == "UNKNOWN"]
            entry = {"actions": [a.action_id for a in ordered],
                     "forward_states": [list(s) for s in trace],
                     "backward_states": [list(s) for s in reverse_states],
                     "goal": list(trace[-1]), "cost": cost,
                     "collateral": list(collateral), "unresolved_dependencies": unknown,
                     "disposition": "CONDITIONAL_HYPOTHESIS" if unknown
                                    else "MODEL_COMPATIBLE_PATH"}
            entry["path_id"] = prevention._digest(entry)
            r["paths"].append(entry)
            if len(r["paths"]) > MAX_PATHS:
                r["unresolved"].append("PATH_BUDGET_EXCEEDED")
                break
            continue
        if len(reverse_actions) == max_steps:
            continue
        for a in reversed(actions):
            r["reverse_expansions"] += 1
            if r["reverse_expansions"] > MAX_EXPANSIONS:
                break
            prev = tuple(x-d for x,d in zip(state,a.delta))
            if (not _inside(prev,world.intermediate_ceiling) or prev in reverse_states
                    or _forward(prev,a,world.intermediate_ceiling) != state):
                continue
            c = cost+a.cost
            h = tuple(x+y for x,y in zip(collateral,a.collateral))
            if c > cost_budget or not _inside(h,collateral_budget):
                continue
            stack.append((prev,reverse_actions+(a,),reverse_states+(prev,),c,h))
        if r["reverse_expansions"] > MAX_EXPANSIONS:
            r["unresolved"].append("SEARCH_BUDGET_EXCEEDED")
            break
    if r["unresolved"]:
        # Partial paths are retained as diagnostics, not a complete frontier.
        return finish()
    r["paths"].sort(key=lambda p:p["path_id"])
    r["direct_path_count"] = sum(len(p["actions"]) == 1 for p in r["paths"])
    def vector(p):
        return (p["cost"], len(p["actions"]), *p["collateral"], *p["goal"])
    def dominates(a,b):
        # Unknown paths cannot displace model-compatible paths. Conditional
        # alternatives are only compared with identical dependency sets.
        if a["unresolved_dependencies"] != b["unresolved_dependencies"]:
            return False
        x,y=vector(a),vector(b)
        return all(i<=j for i,j in zip(x,y)) and any(i<j for i,j in zip(x,y))
    r["pareto_path_ids"] = [p["path_id"] for p in r["paths"]
                            if not any(dominates(q,p) for q in r["paths"])]
    r["status"] = ("MODEL_COMPATIBLE_FUTURE_PATHS" if any(
        p["disposition"] == "MODEL_COMPATIBLE_PATH" for p in r["paths"])
        else "CONDITIONAL_FUTURE_PATHS" if r["paths"]
        else "NO_PATH_WITHIN_DECLARED_MODEL_AND_BUDGETS")
    return finish()
