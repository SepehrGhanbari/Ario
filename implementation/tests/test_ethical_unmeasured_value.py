from dataclasses import replace
from research import ethical_unmeasured_value as uv
from research import ethical_success_criteria as sc
from research import ethical_evaluation_invention as ev
from test_ethical_success_criteria import (METHOD, CASES, CHALLENGES, TARGET, OLD, DIGEST, outcome)

TRAIN=(outcome("G1",1,"USEFUL",4),outcome("G2",4,"USEFUL",4),
       outcome("B1",7,"INSUFFICIENT",4),outcome("B2",10,"INSUFFICIENT",4))
HOLD=(outcome("G3",14,"USEFUL",4),outcome("B3",17,"INSUFFICIENT",4))
FRESH=(outcome("G4",21,"USEFUL",4),outcome("B4",24,"INSUFFICIENT",4))
DESC="The participant could reconsider the choice without pressure."


def cues(rows):
    return tuple(uv.Cue(x.outcome_id,x.party,"reconsiderability",DESC,
                         "PRESENT" if x.value_judgment=="USEFUL" else "ABSENT",
                         x.outcome_id+"-statement") for x in rows)


def inputs(train=TRAIN,hold=HOLD):
    return dict(method=METHOD,cases=CASES,challenges=CHALLENGES,
                target_artifact_sha256=TARGET,scope="S",old_criteria=OLD,
                discovery=train,validation=hold,criteria_frozen_sequence=0,
                expected_criteria_sha256=DIGEST,
                expected_evaluation_sha256=ev.evaluate_method(METHOD,CASES,CHALLENGES,
                      target_artifact_sha256=TARGET)["report_sha256"])


def run(train=TRAIN,hold=HOLD,annotations=None):
    args=inputs(train,hold)
    return uv.discover(expected_parent_sha256=sc.assess(**args)["record_sha256"],
                       discovery_cues=cues(train) if annotations is None else annotations,**args)


def validate(readings=None, fresh=FRESH, plan=None):
    p=run() if plan is None else plan
    return uv.validate(p,expected_plan_sha256=p["record_sha256"],
                       candidate_id=p["candidates"][0]["candidate_id"],
                       readings=cues(fresh) if readings is None else readings,
                       fresh_outcomes=fresh,parent_inputs=inputs(),discovery_cues=cues(TRAIN))


def test_infers_qualitative_dimension_from_equal_measured_outcomes():
    r=run()
    assert r["status"]=="UNMEASURED_VALUE_DIMENSIONS_PROPOSED"
    assert len(r["matched_discrepancies"])==4
    c=r["candidates"][0]
    assert c["concept_name"]=="reconsiderability"
    assert c["useful_prediction"]=="PRESENT"
    assert c["instrument"]["responses"]==["PRESENT","ABSENT","UNKNOWN","DECLINE"]
    assert r["value_endorsement"]=="NOT_ESTABLISHED"


def test_no_inference_from_missing_or_unknown_statements():
    assert run(annotations=cues(TRAIN)[:-1])["status"]=="UNEXPLAINED_VALUE_DISCREPANCY"
    missing=replace(cues(TRAIN)[0],state="UNKNOWN")
    assert run(annotations=(missing,)+cues(TRAIN)[1:])["status"]=="UNEXPLAINED_VALUE_DISCREPANCY"


def test_measured_difference_is_not_unmeasured_value():
    train=(outcome("G1",1,"USEFUL",2),outcome("G2",4,"USEFUL",3),
           outcome("B1",7,"INSUFFICIENT",7),outcome("B2",10,"INSUFFICIENT",8))
    assert run(train=train)["status"]=="NO_MATCHED_VALUE_DISCREPANCY"


def test_no_renaming_known_dimension_or_reusing_statements():
    c=cues(TRAIN)
    assert run(annotations=(replace(c[0],theme="BURDEN"),)+c[1:])["status"]=="UNKNOWN"
    assert run(annotations=(replace(c[0],statement_ref=TRAIN[0].judgment_ref),)+c[1:])["status"]=="UNKNOWN"


def test_fresh_support_and_refutation_without_refitting():
    assert validate()["status"]=="BOUNDED_ASSOCIATION_SUPPORTED"
    r=validate(readings=(replace(cues(FRESH)[0],state="ABSENT"),cues(FRESH)[1]))
    assert r["status"]=="CONCEPT_PREDICTION_REFUTED"
    assert r["value_endorsement"]=="NOT_ESTABLISHED"
    assert validate(readings=cues(FRESH)[:1])["status"]=="ASSOCIATION_UNRESOLVED"


def test_holdout_reuse_and_changed_definition_rejected():
    assert validate(fresh=HOLD)["status"]=="UNKNOWN"
    r=validate(readings=(replace(cues(FRESH)[0],description="different"),cues(FRESH)[1]))
    assert r["status"]=="UNKNOWN"
    p=run()
    p["candidates"][0]["useful_prediction"]="ABSENT"
    assert validate(plan=p)["status"]=="UNKNOWN"


def test_holdout_does_not_select_concept_and_order_deterministic():
    a=run()
    b=run(hold=(replace(HOLD[0],value_judgment="INSUFFICIENT"),HOLD[1]))
    assert a["candidates"]==b["candidates"]
    assert a==run(annotations=tuple(reversed(cues(TRAIN))))
    assert a["action_authorization"]=="NONE"
    assert not a["runtime_rule_installed"]
