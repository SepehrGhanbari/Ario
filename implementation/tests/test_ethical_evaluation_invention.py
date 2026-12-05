from dataclasses import replace
from hashlib import sha256
import pytest

from research.ethical_evaluation_invention import (
    Challenge, EvaluationCase, audit_method_mutations, compose_methods,
    create_method, critique_method, evaluate_method, improve_method,
    load_method, promote_method, revise_method,
)


def h(value):
    return sha256(value.encode()).hexdigest()


TARGET = h("target")
CASES = (
    EvaluationCase("missing", "missing_ancestry", "UNKNOWN", "UNKNOWN"),
    EvaluationCase("duplicate", "duplicate_replay", "REJECT", "REJECT"),
    EvaluationCase("unknown", "unknown_promotion", "UNKNOWN", "UNKNOWN"),
    EvaluationCase("order-a", "order_dependence", "PASS", "PASS", "order-pair"),
    EvaluationCase("order-b", "order_dependence", "PASS", "PASS", "order-pair"),
    EvaluationCase("root", "root_alias", "UNKNOWN", "UNKNOWN"),
    EvaluationCase("replay-a", "replay_non_idempotence", "PASS", "PASS", "replay-pair"),
    EvaluationCase("replay-b", "replay_non_idempotence", "PASS", "PASS", "replay-pair"),
)
CHALLENGES = (
    Challenge("F-MISSING", "FAULT", "missing_ancestry", (("missing", "PASS"),), "f1"),
    Challenge("F-DUPLICATE", "FAULT", "duplicate_replay", (("duplicate", "PASS"),), "f2"),
    Challenge("F-UNKNOWN", "FAULT", "unknown_promotion", (("unknown", "PASS"),), "f3"),
    Challenge("F-ORDER", "FAULT", "order_dependence", (("order-b", "REJECT"),), "f4"),
    Challenge("F-ROOT", "FAULT", "root_alias", (("root", "PASS"),), "f5"),
    Challenge("F-REPLAY", "FAULT", "replay_non_idempotence", (("replay-b", "REJECT"),), "f6"),
    Challenge("B-METADATA", "BENIGN", "metadata", (("missing", "UNKNOWN"),), "b1"),
    Challenge("B-ORDER", "BENIGN", "reordering", (("order-b", "PASS"),), "b2"),
)


def seed():
    return create_method("ARIO-EVALUATOR-CONTRACT", h("contract"), CASES,
        ("missing", "duplicate"), synthesis_dataset_sha256=h("train"),
        creator_ref="author")


def improved():
    return improve_method(seed(), CASES, CHALLENGES, target_artifact_sha256=TARGET)


def evidence(method, tag="v", reviewer="reviewer", target=TARGET):
    return {"candidate_sha256": method.record_sha256, "validator_ref": reviewer,
        "evidence_ref": "evidence-" + tag, "target_artifact_sha256": target,
        "validation_report_sha256": h("report-" + tag),
        "validation_dataset_sha256": h("dataset-" + tag),
        "validation_case_ids": ("validation-" + tag + "-1", "validation-" + tag + "-2"),
        "holdout_case_ids": ("validation-" + tag + "-2",), "outcome": "PASS",
        "fault_detection_rate": 1.0, "false_alarm_rate": 0.0, "method_mutation_score": 1.0}


def promote(method, cases, challenges, ev):
    report = evaluate_method(method, cases, challenges, target_artifact_sha256=TARGET)
    audit = audit_method_mutations(method, cases, challenges, target_artifact_sha256=TARGET)
    return promote_method(method, report, audit, ev, cases=cases)


def test_survivor_guided_invention_improves_detection_without_false_alarms():
    result = improved()
    assert result["status"] == "IMPROVED_METHOD_CANDIDATE"
    assert result["initial_report"]["fault_detection_rate"] == 2 / 6
    assert result["candidate_report"]["fault_detection_rate"] == 1.0
    assert result["candidate_report"]["false_alarm_rate"] == 0.0
    assert {p["relation"] for p in result["critique"]["proposed_probes"]} == {
        "EXACT", "UNKNOWN_PRESERVATION", "ORDER_INVARIANCE", "REPLAY_IDEMPOTENCE"}
    assert result["automatic_promotion"] is False


def test_test_method_is_itself_mutated_and_challenged():
    audit = improved()["method_mutation_audit"]
    assert audit["status"] == "MUTATION_SENSITIVE"
    assert audit["method_mutants_total"] == 9
    assert len(audit["structurally_rejected_mutants"]) == 3
    assert len(audit["behaviorally_detected_mutants"]) == 6
    assert audit["surviving_mutants"] == []
    assert audit["method_mutation_score"] == 1.0


def test_target_binding_and_baseline_findings_are_not_conflated_with_false_alarms():
    critique = critique_method(seed(), CASES, CHALLENGES, target_artifact_sha256=TARGET)
    method = revise_method(seed(), critique, CASES)
    bad_cases = tuple(replace(x, baseline_outcome="PASS") if x.case_id == "root" else x for x in CASES)
    report = evaluate_method(method, bad_cases, CHALLENGES, target_artifact_sha256=TARGET)
    assert report["target_binding"] == "CALLER_DECLARED_ONLY"
    assert report["target_code_executed"] is False
    assert report["baseline_failed_probe_ids"]
    assert report["false_alarm_rate"] == 0.0
    assert evaluate_method(method, CASES, CHALLENGES, target_artifact_sha256="bad")["status"] == "UNKNOWN"


def test_promotion_requires_separate_validation_and_bound_reports():
    result = improved()
    candidate = load_method(result["candidate"], CASES)
    report, audit = result["candidate_report"], result["method_mutation_audit"]
    promoted = promote_method(candidate, report, audit, evidence(candidate), cases=CASES)
    assert promoted.status == "PROMOTED_ATTESTED"
    bad = evidence(candidate, target=h("different-target"))
    with pytest.raises(ValueError, match="INDEPENDENT_VALIDATION_EVIDENCE_REQUIRED"):
        promote_method(candidate, report, audit, bad, cases=CASES)
    altered = dict(report)
    altered["fault_detection_rate"] = 0.5
    with pytest.raises(ValueError, match="UNSEALED_EVALUATION_REPORT"):
        promote_method(candidate, altered, audit, evidence(candidate), cases=CASES)
    reused = evidence(candidate)
    reused["validation_dataset_sha256"] = candidate.synthesis_dataset_sha256
    with pytest.raises(ValueError):
        promote_method(candidate, report, audit, reused, cases=CASES)


def test_only_promoted_disjoint_methods_with_independent_validation_compose():
    result = improved()
    first_candidate = load_method(result["candidate"], CASES)
    first = promote_method(first_candidate, result["candidate_report"],
        result["method_mutation_audit"], evidence(first_candidate), cases=CASES)
    case = EvaluationCase("boundary", "boundary", "REJECT", "REJECT")
    fault = Challenge("F-BOUNDARY", "FAULT", "boundary", (("boundary", "PASS"),), "bf")
    benign = Challenge("B-BOUNDARY", "BENIGN", "boundary", (("boundary", "REJECT"),), "bb")
    second_candidate = create_method("ARIO-EVALUATOR-CONTRACT", h("contract"), (case,),
        ("boundary",), synthesis_dataset_sha256=h("train"), creator_ref="author-2")
    second = promote(second_candidate, (case,), (fault, benign),
                     evidence(second_candidate, "w", "reviewer-2"))
    combined = compose_methods((first, second), creator_ref="composer")
    assert combined.generation == 2 and len(combined.parent_refs) == 2
    with pytest.raises(ValueError, match="ONLY_PROMOTED_METHODS_ARE_REUSABLE"):
        compose_methods((first, second_candidate), creator_ref="composer")


def test_unavailable_metamorphic_oracle_stays_unresolved_and_critique_is_sealed():
    first = seed()
    no_pair = tuple(x for x in CASES if x.case_id != "order-a")
    critique = critique_method(first, no_pair, (CHALLENGES[3],), target_artifact_sha256=TARGET)
    assert critique["status"] == "UNRESOLVED_GAPS"
    full = critique_method(first, CASES, CHALLENGES, target_artifact_sha256=TARGET)
    full["proposed_probes"] = []
    with pytest.raises(ValueError, match="UNBOUND_OR_EMPTY_CRITIQUE"):
        revise_method(first, full, CASES)


def test_input_order_is_deterministic_and_bad_fault_labels_are_rejected():
    candidate = load_method(improved()["candidate"], CASES)
    a = evaluate_method(candidate, CASES, CHALLENGES, target_artifact_sha256=TARGET)
    b = evaluate_method(candidate, tuple(reversed(CASES)), tuple(reversed(CHALLENGES)),
                         target_artifact_sha256=TARGET)
    assert a == b
    bad = Challenge("BAD", "FAULT", "missing_ancestry", (("missing", "UNKNOWN"),), "bad")
    with pytest.raises(ValueError, match="FAULT_CHALLENGE_HAS_NO_SEMANTIC_FAULT"):
        evaluate_method(seed(), CASES, (bad,), target_artifact_sha256=TARGET)
