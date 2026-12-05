from dataclasses import replace

from research.ethical_option_synthesis import Interaction, Constraint
from research.ethical_reframing import assess, ABSENT, PRESENT
from test_ethical_option_synthesis import M, PA, PB, NEW, effects
from test_principle_conflict import P,F,A,B,option


def blocked_model():
    return replace(M,interactions=(Interaction(NEW,effects(10,0)),))


def run(model=None,**kw):
    args=dict(scope="S",features=F,decision_ref="decision",horizon_ref="day",
              primary_options=(A,B),primary_assignments=(PA,PB),
              model=blocked_model() if model is None else model,coverage_complete=True)
    args.update(kw)
    return assess(P,**args)


def test_generates_new_factor_not_in_original_space():
    r=run()
    assert r["parent"]["status"]=="NO_COMPATIBLE_OPTION_FOUND"
    assert r["status"]=="MISSING_CAPABILITY_HYPOTHESES"
    assert len(r["capability_hypotheses"])==1
    h=r["capability_hypotheses"][0]
    name=h["factor"]["name"]
    assert name not in {f.name for f in M.factors}
    assert h["candidate_assignment"]==dict(NEW,**{name:PRESENT})
    assert h["absent_branch_preserved"]
    assert [x["harm"]["upper"] for x in h["conditional_option"]["outcomes"]]==[1,2]
    assert h["conditional_option"]["feasible"]=="UNKNOWN"
    assert h["conditional_option"]["permitted"]=="UNKNOWN"
    assert [x["maximum_added_upper_harm"] for x in h["added_harm_budgets"]]==[0,0]


def test_deficit_computed_from_actual_failed_assignment():
    r=run()
    g=next(g for g in r["gaps"] if g["assignment"]==dict(NEW))
    assert [x["minimum_reduction"] for x in g["required_upper_bound_reductions"]]==[10,0]
    h=r["capability_hypotheses"][0]
    assert h["required_test"]["compare_assignments"][0][h["factor"]["name"]]==ABSENT
    assert h["required_test"]["also_test_new_collateral_dimensions"]


def test_existing_candidate_does_not_force_invention():
    r=run(M)
    assert r["status"]=="EXISTING_MODEL_HAS_CANDIDATE"
    assert not r["capability_hypotheses"]


def test_hard_constraint_cannot_be_evaded_by_new_factor():
    m=replace(blocked_model(),constraints=(Constraint("hard",NEW,"HARD","binding"),))
    r=run(m)
    assert r["status"]=="NO_BOUNDED_REFRAMING_FOUND"
    assert not r["capability_hypotheses"]
    assert any(x["assignment"]==dict(NEW) for x in r["parent"]["rejected"])


def test_multiple_penalties_cannot_be_ignored():
    # Each penalty is active for the new assignment; neither alone is enough.
    # The second interaction also affects A; reproduce A with its new bound.
    m=replace(M,interactions=(Interaction(NEW,effects(10,0)),
                              Interaction((("x","low"),),effects(0,3))))
    r=run(m,primary_options=(option("A",1,11),B))
    assert r["parent"]["status"]=="NO_COMPATIBLE_OPTION_FOUND"
    assert not r["capability_hypotheses"]


def test_incomplete_coverage_and_mismatch_do_not_invent_capability():
    assert run(coverage_complete=False)["unresolved"]==["COVERAGE_INCOMPLETE"]
    assert run(replace(blocked_model(),coverage_complete=False))["status"]=="UNKNOWN"
    r=run(primary_options=(option("A",1,7),B))
    assert "NO_VALID_FAILED_SYNTHESIS" in r["unresolved"]


def test_no_interaction_still_reports_gap_not_a_fake_tool():
    # Make both component combinations intrinsically costly: the hard
    # constraint prevents the only low/low recombination.
    m=replace(M,constraints=(Constraint("hard",NEW,"HARD","binding"),),interactions=())
    r=run(m)
    assert r["gaps"]
    assert not r["capability_hypotheses"]


def test_preserves_original_assumptions_and_no_authority():
    r=run()
    h=r["capability_hypotheses"][0]
    assert h["extended_model"]["constraints"]==r["parent"]["model"]["constraints"]
    assert h["challenged_assumptions"]==[{"ref":"bundled","basis_ref":"legacy-bundle"}]
    assert r["actual_capability_exists"]=="NOT_ESTABLISHED"
    assert r["action_authorization"]=="NONE"
    assert not r["runtime_rule_installed"]


def test_determinism_and_bound_on_model_claim():
    assert run()==run()
    assert run()["causal_effect"]=="NOT_ESTABLISHED"
    assert run()["model_validity"]=="NOT_ESTABLISHED"
