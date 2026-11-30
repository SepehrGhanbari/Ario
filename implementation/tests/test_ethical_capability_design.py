from dataclasses import replace
from research.ethical_capability_design import ResourceModel, Probe, assess
from research.ethical_reframing import assess as reframe
from test_ethical_reframing import blocked_model
from test_ethical_option_synthesis import PA,PB,effects
from test_principle_conflict import P,F,A,B

M=blocked_model()
ARGS=dict(scope="S",features=F,decision_ref="decision",horizon_ref="day",
          primary_options=(A,B),primary_assignments=(PA,PB),model=M,coverage_complete=True)
H=reframe(P,**ARGS)["capability_hypotheses"][0]["hypothesis_id"]
R=ResourceModel(("x","y"),(1,1),4,2,effects(0,0),effects(0,0),"declared-contention-model")
PROBES=(Probe("load",(1,0),False,2,"load-model"),
        Probe("coupling",(0,0),True,1,"coupling-model"))


def run(resource=R,**kw):
    args=dict(ARGS,hypothesis_id=H,resource_model=resource,probes=PROBES,experiment_budget=2)
    args.update(kw)
    return assess(P,**args)


def test_generates_multiple_mechanisms_from_gap_not_supplied_options():
    r=run()
    assert r["status"]=="MODEL_DERIVED_DESIGNS"
    assert {d["mechanism"] for d in r["designs"]}=={
        "TEMPORAL_SEPARATION","SPATIAL_ISOLATION","HYBRID_ISOLATION_AND_SEPARATION"}
    assert r["enumerated_schedules"]>len(r["designs"])
    assert all(not d["nominal"]["collision"] for d in r["designs"])
    assert all([x["harm"]["upper"] for x in d["nominal"]["outcomes"]]==[1,2] for d in r["designs"])
    assert r["baseline_simulation"]["collision"]


def test_cost_tradeoff_is_not_aggregated():
    r=run()
    d={x["mechanism"]:x["nominal"] for x in r["designs"]}
    assert (d["TEMPORAL_SEPARATION"]["makespan"],d["TEMPORAL_SEPARATION"]["channels"])==(2,1)
    assert (d["SPATIAL_ISOLATION"]["makespan"],d["SPATIAL_ISOLATION"]["channels"])==(1,2)


def test_discriminating_probe_selected_from_simulated_predictions():
    r=run()
    assert r["selected_experiment"]["probe_id"]=="coupling"
    assert len(r["selected_experiment"]["separated_pairs"])==2
    assert r["selected_experiment"]["execution"]=="NOT_AUTHORIZED"
    assert r["next_review"]=="TEST_COMPETING_MECHANISMS"


def test_harm_from_delay_or_channels_rejects_mechanism():
    r=run(replace(R,delay_harm=effects(1,0)))
    assert {d["mechanism"] for d in r["designs"]}=={"SPATIAL_ISOLATION"}
    assert r["rejected_counts"]["HARM_BUDGET"]>0
    r=run(replace(R,channel_harm=effects(0,1)))
    assert {d["mechanism"] for d in r["designs"]}=={"TEMPORAL_SEPARATION"}


def test_resource_budget_can_preclude_all_designs():
    r=run(replace(R,max_channels=1,max_makespan=1))
    assert r["status"]=="NO_MODEL_DERIVED_DESIGN"


def test_no_experiment_without_budget_or_distinction():
    assert run(experiment_budget=0)["selected_experiment"] is None
    assert run(replace(R,max_channels=1))["selected_experiment"] is None


def test_probe_resource_budget_is_not_ignored():
    # Both nominal designs fit, but load probe extends one beyond deadline.
    r=run(replace(R,max_makespan=2),probes=(Probe("both-load",(1,1),False,2,"load-model"),))
    assert r["selected_experiment"] is None


def test_invalid_mapping_or_hypothesis_cannot_generate_designs():
    assert run(replace(R,task_factors=("x","other")))["status"]=="UNKNOWN"
    assert run(hypothesis_id="wrong")["status"]=="UNKNOWN"
    assert run(replace(R,delay_harm=effects(0,0)[:1]))["status"]=="UNKNOWN"


def test_no_authority_and_deterministic():
    r=run()
    assert r==run()
    assert r["action_authorization"]=="NONE"
    assert r["empirical_effect"]=="NOT_ESTABLISHED"
    assert r["experiment_execution"]=="NOT_PERFORMED"
    assert all(d["permission"]=="UNKNOWN" for d in r["designs"])
