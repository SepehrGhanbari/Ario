from dataclasses import replace
from copy import deepcopy
from research.ethical_capability_revision import Observation
from research.ethical_capability_design import Probe
from research.ethical_invention_method import assess
from research.action_omission_review import Harm
from research.principle_conflict import Outcome
from test_ethical_capability_design import ARGS,H,R,PROBES,run
from test_principle_conflict import P

Q=PROBES+(Probe("second-load",(0,1),False,1,"second-load-model"),)

def effects(a,b,ref):
    return (Outcome("P","loss","units",Harm(a,a,(ref+"-P",))),
            Outcome("Q","loss","units",Harm(b,b,(ref+"-Q",))))

def setup(value=6):
    parent=run(probes=Q,experiment_budget=4)
    d=next(x for x in parent["designs"] if x["mechanism"]=="TEMPORAL_SEPARATION")
    train=Observation("train",d["design_id"],"coupling",effects(value,2,"train"),True,2,("train-evidence",))
    hold=Observation("hold",d["design_id"],"second-load",effects(value,2,"hold"),True,3,("hold-evidence",))
    return parent,train,hold

def review(parent,train,hold,**kw):
    args=dict(ARGS,hypothesis_id=H,resource_model=R,probes=Q,experiment_budget=4)
    args.update(kw)
    return assess(P,expected_parent_sha256=parent["record_sha256"],
                  training=train,validation=hold,**args)

def test_method_expands_when_original_grammar_cannot_fit():
    p,t,v=setup()
    r=review(p,(t,),(v,))
    assert r["prior_revision"]["status"]=="HYPOTHESIS_SPACE_EXHAUSTED"
    assert r["status"]=="BOUNDED_METHOD_EXTENSION_SUPPORTED"
    assert r["method_comparison"]["original_hypothesis_count"]==6
    assert r["method_comparison"]["extension_hypothesis_count"]==18
    assert r["selected_training_models"]
    assert all(x.endswith(":1") for x in r["selected_training_models"])
    assert all(x["compatible"] for x in r["validation_results"])
    assert not r["method_change_installed"]

def test_holdout_cannot_retune_the_method():
    p,t,v=setup()
    a=review(p,(t,),(v,))
    b=review(p,(t,),(replace(v,outcomes=effects(11,2,"hold")),))
    assert a["selected_training_models"]==b["selected_training_models"]
    assert b["status"]=="METHOD_EXTENSION_VALIDATION_NOT_PASSED"
    assert not b["redesigns"]

def test_no_invention_when_original_fits():
    p,t,v=setup(11)
    r=review(p,(t,),(v,))
    assert r["status"]=="METHOD_EXTENSION_NOT_JUSTIFIED"
    assert not r["extended_models"]

def test_extended_grammar_can_also_fail():
    p,t,v=setup(99)
    r=review(p,(t,),(v,))
    assert r["status"]=="EXTENDED_GRAMMAR_EXHAUSTED"
    assert not r["selected_training_models"]

def test_shared_evidence_or_same_experiment_not_fresh():
    p,t,v=setup()
    r=review(p,(t,),(replace(v,evidence_refs=t.evidence_refs),))
    assert "REUSED_VALIDATION_EVIDENCE" in r["unresolved"]
    r=review(p,(t,),(replace(v,probe_id=t.probe_id),))
    assert "INVALID_OR_REUSED_VALIDATION_CASE" in r["unresolved"]

def test_new_or_missing_dimensions_not_silently_ignored():
    p,t,v=setup()
    r=review(p,(t,),(replace(v,outcomes=v.outcomes[:1]),))
    assert r["status"]=="UNKNOWN"
    assert "INVALID_OR_REUSED_VALIDATION_CASE" in r["unresolved"]

def test_parent_and_history_preserved():
    p,t,v=setup()
    before=deepcopy((p,t,v))
    r=review(p,(t,),(v,))
    assert r==review(p,(t,),(v,))
    assert (p,t,v)==before
    assert r["historical_mutation"]=="NONE"
    assert r["action_authorization"]=="NONE"
    assert r["independent_validation"]=="NOT_ESTABLISHED"
    assert r["experiment_execution"]=="NOT_PERFORMED"
    assert review(dict(p,record_sha256="wrong"),(t,),(v,))["status"]=="UNKNOWN"
