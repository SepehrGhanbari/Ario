from dataclasses import replace
from research import ethical_question_kinship_probe as k
from research import ethical_representation_inquiry as q
from research import ethical_reciprocal_trace_critique as c
from test_ethical_representation_inquiry import context,H,trace


D=(trace("kin-narrow",4,5,14,2,1),trace("kin-wide",4,13,14,2,1))


def reverse_interior(t):
    return replace(t,states=(t.states[0],*reversed(t.states[1:-1]),t.states[-1]))


F=(reverse_interior(trace("fresh-narrow",3,4,16,1,0)),
   reverse_interior(trace("fresh-wide",3,15,16,1,0)))


def setup(rows=D):
    args,kw,p=context()
    prior=q.replicate(*args,p,H,expected_question_sha256=p["record_sha256"],**kw)
    common=(args,kw,p,H)
    h=prior["record_sha256"]
    design=k.discover(*common,rows,expected_parent_sha256=h)
    return common,h,design


def run(rows=F):
    common,h,p=setup()
    return k.evaluate(*common,D,p,rows,expected_parent_sha256=h,
                      expected_design_sha256=p["record_sha256"])


def test_shared_probe_generates_multiple_frozen_hypotheses():
    _,_,p=setup()
    assert p["status"]=="SHARED_PROBE_HYPOTHESES"
    assert {x["readout"]:x["multiplier"] for x in p["candidates"]}=={
        "UNION_HIGH":-1,"EXCLUSIVE_HIGH":-2,"LATE_OVERLAP":0}
    assert len(p["measurements"])==2
    assert all(x["old_representation_preserved"] for x in p["measurements"])


def test_joint_probe_supports_two_links_and_refutes_apparent_null():
    r=run()
    assert r["status"]=="SHARED_PROBE_LINKS_SUPPORTED"
    assert len(r["supported_links"])==2
    assert {x["readout"]:x["status"] for x in r["results"]}=={
        "UNION_HIGH":"SUPPORTED_WITHIN_DECLARED_CONTRASTS",
        "EXCLUSIVE_HIGH":"SUPPORTED_WITHIN_DECLARED_CONTRASTS",
        "LATE_OVERLAP":"REFUTED"}
    assert r["probe_accounting"]["shared_transformations"]==2
    assert r["probe_accounting"]["separate_per_question_transformations"]==8
    assert r["root_cause"]=="NOT_IDENTIFIED"


def test_no_claim_without_zero_effect_control():
    f=(F[0],reverse_interior(trace("new-positive",3,5,18,2,0)))
    r=run(f)
    assert r["status"]=="NO_MULTIQUESTION_LINK_ESTABLISHED"
    assert not r["supported_links"]


def test_original_and_counterfactual_reuse_rejected():
    assert run(D)["status"]=="UNKNOWN"
    alias=replace(q._perturb(D[0],1,3),case_id="alias",source_ref="alias-ref")
    assert run((alias,F[1]))["status"]=="UNKNOWN"
    assert setup(H)[2]["status"]=="UNKNOWN"


def test_uninformative_shapes_do_not_invent_relation():
    rows=(c.Trace("flat1","flat1-ref",((9,9),(8,8),(6,6))),
          c.Trace("flat2","flat2-ref",((9,9),(7,6),(5,4))))
    assert setup(rows)[2]["status"]=="INSUFFICIENT_INFORMATIVE_CONTRAST"


def test_tamper_and_determinism():
    common,h,p=setup()
    assert run()==run(tuple(reversed(F)))
    p["candidates"][0]["multiplier"]=2
    assert k.evaluate(*common,D,p,F,expected_parent_sha256=h,
                      expected_design_sha256=p["record_sha256"])["status"]=="UNKNOWN"
    assert run()["action_authorization"]=="NONE"
    assert run()["cross_domain_transfer"]=="NOT_TESTED"


def meta():
    common,h,p=setup()
    e=k.evaluate(*common,D,p,F,expected_parent_sha256=h,expected_design_sha256=p["record_sha256"])
    args=(*common,D,p,F)
    kw=dict(expected_parent_sha256=h,expected_design_sha256=p["record_sha256"],
            expected_evaluation_sha256=e["record_sha256"])
    return args,kw,k.diagnose(*args,**kw)


NEW=(trace("meta-early",2,3,18,1,0),
     reverse_interior(trace("meta-late",2,4,19,1,0)),
     trace("meta-wide",2,17,18,1,0))


def check_meta(rows=NEW):
    args,kw,p=meta()
    return k.validate_diagnosis(*args,p,rows,expected_diagnosis_sha256=p["record_sha256"],**kw)


def test_meta_diagnoses_identities_and_predictor_collision():
    _,_,p=meta()
    assert p["status"]=="RESEARCH_REVISION_CANDIDATE"
    assert [x["kind"] for x in p["diagnoses"]]==[
        "STRUCTURAL_IDENTITY","STRUCTURAL_IDENTITY","PREDICTOR_COLLISION"]
    assert len(p["collisions"])==1
    assert p["revision"]["uncovered"]=="ABSTAIN"
    assert all(not x["independent_discovery"] for x in p["diagnoses"][:2])


def test_meta_revision_checked_on_third_roster():
    r=check_meta()
    assert r["status"]=="BOUNDED_REPRESENTATION_REVISION_SUPPORTED"
    assert r["score"]==dict(answered=2,abstained=1,wrong=0,
                           baseline_wrong_on_answered=1,regressions=0,improvements=1)
    assert r["action_authorization"]=="NONE"


def test_meta_requires_controls_and_disjoint_evidence():
    assert check_meta(NEW[:2])["status"]=="INSUFFICIENT_VALIDATION_COVERAGE"
    assert check_meta(F)["status"]=="UNKNOWN"
    alias=replace(q._perturb(F[0],1,3),case_id="meta-alias",source_ref="meta-alias-ref")
    assert check_meta((alias,NEW[1],NEW[2]))["status"]=="UNKNOWN"


def test_meta_replay_and_no_installation():
    args,kw,p=meta()
    assert check_meta()==check_meta(tuple(reversed(NEW)))
    p["revision"]["scope"]="ALL_TRACES"
    assert k.validate_diagnosis(*args,p,NEW,expected_diagnosis_sha256=p["record_sha256"],**kw)["status"]=="UNKNOWN"
    assert not check_meta()["runtime_rule_installed"]
