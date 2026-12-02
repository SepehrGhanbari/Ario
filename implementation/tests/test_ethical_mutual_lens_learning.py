from dataclasses import replace
from copy import deepcopy
from research import ethical_mutual_lens_learning as m
from research import ethical_difference_inquiry as d
from test_ethical_difference_inquiry import workshop,LENSES,KEYS,act

CASES=(m.Exercise("A","context-A",(5,5),(4,7),"basis-A"),
       m.Exercise("B","context-B",(5,5),(7,4),"basis-B"),
       m.Exercise("C","context-C",(5,5),(3,3),"basis-C"))


def setup():
    p,s,w=workshop()
    d1=d.assess(p,s,w,LENSES,expected_workshop_sha256=w["record_sha256"])
    f=m.prepare(p,s,w,LENSES,expected_difference_sha256=d1["record_sha256"])
    return p,s,w,d1,f


def run(cases=CASES):
    p,s,w,d1,f=setup()
    return m.evaluate(p,s,w,LENSES,f,cases,
           expected_difference_sha256=d1["record_sha256"],
           expected_method_sha256=f["record_sha256"])


def test_reciprocal_transfer_keeps_original_lens_and_source_identity():
    p,s,w,d1,f=setup()
    assert f["status"]=="RECIPROCAL_METHODS_PROPOSED"
    assert len(f["methods"])==2
    for method in f["methods"]:
        assert method["original_method_retained"]
        assert method["donor"]!=method["recipient"]
        assert method["original_interest"]!=method["additional_interest"]
    assert f["preference_change"]=="NONE"


def test_both_methods_detect_previously_missed_harm_on_fresh_cases():
    r=run()
    assert r["status"]=="EXCHANGE_BENCHMARK_COMPLETED"
    for x in r["results"]:
        assert x["original_missed_coordinates"]==1
        assert x["supplemented_missed_coordinates"]==0
        assert x["supplemented_false_alarms"]==0
        assert x["negative_controls"]==1
        assert x["method_effect"]=="BOUNDED_ADDITIONAL_COVERAGE"
        assert all(y["original_preserved"] for y in x["case_results"])
    assert r["human_learning"]=="NOT_MEASURED"


def test_no_gain_claim_without_positive_and_negative_controls():
    r=run(CASES[:2])
    assert all(x["method_effect"]=="ADDITIONAL_COVERAGE_NOT_DEMONSTRATED"
               for x in r["results"])


def test_repeated_source_contrast_and_duplicate_context_rejected():
    old=m.Exercise("D","context-D",(4,5),(5,1),"basis-D")
    assert run((old,CASES[1]))["status"]=="UNKNOWN"
    assert run((CASES[0],replace(CASES[1],context_ref=CASES[0].context_ref)))["status"]=="UNKNOWN"


def test_optional_human_practice_without_value_inference():
    p,s,w,d1,f=setup()
    kw=dict(expected_difference_sha256=d1["record_sha256"],
            expected_method_sha256=f["record_sha256"])
    original=m.practice(p,s,w,LENSES,f,CASES[0],choice="ORIGINAL",**kw)
    both=m.practice(p,s,w,LENSES,f,CASES[0],choice="BOTH",**kw)
    decline=m.practice(p,s,w,LENSES,f,None,choice="DECLINE",**kw)
    assert original["readings"]==both["readings"][:1]
    assert both["readings"][1]["assessment"]=="WORSENS"
    assert decline["readings"]==[] and "reflection_question" not in decline
    assert both["human_learning"]=="NOT_MEASURED"


def test_withdrawal_or_tampering_prevents_replay():
    p,s,w,d1,f=setup()
    w=act(p,s,w,"LEAVE")
    assert m.evaluate(p,s,w,LENSES,f,CASES,
           expected_difference_sha256=d1["record_sha256"],
           expected_method_sha256=f["record_sha256"])["status"]=="UNKNOWN"
    p,s,w,d1,f=setup()
    f["methods"][0]["recipient"]="OTHER"
    assert m.evaluate(p,s,w,LENSES,f,CASES,
           expected_difference_sha256=d1["record_sha256"],
           expected_method_sha256=f["record_sha256"])["status"]=="UNKNOWN"


def test_deterministic_no_history_mutation():
    p,s,w,d1,f=setup()
    before=deepcopy((p,s,w,f))
    r=m.evaluate(p,s,w,LENSES,f,CASES,expected_difference_sha256=d1["record_sha256"],
                 expected_method_sha256=f["record_sha256"])
    assert r==run(tuple(reversed(CASES)))
    assert before==(p,s,w,f)
    assert r["normative_authority"]=="NONE"
    assert not r["runtime_rule_installed"]
