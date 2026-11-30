"""Bounded synthetic post-correction outcome review, not a delivery service."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json

from research import correction_response_review as response
from research import action_omission_review as paired

PROFILE = "ARIO-CORRECTION-FOLLOWUP-0.1"
REMEDY = "ALTERNATIVE_REMEDY"
WAIT = "NO_ADDITIONAL_REMEDY"
RECEIPT_STATES = ("UNKNOWN", "SENT", "RECEIVED", "ACKNOWLEDGED", "DECLINED")


@dataclass(frozen=True)
class Criterion:
    party: str
    dimension: str
    unit: str
    measure_ref: str
    maximum_residual_harm: int
    basis_ref: str


@dataclass(frozen=True)
class Measurement:
    party: str
    dimension: str
    unit: str
    measure_ref: str
    harm: paired.Harm


@dataclass(frozen=True)
class Snapshot:
    snapshot_ref: str
    sequence: int
    measurements: tuple[Measurement, ...]


@dataclass(frozen=True)
class Notice:
    notice_ref: str
    correction_ref: str
    message_id: str
    record_version: str
    sequence: int
    receipt: str
    evidence_refs: tuple[str, ...]


def _seq(v):
    return type(v) is int and 0 <= v <= paired.MAX_BOUND


def _key(v):
    return (v.party, v.dimension, v.unit, v.measure_ref)


def _criterion(c):
    return (type(c) is Criterion and all(paired._id(x) for x in (*_key(c), c.basis_ref))
            and _seq(c.maximum_residual_harm))


def _snapshot(s):
    return (type(s) is Snapshot and paired._id(s.snapshot_ref) and _seq(s.sequence)
            and type(s.measurements) is tuple and len(s.measurements)<=paired.MAX_ROWS
            and all(type(m) is Measurement and all(paired._id(x) for x in _key(m))
                    and m.harm is not None and paired._harm(m.harm) for m in s.measurements)
            and len({_key(m)[:2] for m in s.measurements})==len(s.measurements))


def _notice(n):
    return (type(n) is Notice and all(paired._id(x) for x in
                (n.notice_ref,n.correction_ref,n.message_id,n.record_version))
            and _seq(n.sequence) and type(n.receipt) is str and n.receipt in RECEIPT_STATES
            and paired._refs(n.evidence_refs))


def _canonical(v):
    return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)


def _finish(r):
    r["unresolved"]=sorted(set(r["unresolved"]))
    r["record_sha256"]=sha256(_canonical(r).encode("ascii")).hexdigest()
    return r


def assess(messages, *, target_id, target_version, correction_ref, scope,
           dependent_id, notice, criteria, baseline, observations=(),
           scenarios=(), complete_inventory=False, outcome_coverage_complete=False,
           alternative_context=None, alternative_consequences=()):
    """Recompute original response; review retained before/after observations.

    Sequence, measurement comparability, receipt and completeness are declared,
    not independently verified. Criteria are explicit, not inferred from harm.
    Review is for one dependent record; no global closure or causal attribution.
    """
    prior=response.assess(messages,target_id=target_id,target_version=target_version,
                         correction_ref=correction_ref,scope=scope,scenarios=scenarios,
                         complete_inventory=complete_inventory)
    r={"profile":PROFILE,"prior_response_sha256":prior["record_sha256"],
       "dependent_id":dependent_id if paired._id(dependent_id) else None,
       "status":"UNKNOWN","next_review":"REVIEW_INPUTS","notice":None,
       "criteria":[],"baseline":None,"observations":[],"outcomes":[],
       "alternative_assessment":None,"unresolved":[],
       "inventory_coverage":prior["impact"]["coverage"],
       "actual_receipt_authentication":"NOT_ESTABLISHED",
       "causal_effect_of_correction":"NOT_ESTABLISHED",
       "moral_or_legal_responsibility":"NOT_ADJUDICATED",
       "global_closure":"NOT_ESTABLISHED","action_authorization":"NONE",
       "delivery_or_remedy_execution":"NOT_PERFORMED","historical_mutation":"NONE"}
    if not paired._id(dependent_id):
        r["unresolved"].append("INVALID_DEPENDENT_ID")
        return _finish(r)
    lead=next((x for x in prior["reviews"] if x["message_id"]==dependent_id),None)
    if lead is None:
        r["unresolved"].append("DECLARED_DEPENDENCY_NOT_ESTABLISHED")
        return _finish(r)
    if not _notice(notice) or (notice.correction_ref,notice.message_id,notice.record_version)!=(
            correction_ref,dependent_id,lead["record_version"]):
        r["unresolved"].append("NOTICE_BINDING_NOT_ESTABLISHED")
        return _finish(r)
    if (type(criteria) is not tuple or not 1<=len(criteria)<=paired.MAX_ROWS
            or not all(_criterion(c) for c in criteria)
            or len({_key(c)[:2] for c in criteria})!=len(criteria)
            or not _snapshot(baseline) or baseline.sequence>=notice.sequence
            or type(observations) is not tuple or len(observations)>32
            or not all(_snapshot(s) for s in observations)
            or type(outcome_coverage_complete) is not bool):
        r["unresolved"].append("INVALID_MEASUREMENT_DECLARATIONS")
        return _finish(r)
    sequences=[s.sequence for s in observations]
    refs=[baseline.snapshot_ref,notice.notice_ref]+[s.snapshot_ref for s in observations]
    if (any(seq<=notice.sequence for seq in sequences)
            or sequences!=sorted(set(sequences)) or len(set(refs))!=len(refs)):
        r["unresolved"].append("NON_MONOTONIC_OR_REUSED_OBSERVATION")
        return _finish(r)
    r["notice"]=asdict(notice)
    r["criteria"]=[asdict(c) for c in sorted(criteria,key=_key)]
    r["baseline"]=asdict(baseline)
    r["observations"]=[asdict(s) for s in observations]
    r["scope_review"]=lead["scope_review"]
    r["outcome_coverage_complete_declared"]=outcome_coverage_complete
    expected={_key(c) for c in criteria}
    old={_key(m):m.harm for m in baseline.measurements}
    latest={_key(m):m.harm for m in observations[-1].measurements} if observations else {}
    # Prior declared impact rows cannot silently disappear from review.
    required={(x["party"],x["dimension"],x["unit"])
              for x in (lead["assessment"] or {}).get("rows",[])}
    if not required:
        r["unresolved"].append("PRIOR_PAIRED_IMPACT_NOT_ESTABLISHED")
    if not required <= {key[:3] for key in expected}:
        r["unresolved"].append("PRIOR_IMPACT_DIMENSION_MISSING")
    if not outcome_coverage_complete:
        r["unresolved"].append("OUTCOME_COVERAGE_NOT_DECLARED_COMPLETE")
    if not observations:
        r["unresolved"].append("NO_FOLLOWUP_OBSERVATION")
    # New or incompatible measurement definitions remain explicit gaps,
    # including harms first seen in an earlier follow-up snapshot.
    observed_keys=set(old)
    for snapshot in observations:
        observed_keys.update(_key(m) for m in snapshot.measurements)
    if observed_keys-expected:
        r["unresolved"].append("UNREVIEWED_OR_INCOMPARABLE_DIMENSIONS")
        r["unreviewed_dimensions"]=[list(key) for key in sorted(observed_keys-expected)]
    for c in sorted(criteria,key=_key):
        key=_key(c)
        before,after=old.get(key),latest.get(key)
        comparison=paired._order(after,before)
        trend={"OMISSION_MORE_HARM":"LOWER_OBSERVED_HARM",
               "ACTION_MORE_HARM":"HIGHER_OBSERVED_HARM",
               "EQUAL_DECLARED_HARM":"UNCHANGED_OBSERVED_HARM",
               "OVERLAPPING_BOUNDS":"TREND_UNRESOLVED","UNKNOWN":"TREND_UNKNOWN"}[comparison]
        if after is None:
            residual="UNKNOWN"
        elif after.upper<=c.maximum_residual_harm:
            residual="WITHIN_DECLARED_CRITERION"
        elif after.lower>c.maximum_residual_harm:
            residual="ABOVE_DECLARED_CRITERION"
        else:
            residual="CRITERION_UNRESOLVED"
        if before is None or after is None:
            r["unresolved"].append("MISSING_COMPARABLE_MEASUREMENT")
        r["outcomes"].append({"criterion":asdict(c),"before":asdict(before) if before else None,
                              "latest":asdict(after) if after else None,"trend":trend,
                              "residual":residual})
    worse=any(x["trend"]=="HIGHER_OBSERVED_HARM" for x in r["outcomes"])
    above=any(x["residual"]=="ABOVE_DECLARED_CRITERION" for x in r["outcomes"])
    all_within=all(x["residual"]=="WITHIN_DECLARED_CRITERION" for x in r["outcomes"])
    if worse or above:
        r["status"]="FURTHER_REMEDY_REVIEW"
        r["next_review"]="REVIEW_WORSENING_OR_RESIDUAL_HARM"
    elif all_within and not r["unresolved"]:
        r["status"]="DECLARED_CRITERIA_MET"
        r["next_review"]="REVIEW_BOUNDED_COMPLETION"
    else:
        r["status"]="OUTCOME_UNRESOLVED"
        r["next_review"]="ASSESS_MISSING_OR_UNCERTAIN_OUTCOMES"
    # Receipt does not substitute for outcomes. A declared refusal changes
    # the follow-up route, but does not erase observed residual harm.
    if notice.receipt=="DECLINED":
        r["next_review"]="RESPECT_DECLINED_CONTACT_REVIEW_NONCONTACT_OPTIONS"
    elif notice.receipt in ("UNKNOWN","SENT"):
        r["unresolved"].append("RECEIPT_NOT_DECLARED_CONFIRMED")
        if r["status"]=="DECLARED_CRITERIA_MET":
            r["next_review"]="REVIEW_RECEIPT_AND_BOUNDED_COMPLETION"
    if lead["scope_review"]=="CROSS_SCOPE_REVIEW_REQUIRED":
        r["unresolved"].append("CROSS_SCOPE_REVIEW_REQUIRED")
    if alternative_context is not None or alternative_consequences!=():
        if (type(alternative_context) is not paired.Context
                or alternative_context.decision_ref!=notice.notice_ref
                or alternative_context.action_ref!=REMEDY or alternative_context.omission_ref!=WAIT):
            r["unresolved"].append("ALTERNATIVE_BINDING_MISMATCH")
        else:
            alt=paired.assess(alternative_context,alternative_consequences)
            if alt["context"] is None or not {_key(c)[:3] for c in criteria} <= {
                    (x["party"],x["dimension"],x["unit"]) for x in alt["rows"]}:
                r["unresolved"].append("ALTERNATIVE_IMPACT_NOT_COVERED")
            else:
                r["alternative_assessment"]=alt
                # Alternative estimates never replace actual follow-up data.
                if r["status"]=="FURTHER_REMEDY_REVIEW" and notice.receipt!="DECLINED":
                    r["next_review"]={
                      "OMISSION_MORE_HARM_ON_DECLARED_DIMENSIONS":"REVIEW_ALTERNATIVE_REMEDY",
                      "ACTION_MORE_HARM_ON_DECLARED_DIMENSIONS":"REVIEW_LESS_HARMFUL_REMEDY",
                      "DECLARED_TRADEOFF":"REVIEW_REMEDY_TRADEOFF",
                    }.get(alt["comparison"],"REVIEW_ALTERNATIVE_UNCERTAINTY")
    return _finish(r)
