from dataclasses import replace
from copy import deepcopy
from research.ethical_experience_principles import assess, revise, screen, HARM, CONTROL, UNKNOWN
from test_recurrence_prevention import case


def c(cid, context, source, value, remedy="ordinary"):
    x = case(cid, context, source, value)
    return replace(x, features=x.features + (("remedy", remedy),))


TRAIN = (c("F1", "new", "unverified", 8), c("F2", "new", "unverified", 6),
         c("C1", "new", "verified", 1), c("C2", "known", "unverified", 1),
         c("C5", "known", "verified", 1, "protected"))
HOLD = (c("F3", "new", "unverified", 7), c("C3", "new", "verified", 1),
        c("C4", "known", "unverified", 2))
REFUTE = (c("X1", "new", "unverified", 1, "protected"),)
FRESH = (c("X2", "new", "unverified", 1, "protected"),
         c("F4", "new", "unverified", 9))


def run(train=TRAIN, hold=HOLD):
    return assess(train, hold, scope="S")


def change(counter=REFUTE, fresh=FRESH, digest=None):
    return revise(TRAIN, HOLD, counter, fresh, scope="S",
                  expected_parent_sha256=run()["record_sha256"] if digest is None else digest)


def test_induces_condition_from_replayed_outcomes_not_supplied_labels():
    r = run()
    assert r["status"] == "BOUNDED_PRINCIPLE_CANDIDATE"
    assert r["principle"]["minimal_rules"] == [[[["context", "new"], ["source", "unverified"]]]]
    assert screen(r, scope="S", features=REFUTE[0].features)["prediction"] == HARM


def test_new_counterexample_induces_exception_and_validates_fresh():
    r = change()
    assert r["status"] == "REVISED_PRINCIPLE_CANDIDATE"
    assert r["exception_cases"][0]["case_id"] == "X1"
    assert r["new_principle"]["minimal_rules"] == [[[["context", "new"],
                                                     ["remedy", "ordinary"],
                                                     ["source", "unverified"]]]]
    assert screen(r, scope="S", features=REFUTE[0].features)["prediction"] == CONTROL
    assert screen(r, scope="S", features=TRAIN[0].features)["review_suggested"]
    assert r["parent"] == run()


def test_fresh_validation_failure_never_tunes_rule():
    a = change()
    b = change(fresh=FRESH + (c("F5", "new", "unverified", 8, "protected"),))
    assert b["status"] == "REVISION_NOT_VALIDATED"
    assert b["new_principle"] == a["new_principle"]
    assert screen(b, scope="S", features=TRAIN[0].features)["prediction"] == UNKNOWN


def test_missing_outcome_or_unseen_context_is_not_safety():
    r = run()
    assert screen(r, scope="S", features=c("Q", "future", "verified", 1).features)["prediction"] == UNKNOWN
    unknown = c("U", "new", "unverified", None)
    assert run(hold=HOLD + (unknown,))["status"] == "PRINCIPLE_VALIDATION_NOT_PASSED"


def test_reused_evidence_and_no_actual_refutation():
    assert change(fresh=HOLD)["status"] == "UNKNOWN"
    assert change(digest="wrong")["status"] == "UNKNOWN"
    assert change(counter=(c("F6", "new", "unverified", 8),))["status"] == "NO_NEW_COUNTEREXAMPLE"


def test_disjunctive_rule_and_ambiguity_retained():
    train = TRAIN + (c("F7", "known", "verified", 7),)
    # F7 differs from C5 only in remedy. At least one disjunct needed.
    hold = HOLD + (c("F8", "known", "verified", 8),)
    r = run(train, hold)
    assert r["principle"] is not None
    assert all(len(rule) == 2 for rule in r["principle"]["minimal_rules"])
    # Other training arrangement has two equally short explanations.
    t = (c("F9", "new", "unverified", 8), c("F10", "new", "unverified", 7),
         c("C9", "known", "verified", 1), c("C10", "known", "verified", 1))
    h = (c("F11", "new", "unverified", 8), c("C11", "known", "verified", 1))
    a = run(t, h)
    assert len(a["principle"]["minimal_rules"]) == 2
    assert screen(a, scope="S", features=c("Q", "new", "verified", 1).features)["prediction"] == UNKNOWN


def test_determinism_no_mutation_or_authority():
    before = deepcopy((TRAIN, HOLD, REFUTE, FRESH))
    r = change()
    assert run(tuple(reversed(TRAIN)), tuple(reversed(HOLD))) == run()
    assert before == (TRAIN, HOLD, REFUTE, FRESH)
    assert r["action_authorization"] == "NONE"
    assert not r["runtime_rule_installed"]
    tampered = deepcopy(run())
    tampered["principle"]["minimal_rules"] = []
    assert screen(tampered, scope="S", features=TRAIN[0].features)["prediction"] == UNKNOWN
