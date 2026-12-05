"""Synthetic controls: impact routing is not proof of reliance or authority."""
from copy import deepcopy

from research.aec_correction_impact import assess


def msg(mid, parents=(), scope="S", version="1", sender=None):
    return {"schema_version":"1.0","message_id":mid,"sender_id":sender or "owner-"+mid,
            "scope":scope,"observation_id":"obs-"+mid,"source_id":"src-"+mid,
            "source_type":"SOURCE","record_version":version,"parent_ids":list(parents)}


def run(messages, **kw):
    args=dict(target_id="A",target_version="1",correction_ref="C1",scope="S",
              complete_inventory=True)
    args.update(kw)
    return assess(messages,**args)


def test_direct_and_transitive_impact_not_automatic_retraction():
    messages=[msg("A"),msg("B",("A",)),msg("C",("B",)),msg("D")]
    before=deepcopy(messages)
    r=run(messages)
    assert [(x["message_id"],x["declared_path"]) for x in r["affected"]]==[
        ("B",["A","B"]),("C",["A","B","C"])]
    assert r["no_declared_path"]==["D"]
    assert r["actual_reliance"]=="NOT_ESTABLISHED"
    assert r["decision_authority"]=="NONE"
    assert r["notification_delivery"]=="NOT_PERFORMED"
    assert messages==before
    assert run(list(reversed(messages)))==r


def test_diamond_and_duplicate_contact_remain_distinct_records():
    r=run([msg("A"),msg("B",("A",),sender="P"),msg("C",("A",),sender="P"),
           msg("D",("B","C"))])
    assert [x["message_id"] for x in r["affected"]]==["B","C","D"]
    assert r["affected"][2]["declared_path"]==["A","B","D"]


def test_missing_ancestry_preserves_known_leads_without_negative_claim():
    unknown=msg("D")
    del unknown["parent_ids"]
    r=run([msg("A"),msg("B",("A",)),unknown,msg("E",("ABSENT",))])
    assert r["status"]=="PARTIAL_REVIEW_LEADS"
    assert r["no_declared_path"]==[]
    assert "MISSING_ANCESTRY:D" in r["unresolved"]
    assert "UNRESOLVED_PARENT:E:ABSENT" in r["unresolved"]
    assert r["affected"][0]["message_id"]=="B"


def test_cross_scope_path_never_grants_contact_route():
    r=run([msg("A"),msg("B",("A",),scope="T"),msg("C",("B",))])
    assert all(x["disposition"]=="CROSS_SCOPE_REVIEW_REQUIRED" for x in r["affected"])
    assert all(x["review_contact_candidate"] is None for x in r["affected"])


def test_cycle_and_incomplete_inventory_are_visible():
    r=run([msg("A",("C",)),msg("B",("A",)),msg("C",("B",))],complete_inventory=False)
    assert len(r["affected"])==2
    assert "CYCLIC_DECLARED_DEPENDENCY" in r["unresolved"]
    assert "INVENTORY_COMPLETENESS_NOT_DECLARED" in r["unresolved"]
    assert r["coverage"]=="UNKNOWN"


def test_duplicate_target_and_wrong_version_do_not_route():
    assert run([msg("A"),msg("A",version="2"),msg("B",("A",))])["affected"]==[]
    assert run([msg("A"),msg("B",("A",))],target_version="2")["affected"]==[]
    assert run([msg("A",scope="T"),msg("B",("A",))])["affected"]==[]


def test_unrelated_and_empty_inventory_never_assert_no_real_reliance():
    r=run([msg("A"),msg("Z")])
    assert r["status"]=="NO_DECLARED_LEADS"
    assert r["no_declared_path"]==["Z"]
    assert r["actual_reliance"]=="NOT_ESTABLISHED"
    assert run([])["status"]=="UNKNOWN"


def test_invalid_envelope_not_silently_promoted():
    invalid=msg("D")
    invalid["schema_version"]="99"
    r=run([msg("A"),msg("B",("A",)),invalid])
    assert r["status"]=="PARTIAL_REVIEW_LEADS"
    assert r["no_declared_path"]==[]
