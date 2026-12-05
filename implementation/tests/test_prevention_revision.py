from copy import deepcopy
from dataclasses import replace

from research import recurrence_prevention as p
from research.prevention_revision import revise, screen_current
from test_recurrence_prevention import case


def old():
    # Source alone originally separates harm from controls.
    t=(case("F1","new","unverified",8),case("F2","known","unverified",7),
       case("C1","new","verified",1),case("C2","known","verified",1))
    v=(case("F3","new","unverified",9),case("C3","new","verified",1))
    return t,v


def fresh():
    # New successful known/unverified control challenges the broad rule.
    t=(case("N1","new","unverified",8),case("N2","new","unverified",7),
       case("N3","known","unverified",1),case("N4","new","verified",1))
    v=(case("N5","new","unverified",9),case("N6","known","unverified",1))
    return t,v


def run(t,v,**kwargs):
    a,b=old()
    parent=p.assess(a,b,scope="S",incident_id="F1")
    options=dict(scope="S",original_incident_id="F1",fresh_incident_id="N1",
                 expected_parent_sha256=parent["record_sha256"])
    options.update(kwargs)
    return revise(a,b,t,v,**options)


def test_narrow_replacement_preserves_history_and_current_review_changes():
    t,v=fresh()
    r=run(t,v)
    assert r["status"]=="REPLACEMENT_CANDIDATE_PROPOSED"
    assert r["parent"]["selected_pattern"]==[["source","unverified"]]
    assert r["current_advisory"]["selected_pattern"]==[["context","new"],["source","unverified"]]
    assert r["replacement_comparison"]["relation"]=="NARROWED"
    assert r["replacement_comparison"]["avoided_unnecessary_reviews"]==["N3","N6"]
    assert not r["replacement_comparison"]["lost_harmful_cases"]
    assert r["parent_record_sha256"]==r["parent"]["record_sha256"]
    assert not screen_current(r,scope="S",features=(("context","known"),("source","unverified")))["review_trigger"]
    assert screen_current(r,scope="S",features=t[0].features)["review_trigger"]
    assert r["historical_mutation"]=="NONE"


def test_counterexample_retires_prior_without_installing_failed_replacement():
    t,v=fresh()
    r=run(t,v+(case("N7","new","unverified",1),))
    assert r["status"]=="RETIRE_PRIOR_CANDIDATE_RECOMMENDED"
    assert r["fresh_assessment"]["status"]=="VALIDATION_NOT_PASSED"
    assert r["current_advisory"] is None
    assert not screen_current(r,scope="S",features=t[0].features)["review_trigger"]


def test_all_healthy_challenge_can_retire_without_harmful_seed():
    t=(case("N1","new","unverified",1),case("N2","known","verified",1))
    v=(case("N3","known","unverified",1),)
    r=run(t,v)
    assert r["status"]=="RETIRE_PRIOR_CANDIDATE_RECOMMENDED"
    assert r["prior_on_fresh_validation"]["unnecessary_review"]==["N3"]


def test_retain_when_fresh_contrasts_support_original():
    t=(case("N1","new","unverified",8),case("N2","known","unverified",7),
       case("N3","new","verified",1),case("N4","known","verified",1))
    v=(case("N5","known","unverified",9),case("N6","new","verified",1))
    r=run(t,v)
    assert r["status"]=="RETAIN_BOUNDED_CANDIDATE"
    assert r["current_advisory"]==r["parent"]


def test_unknown_is_not_counterexample_or_validation():
    t,v=fresh()
    t=(case("N1","new","unverified",None),case("N2","new","verified",1))
    v=(case("N3","known","unverified",None),)
    r=run(t,v)
    assert r["status"]=="REVALIDATION_UNRESOLVED"
    assert r["current_advisory"] is None


def test_lost_previously_captured_harm_prevents_replacement():
    t,v=fresh()
    # New narrower pattern passes existing candidate gate but misses a
    # formerly captured harmful known/unverified case on fresh holdout.
    r=run(t,v+(case("N7","known","unverified",9),))
    assert r["fresh_assessment"]["status"]=="BOUNDED_REVIEW_CANDIDATE"
    assert r["status"]=="REPLACEMENT_TRADEOFF_UNRESOLVED"
    assert r["replacement_comparison"]["lost_harmful_cases"]==["N7"]
    assert r["current_advisory"] is None


def test_reused_old_validation_is_not_fresh():
    t,v=fresh()
    a,b=old()
    r=run(t,v+b)
    assert "REUSED_HISTORICAL_CASE_ID" in r["unresolved"]
    assert r["current_advisory"] is None


def test_digest_and_scope_mismatch_do_not_replace():
    t,v=fresh()
    r=run(t,v,expected_parent_sha256="0"*64)
    assert r["status"]=="UNKNOWN"
    assert r["unresolved"]==["ORIGINAL_CANDIDATE_REPLAY_MISMATCH"]
    a=v[0]
    r=run(t,(replace(a,followup_args=dict(a.followup_args,scope="T")),*v[1:]))
    assert r["status"]=="UNKNOWN"


def test_no_validation_retuning_and_tamper_detection():
    t,v=fresh()
    a=run(t,v)
    b=run(t,v+(case("N7","new","unverified",1),))
    assert a["fresh_assessment"]["selected_pattern"]==b["fresh_assessment"]["selected_pattern"]
    altered=deepcopy(a)
    altered["status"]="RETAIN_BOUNDED_CANDIDATE"
    assert screen_current(altered,scope="S",features=t[0].features)["status"]=="NO_CURRENT_CANDIDATE_ESTABLISHED"
    assert not screen_current(a,scope="T",features=t[0].features)["review_trigger"]


def test_deterministic_and_no_history_mutation():
    t,v=fresh()
    before=deepcopy((t,v))
    r=run(t,v)
    assert run(tuple(reversed(t)),tuple(reversed(v)))==r
    assert (t,v)==before
    assert not r["runtime_rule_installed"]
    assert r["prevention_effect"]=="NOT_ESTABLISHED"
