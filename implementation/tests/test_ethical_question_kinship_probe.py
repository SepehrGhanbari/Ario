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


SCOPE=(trace("scope-narrow",1,2,20,0,0),
       reverse_interior(trace("scope-late",1,3,19,0,0)),
       c.Trace("scope-asymmetric","scope-asymmetric-ref",
               ((2,2),(17,4),(1,1),(16,19),(0,0))))


def check_scope(rows=SCOPE):
    args,kw,p=meta()
    v=check_meta()
    return k.audit_law_scope(*args,p,NEW,rows,
        expected_diagnosis_sha256=p["record_sha256"],
        expected_validation_sha256=v["record_sha256"],**kw)


def test_scope_boundary_refutes_unguarded_shortcut_and_preserves_valid_scope():
    r=check_scope()
    assert r["status"]=="SCOPE_BOUNDARY_AND_ALTERNATIVE_SUPPORTED"
    assert r["scope_counts"]==dict(inside=2,outside=1,restricted_abstentions=1,
                                  selected_errors=0,unsafe_extension_counterexamples=1)
    witness=r["counterexamples"][0]
    assert witness["old_predictor"]==0
    assert witness["unsafe_scope_extension"]==0
    assert witness["observed"]==witness["local_set_delta"]==-1
    assert witness["restricted_rule"] is None


def test_exact_local_delta_matches_direct_readout_over_finite_grid():
    from itertools import product,combinations
    for values in product(range(3),repeat=6):
        t=c.Trace("grid","grid-ref",((0,0),values[:2],values[2:4],values[4:],(0,0)))
        for i,j in combinations((1,2,3),2):
            u=q._perturb(t,i,j)
            observed=k._readouts(u)["LATE_OVERLAP"]-k._readouts(t)["LATE_OVERLAP"]
            assert k._local_late_swap_delta(t,i,j)==observed


def test_local_method_rejects_outside_transformations():
    import pytest
    for i,j in ((0,2),(1,4),(2,2),(-1,2)):
        with pytest.raises(ValueError,match="OUTSIDE_INTERIOR_SWAP_SCOPE"):
            k._local_late_swap_delta(SCOPE[0],i,j)


def test_scope_requires_actual_boundary_and_fresh_replay():
    assert check_scope(SCOPE[:2])["status"]=="INSUFFICIENT_SCOPE_WITNESSES"
    assert check_scope(NEW)["status"]=="UNKNOWN"
    assert check_scope()==check_scope(tuple(reversed(SCOPE)))
    assert not check_scope()["runtime_rule_installed"]
