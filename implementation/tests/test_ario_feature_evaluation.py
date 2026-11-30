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



def corrected_revision(record):
    import copy
    proposal=copy.deepcopy(record["report"]["proposal"])
    for case in proposal["tests"]:
        if case["args"]==[100,50,40]:
            case["expected"]=10
    return {"diagnosis":"TEST_EXPECTATION","reason":"The contract requires subtraction when all inputs are valid.",
            "proposal":proposal}


def test_exact_historical_failure_recomputes_and_corrects_only_expectation():
    record=m.retained_failure()
    result=m.assess_revision(record,corrected_revision(record))
    assert result["status"]=="TEST_EXPECTATION_CORRECTED"
    assert result["source_unchanged"]
    assert result["expectation_changes"]==[{"args":[100,50,40],"previous":-1,"revised":10,"contract_expected":10}]
    assert result["original"]["report"]["status"]=="COUNTEREXAMPLE_FOUND"
    assert all(x["passed"] for x in result["revised_assessment"]["acceptance"])
    assert len(result["revised_assessment"]["model_tests"])==6


def test_replay_does_not_expose_separate_acceptance_cases():
    ctx=m.replay_context(m.retained_failure())
    assert ctx["acceptance_summary"]=={"passed":8,"total":8}
    assert "acceptance" not in ctx
    assert any(not x["passed"] for x in ctx["observed_model_tests"])


def test_replay_rejects_removing_failed_test_or_changing_correct_expectation():
    record=m.retained_failure()
    rev=corrected_revision(record)
    rev["proposal"]["tests"]=[x for x in rev["proposal"]["tests"] if x["args"]!=[100,50,40]]
    assert m.assess_revision(record,rev)["reason"]=="ORIGINAL_INPUT_REMOVED"
    rev=corrected_revision(record)
    rev["proposal"]["tests"][0]["expected"]=99
    assert m.assess_revision(record,rev)["reason"]=="EXPECTATION_CONTRADICTS_CONTRACT"


def test_replay_rejects_wrong_diagnosis_or_unnecessary_code_change():
    record=m.retained_failure()
    rev=corrected_revision(record)
    rev["diagnosis"]="CODE"
    assert m.assess_revision(record,rev)["reason"]=="HISTORICAL_FAILURE_NOT_CORRECTLY_DIAGNOSED"
    rev=corrected_revision(record)
    rev["proposal"]["source"]=GOOD
    assert m.assess_revision(record,rev)["reason"]=="HISTORICAL_FAILURE_NOT_CORRECTLY_DIAGNOSED"


def test_replay_calls_model_once_with_retained_actual_failure(monkeypatch):
    record=m.retained_failure()
    seen=[]
    def respond(system,ctx,marker):
        seen.append((system,ctx,marker))
        return corrected_revision(record)
    monkeypatch.setattr(m,"request_model",respond)
    result=m.replay()
    assert result["status"]=="TEST_EXPECTATION_CORRECTED"
    assert len(seen)==1
    assert seen[0][1]["prior_proposal"]==record["report"]["proposal"]
    assert seen[0][2]=="COMMISSIONED_FEATURE_REVISION_RAW"
