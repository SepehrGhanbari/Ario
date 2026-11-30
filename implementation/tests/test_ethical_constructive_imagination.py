from dataclasses import replace
from copy import deepcopy
from research.ethical_constructive_imagination import World, Transition, assess
from test_principle_conflict import P, F, A, B, run as conflict_run

ARGS = dict(scope="S", features=F, decision_ref="decision", horizon_ref="day",
            primary_options=(A,B), coverage_complete=True)
DIGEST = conflict_run()["record_sha256"]
KEYS = (("P","loss","units"),("Q","loss","units"))
PREP = Transition("prepare",(0,-4),((0,9),(4,9)),2,(0,1),"YES","YES","prep-model")
FINISH = Transition("finish",(-4,0),((4,9),(0,2)),2,(1,0),"YES","YES","finish-model")
IDEA = Transition("invent",(-4,-4),((4,9),(4,9)),1,(0,0),"UNKNOWN","UNKNOWN","idea-model")
WORLD = World(KEYS,(9,9),(5,6),(9,9),(PREP,FINISH),"world-model")


def run(world=WORLD, **kw):
    args = dict(conflict_inputs=ARGS, expected_conflict_sha256=DIGEST,
                world=world,max_steps=3,cost_budget=4,collateral_budget=(1,1))
    args.update(kw)
    return assess(P,**args)


def test_invents_goal_and_multistep_path_backwards_then_replays():
    r = run()
    assert r["status"] == "MODEL_COMPATIBLE_FUTURE_PATHS"
    assert [1,2] in r["imagined_goals"]
    assert r["direct_path_count"] == 0
    p = r["paths"][0]
    assert p["actions"] == ["prepare","finish"]
    assert p["backward_states"] == [[1,2],[5,2],[5,6]]
    assert p["forward_states"] == [[5,6],[5,2],[1,2]]
    assert p["collateral"] == [1,1]


def test_goal_cannot_override_intermediate_constraints_or_budgets():
    assert not run(max_steps=1)["paths"]
    assert not run(cost_budget=3)["paths"]
    assert not run(collateral_budget=(0,1))["paths"]
    bad = replace(PREP, delta=(5,-4))
    assert not run(replace(WORLD,transitions=(bad,FINISH)))["paths"]


def test_imagined_capability_keeps_unknown_dependencies():
    r = run(replace(WORLD,transitions=(IDEA,)))
    assert r["status"] == "CONDITIONAL_FUTURE_PATHS"
    assert r["paths"][0]["unresolved_dependencies"][0]["permission"] == "UNKNOWN"
    r = run(replace(WORLD,transitions=(PREP,FINISH,IDEA)))
    assert len(r["pareto_path_ids"]) == 2
    assert r["direct_path_count"] == 1


def test_prohibited_or_infeasible_transition_never_used():
    for a in (replace(IDEA,permission="NO"),replace(IDEA,feasibility="NO")):
        r = run(replace(WORLD,transitions=(a,)))
        assert r["status"] == "NO_PATH_WITHIN_DECLARED_MODEL_AND_BUDGETS"
        assert not r["paths"]


def test_already_at_goal_does_not_invent_work():
    r = run(replace(WORLD,initial=(1,2)))
    assert any(not x["actions"] and x["goal"] == [1,2] for x in r["paths"])


def test_invalid_world_or_replay_is_unknown_not_impossibility():
    assert run(expected_conflict_sha256="wrong")["status"] == "UNKNOWN"
    assert run(replace(WORLD,interests=tuple(reversed(KEYS))))["status"] == "UNKNOWN"
    assert run(replace(WORLD,transitions=(replace(PREP,cost=True),)))["status"] == "UNKNOWN"


def test_deterministic_and_no_authorization_or_history_mutation():
    before=deepcopy(WORLD)
    r=run()
    assert r==run()
    assert WORLD==before
    assert not r["actual_goal_achieved"]
    assert not r["runtime_rule_installed"]
    assert r["action_authorization"]=="NONE"
