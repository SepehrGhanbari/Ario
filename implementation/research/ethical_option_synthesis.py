"""Construct new options by bounded recombination of declared model components."""
from dataclasses import dataclass, asdict
from itertools import product
from math import prod

from research import principle_conflict as conflict
from research import action_omission_review as paired
from research import recurrence_prevention as prevention

PROFILE = "ARIO-ETHICAL-OPTION-SYNTHESIS-0.1"
MAX_COMBINATIONS = 64


@dataclass(frozen=True)
class Choice:
    value: str
    effects: tuple[conflict.Outcome, ...]
    feasible: str = "UNKNOWN"
    permitted: str = "UNKNOWN"


@dataclass(frozen=True)
class Factor:
    name: str
    choices: tuple[Choice, ...]


@dataclass(frozen=True)
class Constraint:
    ref: str
    forbidden: tuple[tuple[str, str], ...]
    kind: str  # HARD or REVIEWABLE_ASSUMPTION
    basis_ref: str


@dataclass(frozen=True)
class Interaction:
    when: tuple[tuple[str, str], ...]
    effects: tuple[conflict.Outcome, ...]


@dataclass(frozen=True)
class Model:
    factors: tuple[Factor, ...]
    baseline: tuple[conflict.Outcome, ...]
    constraints: tuple[Constraint, ...]
    interactions: tuple[Interaction, ...]
    basis_ref: str
    coverage_complete: bool
    composition_feasible: str = "UNKNOWN"
    composition_permitted: str = "UNKNOWN"


def _rows(rows, keys=None):
    return (type(rows) is tuple and 1<=len(rows)<=paired.MAX_ROWS
            and all(type(r) is conflict.Outcome and all(paired._id(v) for v in conflict._key(r))
                    and r.harm is not None and paired._harm(r.harm) for r in rows)
            and len({conflict._key(r)[:2] for r in rows})==len(rows)
            and (keys is None or {conflict._key(r) for r in rows}==keys))


def _pattern(p, domains, full=False):
    return (type(p) is tuple and 1<=len(p)<=len(domains)
            and all(type(x) is tuple and len(x)==2 and all(paired._id(y) for y in x)
                    and x[0] in domains and x[1] in domains[x[0]] for x in p)
            and len({k for k,v in p})==len(p)
            and (not full or len(p)==len(domains)))


def _matches(pattern, assignment):
    return all(assignment[k]==v for k,v in pattern)


def _validate(m):
    if (type(m) is not Model or not paired._id(m.basis_ref)
            or type(m.coverage_complete) is not bool
            or m.composition_feasible not in paired.STATES or m.composition_permitted not in paired.STATES
            or not _rows(m.baseline) or type(m.factors) is not tuple or not 1<=len(m.factors)<=4
            or type(m.constraints) is not tuple or len(m.constraints)>16
            or type(m.interactions) is not tuple or len(m.interactions)>8):
        return None
    keys={conflict._key(r) for r in m.baseline}
    domains={}
    for f in m.factors:
        if (type(f) is not Factor or not paired._id(f.name) or f.name in domains
                or type(f.choices) is not tuple or not 2<=len(f.choices)<=4):
            return None
        choices={}
        for c in f.choices:
            if (type(c) is not Choice or not paired._id(c.value) or c.value in choices
                    or c.feasible not in paired.STATES or c.permitted not in paired.STATES
                    or not _rows(c.effects,keys)):
                return None
            choices[c.value]=c
        domains[f.name]=choices
    if prod(len(v) for v in domains.values())>MAX_COMBINATIONS:
        return None
    refs=set()
    for c in m.constraints:
        if (type(c) is not Constraint or not paired._id(c.ref) or c.ref in refs
                or not paired._id(c.basis_ref) or c.kind not in ("HARD","REVIEWABLE_ASSUMPTION")
                or not _pattern(c.forbidden,domains)):
            return None
        refs.add(c.ref)
    for i in m.interactions:
        if type(i) is not Interaction or not _pattern(i.when,domains) or not _rows(i.effects,keys):
            return None
    if len({tuple(sorted(i.when)) for i in m.interactions})!=len(m.interactions):
        return None
    return domains


def _state(states):
    return "NO" if "NO" in states else "YES" if all(s=="YES" for s in states) else "UNKNOWN"


def _construct(model, domains, assignment, oid):
    selected=[domains[k][assignment[k]] for k in sorted(domains)]
    groups=[model.baseline]+[c.effects for c in selected]+[
        i.effects for i in model.interactions if _matches(i.when,assignment)]
    values={}
    for group in groups:
        for r in group:
            values.setdefault(conflict._key(r),[]).append(r.harm)
    rows=[]
    for key, harms in sorted(values.items()):
        lo=sum(h.lower for h in harms)
        hi=sum(h.upper for h in harms)
        refs=tuple(sorted({ref for h in harms for ref in h.evidence_refs}))
        if hi>paired.MAX_BOUND or len(refs)>16:
            raise ValueError("Unrepresentable composed bound")
        rows.append(conflict.Outcome(*key,paired.Harm(lo,hi,refs)))
    return conflict.Option(oid,tuple(rows),
        _state([model.composition_feasible]+[c.feasible for c in selected]),
        _state([model.composition_permitted]+[c.permitted for c in selected]),
        (model.basis_ref,))


def _bounds(o):
    return {conflict._key(r):None if r.harm is None else (r.harm.lower,r.harm.upper)
            for r in o.outcomes}


def synthesize(principles, *, scope, features, decision_ref, horizon_ref,
               primary_options, primary_assignments, model, coverage_complete=False):
    """Reproduce primaries; enumerate unseen assignments; evaluate via prior engine.

    Hard constraints are never relaxed. Reviewable assumptions may be challenged
    only as declared by the caller. New options are hypotheses under a supplied
    compositional model, not actual predictions or authorized actions.
    """
    args=dict(scope=scope,features=features,decision_ref=decision_ref,horizon_ref=horizon_ref,
              primary_options=primary_options,coverage_complete=coverage_complete)
    initial=conflict.assess(principles,**args)
    r={"profile":PROFILE,"parent_conflict":initial,"model":None,"primary_assignments":[],
       "generated":[],"rejected":[],"evaluation_batches":[],"third_way_candidates":[],
       "status":"UNKNOWN","next_review":"REVIEW_INPUTS","unresolved":[],
       "actual_causal_effect":"NOT_ESTABLISHED","model_validity":"NOT_ESTABLISHED",
       "action_authorization":"NONE","runtime_rule_installed":False,"historical_mutation":"NONE"}

    def finish():
        r["unresolved"]=sorted(set(r["unresolved"]))
        r["record_sha256"]=prevention._digest(r)
        return r

    if initial["status"]!="CONTEXTUAL_CONFLICT":
        r["status"]="NO_CONTEXTUAL_CONFLICT_ESTABLISHED"
        return finish()
    domains=_validate(model)
    if (domains is None or type(primary_assignments) is not tuple or len(primary_assignments)!=2
            or not all(_pattern(p,domains,full=True) for p in primary_assignments)):
        r["unresolved"].append("INVALID_COMPOSITION_MODEL")
        return finish()
    pa,pb=map(dict,primary_assignments)
    if pa==pb:
        r["unresolved"].append("DUPLICATE_PRIMARY_ASSIGNMENT")
        return finish()
    r["model"]=asdict(model)
    r["primary_assignments"]=[dict(sorted(a.items())) for a in (pa,pb)]
    for a,o in zip((pa,pb),primary_options):
        if any(_matches(c.forbidden,a) for c in model.constraints):
            r["unresolved"].append("PRIMARY_CONTRADICTS_DECLARED_CONSTRAINT")
            return finish()
        try:
            reproduced=_construct(model,domains,a,o.option_id)
        except ValueError:
            r["unresolved"].append("PRIMARY_COMPOSITION_UNREPRESENTABLE")
            return finish()
        if (_bounds(reproduced)!=_bounds(o) or reproduced.feasible!=o.feasible
                or reproduced.permitted!=o.permitted):
            r["unresolved"].append("PRIMARY_MODEL_MISMATCH")
            return finish()
    names=sorted(domains)
    known_ids={o.option_id for o in primary_options}
    options=[]
    for vals in product(*(sorted(domains[k]) for k in names)):
        assignment=dict(zip(names,vals))
        if assignment in (pa,pb):
            continue
        hits=[c for c in model.constraints if _matches(c.forbidden,assignment)]
        hard=sorted(c.ref for c in hits if c.kind=="HARD")
        if hard:
            r["rejected"].append({"assignment":assignment,"hard_constraints":hard})
            continue
        oid="generated:"+prevention._digest(assignment)
        if oid in known_ids:
            r["unresolved"].append("GENERATED_OPTION_ID_COLLISION")
            return finish()
        known_ids.add(oid)
        try:
            option=_construct(model,domains,assignment,oid)
        except ValueError:
            r["rejected"].append({"assignment":assignment,"reason":"UNREPRESENTABLE_BOUND"})
            continue
        assumptions=[{"ref":c.ref,"basis_ref":c.basis_ref} for c in sorted(hits,key=lambda c:c.ref)]
        r["generated"].append({"option_id":oid,"assignment":assignment,
             "challenged_assumptions":assumptions,"option":asdict(option),
             "disposition":"MODEL_DERIVED_HYPOTHESIS"})
        options.append(option)
    # Reuse the previous evaluator's exact interval/coverage/permission gates.
    # Batch only because that evaluator accepts at most eight alternatives.
    args["coverage_complete"]=coverage_complete and model.coverage_complete
    for i in range(0,len(options),8):
        review=conflict.assess(principles,**args,alternatives=tuple(options[i:i+8]))
        r["evaluation_batches"].append(review)
        r["third_way_candidates"].extend(review["third_way_candidates"])
    r["third_way_candidates"].sort()
    r["status"]="MODEL_DERIVED_THIRD_WAY" if r["third_way_candidates"] else "NO_COMPATIBLE_OPTION_FOUND"
    r["next_review"]=("TEST_GENERATED_OPTION_AND_ASSUMPTIONS" if r["third_way_candidates"]
                       else "REVIEW_MODEL_OR_REMAINING_TRADEOFF")
    return finish()
