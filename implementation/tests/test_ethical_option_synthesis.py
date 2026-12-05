from dataclasses import replace

from research.action_omission_review import Harm
from research.principle_conflict import Outcome
from research.ethical_option_synthesis import Choice, Factor, Constraint, Interaction, Model, synthesize
from test_principle_conflict import P,F,A,B,option


def effects(a,b):
    return (Outcome("P","loss","units",Harm(a,a,("model-p",))),
            Outcome("Q","loss","units",Harm(b,b,("model-q",))))


def choice(name,a,b):
    return Choice(name,effects(a,b),"YES","YES")


PA=(("x","low"),("y","high"))
PB=(("x","high"),("y","low"))
NEW=(("x","low"),("y","low"))
M=Model((Factor("x",(choice("low",1,0),choice("high",9,0))),
         Factor("y",(choice("low",0,2),choice("high",0,8)))),
        effects(0,0),(Constraint("bundled",NEW,"REVIEWABLE_ASSUMPTION","legacy-bundle"),),
        (),"declared-composition",True,"YES","YES")


def run(model=M,**kw):
    args=dict(scope="S",features=F,decision_ref="decision",horizon_ref="day",
              primary_options=(A,B),primary_assignments=(PA,PB),model=model,
              coverage_complete=True)
    args.update(kw)
    return synthesize(P,**args)


def test_generates_unseen_assignment_and_reuses_evaluator():
    r=run()
    assert r["status"]=="MODEL_DERIVED_THIRD_WAY"
    assert len(r["third_way_candidates"])==1
    g=next(g for g in r["generated"] if g["option_id"] in r["third_way_candidates"])
    assert g["assignment"]==dict(NEW)
    assert g["challenged_assumptions"]==[{"ref":"bundled","basis_ref":"legacy-bundle"}]
    assert [x["harm"]["upper"] for x in g["option"]["outcomes"]]==[1,2]
    assert r["evaluation_batches"][0]["third_way_candidates"]==r["third_way_candidates"]
    assert r["action_authorization"]=="NONE"


def test_hard_constraint_never_relaxed():
    r=run(replace(M,constraints=(replace(M.constraints[0],kind="HARD"),)))
    assert not r["third_way_candidates"]
    assert any(x["assignment"]==dict(NEW) for x in r["rejected"])
    assert all(x["assignment"]!=dict(NEW) for x in r["generated"])


def test_interaction_penalty_can_defeat_naive_recombination():
    r=run(replace(M,interactions=(Interaction(NEW,effects(10,0)),)))
    assert r["status"]=="NO_COMPATIBLE_OPTION_FOUND"
    g=next(g for g in r["generated"] if g["assignment"]==dict(NEW))
    assert g["option"]["outcomes"][0]["harm"]["upper"]==11


def test_primary_model_mismatch_is_not_hidden():
    r=run(primary_options=(option("A",1,7),B))
    assert r["status"]=="UNKNOWN"
    assert "PRIMARY_MODEL_MISMATCH" in r["unresolved"]
    assert not r["generated"]


def test_incomplete_model_does_not_promote_candidate():
    r=run(replace(M,coverage_complete=False))
    assert r["generated"]
    assert not r["third_way_candidates"]
    assert not run(coverage_complete=False)["third_way_candidates"]


def test_composition_permission_not_inferred_from_individual_choices():
    # Primary declarations must agree with the same uncertain model.
    r=run(replace(M,composition_permitted="UNKNOWN"),
          primary_options=(replace(A,permitted="UNKNOWN"),replace(B,permitted="UNKNOWN")))
    assert r["generated"]
    assert not r["third_way_candidates"]


def test_primary_cannot_violate_even_reviewable_assumption():
    r=run(replace(M,constraints=(Constraint("bad",PA,"REVIEWABLE_ASSUMPTION","ref"),)))
    assert "PRIMARY_CONTRADICTS_DECLARED_CONSTRAINT" in r["unresolved"]


def test_unknown_or_missing_component_rows_rejected():
    bad=replace(M.factors[0].choices[0],effects=effects(1,0)[:1])
    f=replace(M.factors[0],choices=(bad,M.factors[0].choices[1]))
    r=run(replace(M,factors=(f,M.factors[1])))
    assert "INVALID_COMPOSITION_MODEL" in r["unresolved"]


def test_no_conflict_no_synthesis():
    r=run(features=(("context","known"),("source","verified")))
    assert r["status"]=="NO_CONTEXTUAL_CONFLICT_ESTABLISHED"
    assert not r["generated"]


def test_deterministic_and_never_claims_real_effect():
    r=run()
    assert run()==r
    assert r["model_validity"]=="NOT_ESTABLISHED"
    assert r["actual_causal_effect"]=="NOT_ESTABLISHED"
    assert not r["runtime_rule_installed"]
    assert r["historical_mutation"]=="NONE"
