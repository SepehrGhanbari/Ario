from dataclasses import replace
from copy import deepcopy

from research.ethical_relational_intuition import Structure, assess
from research.ethical_capability_design import assess as design, Probe
from research.ethical_reframing import assess as reframe
from test_ethical_capability_design import ARGS,H,R,PROBES
from test_ethical_option_synthesis import effects
from test_principle_conflict import P

# Different labels, same declared relational structure.
S=Structure("engineering",(("x","ACTIVITY"),("y","ACTIVITY"),("bus","RESOURCE"),
                           ("monitor","OBSERVER")),
    (("x","USES_RESOURCE","bus"),("y","USES_RESOURCE","bus"),
     ("monitor","OBSERVES","x")),"source-structure")
T=Structure("social-process",(("review","ACTIVITY"),("appeal","ACTIVITY"),
    ("agenda","RESOURCE"),("auditor","OBSERVER")),
    (("appeal","USES_RESOURCE","agenda"),("review","USES_RESOURCE","agenda"),
     ("auditor","OBSERVES","review")),"target-structure")
# The source and destination models differ in task IDs and timing.
rename={"x":"review","y":"appeal"}
def pattern(p):
    return tuple((rename[k],v) for k,v in p)

def target_inputs(resource=None, probes=()):
    m=ARGS["model"]
    tm=replace(m,factors=tuple(replace(f,name=rename[f.name]) for f in m.factors),
               constraints=tuple(replace(c,forbidden=pattern(c.forbidden)) for c in m.constraints),
               interactions=tuple(replace(i,when=pattern(i.when)) for i in m.interactions),
               basis_ref="target-composition")
    a=dict(ARGS,model=tm,primary_assignments=tuple(pattern(x) for x in ARGS["primary_assignments"]),
           decision_ref="target-decision")
    h=reframe(P,**a)["capability_hypotheses"][0]["hypothesis_id"]
    rm=replace(R,task_factors=("review","appeal"),durations=(2,1),
               basis_ref="target-resource-model") if resource is None else resource
    return dict(a,hypothesis_id=h,resource_model=rm,probes=probes,experiment_budget=4)

SOURCE=dict(ARGS,hypothesis_id=H,resource_model=R,probes=PROBES,experiment_budget=2)
D=design(P,**SOURCE)

def run(t=T,inputs=None,**kw):
    args=dict(source_inputs=SOURCE,target_inputs=target_inputs() if inputs is None else inputs,
              source_structure=S,target_structure=t,expected_source_sha256=D["record_sha256"])
    args.update(kw)
    return assess(P,P,**args)

def test_role_mapping_not_label_similarity_and_adapts_timing():
    r=run()
    assert r["status"]=="ANALOGICAL_HYPOTHESES_SUPPORTED_IN_TARGET_MODEL"
    assert len(r["mappings"])==1
    assert r["mappings"][0]["mapping"]["x"]=="review"
    assert r["mappings"][0]["mapping"]["y"]=="appeal"
    e=next(x for x in r["transfers"] if x["source_mechanism"]=="TEMPORAL_SEPARATION")
    assert e["target_starts"]==[0,2]
    assert e["checks"][0]["simulation"]["makespan"]==3
    assert e["disposition"]=="TARGET_MODEL_COMPATIBLE_HYPOTHESIS"

def test_destination_side_effects_can_refute_all_transfers():
    rm=replace(R,task_factors=("review","appeal"),durations=(2,1),
               delay_harm=effects(1,0),channel_harm=effects(0,1),basis_ref="target")
    r=run(inputs=target_inputs(rm))
    assert r["status"]=="ANALOGY_NOT_SUFFICIENT_FOR_TARGET"
    assert not r["supported_transfers"]
    assert all(x["disposition"]=="TARGET_MODEL_COUNTEREXAMPLE" for x in r["transfers"])

def test_target_perturbation_refutes_spatial_transfer():
    r=run(inputs=target_inputs(probes=(Probe("coupling",(0,0),True,1,"target-coupling"),)))
    e=next(x for x in r["transfers"] if x["source_mechanism"]=="SPATIAL_ISOLATION")
    assert e["checks"][0]["model_bounds_met"]
    assert not e["checks"][1]["model_bounds_met"]
    assert e["disposition"]=="TARGET_MODEL_COUNTEREXAMPLE"

def test_new_target_relation_keeps_partial_analogy_not_promotion():
    t=replace(T,relations=T.relations+(("auditor","CONTROLS","appeal"),))
    r=run(t)
    assert r["status"]=="PARTIAL_STRUCTURE_MATCH_ONLY"
    assert r["mappings"][0]["additional_target_relations"]
    assert not r["transfers"]

def test_missing_relation_is_not_silently_filled():
    t=replace(T,relations=(("review","USES_RESOURCE","agenda"),
                            ("appeal","USES_RESOURCE","agenda"),
                            ("auditor","CONTROLS","review")))
    r=run(t)
    assert r["status"]=="PARTIAL_STRUCTURE_MATCH_ONLY"
    assert r["mappings"][0]["missing_relations"]

def test_multiple_equal_role_mappings_are_retained():
    s=Structure("engineering",S.nodes[:3],S.relations[:2],"symmetric-source")
    t=Structure("social",T.nodes[:3],T.relations[:2],"symmetric-target")
    r=run(t,source_structure=s)
    assert len(r["mappings"])==2
    assert len(r["transfers"])==6

def test_replay_and_same_domain_validation():
    assert run(expected_source_sha256="wrong")["status"]=="UNKNOWN"
    assert run(replace(T,domain_id=S.domain_id))["status"]=="UNKNOWN"
    assert run(replace(T,relations=T.relations[:1]))["status"]=="UNKNOWN"

def test_deterministic_and_no_authority_or_history_mutation():
    a=target_inputs()
    before=deepcopy(a)
    r=run(inputs=a)
    assert r==run(inputs=a)
    assert a==before
    assert r["empirical_transfer"]=="NOT_ESTABLISHED"
    assert r["action_authorization"]=="NONE"
    assert r["historical_mutation"]=="NONE"
    assert not r["runtime_rule_installed"]
