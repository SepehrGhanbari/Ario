from copy import deepcopy
from dataclasses import replace
import pytest
from research import ethical_value_opportunity as v
from research import ethical_constructive_imagination as im
from test_ethical_constructive_imagination import P,ARGS,DIGEST,WORLD,IDEA


def design(world=WORLD,inventory=(),digest=None):
    args=dict(conflict_inputs=ARGS,expected_conflict_sha256=DIGEST,world=world,
              max_steps=3,cost_budget=4,collateral_budget=(1,1))
    p=im.assess(P,**args)
    return v.design(P,expected_imagination_sha256=p["record_sha256"] if digest is None else digest,
                    inventory=inventory,**args)


def start():
    p=design()
    s=v.start(p,expected_plan_sha256=p["record_sha256"],
              opportunity_id=p["opportunities"][0]["opportunity_id"],session_id="session")
    return p,s


def step(p,s,command,**kw):
    return v.advance(p,s,expected_session_sha256=s["record_sha256"],command=command,**kw)


def test_generates_optional_experience_from_replayed_route():
    p,s=start()
    assert p["status"]=="OPTIONAL_EXPERIENCE_PROTOTYPES_AVAILABLE"
    assert p["opportunities"][0]["states"]==[[5,6],[5,2],[1,2]]
    assert v.view(p,s)["commands"]==["ACCEPT","DECLINE","LEAVE"]
    assert p["value_created"]=="NOT_ESTABLISHED"


def test_real_local_prototype_steps_rewinds_and_compares_without_side_effect():
    p,s=start()
    before=deepcopy(s)
    with pytest.raises(ValueError): step(p,s,"STEP")
    s1=step(p,s,"ACCEPT")
    s2=step(p,s1,"STEP")
    assert v.view(p,s2)["simulation"]["current"]==[5,2]
    s3=step(p,s2,"COMPARE")
    assert v.view(p,s3)["simulation"]["current"]==[5,2]
    s4=step(p,s3,"REWIND")
    assert v.view(p,s4)["simulation"]["current"]==[5,6]
    assert s==before and s4["external_effect"]=="NONE_SIMULATED_ONLY"


def test_decline_and_withdrawal_are_terminal_and_not_negative_value_labels():
    p,s=start()
    d=step(p,s,"DECLINE")
    assert v.view(p,d)["commands"]==[]
    assert v.learning_record(p,d)["learning_status"]=="NO_DECLARATION"
    with pytest.raises(ValueError): step(p,d,"ACCEPT")
    w=step(p,step(p,s,"ACCEPT"),"LEAVE")
    assert v.view(p,w)["feedback_question"] is None
    with pytest.raises(ValueError): step(p,w,"FEEDBACK",statement="yes",source_ref="ref")


def test_feedback_is_optional_and_preserves_own_words_without_adoption():
    p,s=start()
    f=step(p,step(p,s,"ACCEPT"),"FINISH")
    assert v.view(p,f)["commands"]==["FEEDBACK","SKIP_FEEDBACK","LEAVE"]
    assert v.learning_record(p,step(p,f,"SKIP_FEEDBACK"))["feedback"] is None
    c=step(p,f,"FEEDBACK",statement="I found nothing useful.",source_ref="participant-statement")
    r=v.learning_record(p,c)
    assert r["feedback"]["statement"]=="I found nothing useful."
    assert r["new_value_origin"]=="UNKNOWN"
    assert r["normative_authority"]=="NONE"


def test_existing_bundle_and_conditional_path_do_not_trigger_new_experience():
    item=v.ExistingExperience("known",v.AFFORDANCES,"inventory")
    assert design(inventory=(item,))["status"]=="EXISTING_AFFORDANCE_BUNDLE_AVAILABLE"
    assert design(world=replace(WORLD,transitions=(IDEA,)))["status"]=="NO_MODEL_COMPATIBLE_EXPERIENCE_PATH"
    assert design(digest="wrong")["status"]=="UNKNOWN"


def test_digest_and_replay_reject_modified_session_or_plan():
    p,s=start()
    s["cursor"]=1
    with pytest.raises(ValueError): v.view(p,s)
    p,s=start()
    p["opportunities"][0]["states"][0]=[0,0]
    with pytest.raises(ValueError): v.view(p,s)


def test_deterministic_no_endorsement_or_runtime_mutation():
    p,s=start()
    assert p==design()
    a=step(p,s,"ACCEPT")
    b=step(p,s,"ACCEPT")
    assert a==b
    assert a["value_endorsement"]=="NOT_INFERRED"
    assert not p["runtime_rule_installed"]


def test_preview_compare_and_exit_at_event_limit():
    p,s=start()
    s=step(p,s,"ACCEPT")
    preview=step(p,s,"PREVIEW")
    assert v.view(p,preview)["simulation"]["preview_states"]==[[5,6],[5,2],[1,2]]
    s=step(p,s,"STEP")
    s=step(p,s,"COMPARE")
    assert v.view(p,s)["simulation"]["change_from_initial"]==[0,-4]
    for _ in range(v.MAX_EVENTS-1-len(s["events"])):
        s=step(p,s,"COMPARE")
    assert v.view(p,s)["commands"]==["LEAVE"]
    with pytest.raises(ValueError): step(p,s,"COMPARE")
    assert step(p,s,"LEAVE")["phase"]=="WITHDRAWN"
