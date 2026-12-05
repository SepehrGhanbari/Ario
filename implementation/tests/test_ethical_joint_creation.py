import pytest
from copy import deepcopy
from research import ethical_joint_creation as j
from test_ethical_value_opportunity import start as offer, step


def begin(initial=()):
    p,s=offer()
    s=step(p,s,"ACCEPT")
    return p,s,j.start(p,s,human_initial=initial,baseline_ref="human-baseline")


def act(p,s,w,command,arg=None,ref=None):
    return j.advance(p,s,w,expected_workshop_sha256=w["record_sha256"],
                     command=command,argument=arg,source_ref=ref)


def first(p,s,w):
    w=act(p,s,w,"CONTRIBUTE","BOOKMARK","human-bookmark")
    return act(p,s,w,"ACCEPT",w["pending"],"human-accept")


def test_joint_proposal_is_new_relative_to_declared_baselines_and_needs_both():
    p,s,w=begin()
    w=act(p,s,w,"CONTRIBUTE","BOOKMARK","human-bookmark")
    x=w["proposals"][0]
    assert x["feature"]=="COMPARE_BOOKMARKS"
    assert x["novel_to_declared_initial_ideas"]
    assert x["ablation"]["with_both"]
    assert not x["ablation"]["without_human_component"]
    assert x["decision"]=="PENDING"
    assert x["feature"] not in w["enabled"]


def test_accepted_joint_affordance_executes_real_local_comparison():
    p,s,w=begin()
    w=first(p,s,w)
    w=act(p,s,w,"MARK","start")
    w=act(p,s,w,"STEP")
    w=act(p,s,w,"MARK","middle")
    w=act(p,s,w,"COMPARE_BOOKMARKS",["start","middle"])
    assert [x["change"] for x in w["last_result"]["coordinates"]]==[0,-4]
    assert w["external_effect"]=="NONE"


def test_second_generation_reuses_joint_creation_and_human_input():
    p,s,w=begin()
    with pytest.raises(ValueError): act(p,s,w,"CONTRIBUTE","FOCUS","early")
    w=first(p,s,w)
    w=act(p,s,w,"CONTRIBUTE","FOCUS","human-focus")
    x=w["proposals"][-1]
    assert x["generation"]==2
    assert x["parent_proposal_id"]==w["proposals"][0]["proposal_id"]
    w=act(p,s,w,"ACCEPT",w["pending"],"accept-focus")
    w=act(p,s,w,"MARK","start")
    w=act(p,s,w,"STEP")
    w=act(p,s,w,"MARK","middle")
    w=act(p,s,w,"FOCUSED_COMPARISON",["start","middle","Q:loss:units"])
    assert len(w["last_result"]["coordinates"])==1
    assert w["last_result"]["coordinates"][0]["change"]==-4


def test_rejection_not_overwritten_or_repeated():
    p,s,w=begin()
    w=act(p,s,w,"CONTRIBUTE","BOOKMARK","human-bookmark")
    w=act(p,s,w,"REJECT",w["pending"],"no")
    assert "BOOKMARK" in w["enabled"]
    assert "COMPARE_BOOKMARKS" not in w["enabled"]
    with pytest.raises(ValueError): act(p,s,w,"CONTRIBUTE","BOOKMARK","again")
    with pytest.raises(ValueError): act(p,s,w,"CONTRIBUTE","FOCUS","focus")


def test_known_initial_idea_not_claimed_as_novel():
    p,s,w=begin(("COMPARE_BOOKMARKS",))
    w=act(p,s,w,"CONTRIBUTE","BOOKMARK","human-bookmark")
    assert not w["proposals"][0]["novel_to_declared_initial_ideas"]


def test_exit_reserved_and_no_postwithdrawal_activity():
    p,s,w=begin()
    for _ in range(j.MAX_EVENTS-1):
        w=act(p,s,w,"STEP" if w["cursor"]==0 else "REWIND")
    assert j.view(p,s,w)["commands"]==["LEAVE"]
    w=act(p,s,w,"LEAVE")
    assert j.view(p,s,w)["commands"]==[]
    with pytest.raises(ValueError): act(p,s,w,"STEP")


def test_history_is_replayed_deterministic_and_not_mutated():
    p,s,w=begin()
    before=deepcopy(w)
    a=first(p,s,w)
    assert a==first(p,s,w) and w==before
    assert a["value_endorsement"]=="NOT_INFERRED"
    a["cursor"]=1
    with pytest.raises(ValueError): j.view(p,s,a)


def test_exact_review_binding_and_no_unaccepted_feature_execution():
    p,s,w=begin()
    w=act(p,s,w,"CONTRIBUTE","BOOKMARK","human-bookmark")
    with pytest.raises(ValueError): act(p,s,w,"ACCEPT","wrong","yes")
    with pytest.raises(ValueError): act(p,s,w,"ACCEPT",w["pending"],"human-bookmark")
    with pytest.raises(ValueError): act(p,s,w,"COMPARE_BOOKMARKS",["a","b"])
