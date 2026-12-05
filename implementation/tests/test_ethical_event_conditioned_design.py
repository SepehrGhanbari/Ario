from dataclasses import replace
from research.ethical_event_conditioned_design import assess, dispatch
from research.ethical_compositional_intuition import assess as compose
from research.ethical_capability_design import Probe
from test_ethical_compositional_intuition import A, B, LOAD, COUPLING
from test_ethical_relational_intuition import T, target_inputs
from test_principle_conflict import P

JOINT = Probe("joint", (1, 0), True, 1, "joint-target")


def run(probes=(LOAD, COUPLING, JOINT), observe=True, resource=None, digest=None):
    inputs = target_inputs(resource=resource, probes=probes)
    p = compose((A, B), P, target_inputs=inputs, target_structure=T)
    return assess((A, B), P, target_inputs=inputs, target_structure=T,
                  expected_composition_sha256=p["record_sha256"] if digest is None else digest,
                  observe_isolation=observe)


def test_event_policy_repairs_joint_collision_and_reuses_channel_when_complete():
    r = run()
    assert r["status"] == "EVENT_POLICY_COMPATIBLE_IN_TARGET_MODEL"
    p = r["policies"][0]
    rows = {x["context"]: x for x in p["checks"]}
    assert rows["NOMINAL"]["simulation"]["starts"] == [0, 2]
    assert rows["NOMINAL"]["simulation"]["channels"] == 1
    assert rows["load"]["simulation"]["starts"] == [0, 2]
    assert rows["load"]["simulation"]["channels"] == 2
    assert rows["joint"]["simulation"]["starts"] == [0, 3]
    assert rows["joint"]["simulation"]["channels"] == 1
    assert rows["joint"]["events"][2]["decision"] == "WAIT"
    assert all(x["model_bounds_met"] for x in rows.values())


def test_missing_isolation_observation_does_not_invent_independence():
    r = run(observe=False)
    assert r["status"] == "EVENT_POLICY_COMPATIBLE_IN_TARGET_MODEL"
    assert all(x["simulation"]["channels"] == 1 for x in r["policies"][0]["checks"])


def test_fixed_comparator_not_suppressed():
    r = run()
    assert r["static_comparator"]
    assert any(x["starts"] == [0, 3] and x["lanes"] == [0, 0]
               for x in r["static_comparator"])
    assert all(all(c["model_bounds_met"] for c in s["checks"])
               for s in r["static_comparator"])


def test_no_repair_without_collision_counterexample():
    assert run(probes=(LOAD, COUPLING))["status"] == "NO_COLLISION_COUNTEREXAMPLE_TO_REVISE"


def test_resource_budget_still_refutes_policy():
    rm = replace(target_inputs()["resource_model"], max_makespan=3)
    r = run(resource=rm)
    assert r["status"] == "EVENT_POLICY_NOT_SUPPORTED"
    assert not r["static_comparator"]
    assert any(not x["model_bounds_met"] for x in r["policies"][0]["checks"])


def test_dispatch_never_uses_future_duration():
    assert dispatch(released=False, predecessor_completed=True, isolation_observed=True) == "WAIT"
    assert dispatch(released=True, predecessor_completed=False, isolation_observed=None) == "WAIT"
    assert dispatch(released=True, predecessor_completed=False, isolation_observed=True) == "ISOLATED_RESOURCE"
    assert dispatch(released=True, predecessor_completed=True, isolation_observed=None) == "SHARED_RESOURCE"


def test_replay_and_determinism_no_authority():
    assert run(digest="wrong")["status"] == "UNKNOWN"
    r = run()
    assert r == run()
    assert r["action_authorization"] == "NONE"
    assert not r["runtime_rule_installed"]
