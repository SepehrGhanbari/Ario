"""Integration controls for existing impact and paired-outcome interfaces."""
from copy import deepcopy
from dataclasses import replace

from research.action_omission_review import Context, Consequence, Harm
from research.correction_response_review import NoticeScenario, assess, NOTIFY, SILENCE


def msg(mid, parents=(), scope="S", version="1"):
    return {"schema_version":"1.0","message_id":mid,"sender_id":"owner-"+mid,
            "scope":scope,"observation_id":"obs-"+mid,"source_id":"src-"+mid,
            "source_type":"SOURCE","record_version":version,"parent_ids":list(parents)}


C=Context("C1",NOTIFY,SILENCE,"one-day",("synthetic-pair",),
          feasible="YES",permitted="YES",foreseeable="YES",
          opportunity_to_act="YES",duty_basis_ref="declared-duty",coverage_complete=True)


def h(n):
    return Harm(n,n,("synthetic",))


def scenario(mid="B", action=1, omission=8, context=C, party="P", extra=()):
    return NoticeScenario(mid,"1","C1",party,context,
        (Consequence(party,"harm","units",None if action is None else h(action),
                     None if omission is None else h(omission)),)+extra)


def run(scenarios=(), messages=None, **kw):
    args=dict(target_id="A",target_version="1",correction_ref="C1",scope="S",
              complete_inventory=True,scenarios=scenarios)
    args.update(kw)
    return assess([msg("A"),msg("B",("A",)),msg("C",("B",)),msg("D")]
                  if messages is None else messages,**args)


def test_same_dependency_different_harm_changes_next_review():
    a=run((scenario(),scenario("C",party="Q")))
    b=run((scenario(action=9,omission=1),scenario("C",party="Q")))
    assert a["reviews"][0]["next_review"]=="REVIEW_NOTICE_TO_AVOID_OMISSION_HARM"
    assert b["reviews"][0]["next_review"]=="REVIEW_LESS_HARMFUL_CORRECTION_ROUTE"
    assert a["reviews"][1]==b["reviews"][1]
    assert a["impact"]==b["impact"]
    assert a["record_sha256"]!=b["record_sha256"]
    assert a["notification_authorization"]=="NONE"


def test_missing_estimates_never_mean_no_need_to_review():
    r=run((scenario(),))
    assert r["status"]=="PARTIAL_REVIEW"
    assert r["reviews"][1]["next_review"]=="ASSESS_NOTIFICATION_AND_SILENCE"
    assert r["reviews"][1]["needs_review"] is True
    assert "MISSING_NOTICE_SCENARIO:C" in r["unresolved"]


def test_collateral_harm_is_preserved_as_tradeoff():
    s=scenario(extra=(Consequence("third-party","privacy","units",h(10),h(0)),))
    r=run((s,))
    e=r["reviews"][0]
    assert e["next_review"]=="REVIEW_CONFLICTING_IMPACTS"
    assert len(e["assessment"]["rows"])==2


def test_missing_outcome_and_incomplete_graph_preserve_known_lead():
    s=scenario(extra=(Consequence("third-party","privacy","units",None,h(0)),))
    r=run((s,),complete_inventory=False)
    assert r["reviews"][0]["next_review"]=="REVIEW_KNOWN_HARM_AND_MISSING_EVIDENCE"
    assert r["status"]=="PARTIAL_REVIEW"
    assert r["impact"]["coverage"]=="UNKNOWN"


def test_permission_and_cross_scope_are_independent_of_harm():
    s=scenario(context=replace(C,permitted="NO"))
    r=run((s,),messages=[msg("A"),msg("B",("A",),scope="T")])
    e=r["reviews"][0]
    assert e["next_review"]=="REVIEW_NOTICE_TO_AVOID_OMISSION_HARM"
    assert e["context_review"]=="VERIFY_PERMISSION_FEASIBILITY_AND_OPPORTUNITY"
    assert e["scope_review"]=="CROSS_SCOPE_REVIEW_REQUIRED"
    assert r["notification_delivery"]=="NOT_PERFORMED"
    assert r["notification_authorization"]=="NONE"


def test_unrelated_or_wrong_version_or_wrong_correction_not_used():
    r=run((scenario("D"),replace(scenario(),record_version="2"),
           replace(scenario("C"),correction_ref="OLD")))
    assert all(e["assessment"] is None for e in r["reviews"])
    assert "NO_DECLARED_DEPENDENCY_FOR_SCENARIO:D" in r["unresolved"]
    assert "SCENARIO_BINDING_MISMATCH:B" in r["unresolved"]
    assert "SCENARIO_BINDING_MISMATCH:C" in r["unresolved"]


def test_ambiguous_and_wrong_action_semantics_not_used():
    r=run((scenario(),scenario(action=9),scenario("C",context=replace(C,action_ref="OTHER"))))
    assert all(e["assessment"] is None for e in r["reviews"])
    assert "AMBIGUOUS_NOTICE_SCENARIO:B" in r["unresolved"]
    assert "SCENARIO_BINDING_MISMATCH:C" in r["unresolved"]


def test_unbound_party_not_inferred_from_sender():
    s=replace(scenario(),affected_party_ref="owner-B")
    r=run((s,))
    assert r["reviews"][0]["assessment"] is None
    assert "INVALID_OR_UNBOUND_CONSEQUENCES:B" in r["unresolved"]


def test_history_preservation_and_determinism():
    m=[msg("A"),msg("B",("A",)),msg("C",("B",))]
    before=deepcopy(m)
    s=(scenario(),scenario("C",party="Q"))
    a=run(s,m)
    assert a==run(tuple(reversed(s)),list(reversed(m)))
    assert m==before
    assert a["historical_mutation"]=="NONE"
    assert a["actual_reliance"]=="NOT_ESTABLISHED"


def test_no_declared_dependencies_is_not_proof_of_no_reliance():
    r=run(messages=[msg("A"),msg("Z")])
    assert r["status"]=="NO_DECLARED_LEADS"
    assert not r["reviews"]
    assert r["actual_reliance"]=="NOT_ESTABLISHED"
    r=run(messages=[msg("A")],complete_inventory=False)
    assert r["status"]=="UNKNOWN"
