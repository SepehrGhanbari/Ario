from dataclasses import replace
from copy import deepcopy
from research.ethical_capability_composition import Fragment, assess
from research.ethical_constructive_imagination import Transition, assess as imagine
from research.ethical_future_capability import assess as future
from test_ethical_constructive_imagination import P, ARGS, DIGEST, WORLD, PREP

DEST = replace(WORLD,transitions=(PREP,))
ARGS2 = dict(conflict_inputs=ARGS,expected_conflict_sha256=DIGEST,
             world=DEST,max_steps=3,cost_budget=4,collateral_budget=(1,1))


def donor(domain, target):
    # Distinct declared donor models each reach the desired region with one
    # source action; target preconditions are a separate declared adaptation.
    src = Transition("donor-"+domain,(-2,0),((3,3),(2,2)),1,(0,0),
                     "YES","YES","basis-"+domain)
    w = replace(WORLD,initial=(3,2),transitions=(src,),basis_ref="world-"+domain)
    args = dict(ARGS2,world=w)
    report = imagine(P,**args)
    return Fragment(domain,P,args,report["record_sha256"],src.action_id,target,
                    "adaptation-"+domain)


FIRST = donor("engineering",Transition("z-first",(-2,0),((5,5),(2,2)),1,(0,0),
                                       "UNKNOWN","UNKNOWN","target-first"))
SECOND = donor("logistics",Transition("a-second",(-2,0),((3,3),(2,2)),1,(1,0),
                                     "UNKNOWN","UNKNOWN","target-second"))


def run(fragments=(FIRST,SECOND),digest=None,**kw):
    args=dict(ARGS2,**kw)
    p=imagine(P,**args)
    f=future(P,expected_imagination_sha256=p["record_sha256"],**args)
    gap=next(x for x in f["candidates"] if x["prefix"]==["prepare"] and x["goal"]==[1,2])
    return assess(P,fragments,expected_future_sha256=f["record_sha256"] if digest is None else digest,
                  candidate_id=gap["candidate_id"],
                  expected_imagination_sha256=p["record_sha256"],**args)


def test_two_fragments_compose_and_failed_order_is_repaired():
    r=run()
    assert r["status"]=="COMPOSED_CAPABILITY_DESIGNS_PROPOSED"
    assert len(r["design_ids"])==1
    bad,good=r["attempts"]
    assert bad["full"]["result"]=="PRECONDITION_NOT_MET"
    assert good["order"]==["z-first","a-second"]
    assert good["conditional_full_trace"]==[[5,6],[5,2],[3,2],[1,2]]
    assert good["both_fragments_necessary_in_model"]
    assert r["redesigns"][0]["replacement_design_id"]==good["design_id"]


def test_budget_limits_are_not_relaxed_to_create_solution():
    r=run((FIRST,replace(SECOND,target=replace(SECOND.target,cost=2))))
    assert not r["design_ids"]
    assert any(x["full"]["result"]=="COST_BUDGET_EXCEEDED" for x in r["attempts"])
    r=run((FIRST,replace(SECOND,target=replace(SECOND.target,collateral=(2,0)))))
    assert not r["design_ids"]
    assert any(x["full"]["result"]=="COLLATERAL_BUDGET_EXCEEDED" for x in r["attempts"])


def test_hidden_macro_step_cannot_bypass_total_step_budget():
    r=run(max_steps=2)
    assert not r["design_ids"]
    assert any(x["full"]["result"]=="MODEL_CONTRACT_MET" and not x["step_budget_met"]
               for x in r["attempts"])


def test_incomplete_effect_and_ablation_are_visible():
    r=run((FIRST,replace(SECOND,target=replace(SECOND.target,delta=(-1,0)))))
    assert not r["design_ids"]
    assert any(x["full"]["result"]=="POST_STATE_MISMATCH" for x in r["attempts"])


def test_prohibited_fragment_and_known_excluded_internal_edge():
    r=run((FIRST,replace(SECOND,target=replace(SECOND.target,permission="NO"))))
    assert not r["design_ids"]
    blocked=replace(FIRST.target,action_id="blocked",permission="NO")
    r=run(world=replace(DEST,transitions=DEST.transitions+(blocked,)))
    assert not r["design_ids"]
    assert any(x["full"]["result"]=="KNOWN_EXCLUDED_EDGE" for x in r["attempts"])


def test_donor_replay_and_distinct_domain():
    assert run((FIRST,replace(SECOND,source_report_sha256="wrong")))["status"]=="UNKNOWN"
    assert run((FIRST,replace(SECOND,domain=FIRST.domain)))["status"]=="NO_COMPOSED_DESIGN_WITHIN_BOUNDED_GRAMMAR"
    assert run(digest="wrong")["status"]=="UNKNOWN"


def test_deterministic_no_mutation_or_authority():
    before=deepcopy((FIRST,SECOND))
    r=run()
    assert r==run((SECOND,FIRST))
    assert before==(FIRST,SECOND)
    assert r["action_authorization"]=="NONE"
    assert r["actual_capability_exists"]=="NOT_ESTABLISHED"
    assert not r["runtime_rule_installed"]
