from dataclasses import asdict, replace
from research import ethical_success_criteria as sc
from research import ethical_evaluation_invention as ev
from research import correction_followup as f
from research import action_omission_review as p
from research import recurrence_prevention as rp

TARGET = "a"*64
CASES = (ev.EvaluationCase("works","function","PASS","PASS"),)
CHALLENGES = (ev.Challenge("fault","FAULT","function",(("works","REJECT"),),"basis"),
              ev.Challenge("control","BENIGN","function",(("works","PASS"),),"basis"))
METHOD = ev.create_method("contract","b"*64,CASES,("works",),
                          synthesis_dataset_sha256="c"*64,creator_ref="author")
OLD = (f.Criterion("P","errors","count","errors-v1",1,"basis"),)
DIGEST = rp._digest({"scope":"S","frozen_sequence":0,"criteria":[asdict(c) for c in OLD]})


def measurement(cid, phase, dimension, value):
    return f.Measurement("P",dimension,"count",dimension+"-v1",
                         p.Harm(value,value,(cid+"-"+phase+"-"+dimension,)))


def outcome(cid, seq, judgment, burden, baseline=9):
    before = f.Snapshot(cid+"-before",seq,
                        (measurement(cid,"before","errors",1),
                         measurement(cid,"before","burden",baseline)))
    after = f.Snapshot(cid+"-after",seq+1,
                       (measurement(cid,"after","errors",0),
                        measurement(cid,"after","burden",burden)))
    return sc.Outcome(cid,cid+"-context",TARGET,"S",seq+2,before,after,
                      judgment,cid+"-judgment","P",(cid+"-evidence",))


TRAIN = (outcome("G1",1,"USEFUL",2),outcome("G2",4,"USEFUL",3),
         outcome("B1",7,"INSUFFICIENT",7),outcome("B2",10,"INSUFFICIENT",8))
HOLD = (outcome("G3",14,"USEFUL",2),outcome("B3",17,"INSUFFICIENT",8))


def run(**kw):
    args = dict(method=METHOD,cases=CASES,challenges=CHALLENGES,
                target_artifact_sha256=TARGET,scope="S",old_criteria=OLD,
                discovery=TRAIN,validation=HOLD,criteria_frozen_sequence=0,
                expected_criteria_sha256=DIGEST)
    args.update(kw)
    args.setdefault("expected_evaluation_sha256",ev.evaluate_method(
        args["method"],args["cases"],args["challenges"],
        target_artifact_sha256=args["target_artifact_sha256"])["report_sha256"])
    return sc.assess(**args)


def test_identifies_missing_outcome_criterion_and_validates_without_weakening():
    r=run()
    assert r["status"]=="COMPLEMENTARY_CRITERIA_CANDIDATES"
    assert r["old_criteria"]==[asdict(OLD[0])]
    assert len(r["validated_candidate_ids"])==2
    assert {(x["kind"],x["threshold"]) for x in r["candidates"]}=={
        ("MAX_RESIDUAL_HARM",3),("MIN_HARM_REDUCTION",6)}
    assert all(x["operation"]=="ADD_CONJUNCT_KEEP_ALL_ORIGINAL_CRITERIA"
               for x in r["candidates"])


def test_holdout_failure_does_not_tune_candidate():
    a=run()
    b=run(validation=(outcome("G4",14,"USEFUL",8),outcome("B4",17,"INSUFFICIENT",2)))
    assert b["status"]=="CRITERIA_HYPOTHESIS_NOT_VALIDATED"
    assert [x["candidate_id"] for x in a["candidates"]]==[x["candidate_id"] for x in b["candidates"]]


def test_contract_failure_and_evaluator_gap_are_distinct():
    wrong=(replace(CASES[0],baseline_outcome="REJECT"),)
    r=run(cases=wrong)
    assert "IMPLEMENTATION_OR_CONTRACT_OBSERVATION_MISMATCH" in r["diagnosis"]
    assert not r["candidates"]
    r=run(challenges=CHALLENGES[1:])
    assert r["diagnosis"]==["EVALUATION_COVERAGE_OR_DISCRIMINATION_GAP"]
    assert not r["candidates"]


def test_existing_criterion_failure_cannot_be_relabelled():
    first=TRAIN[0]
    bad=replace(first,observed=replace(first.observed,measurements=(
        measurement("G1","after","errors",2),first.observed.measurements[1])))
    assert run(discovery=(bad,)+TRAIN[1:])["status"]=="ORIGINAL_CRITERIA_NOT_ESTABLISHED"


def test_reused_or_early_validation_and_parent_tamper_are_rejected():
    assert run(validation=TRAIN[:2])["status"]=="UNKNOWN"
    assert run(expected_criteria_sha256="wrong")["status"]=="UNKNOWN"
    assert run(expected_evaluation_sha256="wrong")["status"]=="UNKNOWN"
    assert run(validation=(replace(HOLD[0],evidence_refs=TRAIN[0].evidence_refs),HOLD[1]))["status"]=="UNKNOWN"


def test_unknown_judgment_cannot_be_counted_as_success():
    r=run(discovery=(replace(TRAIN[0],value_judgment="UNKNOWN"),)+TRAIN[1:])
    assert r["status"]=="INSUFFICIENT_DISCOVERY_CONTRAST"
    r=run(validation=(replace(HOLD[0],value_judgment="UNKNOWN"),HOLD[1]))
    assert not r["validated_candidate_ids"]


def test_deterministic_and_no_normative_authority():
    r=run()
    assert r==run(discovery=tuple(reversed(TRAIN)),validation=tuple(reversed(HOLD)))
    assert r["normative_authority"]=="NONE"
    assert r["action_authorization"]=="NONE"
    assert r["historical_mutation"]=="NONE"
    assert not r["runtime_rule_installed"]
