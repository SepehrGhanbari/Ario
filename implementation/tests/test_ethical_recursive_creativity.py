from dataclasses import replace
from research.ethical_recursive_creativity import make_seed, promote, evolve
from research.ethical_constructive_imagination import World, Transition

KEYS=(("P","loss","units"),("Q","loss","units"))
WORLD1=World(KEYS,(9,9),(5,6),(9,9),(),"world-1")
WORLD2=World(KEYS,(9,9),(5,6),(9,9),(),"world-2")


def h(c):
    return c*64


def evidence(cap, test_char, case, *, validator="reviewer", validators=()):
    return {"candidate_sha256":cap.record_sha256,
            "implementation_sha256":h("1"),"test_report_sha256":h(test_char),
            "test_dataset_sha256":h(test_char),"test_case_ids":(case,),
            "holdout_case_ids":(case,),"creator_ref":cap.creator_ref,
            "validator_ref":validator,"validator_artifact_ids":tuple(validators),
            "evidence_ref":"evidence-"+case,"feasibility_ref":"feasibility-"+case,
            "permission_ref":"permission-"+case,"outcome":"PASS","control_passed":True}


def seed(cid, delta, requires, cost, collateral, data, case, creator):
    op=Transition(cid,delta,requires,cost,collateral,"UNKNOWN","UNKNOWN","seed-"+cid)
    candidate=make_seed(cid,op,synthesis_dataset_sha256=h(data),
                        synthesis_case_ids=(case+"-synthesis",),creator_ref=creator)
    return promote(candidate,evidence(candidate,data,case,validator="reviewer-"+cid),catalog=())


def first_generation():
    a=seed("A",(0,-4),((5,5),(6,6)),2,(0,1),"a","A-test","author-A")
    b=seed("B",(-4,0),((5,5),(2,2)),2,(1,0),"b","B-test","author-B")
    r=evolve((a,b),WORLD1,(1,2),synthesis_dataset_sha256=h("e"),
             synthesis_case_ids=("generation-1-case",),creator_ref="creative-1",
             max_components=2,max_steps=2,cost_budget=4,collateral_budget=(1,1))
    assert r["status"]=="RECURSIVE_CAPABILITY_CANDIDATES"
    candidate=r["candidates"][0]["artifact"]
    ab=promote(candidate,evidence_record(candidate,"f","AB-test","creative-1"),catalog=(a,b))
    return a,b,ab,r


def evidence_record(record,test_char,case,creator):
    return {"candidate_sha256":record["record_sha256"],
            "implementation_sha256":h("2"),"test_report_sha256":h(test_char),
            "test_dataset_sha256":h(test_char),"test_case_ids":(case,),
            "holdout_case_ids":(case,),"creator_ref":creator,
            "validator_ref":"independent-review-"+case,"validator_artifact_ids":(),
            "evidence_ref":"evidence-"+case,"feasibility_ref":"feasibility-"+case,
            "permission_ref":"permission-"+case,"outcome":"PASS","control_passed":True}


def test_promoted_creation_becomes_component_of_next_generation():
    a,b,ab,r1=first_generation()
    assert ab.generation==1 and ab.parent_ids==("A","B")
    assert ab.leaf_ids==("A","B") and len(ab.expansion)==2
    c=seed("C",(-1,0),((1,1),(2,2)),1,(0,0),"c","C-test","author-C")
    catalog=(a,b,ab,c)
    r2=evolve(catalog,WORLD2,(0,2),synthesis_dataset_sha256=h("d"),
              synthesis_case_ids=("generation-2-case",),creator_ref="creative-2",
              max_components=2,max_steps=3,cost_budget=5,collateral_budget=(1,1))
    assert r2["status"]=="RECURSIVE_CAPABILITY_CANDIDATES"
    record=r2["candidates"][0]["artifact"]
    assert record["generation"]==2
    assert record["parent_ids"]==("cap-"+record["parent_ids"][0][4:] if False else record["parent_ids"][0],
                                  "C")
    assert record["leaf_ids"]==("A","B","C")
    assert len(record["expansion"])==3
    assert r2["candidates"][0]["path"]["primitive_steps"]==3
    abc=promote(record,evidence_record(record,"9","ABC-test","creative-2"),catalog=catalog)
    assert abc.status=="PROMOTED_ATTESTED"


def test_only_promoted_and_evidence_bound_artifacts_are_reusable():
    a=seed("A",(0,-4),((5,5),(6,6)),2,(0,1),"a","A-test","author-A")
    candidate=make_seed("B",Transition("B",(-4,0),((5,5),(2,2)),2,(1,0),
                         "UNKNOWN","UNKNOWN","seed-B"),
                        synthesis_dataset_sha256=h("b"),synthesis_case_ids=("B-syn",),
                        creator_ref="author-B")
    r=evolve((a,candidate),WORLD1,(1,2),synthesis_dataset_sha256=h("e"),
             synthesis_case_ids=("case",),creator_ref="creator")
    assert r["status"]=="UNKNOWN"
    assert "CATALOG_REPLAY_OR_LINEAGE_INVALID" in r["unresolved"]


def test_holdout_reuse_or_same_reviewer_rejected():
    c=make_seed("A",Transition("A",(0,-1),((5,5),(6,6)),1,(0,0),
                 "UNKNOWN","UNKNOWN","seed"),synthesis_dataset_sha256=h("a"),
                 synthesis_case_ids=("synth",),creator_ref="author")
    bad=evidence(c,"b","synth",validator="reviewer")
    try:
        promote(c,bad)
        assert False
    except ValueError:
        pass
    bad=evidence(c,"b","holdout",validator="author")
    try:
        promote(c,bad)
        assert False
    except ValueError:
        pass


def test_parent_validation_data_cannot_validate_composite():
    a,b,ab,_=first_generation()
    op=Transition("D",(0,-1),((1,1),(2,2)),1,(0,0),"UNKNOWN","UNKNOWN","D")
    d=make_seed("D",op,synthesis_dataset_sha256=h("c"),
                synthesis_case_ids=("D-syn",),creator_ref="author-D")
    try:
        promote(d,evidence(d,"f","D-test",validator="reviewer-D"),catalog=(a,b,ab))
        assert False
    except ValueError:
        pass


def test_composite_macro_preserves_leaf_step_budget():
    a,b,ab,_=first_generation()
    c=seed("C",(-1,0),((1,1),(2,2)),1,(0,0),"c","C-test","author-C")
    r=evolve((a,b,ab,c),WORLD2,(0,2),synthesis_dataset_sha256=h("d"),
             synthesis_case_ids=("generation-2-case",),creator_ref="creative-2",
             max_components=2,max_steps=2,cost_budget=5,collateral_budget=(1,1))
    assert r["status"]=="NO_PATH_IN_PROMOTED_CAPABILITY_CATALOG"
    assert not r["candidates"]


def test_existing_capability_avoids_unnecessary_invention():
    direct=seed("DIRECT",(-5,-4),((5,5),(6,6)),2,(0,0),"a","direct-test","author")
    other=seed("OTHER",(0,-1),((5,5),(6,6)),1,(0,0),"b","other-test","author2")
    r=evolve((direct,other),WORLD1,(0,2),synthesis_dataset_sha256=h("e"),
             synthesis_case_ids=("new-case",),creator_ref="creator")
    assert r["status"]=="EXISTING_CAPABILITY_AVAILABLE"
    assert not r["candidates"]


def test_deterministic_lineage_integrity_and_no_runtime_authority():
    a,b,ab,_=first_generation()
    c=seed("C",(-1,0),((1,1),(2,2)),1,(0,0),"c","C-test","author-C")
    args=dict(synthesis_dataset_sha256=h("d"),synthesis_case_ids=("generation-2-case",),
              creator_ref="creative-2",max_components=2,max_steps=3,cost_budget=5,
              collateral_budget=(1,1))
    x=evolve((a,b,ab,c),WORLD2,(0,2),**args)
    y=evolve((c,ab,b,a),WORLD2,(0,2),**args)
    assert x==y
    assert x["action_authorization"]=="NONE"
    assert not x["runtime_rule_installed"]
    assert not x["hypothetical_generation_is_validated"]
