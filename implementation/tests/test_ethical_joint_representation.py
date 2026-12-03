from dataclasses import replace
from research import ethical_joint_representation as j
from research import ethical_reciprocal_trace_critique as c
from test_ethical_reciprocal_trace_critique import build,H


def examples(prefix,low,high,base,valley,end):
    out=[]
    for a in (False,True):
        for b in (False,True):
            first=(high if a else low,high if b else low)
            second=(low if a else high,low if b else high)
            name=prefix+str(int(a))+str(int(b))
            t=c.Trace(name,name+"-trace",((base,base),first,(valley,valley),second,(end,end)))
            out.append(j.Example(t,int(a==b),name+"-label"))
    return tuple(out)


D=examples("train",7,9,5,4,3)
T=examples("test",8,10,6,2,1)


def setup():
    args,kw,p=build()
    parent=c.validate(*args,p,H,expected_proposal_sha256=p["record_sha256"],**kw)
    common=(args,kw,p,H,D)
    h=parent["record_sha256"]
    design=j.synthesize(*common,expected_parent_sha256=h)
    return common,h,design


def run(holdout=T):
    common,h,design=setup()
    return j.evaluate(*common,design,holdout,expected_parent_sha256=h,
                      expected_design_sha256=design["record_sha256"])


def test_old_complete_probe_outputs_collide_but_new_relation_separates():
    _,_,p=setup()
    assert p["status"]=="JOINT_REPRESENTATION_CANDIDATES"
    assert len(p["control_collisions"]["POOLED_OLD"])==1
    assert len(p["control_collisions"]["FIRST_PEAK_ONLY"])==2
    assert len(p["control_collisions"]["SECOND_PEAK_ONLY"])==2
    assert not p["control_collisions"]["POOLED_PEAK_TIMES"]
    assert [(x["relation"],x["invert"]) for x in p["candidates"]]==[("COINCIDENT_PEAK",False)]


def test_frozen_relation_generalizes_to_new_magnitudes():
    r=run()
    assert r["status"]=="SHARED_REPRESENTATION_SUPPORTED"
    assert r["results"][0]["correct"]==4
    assert r["control_collisions"]["POOLED_OLD"]
    assert r["interpretation"].startswith("POOLED_NEW_PEAK_TIMES_SUFFICIENT")


def test_counterexamples_refute_without_refitting():
    r=run(tuple(replace(x,label=1-x.label) for x in T))
    assert r["status"]=="NO_SUPPORTED_REPRESENTATION"
    assert r["results"][0]["status"]=="RELATION_REFUTED"
    assert r["results"][0]["correct"]==0


def test_reuse_and_reference_alias_rejected():
    assert run(D)["status"]=="UNKNOWN"
    assert run((replace(T[0],reference_ref=D[0].reference_ref),)+T[1:])["status"]=="UNKNOWN"


def test_control_that_already_suffices_blocks_invention():
    common,h,_=setup()
    rows=tuple(replace(e,label=int(j._peaks(e.trace)[0]==(1,))) for e in D)
    p=j.synthesize(*common[:-1],rows,expected_parent_sha256=h)
    assert p["status"]=="NO_STRUCTURAL_GAP_IN_DECLARED_CONTROLS"
    assert not p["candidates"]


def test_tied_peaks_and_no_false_order():
    t=c.Trace("tie","tie-source",((5,5),(9,7),(4,4),(9,9),(3,3)))
    assert j._relation(t,"COINCIDENT_PEAK")==1
    assert j._relation(t,"FIRST_PEAK_PRECEDES")==0
    assert j._relation(t,"SECOND_PEAK_PRECEDES")==0


def test_replay_and_no_authority():
    common,h,p=setup()
    assert run()==run(tuple(reversed(T)))
    assert run()["action_authorization"]=="NONE"
    p["candidates"][0]["relation"]="SECOND_PEAK_PRECEDES"
    assert j.evaluate(*common,p,T,expected_parent_sha256=h,
                      expected_design_sha256=p["record_sha256"])["status"]=="UNKNOWN"
