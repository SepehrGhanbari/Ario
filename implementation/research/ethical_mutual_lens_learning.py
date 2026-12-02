"""Bidirectional lens exchange in a bounded local learning exercise.

Transfer a measurement method, not an endorsement or a preference.
"""
from dataclasses import dataclass, asdict
from copy import deepcopy
from research import ethical_difference_inquiry as difference
from research import ethical_joint_creation as joint
from research import ethical_constructive_imagination as imagination
from research import recurrence_prevention as prevention
from research import action_omission_review as paired

PROFILE = "ARIO-MUTUAL-LENS-LEARNING-0.1"
MAX_CASES = 32


@dataclass(frozen=True)
class Exercise:
    case_id: str
    context_ref: str
    before: tuple[int, ...]
    after: tuple[int, ...]
    basis_ref: str


def _seal(r):
    return dict(r, record_sha256=prevention._digest(r))


def _signature(a,b):
    # A translated copy of an old transition is not a fresh contrast.
    return tuple(y-x for x,y in zip(a,b))


def _read_cases(cases,n,reserved):
    if type(cases) is not tuple or not 2<=len(cases)<=MAX_CASES:
        raise ValueError("INVALID_EXERCISE_SET")
    ids,refs,signatures=set(),set(),set()
    rows=[]
    for c in cases:
        if (type(c) is not Exercise or not all(paired._id(x) for x in
                (c.case_id,c.context_ref,c.basis_ref))
                or not imagination._ints(c.before,n) or not imagination._ints(c.after,n)
                or c.case_id in ids or c.context_ref==c.basis_ref
                or refs.intersection((c.context_ref,c.basis_ref))):
            raise ValueError("INVALID_OR_REUSED_EXERCISE")
        sig=_signature(c.before,c.after)
        if sig in reserved or sig in signatures:
            raise ValueError("REUSED_TRANSITION_CONTRAST")
        ids.add(c.case_id);refs.update((c.context_ref,c.basis_ref));signatures.add(sig)
        rows.append(c)
    return sorted(rows,key=lambda c:c.case_id)


def prepare(plan,session,workshop,lenses,*,expected_difference_sha256):
    """Freeze the original perspectives and offer a supplementary tool."""
    parent=difference.assess(plan,session,workshop,lenses,
                             expected_workshop_sha256=workshop["record_sha256"])
    r={"profile":PROFILE,"parent_sha256":parent["record_sha256"],
       "status":"UNKNOWN","methods":[],"source_contrasts":[],
       "unresolved":[],"preference_change":"NONE","action_authorization":"NONE"}
    if (parent["record_sha256"]!=expected_difference_sha256
            or parent["status"]!="DIFFERENCE_GENERATED_INQUIRIES"):
        r["unresolved"].append("DIFFERENCE_REPLAY_NOT_ESTABLISHED")
        return _seal(r)
    _,item=joint._replay(plan,session,workshop,workshop["record_sha256"])
    keys=[tuple(x) for x in item["interests"]]
    r["interests"]=[list(x) for x in keys]
    r["source_contrasts"]=sorted({ _signature(a,b)
        for i,a in enumerate(item["states"]) for b in item["states"][i+1:]})
    r["source_refs"]=sorted({x.declaration_ref for x in lenses})
    for lens in sorted(lenses,key=lambda x:x.actor):
        other=next(x for x in lenses if x.actor!=lens.actor)
        method={"recipient":lens.actor,"original_interest":list(lens.interest),
                "additional_interest":list(other.interest),"donor":other.actor,
                "original_ref":lens.declaration_ref,"donor_ref":other.declaration_ref,
                "operation":"REPORT_EACH_COORDINATE_SEPARATELY",
                "original_method_retained":True,"optional":True}
        method["method_id"]=prevention._digest(method)
        r["methods"].append(method)
    r["status"]="RECIPROCAL_METHODS_PROPOSED"
    return _seal(r)


def _read_method(frozen,recipient):
    return next(x for x in frozen["methods"] if x["recipient"]==recipient)


def _reading(case,indices):
    return [difference._compare(case.before,case.after,i) for i in indices]


def evaluate(plan,session,workshop,lenses,frozen,exercises,*,
             expected_difference_sha256,expected_method_sha256):
    """Test fixed lens augmentation against a full-coordinate model oracle.

    No fitting on the target cases, no human performance inference.
    """
    r={"profile":PROFILE,"status":"UNKNOWN","method_sha256":expected_method_sha256,
       "results":[],"unresolved":[],"human_learning":"NOT_MEASURED",
       "normative_authority":"NONE","action_authorization":"NONE",
       "runtime_rule_installed":False}
    replay=prepare(plan,session,workshop,lenses,
                   expected_difference_sha256=expected_difference_sha256)
    if (replay!=frozen or replay["record_sha256"]!=expected_method_sha256
            or replay["status"]!="RECIPROCAL_METHODS_PROPOSED"):
        r["unresolved"].append("METHOD_REPLAY_NOT_ESTABLISHED")
        return _seal(r)
    keys=[tuple(x) for x in replay["interests"]]
    try:
        rows=_read_cases(exercises,len(keys),set(map(tuple,replay["source_contrasts"])))
        if set(replay["source_refs"]).intersection(
                x for c in rows for x in (c.context_ref,c.basis_ref)):
            raise ValueError("SOURCE_REFERENCE_REUSE")
    except (ValueError,TypeError,AttributeError) as e:
        r["unresolved"].append(str(e))
        return _seal(r)
    r["exercises"]=[asdict(c) for c in rows]
    for method in replay["methods"]:
        i=keys.index(tuple(method["original_interest"]))
        j=keys.index(tuple(method["additional_interest"]))
        results=[]
        for c in rows:
            baseline=_reading(c,(i,))
            supplemented=_reading(c,(i,j))
            oracle=[k for k,(a,b) in enumerate(zip(c.before,c.after)) if b>a]
            own=[i] if baseline[0]["assessment"]=="WORSENS" else []
            augmented=[k for k,x in zip((i,j),supplemented) if x["assessment"]=="WORSENS"]
            results.append({"case_id":c.case_id,"original":baseline,
                            "supplemented":supplemented,
                            "oracle_worsened_coordinates":oracle,
                            "original_missed":sorted(set(oracle)-set(own)),
                            "supplemented_missed":sorted(set(oracle)-set(augmented)),
                            "supplemented_false_alarms":sorted(set(augmented)-set(oracle)),
                            "original_preserved":baseline==supplemented[:1]})
        positive=sum(bool(x["oracle_worsened_coordinates"]) for x in results)
        negative=len(results)-positive
        old=sum(len(x["original_missed"]) for x in results)
        new=sum(len(x["supplemented_missed"]) for x in results)
        false=sum(len(x["supplemented_false_alarms"]) for x in results)
        r["results"].append({"recipient":method["recipient"],"method_id":method["method_id"],
             "case_results":results,"positive_cases":positive,"negative_controls":negative,
             "original_missed_coordinates":old,"supplemented_missed_coordinates":new,
             "supplemented_false_alarms":false,
             "method_effect":"BOUNDED_ADDITIONAL_COVERAGE" if positive and negative
                 and old>new and not false else "ADDITIONAL_COVERAGE_NOT_DEMONSTRATED",
             "human_side_semantics":"TOOL_BENCHMARK_NOT_HUMAN_PERFORMANCE"
                 if method["recipient"]=="HUMAN" else "MODEL_METHOD_BENCHMARK"})
    r["status"]="EXCHANGE_BENCHMARK_COMPLETED"
    return _seal(r)


def practice(plan,session,workshop,lenses,frozen,exercise,*,expected_difference_sha256,
             expected_method_sha256,choice):
    """Participant may use their original view, both views, or decline.

    Local exercise only. Never interpret a choice as learning or endorsement.
    """
    replay=prepare(plan,session,workshop,lenses,
                   expected_difference_sha256=expected_difference_sha256)
    if (replay!=frozen or replay["record_sha256"]!=expected_method_sha256
            or replay["status"]!="RECIPROCAL_METHODS_PROPOSED"):
        raise ValueError("METHOD_REPLAY_NOT_ESTABLISHED")
    if choice not in ("ORIGINAL","BOTH","DECLINE"):
        raise ValueError("EXPLICIT_CHOICE_REQUIRED")
    r={"status":"DECLINED" if choice=="DECLINE" else "LOCAL_PRACTICE",
       "method_sha256":expected_method_sha256,"choice":choice,"readings":[],
       "human_learning":"NOT_MEASURED","endorsement":"NOT_INFERRED",
       "action_authorization":"NONE"}
    if choice!="DECLINE":
        keys=[tuple(x) for x in replay["interests"]]
        if (type(exercise) is not Exercise or not imagination._ints(exercise.before,len(keys))
                or not imagination._ints(exercise.after,len(keys))):
            raise ValueError("INVALID_PRACTICE_CASE")
        m=_read_method(replay,"HUMAN")
        selected=[tuple(m["original_interest"])]
        if choice=="BOTH": selected.append(tuple(m["additional_interest"]))
        r["readings"]=[{"interest":list(k),**difference._compare(
            exercise.before,exercise.after,keys.index(k))} for k in selected]
        r["reflection_question"]="What, if anything, does the additional view help you notice?"
    return _seal(r)
