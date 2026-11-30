from research import ario_behavioral_repair as r

RAW=b"def clamp(x):\n    return 0 if x <= 0 else x + 1\n"
FIX="    return 0 if x <= 0 else x"
CASES=[{"args":[3],"expected":3},{"args":[0],"expected":0},{"args":[-2],"expected":0}]


def test_real_behavioral_difference_and_preservation():
    report=r.evaluate(RAW,2,FIX,CASES)
    assert report["status"]=="RED_GREEN_WITH_PRESERVATION_CONTROL"
    assert report["cases"][0]["before"]=={"value":4}
    assert report["cases"][0]["after"]=={"value":3}
    assert all(x["after_matches"] for x in report["cases"])
    assert report["cases"][1]["before_matches"]
    assert report["before_sha256"]!=report["after_sha256"]
    assert not report["runtime_execution"] and not report["merge_authorized"]
    assert not report["independent_oracle"]


def test_candidate_fails_and_non_discriminating_cases():
    assert r.evaluate(RAW,2,"    return x",CASES)["status"]=="CANDIDATE_FAILS_PROPOSED_CASES"
    assert r.evaluate(RAW,2,FIX,CASES[1:])["status"]=="NO_REPRODUCED_DIFFERENCE"
    assert r.evaluate(RAW,2,FIX,[{"args":[1],"expected":1},{"args":[2],"expected":2}])["status"]=="NO_PRESERVATION_CONTROL"


def test_no_call_import_attribute_or_arbitrary_execution():
    for replacement in ("    return __import__('os')","    return x.real",
                        "    return x ** 999999999","    return 0; print('bad')",
                        "    return (lambda: x)()"):
        assert r.evaluate(RAW,2,replacement,CASES)["status"]=="UNSUPPORTED_PROPOSAL"


def test_cannot_change_function_signature_or_multiple_statements():
    assert r.evaluate(b"def f(x):\n    y=x\n    return y\n",3,"    return x",CASES)["status"]=="UNSUPPORTED_PROPOSAL"
    assert r.evaluate(b"@decorate\ndef f(x):\n    return x\n",3,"    return 0",CASES)["status"]=="UNSUPPORTED_PROPOSAL"
    assert r.evaluate(RAW,2,"    return x\n    return 0",CASES)["status"]=="UNSUPPORTED_PROPOSAL"


def test_duplicate_inputs_and_wrong_types():
    assert not r.normalize_cases([{"args":[1],"expected":1},{"args":[1],"expected":2}])
    assert not r.normalize_cases([{"args":[[]],"expected":0},{"args":[0],"expected":0}])
    assert not r.normalize_cases([{"args":[0],"expected":0},{"args":[1],"expected":10**20}])
    report=r.evaluate(b"def f(x):\n    return x == 1\n",2,"    return x",[
        {"args":[1],"expected":1},{"args":[0],"expected":0}])
    assert report["status"]=="NO_PRESERVATION_CONTROL"


def test_short_circuit_and_bounded_error():
    raw=b"def f(x):\n    return x == 0 or 10 // x > 2\n"
    cases=[{"args":[0],"expected":True},{"args":[2],"expected":True},{"args":[10],"expected":False}]
    assert r.evaluate(raw,2,"    return x == 0 or 10 // x > 3",cases)["status"]=="NO_REPRODUCED_DIFFERENCE"
    assert r.evaluate(raw,2,"    return 10 // x > 2",cases)["status"]=="INCONCLUSIVE"
