from dataclasses import replace
from copy import deepcopy
from research.ethical_primitive_invention import assess
from research.ethical_capability_composition import assess as compose
from research.ethical_future_capability import assess as future
from research.ethical_constructive_imagination import assess as imagine
from test_ethical_capability_composition import P, ARGS2, FIRST, SECOND, DEST

PARTIAL = replace(SECOND,target=replace(SECOND.target,delta=(-1,0)))


def run(fragments=(FIRST,PARTIAL),digest=None,**kw):
    args=dict(ARGS2,max_steps=4,cost_budget=5)
    args.update(kw)
    p=imagine(P,**args)
    f=future(P,expected_imagination_sha256=p["record_sha256"],**args)
    gap=next(x for x in f["candidates"] if x["prefix"]==["prepare"] and x["goal"]==[1,2])
    common=dict(expected_future_sha256=f["record_sha256"],candidate_id=gap["candidate_id"],
                expected_imagination_sha256=p["record_sha256"],**args)
    c=compose(P,fragments,**common)
    return assess(P,fragments,expected_composition_sha256=c["record_sha256"]
                  if digest is None else digest,**common)


def test_infers_residual_component_after_known_fragments():
    r=run()
    assert r["status"]=="MISSING_PRIMITIVE_CONTRACTS_PROPOSED"
    x=next(x for x in r["primitives"] if x["prefix"]==["z-first","a-second"]
           and x["primitive"]["post_state"]==[1,2])
    assert x["primitive"]["pre_state"]==[2,2]
    assert x["primitive"]["effect"]==[-1,0]
    assert x["conditional_trace"]==[[5,6],[5,2],[3,2],[2,2],[1,2]]
    assert x["without_primitive"]["result"]=="POST_STATE_MISMATCH"
    assert x["primitive_id"] in r["minimal_primitive_ids"]
    assert x["primitive"]["max_cost"]==1
    assert x["primitive"]["max_collateral"]==[0,0]


def test_no_invention_when_existing_pair_solves_problem():
    assert run((FIRST,SECOND))["status"]=="EXISTING_COMPOSITION_AVAILABLE"


def test_longer_known_composition_prevents_unnecessary_invention():
    repeat=replace(PARTIAL,target=replace(PARTIAL.target,requires=((2,3),(2,2)),
                   cost=1,collateral=(0,0)))
    r=run((FIRST,repeat))
    assert r["status"]=="LONGER_OR_SIMPLER_KNOWN_COMPOSITION_AVAILABLE"
    assert any(x["actions"]==["z-first","a-second","a-second"] for x in r["known_paths"])
    assert not r["primitives"]


def test_step_limit_does_not_hide_new_primitive_as_macro():
    r=run(max_steps=2)
    assert not r["primitives"]
    assert r["status"]=="NO_SINGLE_PRIMITIVE_WITH_KNOWN_FRAGMENT_IN_BOUNDED_GRAMMAR"


def test_known_excluded_primitive_edge_is_not_reintroduced():
    blocked=replace(PARTIAL.target,action_id="blocked",delta=(-1,0),
                    requires=((2,2),(2,2)),permission="NO")
    r=run(world=replace(DEST,transitions=DEST.transitions+(blocked,)))
    assert not any(x["primitive"]["pre_state"]==[2,2]
                   and x["primitive"]["post_state"]==[1,2] for x in r["primitives"])


def test_no_whole_contract_renaming_or_assumed_feasibility():
    r=run()
    assert all(x["prefix"] or x["suffix"] for x in r["primitives"])
    assert all(x["primitive"]["implementation"]=="NOT_DESIGNED"
               and x["primitive"]["feasibility"]=="UNKNOWN" for x in r["primitives"])
    assert r["actual_primitive_exists"]=="NOT_ESTABLISHED"
    assert r["action_authorization"]=="NONE"


def test_deterministic_parent_binding_and_no_mutation():
    before=deepcopy((FIRST,PARTIAL))
    r=run()
    assert r==run((PARTIAL,FIRST))
    assert before==(FIRST,PARTIAL)
    assert run(digest="wrong")["status"]=="UNKNOWN"
