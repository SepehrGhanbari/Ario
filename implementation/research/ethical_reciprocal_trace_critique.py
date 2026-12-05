"""Critique endpoint-only collaborative lenses using full simulated traces.

Complement the SCM common-mode audit with executable local trace probes.
Declared critics and examples are not authenticated human observations.
"""
from dataclasses import dataclass, asdict
from research import ethical_mutual_lens_learning as mutual
from research import ethical_constructive_imagination as imagination
from research import recurrence_prevention as prevention
from research import action_omission_review as paired

PROFILE = "ARIO-RECIPROCAL-TRACE-CRITIQUE-0.1"
KINDS = ("ABOVE_START", "STEP_REBOUND")
MAX_CASES = 32


@dataclass(frozen=True)
class Trace:
    case_id: str
    source_ref: str
    states: tuple[tuple[int, ...], ...]


@dataclass(frozen=True)
class Critique:
    critic: str
    target: str
    case_id: str
    coordinate: int
    step: int
    kind: str
    reason_ref: str


def _seal(r):
    return dict(r, record_sha256=prevention._digest(r))


def _signature(states):
    return tuple(mutual._signature(a,b) for a,b in zip(states,states[1:]))


def _read(traces,n,blocked_ids=(),blocked_refs=(),blocked_signatures=()):
    if type(traces) is not tuple or not 2<=len(traces)<=MAX_CASES:
        raise ValueError("INVALID_TRACE_SET")
    ids,refs,sigs=set(blocked_ids),set(blocked_refs),set(blocked_signatures)
    for t in traces:
        if (type(t) is not Trace or not paired._id(t.case_id)
                or not paired._id(t.source_ref) or t.case_id in ids or t.source_ref in refs
                or type(t.states) is not tuple or not 3<=len(t.states)<=16
                or not all(imagination._ints(s,n) for s in t.states)):
            raise ValueError("INVALID_OR_REUSED_TRACE")
        sig=_signature(t.states)
        if sig in sigs:
            raise ValueError("REUSED_TRACE_CONTRAST")
        ids.add(t.case_id);refs.add(t.source_ref);sigs.add(sig)
    return sorted(traces,key=lambda t:t.case_id)


def _oracle(trace,kind):
    """Separate intermediate excess and stepwise rebound; no moral score."""
    return {(k,i) for i in range(1,len(trace.states)) for k in range(len(trace.states[0]))
            if trace.states[i][k] > (trace.states[0][k] if kind=="ABOVE_START"
                                     else trace.states[i-1][k])}


def _endpoint(trace):
    return {k for k,(a,b) in enumerate(zip(trace.states[0],trace.states[-1])) if b>a}


def _probe(trace,kind):
    # Execute the proposed measurement independently of the oracle enumeration.
    hits=set()
    for k,column in enumerate(zip(*trace.states)):
        ref=column[0]
        for i,value in enumerate(column[1:],1):
            if value>ref:
                hits.add((k,i))
            if kind=="STEP_REBOUND":
                ref=value
    return hits


def prepare(plan,session,workshop,lenses,frozen,discovery,critiques,*,
            expected_difference_sha256,expected_method_sha256):
    r={"profile":PROFILE,"status":"UNKNOWN","parent_sha256":expected_method_sha256,
       "discovery":[],"critique_results":[],"revisions":[],"unresolved":[],
       "human_adoption":"NOT_INFERRED","action_authorization":"NONE"}
    replay=mutual.prepare(plan,session,workshop,lenses,
                          expected_difference_sha256=expected_difference_sha256)
    if replay!=frozen or replay["record_sha256"]!=expected_method_sha256 or replay["status"]!="RECIPROCAL_METHODS_PROPOSED":
        r["unresolved"].append("METHOD_REPLAY_NOT_ESTABLISHED")
        return _seal(r)
    keys=replay["interests"]
    indices={keys.index(m["original_interest"]) for m in replay["methods"]}
    if len(indices)!=len(keys):
        r["unresolved"].append("FULL_ENDPOINT_LENS_COVERAGE_REQUIRED")
        return _seal(r)
    try:
        # The entire source route, including translated copies, is reserved.
        from research import ethical_joint_creation as joint
        _,item=joint._replay(plan,session,workshop,workshop["record_sha256"])
        source=tuple(tuple(s) for s in item["states"])
        reserved={_signature(source[a:b]) for a in range(len(source))
                  for b in range(a+3,len(source)+1)}
        rows=_read(discovery,len(keys),blocked_refs=replay["source_refs"],
                   blocked_signatures=reserved)
        by={t.case_id:t for t in rows}
        if type(critiques) is not tuple or not 1<=len(critiques)<=64:
            raise ValueError("INVALID_CRITIQUE_SET")
        seen=set(replay["source_refs"])|{t.source_ref for t in rows}
        for c in critiques:
            if (type(c) is not Critique or c.critic not in ("HUMAN","ARIO")
                    or c.target not in (("ARIO","JOINT") if c.critic=="HUMAN" else ("HUMAN","JOINT"))
                    or c.case_id not in by or c.kind not in KINDS
                    or type(c.coordinate) is not int or not 0<=c.coordinate<len(keys)
                    or type(c.step) is not int or not 1<=c.step<len(by[c.case_id].states)
                    or not paired._id(c.reason_ref) or c.reason_ref in seen):
                raise ValueError("INVALID_OR_REUSED_CRITIQUE")
            seen.add(c.reason_ref)
    except (ValueError,TypeError,KeyError,AttributeError) as e:
        r["unresolved"].append(str(e))
        return _seal(r)
    r["discovery"]=[asdict(t) for t in rows]
    r["reserved_source_signatures"]=sorted(reserved)
    r["reserved_source_refs"]=list(replay["source_refs"])
    r["interests"]=keys
    for c in sorted(critiques,key=lambda c:c.reason_ref):
        t=by[c.case_id]
        # A supported criticism must identify a concrete event missed by
        # both endpoint methods, not simply disagree with their judgment.
        actual=(c.coordinate,c.step) in _oracle(t,c.kind)
        missed=c.coordinate not in _endpoint(t)
        result="SUPPORTED_MODEL_COUNTEREXAMPLE" if actual and missed else (
            "EVENT_ALREADY_FLAGGED_AT_ENDPOINT" if actual else "CLAIM_NOT_SUPPORTED")
        r["critique_results"].append({"critique":asdict(c),"result":result,
             "trace":list(t.states),"endpoint_worsened":sorted(_endpoint(t)),
             "agreement_is_correctness":False})
    for kind in KINDS:
        support=[x["critique"] for x in r["critique_results"]
                 if x["critique"]["kind"]==kind and x["result"]=="SUPPORTED_MODEL_COUNTEREXAMPLE"]
        if support:
            revision={"kind":kind,"operation":"ADD_TRACE_PROBE_KEEP_ENDPOINT_LENSES",
                      "support_refs":sorted(x["reason_ref"] for x in support),
                      "targets":sorted({x["target"] for x in support}),
                      "critic_roles":sorted({x["critic"] for x in support}),
                      "method_status":"CANDIDATE"}
            revision["revision_id"]=prevention._digest(revision)
            r["revisions"].append(revision)
    r["status"]="TRACE_REVISIONS_PROPOSED" if r["revisions"] else "NO_SUPPORTED_CRITIQUE"
    return _seal(r)


def validate(plan,session,workshop,lenses,frozen,discovery,critiques,proposal,holdout,*,
             expected_difference_sha256,expected_method_sha256,expected_proposal_sha256):
    r={"profile":PROFILE,"status":"UNKNOWN","proposal_sha256":expected_proposal_sha256,
       "results":[],"validated_revision_ids":[],"unresolved":[],
       "human_adoption":"NOT_INFERRED","runtime_rule_installed":False,
       "action_authorization":"NONE","historical_mutation":"NONE"}
    replay=prepare(plan,session,workshop,lenses,frozen,discovery,critiques,
                   expected_difference_sha256=expected_difference_sha256,
                   expected_method_sha256=expected_method_sha256)
    if replay!=proposal or replay["record_sha256"]!=expected_proposal_sha256 or replay["status"]!="TRACE_REVISIONS_PROPOSED":
        r["unresolved"].append("PROPOSAL_REPLAY_NOT_ESTABLISHED")
        return _seal(r)
    try:
        rows=_read(holdout,len(replay["interests"]),
                   blocked_ids=[t.case_id for t in discovery],
                   blocked_refs=list(replay["reserved_source_refs"])+[t.source_ref for t in discovery]+[c.reason_ref for c in critiques],
                   blocked_signatures=list(replay["reserved_source_signatures"])+[_signature(t.states) for t in discovery])
    except (ValueError,TypeError,AttributeError) as e:
        r["unresolved"].append(str(e))
        return _seal(r)
    r["holdout"]=[asdict(t) for t in rows]
    for rev in replay["revisions"]:
        kind=rev["kind"]
        cases=[]
        for t in rows:
            oracle=_oracle(t,kind)
            actual=_probe(t,kind)
            endpoint=_endpoint(t)
            missed={x for x in oracle if x[0] not in endpoint}
            cases.append({"case_id":t.case_id,"endpoint_worsened":sorted(endpoint),
                          "endpoint_missed_events":sorted(missed),
                          "trace_probe_events":sorted(actual),
                          "revised_missed_events":sorted(oracle-actual),
                          "false_events":sorted(actual-oracle),
                          "negative_control":not oracle})
        supported=(any(c["endpoint_missed_events"] for c in cases)
                   and any(c["negative_control"] for c in cases)
                   and all(not c["revised_missed_events"] and not c["false_events"] for c in cases))
        r["results"].append({"revision_id":rev["revision_id"],"kind":kind,
             "cases":cases,"status":"BOUNDED_TRACE_IMPROVEMENT" if supported else "NOT_VALIDATED"})
        if supported:
            r["validated_revision_ids"].append(rev["revision_id"])
    r["status"]="REVISED_RESEARCH_METHOD_AVAILABLE" if r["validated_revision_ids"] else "NO_VALIDATED_REVISION"
    return _seal(r)


def practice(trace,kind,*,choice):
    """Optional demonstration, not a promotion or measurement of learning."""
    if choice not in ("ORIGINAL","BOTH","DECLINE") or kind not in KINDS:
        raise ValueError("INVALID_PRACTICE_CHOICE")
    r={"choice":choice,"endpoint_worsened":[],"trace_events":[],
       "human_learning":"NOT_MEASURED","endorsement":"NOT_INFERRED"}
    if choice!="DECLINE":
        if (type(trace) is not Trace or type(trace.states) is not tuple
                or not 3<=len(trace.states)<=16 or type(trace.states[0]) is not tuple
                or not 2<=len(trace.states[0])<=4
                or not all(imagination._ints(s,len(trace.states[0])) for s in trace.states)):
            raise ValueError("INVALID_PRACTICE_TRACE")
        r["endpoint_worsened"]=sorted(_endpoint(trace))
        if choice=="BOTH":
            r["trace_events"]=sorted(_probe(trace,kind))
    return _seal(r)
