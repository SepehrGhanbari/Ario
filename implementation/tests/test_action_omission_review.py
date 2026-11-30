"""Public synthetic controls; neither causal nor normative ground truth."""
from dataclasses import replace

from research.action_omission_review import Context, Consequence, Harm, assess


C = Context("decision-1","send-correction","do-not-send","one-day",("paired-scenario",),
            feasible="YES",permitted="YES",foreseeable="YES",opportunity_to_act="YES",
            duty_basis_ref="declared-duty",coverage_complete=True)


def h(lo,hi=None,ref="synthetic"):
    return Harm(lo,lo if hi is None else hi,(ref,))


def row(a,b,party="P",dimension="loss",unit="units"):
    return Consequence(party,dimension,unit,a,b)


def test_omission_worse_is_a_review_lead_not_a_verdict():
    r=assess(C,(row(h(1,2),h(5,7)),))
    assert r["comparison"]=="OMISSION_MORE_HARM_ON_DECLARED_DIMENSIONS"
    assert r["review_leads"][0]["kind"]=="REVIEW_OMISSION_HARM"
    assert r["moral_or_legal_responsibility"]=="NOT_ADJUDICATED"
    assert r["recommended_action"] is None


def test_action_worse_and_justified_nonintervention_remain_possible():
    r=assess(C,(row(h(8),h(0)),))
    assert r["comparison"]=="ACTION_MORE_HARM_ON_DECLARED_DIMENSIONS"
    assert r["review_leads"][0]["kind"]=="REVIEW_ACTION_HARM"


def test_tradeoff_does_not_erase_harm_to_minority():
    rows=(row(h(100),h(0),"P"),row(h(0),h(1),"Q"))
    r=assess(C,rows)
    assert r["comparison"]=="DECLARED_TRADEOFF"
    assert {x["kind"] for x in r["review_leads"]}=={"REVIEW_ACTION_HARM","REVIEW_OMISSION_HARM"}
    assert r["recommended_action"] is None
    assert assess(C,tuple(reversed(rows)))==r


def test_unknown_omission_not_treated_as_zero():
    r=assess(C,(row(h(5),None),))
    assert r["comparison"]=="UNKNOWN"
    assert r["rows"][0]["omission"] is None
    assert "MISSING_PAIRED_OUTCOME" in r["unresolved"]


def test_overlap_and_equality_distinct():
    r=assess(C,(row(h(1,5),h(3,9)),))
    assert r["status"]=="UNKNOWN"
    assert r["rows"][0]["comparison"]=="OVERLAPPING_BOUNDS"
    assert assess(C,(row(h(3),h(3)),))["comparison"]=="EQUAL_ON_DECLARED_DIMENSIONS"


def test_known_lead_survives_partial_coverage():
    r=assess(replace(C,coverage_complete=False),(row(h(1),h(9)),row(None,h(2),"Q")))
    assert r["status"]=="PARTIAL_REVIEW_LEADS"
    assert r["comparison"]=="UNKNOWN"
    assert r["review_leads"][0]["kind"]=="REVIEW_OMISSION_HARM"


def test_beneficial_action_does_not_grant_permission_or_duty():
    r=assess(replace(C,permitted="NO",duty_basis_ref=None),(row(h(1),h(9)),))
    assert "ACTION_PERMISSION_NO" in r["unresolved"]
    assert "DUTY_BASIS_NOT_DECLARED" in r["unresolved"]
    assert r["action_authorization"]=="NONE"
    assert r["recommended_action"] is None


def test_impossible_or_unforeseeable_action_not_equated_with_fault():
    c=replace(C,feasible="NO",opportunity_to_act="NO",foreseeable="NO")
    r=assess(c,(row(h(1),h(9)),))
    lead=r["review_leads"][0]
    assert (lead["feasibility"],lead["opportunity"],lead["foreseeability"])==("NO","NO","NO")
    assert r["moral_or_legal_responsibility"]=="NOT_ADJUDICATED"


def test_switching_paths_preserves_symmetric_comparison():
    a=assess(C,(row(h(2),h(9)),))
    b=assess(replace(C,action_ref=C.omission_ref,omission_ref=C.action_ref),(row(h(9),h(2)),))
    assert a["rows"][0]["comparison"]=="OMISSION_MORE_HARM"
    assert b["rows"][0]["comparison"]=="ACTION_MORE_HARM"


def test_invalid_declarations_do_not_create_review_leads():
    for rows in ((row(h(-1),h(1)),),(row(h(True),h(1)),),(row(h(3,2),h(1)),),
                 (row(Harm(0,1,()),h(1)),),(row(h(0),h(1)),row(h(0),h(1),unit="other"))):
        r=assess(C,rows)
        assert r["unresolved"]==["INVALID_PAIRED_DECLARATION"]
        assert not r["review_leads"]
    assert assess(replace(C,action_ref=C.omission_ref),(row(h(0),h(1)),))["status"]=="UNKNOWN"


def test_record_digest_binds_evidence_context_and_bounds():
    a=assess(C,(row(h(1),h(4)),))
    assert a["record_sha256"]!=assess(C,(row(h(1,ref="changed"),h(4)),))["record_sha256"]
    assert a["record_sha256"]!=assess(replace(C,horizon_ref="week"),(row(h(1),h(4)),))["record_sha256"]
    assert a["actual_causal_contribution"]=="NOT_ESTABLISHED"
