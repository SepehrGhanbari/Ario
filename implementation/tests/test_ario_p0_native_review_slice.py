"""Narrow P0 native report binding: actual retained workflow, mocked transport."""
import copy
import json

import pytest

import ario_planner
from ario_workflow import run_workflow
from core.planner_experience import Experience, canonical, digest
from research import ario_p0_native_review_slice as p
from test_planner_deliberation import payload
from test_planner_result_revision import prepare_both, responses


def test_native_review_reaches_next_choice_and_is_retained(tmp_path, monkeypatch):
    ledger = prepare_both(tmp_path)
    directory = tmp_path / "experience"
    goal = "Review the planner"
    responses(monkeypatch, payload("ORDINARY", basis=None))
    choice = {}
    workflow = ario_planner.request_plan(goal, tmp_path, deliberate=True,
                                         choice_report=choice)
    paths = list(ario_planner._source_review_paths(workflow))
    first = Experience(directory, tmp_path, ledger, goal)
    try:
        assert p.build_review(first) is None
        decision = first.begin(workflow, choice, paths)
        with first.execution_budget(decision):
            outcome = run_workflow(workflow, tmp_path, ledger)
        key = first.finish(decision, outcome, {})
    finally:
        first.close()
    original = ledger.read_bytes()
    second = Experience(directory, tmp_path, ledger, goal)
    try:
        review = p.build_review(second)
        assert review["record"]["advice"][0]["outcome_id"] == key
        assert review["record"]["advice"][0]["recommendation"] == "REVIEW_NEW_VALUE_BEFORE_REPEAT"
        assert review["record"]["authority"] == "NONE"
        facts = review["record"]["advice"][0]["recorded_review"]
        assert facts["task_goal_excerpt"] == workflow["stages"][0]["task"]["goal"][:512]
        assert facts["ledger_range"] == [0, len(original)]
        assert facts["observation_coverage"] == "MATCHED_RECORDED_STEPS"
        assert {row["path"] for row in facts["read_observations"]} == set(paths)
        assert all(row["status"] == "SUCCEEDED" for row in facts["read_observations"])
        assert facts["answer_verified"] == facts["lesson_verified"] == facts["repair_verified"] == "UNKNOWN"
        legacy = copy.deepcopy(review)
        legacy["record"]["schema"] = p.LEGACY_SCHEMA
        for item in legacy["record"]["advice"]:
            del item["recorded_review"]
        legacy["sha256"] = digest(canonical(legacy["record"]))
        assert p.validate_review(legacy, second.context) == legacy["record"]
        forged = copy.deepcopy(review)
        forged["record"]["advice"][0]["recorded_review"]["lesson_verified"] = "VERIFIED"
        forged["sha256"] = digest(canonical(forged["record"]))
        with pytest.raises(ValueError, match="recorded review bounds"):
            p.validate_review(forged, second.context)
        transport = responses(monkeypatch, payload("ORDINARY", basis=None))
        next_choice = {}
        later = p.request_with_review(second, goal, tmp_path, choice_report=next_choice)
        sent = json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
        assert sent["p0_native_review"] == review["record"]
        assert next_choice["p0_context_status"] == "INCLUDED_IN_REQUEST_NOT_PROVEN_USED"
        assert next_choice["p0_native_review"] == review
        next_id = second.begin(later, next_choice, list(ario_planner._source_review_paths(later)))
        saved = json.loads((directory / (next_id + ".experience.json")).read_bytes())
        assert saved["payload"]["choice"]["p0_native_review"] == review
        bad = copy.deepcopy(review)
        bad["record"]["advice"][0]["recommendation"] = "EXECUTE"
        bad["sha256"] = digest(canonical(bad["record"]))
        with pytest.raises(ValueError, match="advice mismatch"):
            p.validate_review(bad, second.context)
        with pytest.raises(ValueError, match="binding mismatch"):
            p.validate_review(review, [])
        with pytest.raises(ValueError, match="goal mismatch"):
            p.request_with_review(second, "Different goal", tmp_path)
        ledger.write_bytes(original + b"\n")
        with pytest.raises(ValueError, match="ledger changed"):
            p.build_review(second)
        ledger.write_bytes(original)
    finally:
        second.close()
    assert ledger.read_bytes() == original


def test_native_review_records_corrective_trajectory_without_claiming_repair(tmp_path, monkeypatch):
    from research import ario_mci_cycle as cycle
    from test_planner_result_revision import changed_source_once, corrected
    ledger = prepare_both(tmp_path)
    directory = tmp_path / "experience"
    goal = "Review the planner"
    args = dict(goal=goal, workspace=tmp_path, ledger=ledger, experience_dir=directory)
    changed_source_once(monkeypatch, tmp_path)
    responses(monkeypatch, payload("ORDINARY", basis=None))
    first = cycle.run_step(**args)
    assert first["status"] == "STOPPED"
    responses(monkeypatch, corrected())
    revision = cycle.run_step(**args, prior_outcome=first["outcome"], revise=True)
    assert revision["status"] == "COMPLETED"
    before = ledger.read_bytes()
    old = {f.name: f.read_bytes() for f in directory.glob("*.experience.json")}
    exp = Experience(directory, tmp_path, ledger, goal)
    try:
        review = p.build_review(exp)
        facts = next(a["recorded_review"] for a in review["record"]["advice"]
                     if a["outcome_id"] == revision["outcome"])
        assert facts["prior_outcome_id"] == first["outcome"]
        assert facts["prior_execution_status"] == "STOPPED"
        assert facts["prior_link_status"] == "MATCHED_RETAINED_OUTCOME"
        assert facts["observation_coverage"] == "MATCHED_RECORDED_STEPS"
        assert facts["answer_verified"] == facts["lesson_verified"] == facts["repair_verified"] == "UNKNOWN"
        assert p.validate_review(review, exp.context) == review["record"]
        induction = review["record"]["induction"]
        assert induction["eligible_links"] == 1
        assert induction["examples"][0]["prior_outcome_id"] == first["outcome"]
        assert induction["examples"][0]["outcome_id"] == revision["outcome"]
        assert induction["assessment"]["status"] == "INSUFFICIENT_DIVERSE_EXPERIENCE"
        assert induction["authority"] == "NONE"
        transport = responses(monkeypatch, payload("ORDINARY", "STOP", None))
        with pytest.raises(ario_planner.PlannerChoiceEnded):
            p.request_with_review(exp, goal, tmp_path)
        sent = json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
        assert sent["p0_native_review"]["induction"] == induction
    finally:
        exp.close()
    assert ledger.read_bytes() == before
    assert {f.name: f.read_bytes() for f in directory.glob("*.experience.json")} == old


def _episode(i, pair, status, failure="READ_BOUNDARY_CHANGED"):
    return {"prior_outcome_id": digest(f"prior-{i}".encode()),
            "outcome_id": digest(f"outcome-{i}".encode()), "failed_pair": pair,
            "correction_pair": "P2" if pair == "P1" else "P1",
            "failure_kind": failure, "status": status, "ledger_end": i*100}


def test_induction_requires_diverse_experience_and_later_test_and_keeps_counterexample():
    a, b = _episode(1, "P1", "COMPLETED"), _episode(2, "P2", "COMPLETED")
    assert p._induce_revision_rule([a, _episode(2, "P1", "COMPLETED")])["rule"] is None
    rule = p._induce_revision_rule([a,b])
    assert rule["status"] == "AWAITING_LATER_TEST"
    assert rule["rule"]["after"] == "READ_BOUNDARY_CHANGED"
    c = _episode(3, "P1", "COMPLETED")
    tested = p._induce_revision_rule([a,b,c])
    assert tested["status"] == "SURVIVED_LATER_RECORDED_CASES"
    assert tested["rule"] == rule["rule"]
    assert tested["training_outcomes"] == rule["training_outcomes"]
    assert tested["later_test_outcomes"] == [c["outcome_id"]]
    d = _episode(4, "P2", "STOPPED")
    refuted = p._induce_revision_rule([a,b,c,d])
    assert refuted["status"] == "REFUTED_IN_RETAINED_HISTORY"
    assert refuted["counterexamples"] == [d["outcome_id"]]
    assert refuted["rule"] == rule["rule"]
    earlier_negative = _episode(1, "P1", "STOPPED")
    assert p._induce_revision_rule([earlier_negative, b, c])["status"] == "REFUTED_IN_RETAINED_HISTORY"


def test_induction_generalizes_only_declared_failure_grammar_and_rejects_duplicate_prior():
    a = _episode(1, "P1", "COMPLETED")
    b = _episode(2, "P2", "COMPLETED", "READ_FAILED")
    rule = p._induce_revision_rule([a,b])
    assert rule["rule"]["after"] == "ANY_RECORDED_READ_FAILURE"
    c = _episode(3, "P1", "STOPPED", "READ_FAILED")
    assert p._induce_revision_rule([a,b,c])["status"] == "REFUTED_IN_RETAINED_HISTORY"
    c["prior_outcome_id"] = a["prior_outcome_id"]
    assert p._induce_revision_rule([a,b,c])["status"] == "AMBIGUOUS_REPEATED_PRIOR"


def test_induction_validation_recomputes_assessment_and_never_claims_truth():
    examples = [_episode(1, "P1", "COMPLETED"), _episode(2, "P2", "COMPLETED"),
                _episode(3, "P1", "STOPPED")]
    value = {"scope": "VALIDATED_SAME_SCOPE_EXECUTED_DISJOINT_CORRECTIONS",
             "authority": "NONE", "claim_truth": "UNKNOWN",
             "interpretation": "HISTORICAL_SELECTION_BIASED_NOT_CAUSAL_OR_INDEPENDENT_TEST",
             "eligible_links": 3, "unresolved_links": 0, "coverage": "VALIDATED_LINKS_ONLY",
             "examples": examples, "assessment": p._induce_revision_rule(examples)}
    p._validate_induction(value)
    forged = copy.deepcopy(value)
    forged["assessment"]["counterexamples"] = []
    with pytest.raises(ValueError, match="induction assessment"):
        p._validate_induction(forged)
    incomplete = {**value, "eligible_links": 4, "unresolved_links": 1,
                  "coverage": "INCOMPLETE_LINKS", "assessment": None}
    p._validate_induction(incomplete)
    incomplete["assessment"] = value["assessment"]
    with pytest.raises(ValueError, match="induction assessment"):
        p._validate_induction(incomplete)
