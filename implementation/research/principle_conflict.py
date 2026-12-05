"""Contextual conflict review of two replayed prevention candidates.

Search a bounded declared option menu. No invented outcome estimates, moral
ranking, rule mutation, or action authorization.
"""
from dataclasses import dataclass, asdict
from research import recurrence_prevention as prevention
from research import action_omission_review as paired

PROFILE="ARIO-PRINCIPLE-CONFLICT-0.1"


@dataclass(frozen=True)
class Principle:
    principle_id: str
    training: tuple
    validation: tuple
    incident_id: str
    expected_sha256: str
    # Explicit current affected party/dimension/unit binding, not inferred
    # from past party identity. The dimension/unit must occur in the profile.
    interests: tuple[tuple[str,str,str], ...]


@dataclass(frozen=True)
class Outcome:
    party: str
    dimension: str
    unit: str
    harm: paired.Harm | None


@dataclass(frozen=True)
class Option:
    option_id: str
    outcomes: tuple[Outcome, ...]
    feasible: str
    permitted: str
    basis_refs: tuple[str, ...]


def _key(row):
    return row.party,row.dimension,row.unit


def _option(o):
    return (type(o) is Option and paired._id(o.option_id)
            and o.feasible in paired.STATES and o.permitted in paired.STATES
            and paired._refs(o.basis_refs)
            and type(o.outcomes) is tuple and 1<=len(o.outcomes)<=paired.MAX_ROWS
            and all(type(r) is Outcome and all(paired._id(x) for x in _key(r))
                    and paired._harm(r.harm) for r in o.outcomes)
            and len({(r.party,r.dimension) for r in o.outcomes})==len(o.outcomes))


def _map(o):
    return {_key(r):r.harm for r in o.outcomes}


def _pair(a,b,decision,horizon,coverage):
    am,bm=_map(a),_map(b)
    rows=tuple(paired.Consequence(*k,am.get(k),bm.get(k))
               for k in sorted(set(am)|set(bm)))
    # Avoid combining incompatible units or silently discarding dimensions.
    if len({k[:2] for k in set(am)|set(bm)})!=len(set(am)|set(bm)):
        return None
    ctx=paired.Context(decision,a.option_id,b.option_id,horizon,
                      tuple(dict.fromkeys(a.basis_refs+b.basis_refs))[:16],
                      feasible=a.feasible,permitted=a.permitted,
                      coverage_complete=coverage and set(am)==set(bm))
    return paired.assess(ctx,rows)


def _dominates(candidate, reference, keys):
    """Conservative weak interval dominance, with at least one strict gain."""
    a,b=_map(candidate),_map(reference)
    if set(a)!=keys or set(b)!=keys or any(a[k] is None or b[k] is None for k in keys):
        return False
    return (all(a[k].upper<=b[k].lower for k in keys)
            and any(a[k].upper<b[k].lower for k in keys))


def assess(principles, *, scope, features, decision_ref, horizon_ref,
           primary_options, alternatives=(), coverage_complete=False):
    r={"profile":PROFILE,"scope":scope if paired._id(scope) else None,
       "decision_ref":decision_ref if paired._id(decision_ref) else None,
       "horizon_ref":horizon_ref if paired._id(horizon_ref) else None,
       "status":"UNKNOWN","principles":[],"primary_options":[],"alternative_options":[],
       "primary_comparison":None,"conflict_interests":[],"search_constraints":[],
       "alternative_reviews":[],"third_way_candidates":[],"unresolved":[],
       "next_review":"REVIEW_INPUTS","principle_changes":[],
       "actual_causal_effect":"NOT_ESTABLISHED","action_authorization":"NONE",
       "historical_mutation":"NONE","runtime_rule_installed":False}

    def finish():
        r["unresolved"]=sorted(set(r["unresolved"]))
        r["record_sha256"]=prevention._digest(r)
        return r

    if (not all(paired._id(v) for v in (scope,decision_ref,horizon_ref))
            or not prevention._features(features) or type(coverage_complete) is not bool
            or type(principles) is not tuple or len(principles)!=2
            or type(primary_options) is not tuple or len(primary_options)!=2
            or type(alternatives) is not tuple or len(alternatives)>8
            or not all(_option(o) for o in primary_options+alternatives)
            or len({o.option_id for o in primary_options+alternatives})!=2+len(alternatives)):
        r["unresolved"].append("INVALID_CONFLICT_INPUT")
        return finish()
    a,b=primary_options
    r["features"]=dict(sorted(features))
    r["coverage_complete_declared"]=coverage_complete
    r["primary_options"]=[asdict(o) for o in primary_options]
    r["alternative_options"]=[asdict(o) for o in sorted(alternatives,key=lambda x:x.option_id)]
    keys=set(_map(a))|set(_map(b))
    seen=set()
    digests=set()
    for p in principles:
        if (type(p) is not Principle or not paired._id(p.principle_id)
                or p.principle_id in seen or type(p.interests) is not tuple
                or not 1<=len(p.interests)<=paired.MAX_ROWS
                or not all(type(k) is tuple and len(k)==3 and all(paired._id(v) for v in k)
                           for k in p.interests)
                or len(set(p.interests))!=len(p.interests)):
            r["unresolved"].append("INVALID_PRINCIPLE_BINDING")
            return finish()
        seen.add(p.principle_id)
        parent=prevention.assess(p.training,p.validation,scope=scope,incident_id=p.incident_id)
        if (parent["record_sha256"]!=p.expected_sha256
                or parent["status"]!="BOUNDED_REVIEW_CANDIDATE"
                or parent["record_sha256"] in digests):
            r["unresolved"].append("PRINCIPLE_REPLAY_NOT_ESTABLISHED:"+p.principle_id)
            return finish()
        digests.add(parent["record_sha256"])
        profile={(x[0],x[1]) for x in parent["training"][0]["measurement_profile"]}
        if any(k not in keys or k[1:] not in profile for k in p.interests):
            r["unresolved"].append("UNBOUND_PRINCIPLE_INTEREST:"+p.principle_id)
            return finish()
        screened=prevention.screen(parent,scope=scope,features=features)
        r["principles"].append({"principle_id":p.principle_id,"report":parent,
                                "interests":[list(k) for k in sorted(p.interests)],
                                "screen":screened})
    r["principles"].sort(key=lambda p:p["principle_id"])
    if any(p["screen"]["status"]=="NOT_ESTABLISHED" for p in r["principles"]):
        r["unresolved"].append("CONTEXT_APPLICABILITY_NOT_ESTABLISHED")
        return finish()
    if not all(p["screen"]["review_trigger"] for p in r["principles"]):
        r["status"]="NO_JOINT_TRIGGER"
        r["next_review"]="REVIEW_APPLICABLE_PRINCIPLES"
        return finish()
    comparison=_pair(a,b,decision_ref,horizon_ref,coverage_complete)
    r["primary_comparison"]=comparison
    if comparison is None or comparison["context"] is None:
        r["unresolved"].append("INCOMPARABLE_PRIMARY_OUTCOMES")
        return finish()
    orders={(x["party"],x["dimension"],x["unit"]):x["comparison"] for x in comparison["rows"]}
    for p in r["principles"]:
        interests=[tuple(k) for k in p["interests"]]
        favored=sorted({a.option_id if orders[k]=="OMISSION_MORE_HARM" else b.option_id
                        for k in interests if orders[k] in ("OMISSION_MORE_HARM","ACTION_MORE_HARM")})
        r["conflict_interests"].append({"principle_id":p["principle_id"],
                  "favored_options_on_declared_interests":favored,
                  "unresolved_interests":[list(k) for k in interests
                       if orders[k] in ("UNKNOWN","OVERLAPPING_BOUNDS")]})
    left,right=r["conflict_interests"]
    opposing=any(x!=y for x in left["favored_options_on_declared_interests"]
                        for y in right["favored_options_on_declared_interests"])
    if not opposing:
        r["status"]="NO_OPPOSING_DIRECTION_ESTABLISHED"
        r["next_review"]="REVIEW_SHARED_OR_UNCERTAIN_INTERESTS"
        return finish()
    r["status"]="CONTEXTUAL_CONFLICT"
    r["next_review"]="SEARCH_COMPATIBLE_THIRD_WAY"
    am,bm=_map(a),_map(b)
    # A design brief: preserve the best declared bound of EACH dimension.
    # This requests a new option; it does not fabricate an outcome for one.
    for k in sorted(keys):
        x,y=am.get(k),bm.get(k)
        r["search_constraints"].append({"interest":list(k),
                    "maximum_candidate_upper_bound":None if x is None or y is None
                                                        else min(x.lower,y.lower)})
    comparable=(coverage_complete and set(am)==set(bm)
                and all(am[k] is not None and bm[k] is not None for k in keys))
    if not comparable:
        r["unresolved"].append("INCOMPLETE_PRIMARY_COVERAGE")
    for o in sorted(alternatives,key=lambda o:o.option_id):
        pa=_pair(o,a,decision_ref,horizon_ref,coverage_complete)
        pb=_pair(o,b,decision_ref,horizon_ref,coverage_complete)
        favorable=(comparable and o.feasible=="YES" and o.permitted=="YES"
                   and _dominates(o,a,keys) and _dominates(o,b,keys)
                   and pa is not None and pb is not None
                   and pa["context"] is not None and pb["context"] is not None)
        r["alternative_reviews"].append({"option_id":o.option_id,
              "against_first":pa,"against_second":pb,"declared_dominance":favorable})
        if favorable:
            r["third_way_candidates"].append(o.option_id)
    if r["third_way_candidates"]:
        r["status"]="THIRD_WAY_REVIEW_CANDIDATES"
        r["next_review"]="REVIEW_COMPATIBLE_OPTIONS_WITH_AFFECTED_PARTIES"
    else:
        r["next_review"]="REVIEW_TRADEOFF_AND_PRINCIPLE_SCOPE"
    # Never rewrite a principle based on one conflict; request a separate
    # versioned fresh-evidence revision using the existing revision workflow.
    r["principle_changes"]=[{"principle_id":p["principle_id"],
         "disposition":"REVIEW_SCOPE_WITH_FRESH_CONTRASTS","mutation":"NONE"}
         for p in r["principles"]]
    return finish()
