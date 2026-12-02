from dataclasses import replace
from copy import deepcopy
from research import ethical_difference_inquiry as d
from research import ethical_joint_creation as j
from research import ethical_value_opportunity as v
from test_ethical_value_opportunity import design,step
from test_ethical_joint_creation import act,first
from test_ethical_constructive_imagination import WORLD,PREP,FINISH,KEYS


TRADE=replace(WORLD,transitions=(replace(PREP,delta=(1,-4)),
                                replace(FINISH,delta=(-5,0))))
LENSES=(d.Lens("HUMAN",KEYS[0],"human-lens"),d.Lens("ARIO",KEYS[1],"ario-lens"))


def workshop(world=TRADE,mark=True,accepted=True):
    p=design(world=world)
    s=v.start(p,expected_plan_sha256=p["record_sha256"],
              opportunity_id=p["opportunities"][0]["opportunity_id"],session_id="session")
    s=step(p,s,"ACCEPT")
    w=j.start(p,s,human_initial=(),baseline_ref="initial")
    if accepted:
        w=first(p,s,w)
        if mark:
            w=act(p,s,w,"MARK","start")
            w=act(p,s,w,"STEP")
            w=act(p,s,w,"MARK","middle")
    return p,s,w


def run(world=TRADE,lenses=LENSES,mark=True,accepted=True):
    p,s,w=workshop(world,mark,accepted)
    return d.assess(p,s,w,lenses,expected_workshop_sha256=w["record_sha256"])


def test_distinct_lenses_generate_inquiry_and_equal_controls_do_not():
    r=run()
    assert r["status"]=="DIFFERENCE_GENERATED_INQUIRIES"
    row=r["comparisons"][0]
    assert row["before"]==[5,6] and row["after"]==[6,2]
    assert {x["assessment"] for x in row["distinct_lenses"]["readings"]}=={"IMPROVES","WORSENS"}
    assert not any(x["opposed"] for x in row["equal_lens_controls"])
    x=r["inquiries"][0]
    assert x["matching_cursors"]==[2]
    assert x["later_states"][0]["state"]==[1,2]
    assert x["dissent_retained"] and x["recommendation"] is None


def test_same_lens_or_aligned_trajectory_not_called_productive_difference():
    assert run(lenses=(LENSES[0],replace(LENSES[1],interest=KEYS[0])))["status"]=="NO_OPPOSED_LENSES_IN_MARKED_STATES"
    assert run(world=WORLD)["status"]=="NO_OPPOSED_LENSES_IN_MARKED_STATES"


def test_recovery_control_checks_all_coordinates_and_gain_retention():
    rows=d._recovery([[5,6,2],[6,2,2],[5,2,3],[5,3,2],[5,2,2]],0,1,(0,1))
    assert not rows[0]["all_modeled_interests_no_worse_than_start"]
    assert not rows[1]["improved_lens_gain_retained"]
    assert rows[2]["all_modeled_interests_no_worse_than_start"]
    assert d._recovery([[5,6],[6,2]],0,1,(0,1))==[]


def test_missing_marks_or_unaccepted_tool_not_evidence():
    assert run(mark=False)["status"]=="INSUFFICIENT_MARKED_STATES"
    assert run(accepted=False)["status"]=="UNKNOWN"


def test_replay_binding_and_withdrawal():
    p,s,w=workshop()
    assert d.assess(p,s,w,LENSES,expected_workshop_sha256="wrong")["status"]=="UNKNOWN"
    w=act(p,s,w,"LEAVE")
    assert d.assess(p,s,w,LENSES,expected_workshop_sha256=w["record_sha256"])["status"]=="UNKNOWN"


def test_no_duplicate_cursor_inflation_and_no_missing_lens_inference():
    p,s,w=workshop()
    w=act(p,s,w,"MARK","middle-alias")
    r=d.assess(p,s,w,LENSES,expected_workshop_sha256=w["record_sha256"])
    assert len(r["comparisons"])==1
    assert run(lenses=(LENSES[0],))["status"]=="UNKNOWN"
    assert run(lenses=(LENSES[0],replace(LENSES[1],declaration_ref="human-lens")))["status"]=="UNKNOWN"


def test_deterministic_without_history_mutation_or_authority():
    p,s,w=workshop()
    before=deepcopy((p,s,w))
    r=d.assess(p,s,w,LENSES,expected_workshop_sha256=w["record_sha256"])
    assert r==d.assess(p,s,w,tuple(reversed(LENSES)),expected_workshop_sha256=w["record_sha256"])
    assert (p,s,w)==before
    assert not r["agreement_required"]
    assert r["action_authorization"]=="NONE"
    assert r["value_endorsement"]=="NOT_INFERRED"
