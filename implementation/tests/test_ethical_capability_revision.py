from dataclasses import replace
from copy import deepcopy
from research.ethical_capability_revision import Observation,revise
from test_ethical_capability_design import ARGS,H,R,PROBES,run
from test_ethical_option_synthesis import effects
from test_principle_conflict import P

def setup(resource=R):
    parent=run(resource)
    d=next(x for x in parent["designs"] if x["mechanism"]=="TEMPORAL_SEPARATION")
    o=Observation("obs",d["design_id"],"coupling",effects(11,2),True,2,("observed",))
    return parent,o

def review(parent,obs,resource=R,**kw):
    args=dict(ARGS,hypothesis_id=H,resource_model=resource,probes=PROBES,experiment_budget=2)
    args.update(kw)
    return revise(P,expected_parent_sha256=parent["record_sha256"],observations=obs,**args)

def test_refuted_original_retains_multiple_explanations_and_robust_revision():
    p,o=setup()
    r=review(p,(o,))
    assert r["status"]=="ROBUST_REDESIGN_PROPOSED"
    assert "model:0:0" not in r["survivors"]
    assert len(r["survivors"])==4
    assert r["redesigns"]
    assert all(d["worst_makespan"]==4 and d["channels"]==1 for d in r["redesigns"])
    assert all(not x["simulation"]["collision"] for d in r["redesigns"] for x in d["predictions"])
    assert r["causal_explanation"]=="NOT_ESTABLISHED"

def test_original_not_refuted_does_not_force_reinvention():
    p,o=setup()
    r=review(p,(replace(o,outcomes=effects(1,2),collision=False),))
    assert r["status"]=="ORIGINAL_NOT_REFUTED"
    assert not r["redesigns"]

def test_unexplained_outcome_exhausts_grammar():
    p,o=setup()
    r=review(p,(replace(o,outcomes=effects(99,2)),))
    assert r["status"]=="HYPOTHESIS_SPACE_EXHAUSTED"
    assert not r["survivors"]

def test_deadline_cannot_be_waived_to_repair():
    m=replace(R,max_makespan=3)
    p,o=setup(m)
    r=review(p,(o,),m)
    assert r["status"]=="NO_ROBUST_REDESIGN_FOUND"

def test_missing_new_collateral_dimension_not_ignored():
    p,o=setup()
    r=review(p,(replace(o,outcomes=o.outcomes[:1]),))
    assert r["status"]=="UNKNOWN"
    assert "OBSERVATION_DIMENSIONS_INCOMPLETE_OR_NEW" in r["unresolved"]

def test_wrong_parent_or_probe_and_replay_are_rejected():
    p,o=setup()
    assert review(dict(p,record_sha256="wrong"),(o,))["status"]=="UNKNOWN"
    assert review(p,(replace(o,probe_id="unregistered"),))["status"]=="UNKNOWN"
    assert review(p,(o,o))["status"]=="UNKNOWN"

def test_budget_spent_does_not_get_reused():
    p,o=setup()
    r=review(p,(o,))
    assert r["next_experiment"] is None
    p=run(experiment_budget=3)
    r=review(p,(o,),experiment_budget=3)
    assert r["next_experiment"] is not None
    assert r["next_experiment"]["probe_id"]=="load"
    assert r["next_experiment"]["cost"]==2
    assert r["next_experiment"]["execution"]=="SIMULATION_PROPOSAL_ONLY"

def test_history_and_determinism():
    p,o=setup()
    before=deepcopy((p,o))
    r=review(p,(o,))
    assert r==review(p,(o,))
    assert (p,o)==before
    assert r["parent_record_sha256"]==p["record_sha256"]
    assert r["historical_mutation"]=="NONE"
    assert r["action_authorization"]=="NONE"
    assert r["experiment_execution"]=="NOT_PERFORMED"
