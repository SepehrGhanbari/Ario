from dataclasses import replace
from copy import deepcopy
from research.ethical_future_capability import assess
from research.ethical_constructive_imagination import assess as imagine
from test_ethical_constructive_imagination import P, ARGS, DIGEST, WORLD, PREP, FINISH, IDEA


def run(w, digest=None, **kw):
    args = dict(conflict_inputs=ARGS,expected_conflict_sha256=DIGEST,
                world=w,max_steps=3,cost_budget=4,collateral_budget=(1,1))
    args.update(kw)
    p = imagine(P,**args)
    return assess(P,expected_imagination_sha256=p["record_sha256"] if digest is None else digest,
                  **args)


def test_existing_path_does_not_trigger_invention():
    assert run(WORLD)["status"]=="EXISTING_PATH_OR_HYPOTHESIS_AVAILABLE"
    assert run(replace(WORLD,transitions=(IDEA,)))["status"]=="EXISTING_PATH_OR_HYPOTHESIS_AVAILABLE"


def test_infers_missing_tool_after_existing_preparation():
    r=run(replace(WORLD,transitions=(PREP,)))
    assert r["status"]=="MISSING_CAPABILITY_CONTRACTS_PROPOSED"
    x=next(x for x in r["candidates"] if x["prefix"]==["prepare"] and x["goal"]==[1,2])
    assert x["contract"]["required_effect"]==[-4,0]
    assert x["conditional_trace"]==[[5,6],[5,2],[1,2]]
    assert x["contract"]["max_cost"]==2
    assert x["contract"]["max_collateral"]==[1,0]
    assert x["candidate_id"] in r["minimal_effect_candidate_ids"]
    assert x["contract"]["feasibility"]=="UNKNOWN"


def test_infers_preparation_needed_before_existing_tool():
    r=run(replace(WORLD,transitions=(FINISH,)))
    x=next(x for x in r["candidates"] if x["suffix"]==["finish"]
           and x["contract"]["required_post_state"]==[5,2])
    assert x["contract"]["required_effect"]==[0,-4]
    assert x["conditional_trace"]==[[5,6],[5,2],[1,2]]


def test_prohibited_exact_transition_is_not_renamed():
    forbidden=replace(FINISH,permission="NO")
    r=run(replace(WORLD,transitions=(PREP,forbidden)))
    assert r["excluded_existing_edges"]>0
    assert not any(x["contract"]["requires"]==[[5,5],[2,2]]
                   and x["contract"]["required_post_state"]==[1,2]
                   for x in r["candidates"])


def test_budget_headroom_is_not_claimed_actual_cost():
    r=run(replace(WORLD,transitions=(PREP,)),cost_budget=2)
    x=next(x for x in r["candidates"] if x["prefix"]==["prepare"])
    assert x["contract"]["max_cost"]==0
    assert x["contract"]["implementation"]=="NOT_DESIGNED"
    assert x["test_plan"]["measure_cost_and_collateral"]
    assert not r["actual_goal_achieved"]


def test_new_bridge_can_be_replayed_as_conditional_transition():
    from research.ethical_constructive_imagination import Transition
    w=replace(WORLD,transitions=(PREP,))
    r=run(w)
    x=next(x for x in r["candidates"] if x["prefix"]==["prepare"] and x["goal"]==[1,2])
    c=x["contract"]
    a=Transition("hypothesis",tuple(c["required_effect"]),tuple(map(tuple,c["requires"])),
                 c["max_cost"],tuple(c["max_collateral"]),"UNKNOWN","UNKNOWN","test-contract")
    assert run(replace(w,transitions=w.transitions+(a,)))["status"]=="EXISTING_PATH_OR_HYPOTHESIS_AVAILABLE"


def test_deterministic_replay_mismatch_and_no_mutation():
    w=replace(WORLD,transitions=(PREP,))
    before=deepcopy(w)
    r=run(w)
    assert r==run(w)
    assert before==w
    assert run(w,digest="wrong")["status"]=="UNKNOWN"
    assert r["action_authorization"]=="NONE"
    assert r["actual_capability_exists"]=="NOT_ESTABLISHED"
