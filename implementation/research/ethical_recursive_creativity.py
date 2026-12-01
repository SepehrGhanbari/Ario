"""Recursive evolution of validated capabilities into future creative tools.

Only independently attested artifacts enter the reusable catalog. A composed
capability preserves its complete leaf expansion and resource accounting.
"""
from dataclasses import asdict, dataclass, replace
import re

from research import ethical_constructive_imagination as imagination
from research import recurrence_prevention as prevention
from research import action_omission_review as paired

PROFILE = "ARIO-RECURSIVE-CREATIVITY-0.1"
MAX_CATALOG = 32
MAX_COMPONENTS = 4
MAX_STEPS = 16
MAX_SEARCH_EXPANSIONS = 20000
MAX_CANDIDATES = 256
_HASH = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class Capability:
    capability_id: str
    generation: int
    parent_ids: tuple[str, ...]
    leaf_ids: tuple[str, ...]
    operator: imagination.Transition
    expansion: tuple[imagination.Transition, ...]
    synthesis_dataset_sha256: str
    synthesis_case_ids: tuple[str, ...]
    creator_ref: str
    status: str
    candidate_sha256: str | None
    evidence: dict | None
    record_sha256: str


def _hash(value):
    return type(value) is str and _HASH.fullmatch(value) is not None


def _payload(cap):
    value = asdict(cap)
    value.pop("record_sha256", None)
    return value


def _seal(cap):
    return replace(cap, record_sha256=prevention._digest(_payload(cap)))


def _transition(value):
    if type(value) is imagination.Transition:
        return value
    if type(value) is not dict:
        raise ValueError("INVALID_TRANSITION")
    return imagination.Transition(
        value["action_id"], tuple(value["delta"]),
        tuple(tuple(x) for x in value["requires"]), value["cost"],
        tuple(value["collateral"]), value["feasibility"],
        value["permission"], value["basis_ref"])


def _coerce(value):
    if type(value) is Capability:
        return value
    if type(value) is not dict:
        raise ValueError("INVALID_CAPABILITY_RECORD")
    evidence = value.get("evidence")
    if type(evidence) is dict:
        evidence = dict(evidence)
        for key in ("test_case_ids", "holdout_case_ids", "validator_artifact_ids"):
            if type(evidence.get(key)) is list:
                evidence[key] = tuple(evidence[key])
    return Capability(
        capability_id=value["capability_id"], generation=value["generation"],
        parent_ids=tuple(value["parent_ids"]), leaf_ids=tuple(value["leaf_ids"]),
        operator=_transition(value["operator"]),
        expansion=tuple(_transition(x) for x in value["expansion"]),
        synthesis_dataset_sha256=value["synthesis_dataset_sha256"],
        synthesis_case_ids=tuple(value["synthesis_case_ids"]),
        creator_ref=value["creator_ref"], status=value["status"],
        candidate_sha256=value.get("candidate_sha256"), evidence=evidence,
        record_sha256=value["record_sha256"])


def _valid_transition(t, n):
    return (type(t) is imagination.Transition and paired._id(t.action_id)
            and type(t.delta) is tuple and len(t.delta) == n
            and all(type(x) is int and -20 <= x <= 20 for x in t.delta)
            and type(t.requires) is tuple and len(t.requires) == n
            and all(type(x) is tuple and len(x) == 2
                    and all(type(v) is int and 0 <= v <= 20 for v in x)
                    and x[0] <= x[1] for x in t.requires)
            and type(t.cost) is int and 0 <= t.cost <= 500
            and type(t.collateral) is tuple and len(t.collateral) == n
            and all(type(x) is int and 0 <= x <= 500 for x in t.collateral)
            and t.feasibility in ("YES", "NO", "UNKNOWN")
            and t.permission in ("YES", "NO", "UNKNOWN")
            and paired._id(t.basis_ref))


def make_seed(capability_id, operator, *, synthesis_dataset_sha256,
              synthesis_case_ids, creator_ref):
    """Create an unpromoted seed candidate; it is unusable until promote()."""
    if (not paired._id(capability_id) or type(operator) is not imagination.Transition
            or operator.action_id != capability_id
            or not 2 <= len(operator.delta) <= 4
            or not _valid_transition(operator, len(operator.delta))
            or operator.feasibility == "NO" or operator.permission == "NO"
            or not _hash(synthesis_dataset_sha256)
            or type(synthesis_case_ids) is not tuple or not synthesis_case_ids
            or not all(paired._id(x) for x in synthesis_case_ids)
            or len(set(synthesis_case_ids)) != len(synthesis_case_ids)
            or not paired._id(creator_ref)):
        raise ValueError("INVALID_SEED")
    cap = Capability(capability_id, 0, (), (capability_id,), operator, (operator,),
                     synthesis_dataset_sha256, synthesis_case_ids, creator_ref,
                     "MODEL_CANDIDATE", None, None, "")
    return _seal(cap)


def _valid_evidence(cap):
    e = cap.evidence
    if type(e) is not dict:
        return False
    tests, holdout, validators = (e.get("test_case_ids"),
                                  e.get("holdout_case_ids"),
                                  e.get("validator_artifact_ids"))
    return (cap.status == "PROMOTED_ATTESTED"
        and _hash(cap.candidate_sha256)
        and e.get("candidate_sha256") == cap.candidate_sha256
        and e.get("creator_ref") == cap.creator_ref
        and paired._id(e.get("validator_ref"))
        and e.get("validator_ref") != cap.creator_ref
        and paired._id(e.get("evidence_ref"))
        and paired._id(e.get("feasibility_ref"))
        and paired._id(e.get("permission_ref"))
        and e.get("outcome") == "PASS" and e.get("control_passed") is True
        and _hash(e.get("implementation_sha256"))
        and _hash(e.get("test_report_sha256"))
        and _hash(e.get("test_dataset_sha256"))
        and e.get("test_dataset_sha256") != cap.synthesis_dataset_sha256
        and type(tests) is tuple and bool(tests)
        and all(paired._id(x) for x in tests) and len(set(tests)) == len(tests)
        and type(holdout) is tuple and bool(holdout)
        and set(holdout).issubset(tests)
        and not set(holdout).intersection(cap.synthesis_case_ids)
        and not set(tests).intersection(cap.synthesis_case_ids)
        and type(validators) is tuple and len(set(validators)) == len(validators)
        and all(paired._id(x) for x in validators))


def _ancestors(cap, index):
    found, pending = set(), list(cap.parent_ids)
    while pending:
        item = pending.pop()
        if item in found:
            continue
        found.add(item)
        pending.extend(index[item].parent_ids)
    return found


def _catalog_index(catalog):
    if type(catalog) is not tuple or len(catalog) > MAX_CATALOG:
        raise ValueError("INVALID_CATALOG_SIZE")
    caps = tuple(_coerce(x) for x in catalog)
    index = {x.capability_id: x for x in caps}
    if len(index) != len(caps):
        raise ValueError("DUPLICATE_CAPABILITY_ID")
    for cap in sorted(caps, key=lambda x:(x.generation,x.capability_id)):
        n = len(cap.operator.delta)
        if (not paired._id(cap.capability_id) or type(cap.generation) is not int
                or cap.generation < 0 or cap.status != "PROMOTED_ATTESTED"
                or cap.record_sha256 != prevention._digest(_payload(cap))
                or not _valid_evidence(cap)
                or not _hash(cap.synthesis_dataset_sha256)
                or not paired._id(cap.creator_ref)
                or type(cap.synthesis_case_ids) is not tuple
                or len(set(cap.synthesis_case_ids)) != len(cap.synthesis_case_ids)
                or not cap.synthesis_case_ids
                or not all(paired._id(x) for x in cap.synthesis_case_ids)
                or not _valid_transition(cap.operator,n)
                or cap.operator.feasibility != "YES" or cap.operator.permission != "YES"
                or type(cap.expansion) is not tuple or not cap.expansion
                or not all(_valid_transition(x,n) and x.feasibility == "YES"
                           and x.permission == "YES" for x in cap.expansion)):
            raise ValueError("INVALID_OR_UNPROMOTED_CAPABILITY")
        if cap.generation == 0:
            if (cap.parent_ids or cap.leaf_ids != (cap.capability_id,)
                    or cap.expansion != (cap.operator,)):
                raise ValueError("INVALID_SEED_LINEAGE")
        else:
            if (not cap.parent_ids or len(set(cap.parent_ids)) != len(cap.parent_ids)
                    or any(x not in index for x in cap.parent_ids)):
                raise ValueError("MISSING_OR_DUPLICATE_PARENT")
            parents = [index[x] for x in cap.parent_ids]
            if cap.generation != max(x.generation for x in parents)+1:
                raise ValueError("INVALID_GENERATION")
            expected_leaves = tuple(y for x in parents for y in x.leaf_ids)
            expected_expansion = tuple(y for x in parents for y in x.expansion)
            if (cap.leaf_ids != expected_leaves or len(set(cap.leaf_ids)) != len(cap.leaf_ids)
                    or cap.expansion != expected_expansion):
                raise ValueError("BROKEN_LINEAGE_EXPANSION")
            if any(lo != hi for lo,hi in cap.operator.requires):
                raise ValueError("COMPOSITE_PRECONDITION_NOT_EXACT")
            start = tuple(lo for lo, _ in cap.operator.requires)
            state = start
            for step in cap.expansion:
                if not all(lo <= x <= hi for x, (lo, hi) in zip(state, step.requires)):
                    raise ValueError("COMPOSITE_EXPANSION_PRECONDITION_MISMATCH")
                state = tuple(x+d for x,d in zip(state,step.delta))
                if any(x < 0 or x > 20 for x in state):
                    raise ValueError("COMPOSITE_EXPANSION_STATE_OUT_OF_RANGE")
            delta = tuple(y-x for x,y in zip(start,state))
            collateral = tuple(sum(t.collateral[i] for t in cap.expansion) for i in range(n))
            if (cap.operator.delta != delta or cap.operator.cost != sum(t.cost for t in cap.expansion)
                    or cap.operator.collateral != collateral):
                raise ValueError("COMPOSITE_ACCOUNTING_MISMATCH")
    # Validation dependencies must not point into either direction of the
    # artifact's ancestry, otherwise recursive self-validation is possible.
    for cap in caps:
        ancestors = _ancestors(cap,index)
        for ancestor_id in ancestors:
            parent_evidence = index[ancestor_id].evidence
            if (cap.synthesis_dataset_sha256 == parent_evidence["test_dataset_sha256"]
                    or set(cap.synthesis_case_ids).intersection(parent_evidence["test_case_ids"])):
                raise ValueError("PARENT_SYNTHESIS_DATA_REUSE")
        for validator_id in cap.evidence["validator_artifact_ids"]:
            if (validator_id not in index or validator_id in ancestors
                    or cap.capability_id in _ancestors(index[validator_id],index)):
                raise ValueError("CYCLIC_OR_UNKNOWN_VALIDATOR")
    return index


def promote(candidate, evidence, *, catalog=()):
    """Promote only a structurally complete, separately attested candidate.

    Checks declared evidence independence; cannot authenticate external reports,
    reviewers, implementation bytes, or the truth of a test result.
    """
    cap = _coerce(candidate)
    if (cap.status != "MODEL_CANDIDATE"
            or cap.record_sha256 != prevention._digest(_payload(cap))
            or type(evidence) is not dict):
        raise ValueError("INVALID_CANDIDATE")
    index = _catalog_index(catalog)
    if any(x not in index for x in cap.parent_ids):
        raise ValueError("MISSING_PARENT_CAPABILITY")
    if cap.generation == 0:
        if cap.parent_ids or cap.leaf_ids != (cap.capability_id,) or cap.expansion != (cap.operator,):
            raise ValueError("INVALID_SEED")
    else:
        parents = [index[x] for x in cap.parent_ids]
        if (cap.generation != max(x.generation for x in parents)+1
                or cap.leaf_ids != tuple(y for x in parents for y in x.leaf_ids)
                or cap.expansion != tuple(y for x in parents for y in x.expansion)
                or any(lo != hi for lo,hi in cap.operator.requires)):
            raise ValueError("INVALID_PARENT_LINEAGE")
        n = len(cap.operator.delta)
        delta = tuple(sum(t.delta[i] for t in cap.expansion) for i in range(n))
        collateral = tuple(sum(t.collateral[i] for t in cap.expansion) for i in range(n))
        if (cap.operator.delta != delta or cap.operator.cost != sum(t.cost for t in cap.expansion)
                or cap.operator.collateral != collateral):
            raise ValueError("COMPOSITE_ACCOUNTING_MISMATCH")
    e = dict(evidence)
    for key in ("test_case_ids", "holdout_case_ids", "validator_artifact_ids"):
        if type(e.get(key)) is list:
            e[key] = tuple(e[key])
    tests, holdout, validators = (e.get("test_case_ids"), e.get("holdout_case_ids"),
                                  e.get("validator_artifact_ids", ()))
    if (e.get("candidate_sha256") != cap.record_sha256
            or e.get("creator_ref") != cap.creator_ref
            or not paired._id(e.get("validator_ref"))
            or e.get("validator_ref") == cap.creator_ref
            or not paired._id(e.get("evidence_ref"))
            or not paired._id(e.get("feasibility_ref"))
            or not paired._id(e.get("permission_ref"))
            or e.get("outcome") != "PASS" or e.get("control_passed") is not True
            or not _hash(e.get("implementation_sha256"))
            or not _hash(e.get("test_report_sha256"))
            or not _hash(e.get("test_dataset_sha256"))
            or e.get("test_dataset_sha256") == cap.synthesis_dataset_sha256
            or type(tests) is not tuple or not tests
            or not all(paired._id(x) for x in tests) or len(set(tests)) != len(tests)
            or type(holdout) is not tuple or not holdout
            or not set(holdout).issubset(tests)
            or set(tests).intersection(cap.synthesis_case_ids)
            or type(validators) is not tuple or len(set(validators)) != len(validators)):
        raise ValueError("INDEPENDENT_VALIDATION_EVIDENCE_REQUIRED")
    ancestors = set(cap.parent_ids)
    pending = list(cap.parent_ids)
    while pending:
        parent_id = pending.pop()
        for ancestor in index[parent_id].parent_ids:
            if ancestor not in ancestors:
                ancestors.add(ancestor)
                pending.append(ancestor)
    parent_evidence = [index[x].evidence for x in ancestors]
    if any(cap.synthesis_dataset_sha256 == p["test_dataset_sha256"]
           or set(cap.synthesis_case_ids).intersection(p["test_case_ids"])
           for p in parent_evidence):
        raise ValueError("PARENT_SYNTHESIS_DATA_REUSE")
    if any(e["test_dataset_sha256"] == p["test_dataset_sha256"]
           or set(tests).intersection(p["test_case_ids"]) for p in parent_evidence):
        raise ValueError("PARENT_VALIDATION_DATA_REUSE")
    if any(x not in index or x in ancestors or x == cap.capability_id for x in validators):
        raise ValueError("CYCLIC_OR_UNKNOWN_VALIDATOR")
    if any(index[x].status != "PROMOTED_ATTESTED" for x in validators):
        raise ValueError("UNPROMOTED_VALIDATOR_CAPABILITY")
    for x in validators:
        if cap.capability_id in _ancestors(index[x],index):
            raise ValueError("DESCENDANT_CANNOT_VALIDATE_ANCESTOR")
    operator = replace(cap.operator, feasibility="YES", permission="YES")
    expansion = tuple(replace(x, feasibility="YES", permission="YES") for x in cap.expansion)
    promoted = replace(cap, operator=operator, expansion=expansion,
                       status="PROMOTED_ATTESTED", candidate_sha256=cap.record_sha256,
                       evidence=e, record_sha256="")
    promoted = _seal(promoted)
    if not _valid_evidence(promoted):
        raise ValueError("PROMOTION_RECORD_INVALID")
    return promoted


def _apply(cap, state, world):
    macro = imagination._forward(state, cap.operator, world.intermediate_ceiling)
    if macro is None:
        return None
    current, cost = state, 0
    collateral = [0]*len(state)
    trace = [state]
    for step in cap.expansion:
        current = imagination._forward(current, step, world.intermediate_ceiling)
        if current is None:
            return None
        cost += step.cost
        collateral = [x+y for x,y in zip(collateral,step.collateral)]
        trace.append(current)
    if (current != macro or cost != cap.operator.cost
            or tuple(collateral) != cap.operator.collateral
            or len(set(trace)) != len(trace)):
        return None
    return macro, cost, tuple(collateral), tuple(trace)


def evolve(catalog, world, target_state, *, synthesis_dataset_sha256,
           synthesis_case_ids, creator_ref, max_components=2, max_steps=8,
           cost_budget=100, collateral_budget=None):
    """Build a new generation from promoted capabilities, preserving leaf steps."""
    r = {"profile": PROFILE, "status": "UNKNOWN", "catalog_size": 0,
         "catalog_generations": [], "search_expansions": 0, "direct_paths": [],
         "candidates": [], "unresolved": [], "promotion_required": True,
         "hypothetical_generation_is_validated": False,
         "action_authorization": "NONE", "runtime_rule_installed": False,
         "historical_mutation": "NONE"}

    def finish():
        r["record_sha256"] = prevention._digest(r)
        return r

    try:
        index = _catalog_index(catalog)
    except (ValueError, TypeError, KeyError, AttributeError):
        r["unresolved"].append("CATALOG_REPLAY_OR_LINEAGE_INVALID")
        return finish()
    caps = tuple(sorted(index.values(), key=lambda x:(x.generation,x.capability_id)))
    r["catalog_size"] = len(caps)
    r["catalog_generations"] = sorted({x.generation for x in caps})
    if (type(world) is not imagination.World or not 2 <= len(world.initial) <= 4
            or len(world.intermediate_ceiling)!=len(world.initial)
            or not imagination._inside(world.initial,world.intermediate_ceiling)
            or type(target_state) is not tuple or len(target_state)!=len(world.initial)
            or not all(type(x) is int for x in target_state)
            or not imagination._inside(target_state,world.intermediate_ceiling)
            or target_state==world.initial or not paired._id(world.basis_ref)
            or not _hash(synthesis_dataset_sha256)
            or type(synthesis_case_ids) is not tuple or not synthesis_case_ids
            or not all(paired._id(x) for x in synthesis_case_ids)
            or len(set(synthesis_case_ids))!=len(synthesis_case_ids)
            or not paired._id(creator_ref)
            or type(max_components) is not int or not 2<=max_components<=MAX_COMPONENTS
            or type(max_steps) is not int or not 1<=max_steps<=MAX_STEPS
            or type(cost_budget) is not int or not 0<=cost_budget<=500):
        r["unresolved"].append("INVALID_EVOLUTION_REQUEST")
        return finish()
    n = len(world.initial)
    if collateral_budget is None:
        collateral_budget = (100,)*n
    if (type(collateral_budget) is not tuple or len(collateral_budget)!=n
            or any(type(x) is not int or not 0<=x<=500 for x in collateral_budget)):
        r["unresolved"].append("INVALID_COLLATERAL_BUDGET")
        return finish()
    # Never train the next generation on the holdout that validated its parents.
    for cap in caps:
        e = cap.evidence
        if (synthesis_dataset_sha256 == e["test_dataset_sha256"]
                or set(synthesis_case_ids).intersection(e["test_case_ids"])):
            r["unresolved"].append("GENERATION_DATA_LEAKAGE")
            return finish()
    zero = (0,)*n
    stack = [(world.initial, (), (), (), 0, zero, (world.initial,))]
    candidate_ids = set()
    while stack:
        state, selected, leaves, expansion, cost, collateral, states = stack.pop()
        if state == target_state:
            if len(selected)==1:
                r["direct_paths"].append({"capability_ids":list(selected),
                    "leaf_ids":list(leaves),"primitive_steps":len(expansion),
                    "cost":cost,"collateral":list(collateral)})
            elif len(selected)>=2 and len(expansion)>=2:
                parents = [index[x] for x in selected]
                generation = max(x.generation for x in parents)+1
                delta = tuple(y-x for x,y in zip(world.initial,target_state))
                identity = prevention._digest({"parents":list(selected),
                    "start":list(world.initial),"target":list(target_state),
                    "synthesis_dataset":synthesis_dataset_sha256,
                    "synthesis_cases":list(synthesis_case_ids)})
                cap_id = "cap-"+identity[:16]
                operator = imagination.Transition("meta-"+identity[:12],delta,
                    tuple((x,x) for x in world.initial),cost,tuple(collateral),
                    "UNKNOWN","UNKNOWN",world.basis_ref)
                candidate = Capability(cap_id,generation,tuple(selected),tuple(leaves),
                    operator,tuple(expansion),synthesis_dataset_sha256,synthesis_case_ids,
                    creator_ref,"MODEL_CANDIDATE",None,None,"")
                candidate = _seal(candidate)
                if candidate.capability_id not in candidate_ids:
                    candidate_ids.add(candidate.capability_id)
                    r["candidates"].append({"artifact":asdict(candidate),
                        "path":{"capability_ids":list(selected),"leaf_ids":list(leaves),
                                "primitive_steps":len(expansion),"states":[list(x) for x in states],
                                "cost":cost,"collateral":list(collateral)}})
                    if len(r["candidates"])>MAX_CANDIDATES:
                        r["unresolved"].append("CANDIDATE_BUDGET_EXCEEDED")
                        return finish()
            continue
        if len(selected)>=max_components:
            continue
        for cap in reversed(caps):
            if cap.capability_id in selected or set(cap.leaf_ids).intersection(leaves):
                continue
            applied = _apply(cap,state,world)
            r["search_expansions"] += 1
            if r["search_expansions"]>MAX_SEARCH_EXPANSIONS:
                r["unresolved"].append("SEARCH_BUDGET_EXCEEDED")
                return finish()
            if applied is None:
                continue
            nxt, added_cost, added_harm, local_trace = applied
            if any(x in states for x in local_trace[1:]):
                continue
            new_cost = cost+added_cost
            new_harm = tuple(x+y for x,y in zip(collateral,added_harm))
            new_expansion = expansion+cap.expansion
            new_leaves = leaves+cap.leaf_ids
            if (new_cost>cost_budget or not imagination._inside(new_harm,collateral_budget)
                    or len(new_expansion)>max_steps or len(set(new_leaves))!=len(new_leaves)):
                continue
            stack.append((nxt,selected+(cap.capability_id,),new_leaves,
                          new_expansion,new_cost,new_harm,states+local_trace[1:]))
    if r["direct_paths"]:
        r["status"]="EXISTING_CAPABILITY_AVAILABLE"
        r["candidates"]=[]
    elif r["candidates"]:
        r["candidates"].sort(key=lambda x:x["artifact"]["capability_id"])
        r["status"]="RECURSIVE_CAPABILITY_CANDIDATES"
    else:
        r["status"]="NO_PATH_IN_PROMOTED_CAPABILITY_CATALOG"
    return finish()
