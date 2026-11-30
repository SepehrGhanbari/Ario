from research import ario_feature_evaluation as m

GOOD="""def missing_count(total, observed, unreadable):
    if total < 0 or observed < 0 or unreadable < 0:
        return -1
    remaining = total - observed - unreadable
    if remaining < 0:
        return -1
    return remaining
"""

def proposal(source=GOOD, tests=None):
    return {"design":"Use scalar accounting with explicit invalid inputs.",
            "source":source,"limitations":"Only the specified bounded integer domain.",
            "tests":tests if tests is not None else [
                {"args":[10,6,2],"expected":2},{"args":[4,3,2],"expected":-1}]}

def test_commissioned_new_function_passes_separate_fixed_acceptance():
    r=m.assess(proposal())
    assert r["status"]=="ACCEPTANCE_CASES_PASS"
    assert len(r["acceptance"])==8
    assert all(x["passed"] for x in r["acceptance"])
    assert not r["candidate_execution"] and not r["installation_authorized"]

def test_matching_examples_can_still_fail_acceptance():
    code="""def missing_count(total, observed, unreadable):
    remaining = total - observed - unreadable
    if remaining < 0:
        return -1
    return remaining
"""
    r=m.assess(proposal(code))
    assert all(x["passed"] for x in r["examples"]+r["model_tests"])
    assert r["status"]=="COUNTEREXAMPLE_FOUND"
    assert any(not x["passed"] for x in r["acceptance"])

def test_generated_code_is_data_not_executed():
    for code in ("import os\n"+GOOD,GOOD+"\nmissing_count(1,2,3)",
                 GOOD.replace("return remaining","return eval('1')"),
                 GOOD.replace("def missing_count", "@decorator\ndef missing_count"),
                 GOOD.replace("total, observed", "total: int, observed")):
        r=m.assess(proposal(code))
        assert r["status"]=="INVALID_PROPOSAL"
        assert r["reason"]=="UNSUPPORTED_SOURCE"
        assert not r["candidate_execution"]

def test_reject_bad_or_duplicate_tests_and_preserve_counterexample():
    assert m.assess(proposal(tests=[{"args":[1,0,0],"expected":1}]*2))["reason"]=="INVALID_MODEL_TESTS"
    assert m.assess(proposal(tests=[{"args":[True,0,0],"expected":1},{"args":[0,0,0],"expected":0}]))["reason"]=="INVALID_MODEL_TESTS"
    r=m.assess(proposal(tests=[{"args":[1,0,0],"expected":99},{"args":[0,0,0],"expected":0}]))
    assert r["status"]=="COUNTEREXAMPLE_FOUND"
    assert all(x["passed"] for x in r["acceptance"])
    assert not r["model_tests"][0]["passed"]


def test_invalid_tests_are_retained_for_diagnosis():
    raw=proposal(tests=[{"args":[1,0,0],"expected":1}]*2)
    result=m.assess(raw)
    assert result["reason"]=="INVALID_MODEL_TESTS"
    assert result["proposal"]==raw
    assert not result["candidate_execution"]
