"""Learn bounded review-condition candidates from replayed correction outcomes.

No causal discovery, automatic blocking, memory update, or runtime rule install.
"""
from dataclasses import dataclass
from hashlib import sha256
from itertools import combinations
import json

from research import correction_followup as followup
from research import action_omission_review as paired

PROFILE = "ARIO-RECURRENCE-PREVENTION-0.1"
MAX_CASES = 16
MAX_FEATURES = 6


@dataclass(frozen=True)
class Experience:
    case_id: str
    context_ref: str
    features: tuple[tuple[str, str], ...]
    messages: list
    followup_args: dict


def _digest(v):
    return sha256(json.dumps(v, sort_keys=True, separators=(",",":"),
                             ensure_ascii=True, allow_nan=False).encode("ascii")).hexdigest()


def _features(f):
    return (type(f) is tuple and 1<=len(f)<=MAX_FEATURES
            and all(type(x) is tuple and len(x)==2 and all(paired._id(y) for y in x) for x in f)
            and len({x[0] for x in f})==len(f))


def _evaluate_case(case, scope):
    if (type(case) is not Experience or not paired._id(case.case_id)
            or not paired._id(case.context_ref) or not _features(case.features)
            or type(case.followup_args) is not dict or case.followup_args.get("scope")!=scope):
        raise ValueError("Invalid or cross-scope experience")
    r=followup.assess(case.messages,**case.followup_args)
    # Only a replayed outcome, not the sender's impression or receipt, labels
    # a case. A positive harm finding survives incomplete other outcomes.
    if r["status"]=="FURTHER_REMEDY_REVIEW":
        label="RESIDUAL_OR_WORSENING_HARM"
    elif r["status"]=="DECLARED_CRITERIA_MET" and not r["unresolved"] and r["observations"]:
        label="CRITERIA_MET_CONTROL"
    else:
        label="UNKNOWN"
    # The comparison profile excludes party identities, but retains criteria,
    # units, measurement version and basis; compare only the same profile.
    signature=sorted((c["dimension"],c["unit"],c["measure_ref"],
                      c["maximum_residual_harm"],c["basis_ref"]) for c in r["criteria"])
    refs=set()
    for snapshot in ([r["baseline"]] if r["baseline"] else [])+r["observations"]:
        refs.add(snapshot["snapshot_ref"])
        for m in snapshot["measurements"]:
            refs.update(m["harm"]["evidence_refs"])
    return {"case_id":case.case_id,"context_ref":case.context_ref,
            "features":dict(sorted(case.features)),"label":label,
            "followup_sha256":r["record_sha256"],"measurement_profile":signature,
            "outcome_evidence_refs":sorted(refs),"followup":r}


def _match(pattern, features):
    return all(features.get(k)==v for k,v in pattern)


def _scores(pattern, cases):
    result={"true_review":[],"unnecessary_review":[],"missed_harm":[],
            "control_preserved":[],"unknown_matched":[],"unknown_unmatched":[]}
    for c in sorted(cases,key=lambda c:c["case_id"]):
        matched=_match(pattern,c["features"])
        label=c["label"]
        if label=="RESIDUAL_OR_WORSENING_HARM":
            key="true_review" if matched else "missed_harm"
        elif label=="CRITERIA_MET_CONTROL":
            key="unnecessary_review" if matched else "control_preserved"
        else:
            key="unknown_matched" if matched else "unknown_unmatched"
        result[key].append(c["case_id"])
    return result


def assess(training, validation, *, scope, incident_id):
    """Choose on training only; evaluate selected pattern once on validation.

    Features are declared pre-decision context, not authenticated chronology.
    Dataset splits and nonoverlapping refs do not establish independence.
    Candidate patterns are conjunctions of one or two equality conditions from
    the specified harmful incident. Only review triggers, never prohibitions.
    """
    out={"profile":PROFILE,"scope":scope if paired._id(scope) else None,
         "incident_id":incident_id if paired._id(incident_id) else None,
         "status":"UNKNOWN","training":[],"validation":[],"candidates":[],
         "selected_pattern":None,"validation_result":None,"unresolved":[],
         "next_review":"REVIEW_EVIDENCE","causal_explanation":"NOT_ESTABLISHED",
         "independent_validation":"NOT_ESTABLISHED","prevention_effect":"NOT_ESTABLISHED",
         "runtime_rule_installed":False,"action_authorization":"NONE",
         "historical_mutation":"NONE"}

    def finish():
        out["unresolved"]=sorted(set(out["unresolved"]))
        out["record_sha256"]=_digest(out)
        return out

    if (not paired._id(scope) or not paired._id(incident_id)
            or type(training) is not tuple or type(validation) is not tuple
            or not 1<=len(training)<=MAX_CASES or not 1<=len(validation)<=MAX_CASES):
        out["unresolved"].append("INVALID_CASE_COLLECTION")
        return finish()
    try:
        train=[_evaluate_case(c,scope) for c in training]
        hold=[_evaluate_case(c,scope) for c in validation]
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError):
        out["unresolved"].append("INVALID_EXPERIENCE")
        return finish()
    train.sort(key=lambda c:c["case_id"])
    hold.sort(key=lambda c:c["case_id"])
    out["training"],out["validation"]=train,hold
    all_cases=train+hold
    ids=[c["case_id"] for c in all_cases]
    contexts=[c["context_ref"] for c in all_cases]
    digests=[c["followup_sha256"] for c in all_cases]
    if any(len(set(x))!=len(x) for x in (ids,contexts,digests)):
        out["unresolved"].append("REUSED_CASE_CONTEXT_OR_OUTCOME")
        return finish()
    seen=set()
    for c in all_cases:
        refs=set(c["outcome_evidence_refs"])
        if seen & refs:
            out["unresolved"].append("SHARED_DECLARED_OUTCOME_REFERENCES")
        seen.update(refs)
    incident=next((c for c in train if c["case_id"]==incident_id),None)
    if incident is None or incident["label"]!="RESIDUAL_OR_WORSENING_HARM":
        out["unresolved"].append("HARMFUL_TRAINING_INCIDENT_REQUIRED")
    if len({tuple(c["features"]) for c in all_cases})!=1:
        out["unresolved"].append("FEATURE_SCHEMA_MISMATCH")
    if not incident or not incident["measurement_profile"] or any(
            c["measurement_profile"]!=incident["measurement_profile"] for c in all_cases):
        out["unresolved"].append("MEASUREMENT_PROFILE_MISMATCH")
    if out["unresolved"]:
        return finish()
    values=sorted(incident["features"].items())
    # A single failure, or a set containing no healthy contrast, is not enough.
    options=[]
    for size in (1,2):
        for pattern in combinations(values,size):
            scores=_scores(pattern,train)
            eligible=(len(scores["true_review"])>=2
                      and len(scores["control_preserved"])>=2
                      and not scores["unnecessary_review"]
                      and not scores["unknown_matched"])
            out["candidates"].append({"pattern":[list(x) for x in pattern],
                                      "training_result":scores,"eligible":eligible})
            if eligible:
                options.append((pattern,scores))
    if not options:
        out["status"]="NO_SUPPORTED_REVIEW_PATTERN"
        out["next_review"]="COLLECT_CONTRASTING_EVIDENCE_OR_NARROW_HYPOTHESIS"
        return finish()
    # Maximize captured training harm, then prefer fewer conditions. Stable
    # lexical tie-break is declared, not a learned causal preference.
    pattern,_=min(options,key=lambda x:(-len(x[1]["true_review"]),len(x[0]),x[0]))
    out["selected_pattern"]=[list(x) for x in pattern]
    scores=_scores(pattern,hold)
    out["validation_result"]=scores
    passed=(bool(scores["true_review"]) and bool(scores["control_preserved"])
            and not scores["unnecessary_review"] and not scores["unknown_matched"])
    if passed:
        out["status"]="BOUNDED_REVIEW_CANDIDATE"
        out["next_review"]="PROPOSE_TARGETED_PREVENTION_REVIEW"
    else:
        out["status"]="VALIDATION_NOT_PASSED"
        out["next_review"]="REVISE_HYPOTHESIS_WITH_NEW_VALIDATION_CASES"
    return finish()


def screen(report, *, scope, features):
    """Advisory use of a locally retained candidate, never permission/block."""
    result={"status":"NOT_ESTABLISHED","review_trigger":False,"action_authorization":"NONE",
            "runtime_block":False}
    try:
        unsigned={k:v for k,v in report.items() if k!="record_sha256"}
        if (report.get("profile")!=PROFILE or report["record_sha256"]!=_digest(unsigned)
                or report["status"]!="BOUNDED_REVIEW_CANDIDATE"
                or report["scope"]!=scope or not _features(features)):
            return result
        schema=set(report["training"][0]["features"])
        f=dict(features)
        if set(f)!=schema:
            return result
        matched=_match(report["selected_pattern"],f)
        return dict(result,status="TARGETED_REVIEW_SUGGESTED" if matched else "NO_MATCH_DECLARED_PATTERN",
                    review_trigger=matched)
    except (TypeError,ValueError,KeyError,IndexError,AttributeError):
        return result
