"""Invent an explicit cross-lens temporal relation from old representation collisions.

The inputs are synthetic traces with declared binary reference labels.
This is representation synthesis, not a claim of new empirical information.
"""
from dataclasses import dataclass, asdict
from research import ethical_reciprocal_trace_critique as critique
from research import recurrence_prevention as prevention
from research import action_omission_review as paired

PROFILE = "ARIO-JOINT-REPRESENTATION-0.1"
RELATIONS = ("COINCIDENT_PEAK", "FIRST_PEAK_PRECEDES", "SECOND_PEAK_PRECEDES")
MODES = ("POOLED_OLD", "FIRST_PEAK_ONLY", "SECOND_PEAK_ONLY", "POOLED_PEAK_TIMES")


@dataclass(frozen=True)
class Example:
    trace: critique.Trace
    label: int
    reference_ref: str


def _seal(r):
    return dict(r, record_sha256=prevention._digest(r))


def _peaks(t):
    return tuple(tuple(i for i,v in enumerate(col) if v==max(col))
                 for col in zip(*t.states))


def _old(t):
    # Include actual endpoints, the complete indexed outputs of both
    # earlier trace probes, and even unordered per-coordinate magnitudes.
    return (t.states[0],t.states[-1],
            tuple(tuple(sorted(critique._probe(t,k))) for k in critique.KINDS),
            tuple(tuple(sorted(col)) for col in zip(*t.states)))


def _key(t, mode):
    old=_old(t)
    a,b=_peaks(t)
    extra={"POOLED_OLD":(), "FIRST_PEAK_ONLY":(a,), "SECOND_PEAK_ONLY":(b,),
           "POOLED_PEAK_TIMES":(a,b)}[mode]
    return old+extra


def _relation(t,kind):
    a,b=_peaks(t)
    if kind=="COINCIDENT_PEAK":
        return int(bool(set(a)&set(b)))
    if kind=="FIRST_PEAK_PRECEDES":
        return int(max(a)<min(b))
    if kind=="SECOND_PEAK_PRECEDES":
        return int(max(b)<min(a))
    raise ValueError("UNKNOWN_RELATION")


def _collisions(rows,mode):
    cells={}
    for e in rows:
        cells.setdefault(_key(e.trace,mode),[]).append(e)
    return sorted([sorted(x.trace.case_id for x in group) for group in cells.values()
                   if {x.label for x in group}=={0,1}])


def _read(rows, prior_traces, prior_refs, prior_signatures=()):
    if type(rows) is not tuple or not 4<=len(rows)<=32 or any(
            type(e) is not Example or type(e.label) is not int or e.label not in (0,1)
            or not paired._id(e.reference_ref) for e in rows):
        raise ValueError("INVALID_LABELED_EXAMPLES")
    refs=set(prior_refs)|{t.source_ref for t in prior_traces}
    traces=tuple(e.trace for e in rows)
    critique._read(traces,2,blocked_ids=[t.case_id for t in prior_traces],
                   blocked_refs=refs,blocked_signatures=list(prior_signatures)+
                   [critique._signature(t.states) for t in prior_traces])
    refs.update(t.source_ref for t in traces)
    for e in rows:
        if e.reference_ref in refs:
            raise ValueError("REUSED_REFERENCE")
        refs.add(e.reference_ref)
    return sorted(rows,key=lambda e:e.trace.case_id)


def _parent(parent_args, parent_kw, proposal, parent_holdout):
    # Reuse the actual previous discovery and validation code.
    p=critique.validate(*parent_args,proposal,parent_holdout,
          expected_proposal_sha256=proposal["record_sha256"],**parent_kw)
    if p["status"]!="REVISED_RESEARCH_METHOD_AVAILABLE" or len(p["validated_revision_ids"])!=2:
        raise ValueError("BOTH_TRACE_PROBES_MUST_BE_VALIDATED")
    return p


def synthesize(parent_args,parent_kw,proposal,parent_holdout,examples,*,expected_parent_sha256):
    r={"profile":PROFILE,"status":"UNKNOWN","parent_sha256":expected_parent_sha256,
       "examples":[],"control_collisions":{},"candidates":[],"unresolved":[],
       "novelty_scope":"DECLARED_REPRESENTATION_GRAMMAR_ONLY",
       "action_authorization":"NONE","runtime_rule_installed":False}
    try:
        p=_parent(parent_args,parent_kw,proposal,parent_holdout)
        if p["record_sha256"]!=expected_parent_sha256:
            raise ValueError("PARENT_REPLAY_MISMATCH")
        # parent_args is the previous public prepare/validate positional contract.
        discovery,criticisms=parent_args[-2:]
        prior=tuple(discovery)+tuple(parent_holdout)
        refs=list(proposal["reserved_source_refs"])+[c.reason_ref for c in criticisms]
        rows=_read(examples,prior,refs,proposal["reserved_source_signatures"])
    except (ValueError,TypeError,KeyError,AttributeError,IndexError) as e:
        r["unresolved"].append(str(e))
        return _seal(r)
    r["examples"]=[asdict(e) for e in rows]
    r["control_collisions"]={m:_collisions(rows,m) for m in MODES}
    if not all(r["control_collisions"][m] for m in MODES[:-1]):
        r["status"]="NO_STRUCTURAL_GAP_IN_DECLARED_CONTROLS"
        return _seal(r)
    if r["control_collisions"]["POOLED_PEAK_TIMES"]:
        r["status"]="PEAK_TIME_REPRESENTATION_INSUFFICIENT"
        return _seal(r)
    for kind in RELATIONS:
        for polarity in (0,1):
            if all((_relation(e.trace,kind)^polarity)==e.label for e in rows):
                candidate={"relation":kind,"invert":bool(polarity),
                    "components":[{"role":"HUMAN_DECLARED_CONCEPT","operation":"EXTRACT_PEAK_TIMES"},
                                  {"role":"ARIO_RULE_COMPOSITION","operation":kind}],
                    "definition":"Compare ordered peak-index sets, including ties.",
                    "parent_sha256":expected_parent_sha256,
                    "discovery_case_ids":[e.trace.case_id for e in rows]}
                candidate["candidate_id"]=prevention._digest(candidate)
                r["candidates"].append(candidate)
    r["status"]="JOINT_REPRESENTATION_CANDIDATES" if r["candidates"] else "NO_RELATION_IN_GRAMMAR"
    return _seal(r)


def evaluate(parent_args,parent_kw,proposal,parent_holdout,examples,design,holdout,*,
             expected_parent_sha256,expected_design_sha256):
    r={"profile":PROFILE,"status":"UNKNOWN","design_sha256":expected_design_sha256,
       "control_collisions":{},"results":[],"unresolved":[],
       "human_learning":"NOT_MEASURED","action_authorization":"NONE",
       "runtime_rule_installed":False}
    replay=synthesize(parent_args,parent_kw,proposal,parent_holdout,examples,
                       expected_parent_sha256=expected_parent_sha256)
    if replay!=design or replay["record_sha256"]!=expected_design_sha256 or replay["status"]!="JOINT_REPRESENTATION_CANDIDATES":
        r["unresolved"].append("DESIGN_REPLAY_NOT_ESTABLISHED")
        return _seal(r)
    try:
        discovery,criticisms=parent_args[-2:]
        prior=tuple(discovery)+tuple(parent_holdout)+tuple(e.trace for e in examples)
        refs=list(proposal["reserved_source_refs"])+[c.reason_ref for c in criticisms]+[e.reference_ref for e in examples]
        rows=_read(holdout,prior,refs,proposal["reserved_source_signatures"])
    except (ValueError,TypeError,KeyError,AttributeError) as e:
        r["unresolved"].append(str(e))
        return _seal(r)
    r["holdout"]=[asdict(e) for e in rows]
    r["control_collisions"]={m:_collisions(rows,m) for m in MODES}
    gap=all(r["control_collisions"][m] for m in MODES[:-1]) and not r["control_collisions"]["POOLED_PEAK_TIMES"]
    for candidate in replay["candidates"]:
        predictions=[{"case_id":e.trace.case_id,"prediction":_relation(e.trace,candidate["relation"])^int(candidate["invert"]),
                      "reference":e.label} for e in rows]
        correct=sum(x["prediction"]==x["reference"] for x in predictions)
        r["results"].append({"candidate_id":candidate["candidate_id"],"predictions":predictions,
            "correct":correct,"total":len(rows),"status":"BOUNDED_REPRESENTATION_GAIN" if gap and correct==len(rows)
            else "RELATION_REFUTED" if correct<len(rows) else "CONTROL_GAP_NOT_REPRODUCED"})
    r["status"]="SHARED_REPRESENTATION_SUPPORTED" if any(x["status"]=="BOUNDED_REPRESENTATION_GAIN" for x in r["results"]) else "NO_SUPPORTED_REPRESENTATION"
    r["interpretation"]="POOLED_NEW_PEAK_TIMES_SUFFICIENT_IN_MODEL_NOT_NEW_EMPIRICAL_INFORMATION"
    return _seal(r)
