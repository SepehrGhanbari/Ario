from dataclasses import replace
from research import ethical_representation_inquiry as q
from research import ethical_joint_representation as j
from research import ethical_reciprocal_trace_critique as c
from test_ethical_joint_representation import setup,T


def trace(name,base,low,high,valley,end):
    return c.Trace(name,name+"-ref",((base,base),(high,low),(valley,valley),(low,high),(end,end)))


D=(trace("narrow",5,6,12,3,2),trace("wide",5,11,12,3,2))
H=(trace("new-narrow",6,7,15,3,1),trace("new-wide",6,14,15,3,1))


def context(discovery=D):
    common,h,design=setup()
    previous=j.evaluate(*common,design,T,expected_parent_sha256=h,expected_design_sha256=design["record_sha256"])
    args=(*common,design,T,discovery)
    kw=dict(expected_parent_sha256=h,expected_joint_sha256=previous["record_sha256"])
    plan=q.discover(*args,**kw)
    return args,kw,plan


def run(holdout=H):
    args,kw,p=context()
    return q.replicate(*args,p,holdout,expected_question_sha256=p["record_sha256"],**kw)


def test_question_and_executable_matched_perturbations():
    _,_,p=context()
    assert p["status"]=="REPRESENTATION_ENABLED_QUESTION_PROPOSED"
    assert p["question"]["threshold_fraction"]==[3,4]
    assert {x["alignment_effect_samples"] for x in p["contrasts"]}=={0,1}
    assert all(x["old_representation_preserved"] for x in p["contrasts"])
    assert all(x["sham_unchanged"] for x in p["sham_controls"])


def test_fresh_shapes_distinguish_rival_laws():
    r=run()
    assert r["status"]=="CONDITIONAL_DISTINCTION_REPRODUCED"
    assert r["rivals"]["ALWAYS_INCREASES"]["status"]=="REFUTED_ON_DECLARED_CONTRASTS"
    assert r["rivals"]["NO_EFFECT"]["status"]=="REFUTED_ON_DECLARED_CONTRASTS"
    assert r["rivals"]["UNIQUE_HIGH_IMPLIES_INCREASE"]["status"]=="NOT_REFUTED_ON_DECLARED_CONTRASTS"
    assert r["causal_status"]=="SIMULATED_TRANSFORMATION_ONLY"


def test_no_universal_claim_if_only_positive_contrasts():
    h=(H[0],trace("another-narrow",6,8,16,2,1))
    assert run(h)["status"]=="NO_REPLICATED_CONDITIONAL_DISTINCTION"


def test_no_matched_perturbation_retains_unknown():
    rows=(c.Trace("flat-a","flat-a-ref",((9,9),(8,8),(6,6))),
          c.Trace("flat-b","flat-b-ref",((9,9),(7,6),(5,4))))
    assert context(rows)[2]["status"]=="NO_MATCHED_TEMPORAL_PERTURBATION"


def test_discovery_and_transformed_trace_reuse_rejected():
    assert run(D)["status"]=="UNKNOWN"
    swapped=replace(q._perturb(D[0],1,3),case_id="alias",source_ref="alias-ref")
    assert run((swapped,H[1]))["status"]=="UNKNOWN"


def test_parent_digest_and_question_tampering():
    args,kw,p=context()
    assert q.discover(*args,**dict(kw,expected_joint_sha256="wrong"))["status"]=="UNKNOWN"
    p["question"]["threshold_fraction"]=[1,2]
    assert q.replicate(*args,p,H,expected_question_sha256=p["record_sha256"],**kw)["status"]=="UNKNOWN"


def test_determinism_and_no_authority():
    r=run()
    assert r==run(tuple(reversed(H)))
    assert r["action_authorization"]=="NONE"
    assert not r["runtime_rule_installed"]
