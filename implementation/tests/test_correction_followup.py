from dataclasses import replace
from copy import deepcopy

from research.action_omission_review import Context, Consequence, Harm
from research.correction_response_review import NoticeScenario, NOTIFY, SILENCE
from research.correction_followup import (
    Criterion, Measurement, Snapshot, Notice, assess, REMEDY, WAIT,
)


def msg(mid, parents=()):
    return {"schema_version":"1.0","message_id":mid,"sender_id":"owner-"+mid,
            "scope":"S","observation_id":"obs-"+mid,"source_id":"src-"+mid,
            "source_type":"SOURCE","record_version":"1","parent_ids":list(parents)}


M=[msg("A"),msg("B",("A",))]
C=Context("C1",NOTIFY,SILENCE,"day",("scenario",),coverage_complete=True)
S=NoticeScenario("B","1","C1","P",C,
                 (Consequence("P","loss","units",Harm(1,2,("pred-a",)),Harm(7,9,("pred-b",))),))
K=Criterion("P","loss","units","measure-v1",2,"declared-goal")
N=Notice("N1","C1","B","1",2,"ACKNOWLEDGED",("receipt",))


def snapshot(ref,seq,lo,hi=None,measure="measure-v1",extra=()):
    return Snapshot(ref,seq,(Measurement("P","loss","units",measure,
                        Harm(lo,lo if hi is None else hi,(ref+"-evidence",))),)+extra)


B=snapshot("before",1,10)


def run(obs=(),**kw):
    args=dict(target_id="A",target_version="1",correction_ref="C1",scope="S",
              dependent_id="B",notice=N,criteria=(K,),baseline=B,observations=obs,
              scenarios=(S,),complete_inventory=True,outcome_coverage_complete=True)
    args.update(kw)
    return assess(M,**args)


def test_receipt_is_not_recovery():
    r=run()
    assert r["status"]=="OUTCOME_UNRESOLVED"
    assert "NO_FOLLOWUP_OBSERVATION" in r["unresolved"]
    assert r["causal_effect_of_correction"]=="NOT_ESTABLISHED"


def test_improvement_insufficient_and_criterion_met_are_distinct():
    a=run((snapshot("after",3,5),))
    b=run((snapshot("after",3,1),))
    assert a["outcomes"][0]["trend"]==b["outcomes"][0]["trend"]=="LOWER_OBSERVED_HARM"
    assert a["status"]=="FURTHER_REMEDY_REVIEW"
    assert b["status"]=="DECLARED_CRITERIA_MET"
    assert b["global_closure"]=="NOT_ESTABLISHED"


def test_worsening_and_recurrence_are_not_erased():
    first=snapshot("after1",3,1)
    second=snapshot("after2",4,12)
    r=run((first,second))
    assert r["status"]=="FURTHER_REMEDY_REVIEW"
    assert r["outcomes"][0]["trend"]=="HIGHER_OBSERVED_HARM"
    assert len(r["observations"])==2


def test_uncertain_overlap_and_missing_dimension_do_not_close():
    r=run((snapshot("after",3,1,5),))
    assert r["status"]=="OUTCOME_UNRESOLVED"
    assert r["outcomes"][0]["residual"]=="CRITERION_UNRESOLVED"
    r=run((snapshot("after",3,1,measure="measure-v2"),))
    assert r["status"]=="OUTCOME_UNRESOLVED"
    assert "UNREVIEWED_OR_INCOMPARABLE_DIMENSIONS" in r["unresolved"]


def test_new_collateral_harm_is_not_hidden_by_improvement():
    extra=Measurement("Q","privacy","units","privacy-v1",Harm(4,4,("new-harm",)))
    r=run((snapshot("after1",3,1,extra=(extra,)),snapshot("after2",4,1)))
    assert r["status"]=="OUTCOME_UNRESOLVED"
    assert r["unreviewed_dimensions"]==[["Q","privacy","units","privacy-v1"]]


def test_declined_contact_does_not_erase_residual_harm():
    r=run((snapshot("after",3,7),),notice=replace(N,receipt="DECLINED"))
    assert r["status"]=="FURTHER_REMEDY_REVIEW"
    assert r["next_review"]=="RESPECT_DECLINED_CONTACT_REVIEW_NONCONTACT_OPTIONS"
    assert r["action_authorization"]=="NONE"


def test_alternative_comparison_changes_review_but_not_observations():
    c=Context("N1",REMEDY,WAIT,"next-day",("alternative",),coverage_complete=True)
    def alternative(a,b):
        return run((snapshot("after",3,7),),alternative_context=c,
                   alternative_consequences=(Consequence("P","loss","units",
                       Harm(a,a,("alt-a",)),Harm(b,b,("alt-b",))),))
    a,b=alternative(1,7),alternative(8,1)
    assert a["next_review"]=="REVIEW_ALTERNATIVE_REMEDY"
    assert b["next_review"]=="REVIEW_LESS_HARMFUL_REMEDY"
    assert a["outcomes"]==b["outcomes"]
    assert a["delivery_or_remedy_execution"]=="NOT_PERFORMED"


def test_missing_coverage_or_prior_dimension_prevents_completion():
    r=run((snapshot("after",3,1),),outcome_coverage_complete=False)
    assert r["status"]=="OUTCOME_UNRESOLVED"
    r=run((snapshot("after",3,1),),scenarios=())
    assert "PRIOR_PAIRED_IMPACT_NOT_ESTABLISHED" in r["unresolved"]


def test_bad_notice_or_observation_sequence_cannot_be_used():
    for n in (replace(N,record_version="2"),replace(N,correction_ref="old")):
        assert run(notice=n)["status"]=="UNKNOWN"
    for observations in ((snapshot("early",2,1),),
                         (snapshot("same",3,1),snapshot("same",4,2)),
                         (snapshot("late",4,1),snapshot("earlier",3,2))):
        assert run(observations)["status"]=="UNKNOWN"


def test_unchanged_history_and_digest_binds_followup():
    before=deepcopy(M)
    a=run((snapshot("after",3,1),))
    assert a==run((snapshot("after",3,1),))
    assert a["record_sha256"]!=run((snapshot("after",3,2),))["record_sha256"]
    assert M==before
    assert a["historical_mutation"]=="NONE"


def test_alternative_wrong_target_or_missing_harm_dimension_not_used():
    c=Context("other",REMEDY,WAIT,"day",("scenario",))
    r=run((snapshot("after",3,7),),alternative_context=c)
    assert r["alternative_assessment"] is None
    assert "ALTERNATIVE_BINDING_MISMATCH" in r["unresolved"]
    r=run((snapshot("after",3,7),),alternative_context=replace(c,decision_ref="N1"),
          alternative_consequences=(Consequence("Q","loss","units",Harm(0,0,("x",)),Harm(1,1,("y",))),))
    assert "ALTERNATIVE_IMPACT_NOT_COVERED" in r["unresolved"]


def test_sent_only_does_not_claim_confirmed_receipt():
    r=run((snapshot("after",3,1),),notice=replace(N,receipt="SENT"))
    assert "RECEIPT_NOT_DECLARED_CONFIRMED" in r["unresolved"]
    assert r["next_review"]=="REVIEW_RECEIPT_AND_BOUNDED_COMPLETION"
    assert r["actual_receipt_authentication"]=="NOT_ESTABLISHED"
