from copy import deepcopy
from research.ethical_prospective_critique import assess, ImpactModel
from research.ethical_experience_principles import HARM, CONTROL, revise
from test_ethical_experience_principles import TRAIN, HOLD, REFUTE, FRESH, c, run

IMPACT = ImpactModel((2,1), (0,8), (2,0), (0,0), "synthetic-impact")


def critique(train=TRAIN, hold=HOLD, impact=None, digest=None):
    return assess(train, hold, scope="S", impact=impact,
                  expected_parent_sha256=run(train, hold)["record_sha256"]
                  if digest is None else digest)


def test_generates_unseen_exception_without_access_to_its_outcome():
    r = critique()
    assert r["status"] == "PROSPECTIVE_COUNTEREXAMPLES_FOUND"
    w = next(x for x in r["witnesses"] if x["features"] == dict(REFUTE[0].features))
    assert w["parent_prediction"] == HARM and w["rival_prediction"] == CONTROL
    assert w["distance_from_observed"] == 1
    assert w["observation_status"] == "IMAGINED_NOT_OBSERVED"
    assert w["consequences"]["possible_failure"] == "UNNECESSARY_REVIEW"
    assert not r["hypothetical_outcomes_are_evidence"]


def test_finds_both_overgeneralization_and_omission():
    r = critique()
    assert {x["consequences"]["possible_failure"] for x in r["witnesses"]} == {
        "UNNECESSARY_REVIEW", "MISSED_REVIEW"}
    assert len(r["proposed_tests"]) == 2
    known = [dict(c.features) for c in TRAIN+HOLD]
    assert all(w["features"] not in known for w in r["witnesses"])


def test_conditional_consequences_do_not_collapse_distinct_dimensions():
    r = critique(impact=IMPACT)
    w = next(x for x in r["witnesses"] if x["parent_prediction"] == HARM)
    a,b = w["consequences"]["conditional_comparisons"]
    assert a["following_minus_alternative"] == [2,-7]
    assert b["following_minus_alternative"] == [2,0]
    assert r["actual_effect"] == "NOT_ESTABLISHED"
    assert critique(impact=ImpactModel((True,0),(0,0),(0,0),(0,0),"x"))["status"] == "UNKNOWN"


def test_no_witness_is_not_universal_confirmation():
    # Two binary attributes, all four possible contexts observed.
    t = (c("F9","new","unverified",7), c("F10","new","unverified",8),
         c("C9","known","verified",1), c("C10","known","unverified",1),
         c("C11","new","verified",1))
    h = (c("F11","new","unverified",6), c("C12","new","verified",1))
    r = critique(t,h)
    assert r["status"] == "NO_DISAGREEMENT_FOUND_IN_BOUNDED_GRAMMAR"
    assert r["unobserved_contexts"] == 0
    assert r["empirical_refutation"] == "NOT_ESTABLISHED"


def test_fresh_replayed_outcome_can_trigger_existing_revision():
    r = critique()
    assert any(x["features"] == dict(REFUTE[0].features) for x in r["witnesses"])
    successor = revise(TRAIN,HOLD,REFUTE,FRESH,scope="S",
                       expected_parent_sha256=r["parent_sha256"])
    assert successor["status"] == "REVISED_PRINCIPLE_CANDIDATE"


def test_replay_mismatch_or_failed_parent_is_not_critiqued():
    assert critique(digest="wrong")["status"] == "UNKNOWN"
    assert critique(hold=HOLD+REFUTE)["status"] == "UNKNOWN"


def test_deterministic_non_mutating_no_authority():
    before = deepcopy((TRAIN,HOLD))
    r = critique()
    assert r == critique(tuple(reversed(TRAIN)),tuple(reversed(HOLD)))
    assert before == (TRAIN,HOLD)
    assert r["action_authorization"] == "NONE"
    assert not r["runtime_rule_installed"]
