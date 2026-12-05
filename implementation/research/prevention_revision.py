"""Re-evaluate a retained prevention candidate against fresh experiences."""
from research import recurrence_prevention as prevention
from research import action_omission_review as paired

PROFILE = "ARIO-PREVENTION-REVISION-0.1"


def revise(original_training, original_validation, fresh_training, fresh_validation,
           *, scope, original_incident_id, fresh_incident_id, expected_parent_sha256):
    """One versioned successor review; original selection is recomputed.

    Fresh training may suggest a replacement. The selected replacement is
    evaluated on separate fresh validation; never tune it on validation.
    A healthy matched case is a challenge to the review heuristic, not proof
    that a review would have been useless or that the original risk disappeared.
    """
    out={"profile":PROFILE,"scope":scope if paired._id(scope) else None,
         "parent":None,"parent_record_sha256":None,"fresh_assessment":None,
         "prior_on_fresh_training":None,"prior_on_fresh_validation":None,
         "replacement_comparison":None,"status":"UNKNOWN","current_advisory":None,
         "next_review":"REVIEW_EVIDENCE","unresolved":[],
         "causal_explanation":"NOT_ESTABLISHED","prevention_effect":"NOT_ESTABLISHED",
         "independent_validation":"NOT_ESTABLISHED","runtime_rule_installed":False,
         "action_authorization":"NONE","historical_mutation":"NONE"}

    def finish():
        out["unresolved"]=sorted(set(out["unresolved"]))
        out["record_sha256"]=prevention._digest(out)
        return out

    parent=prevention.assess(original_training,original_validation,scope=scope,
                             incident_id=original_incident_id)
    out["parent"],out["parent_record_sha256"]=parent,parent["record_sha256"]
    if (parent["status"]!="BOUNDED_REVIEW_CANDIDATE"
            or expected_parent_sha256!=parent["record_sha256"]):
        out["unresolved"].append("ORIGINAL_CANDIDATE_REPLAY_MISMATCH")
        return finish()
    fresh=prevention.assess(fresh_training,fresh_validation,scope=scope,
                            incident_id=fresh_incident_id)
    out["fresh_assessment"]=fresh
    # A dataset consisting of healthy controls can challenge an old pattern
    # even when no harmful seed exists for proposing a replacement.
    allowed={"HARMFUL_TRAINING_INCIDENT_REQUIRED"}
    if set(fresh["unresolved"])-allowed or not fresh["training"] or not fresh["validation"]:
        out["unresolved"].append("FRESH_EXPERIENCE_NOT_COMPARABLE")
        return finish()
    old_cases=parent["training"]+parent["validation"]
    new_cases=fresh["training"]+fresh["validation"]
    if not all(c["measurement_profile"]==old_cases[0]["measurement_profile"]
               and set(c["features"])==set(old_cases[0]["features"]) for c in new_cases):
        out["unresolved"].append("HISTORICAL_COMPARISON_PROFILE_MISMATCH")
        return finish()
    # Do not pass the old training or validation off as fresh evidence.
    for key in ("case_id","context_ref","followup_sha256"):
        if {c[key] for c in old_cases}&{c[key] for c in new_cases}:
            out["unresolved"].append("REUSED_HISTORICAL_"+key.upper())
    old_refs={ref for c in old_cases for ref in c["outcome_evidence_refs"]}
    new_refs={ref for c in new_cases for ref in c["outcome_evidence_refs"]}
    if old_refs&new_refs:
        out["unresolved"].append("REUSED_HISTORICAL_OUTCOME_REFERENCES")
    if out["unresolved"]:
        return finish()
    pattern=parent["selected_pattern"]
    old_train=prevention._scores(pattern,fresh["training"])
    old_hold=prevention._scores(pattern,fresh["validation"])
    out["prior_on_fresh_training"]=old_train
    out["prior_on_fresh_validation"]=old_hold
    challenged=any(s["unnecessary_review"] or s["missed_harm"] for s in (old_train,old_hold))
    uncertain=any(s["unknown_matched"] for s in (old_train,old_hold))
    contrast=all(s["true_review"] and s["control_preserved"] for s in (old_train,old_hold))
    if not challenged:
        if uncertain or not contrast:
            out["status"]="REVALIDATION_UNRESOLVED"
            out["next_review"]="COLLECT_FRESH_CONTRASTS"
        else:
            out["status"]="RETAIN_BOUNDED_CANDIDATE"
            out["current_advisory"]=parent
            out["next_review"]="CONTINUE_TARGETED_REVIEW_ONLY"
        return finish()

    out["status"]="RETIRE_PRIOR_CANDIDATE_RECOMMENDED"
    out["next_review"]="REVIEW_RETIREMENT_AND_UNRESOLVED_HARM"
    if fresh["status"]!="BOUNDED_REVIEW_CANDIDATE":
        return finish()
    new_pattern=fresh["selected_pattern"]
    new_train=prevention._scores(new_pattern,fresh["training"])
    new_hold=fresh["validation_result"]
    # Compare on the same new cases. Do not hide formerly captured harmful
    # cases merely to reduce unnecessary review. No validation-driven retuning.
    lost=sorted((set(old_train["true_review"])-set(new_train["true_review"])) |
                (set(old_hold["true_review"])-set(new_hold["true_review"])))
    gained=sorted((set(new_train["true_review"])-set(old_train["true_review"])) |
                  (set(new_hold["true_review"])-set(old_hold["true_review"])))
    avoided=sorted((set(old_train["unnecessary_review"])-set(new_train["unnecessary_review"])) |
                   (set(old_hold["unnecessary_review"])-set(new_hold["unnecessary_review"])))
    relation="REVISED"
    old_set={tuple(x) for x in pattern}
    new_set={tuple(x) for x in new_pattern}
    if old_set<new_set:
        relation="NARROWED"
    elif new_set<old_set:
        relation="BROADENED"
    elif old_set==new_set:
        relation="UNCHANGED"
    out["replacement_comparison"]={"relation":relation,"lost_harmful_cases":lost,
        "newly_captured_harmful_cases":gained,"avoided_unnecessary_reviews":avoided,
        "replacement_on_fresh_training":new_train,"replacement_on_fresh_validation":new_hold}
    if not lost and (gained or avoided) and relation!="UNCHANGED":
        out["status"]="REPLACEMENT_CANDIDATE_PROPOSED"
        out["current_advisory"]=fresh
        out["next_review"]="REVIEW_"+relation+"_CANDIDATE"
    else:
        out["status"]="REPLACEMENT_TRADEOFF_UNRESOLVED"
        out["next_review"]="REVIEW_MISSED_HARM_AND_REVIEW_COST"
    return finish()


def screen_current(revision, *, scope, features):
    """Advisory consumer of a locally retained successor, not a history store.

    The caller must supply the current successor; an omitted/rolled-back
    successor cannot be detected here. A hash is not authentication.
    """
    result={"status":"NO_CURRENT_CANDIDATE_ESTABLISHED","review_trigger":False,
            "runtime_block":False,"action_authorization":"NONE"}
    try:
        unsigned={k:v for k,v in revision.items() if k!="record_sha256"}
        if (revision["profile"]!=PROFILE or revision["scope"]!=scope
                or revision["record_sha256"]!=prevention._digest(unsigned)
                or revision["status"] not in ("RETAIN_BOUNDED_CANDIDATE","REPLACEMENT_CANDIDATE_PROPOSED")
                or revision["current_advisory"] is None):
            return result
        return prevention.screen(revision["current_advisory"],scope=scope,features=features)
    except (ValueError,TypeError,KeyError,AttributeError):
        return result
