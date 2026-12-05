"""Controls use actual follow-up evaluation, not prelabelled training rows."""
from dataclasses import replace
from copy import deepcopy

from research.action_omission_review import Context, Consequence, Harm
from research.correction_response_review import NoticeScenario, NOTIFY, SILENCE
from research.correction_followup import Criterion, Measurement, Snapshot, Notice
from research.recurrence_prevention import Experience, assess, screen


def msg(mid,parents=()):
    return {"schema_version":"1.0","message_id":mid,"sender_id":"owner-"+mid,
            "scope":"S","observation_id":"obs-"+mid,"source_id":"src-"+mid,
            "source_type":"SOURCE","record_version":"1","parent_ids":list(parents)}


def case(cid, context, source, value):
    a,b=cid+"-A",cid+"-B"
    corr=cid+"-correction"
    c=Context(corr,NOTIFY,SILENCE,"day",("scenario",),coverage_complete=True)
    scenario=NoticeScenario(b,"1",corr,"P",c,
        (Consequence("P","loss","units",Harm(1,2,("pred-a",)),Harm(7,9,("pred-b",))),))
    def snapshot(suffix,seq,n):
        ref=cid+"-"+suffix
        return Snapshot(ref,seq,(Measurement("P","loss","units","m1",
                   Harm(n,n,(ref+"-evidence",))),))
    args=dict(target_id=a,target_version="1",correction_ref=corr,scope="S",
              dependent_id=b,notice=Notice(cid+"-notice",corr,b,"1",2,"ACKNOWLEDGED",("receipt",)),
              criteria=(Criterion("P","loss","units","m1",2,"goal"),),
              baseline=snapshot("before",1,10),
              observations=() if value is None else (snapshot("after",3,value),),
              scenarios=(scenario,),complete_inventory=True,outcome_coverage_complete=True)
    return Experience(cid,cid+"-predecision",(("context",context),("source",source)),
                      [msg(a),msg(b,(a,))],args)


def dataset():
    train=(case("F1","new","unverified",8),case("F2","new","unverified",6),
           case("C1","new","verified",1),case("C2","known","unverified",1))
    hold=(case("F3","new","unverified",7),case("C3","new","verified",1),
          case("C4","known","unverified",2))
    return train,hold


def run(train,hold):
    return assess(train,hold,scope="S",incident_id="F1")


def test_narrow_conjunction_preserves_both_healthy_controls():
    train,hold=dataset()
    r=run(train,hold)
    assert r["status"]=="BOUNDED_REVIEW_CANDIDATE"
    assert r["selected_pattern"]==[["context","new"],["source","unverified"]]
    assert r["validation_result"]["true_review"]==["F3"]
    assert r["validation_result"]["control_preserved"]==["C3","C4"]
    assert len([c for c in r["candidates"] if not c["eligible"]])==2
    assert r["causal_explanation"]=="NOT_ESTABLISHED"
    assert r["runtime_rule_installed"] is False


def test_single_failure_is_not_a_global_rule():
    train,hold=dataset()
    r=run((train[0],*train[2:]),hold)
    assert r["status"]=="NO_SUPPORTED_REVIEW_PATTERN"
    assert r["selected_pattern"] is None


def test_holdout_counterexample_does_not_tune_candidate():
    train,hold=dataset()
    passed=run(train,hold)
    failed=run(train,hold+(case("C5","new","unverified",1),))
    assert failed["selected_pattern"]==passed["selected_pattern"]
    assert failed["candidates"]==passed["candidates"]
    assert failed["status"]=="VALIDATION_NOT_PASSED"
    assert failed["validation_result"]["unnecessary_review"]==["C5"]


def test_unknown_outcome_is_neither_safe_nor_harm():
    train,hold=dataset()
    r=run(train,hold+(case("U1","new","unverified",None),))
    assert r["status"]=="VALIDATION_NOT_PASSED"
    assert r["validation_result"]["unknown_matched"]==["U1"]
    assert next(c for c in r["validation"] if c["case_id"]=="U1")["label"]=="UNKNOWN"


def test_missed_harm_stays_visible_not_universal_prevention():
    train,hold=dataset()
    r=run(train,hold+(case("F4","known","verified",9),))
    assert r["validation_result"]["missed_harm"]==["F4"]
    assert r["prevention_effect"]=="NOT_ESTABLISHED"


def test_duplicate_or_shared_evidence_does_not_count_twice():
    train,hold=dataset()
    r=run(train,hold+(train[0],))
    assert "REUSED_CASE_CONTEXT_OR_OUTCOME" in r["unresolved"]
    clone=case("X","new","unverified",7)
    args=dict(clone.followup_args,baseline=train[0].followup_args["baseline"])
    r=run(train,hold+(replace(clone,followup_args=args),))
    assert "SHARED_DECLARED_OUTCOME_REFERENCES" in r["unresolved"]


def test_scope_and_measurement_mismatch_are_not_silently_compared():
    train,hold=dataset()
    a=hold[0]
    r=run(train,(replace(a,followup_args=dict(a.followup_args,scope="T")),*hold[1:]))
    assert r["status"]=="UNKNOWN"
    args=dict(a.followup_args,criteria=(Criterion("P","loss","units","m1",9,"goal"),))
    r=run(train,(replace(a,followup_args=args),*hold[1:]))
    assert "MEASUREMENT_PROFILE_MISMATCH" in r["unresolved"]


def test_candidate_is_review_only_and_never_blocks_healthy_work():
    train,hold=dataset()
    r=run(train,hold)
    a=screen(r,scope="S",features=(("context","new"),("source","unverified")))
    b=screen(r,scope="S",features=(("context","new"),("source","verified")))
    assert a["review_trigger"] and not a["runtime_block"]
    assert b["status"]=="NO_MATCH_DECLARED_PATTERN" and not b["runtime_block"]
    assert screen(r,scope="T",features=train[0].features)["status"]=="NOT_ESTABLISHED"
    assert screen(r,scope="S",features=(("context","new"),))["status"]=="NOT_ESTABLISHED"


def test_tampered_or_failed_candidate_not_screened():
    train,hold=dataset()
    r=run(train,hold)
    altered=deepcopy(r)
    altered["selected_pattern"]=[["context","known"]]
    assert screen(altered,scope="S",features=train[0].features)["status"]=="NOT_ESTABLISHED"
    failed=run(train,hold+(case("C5","new","unverified",1),))
    assert not screen(failed,scope="S",features=train[0].features)["review_trigger"]


def test_repeatable_result_and_history_unchanged():
    train,hold=dataset()
    before=deepcopy((train,hold))
    assert run(train,hold)==run(tuple(reversed(train)),tuple(reversed(hold)))
    assert (train,hold)==before
