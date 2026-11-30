"""Offline contract tests for the real-Ollama paired acceptance runner."""
import json

from ario_planner_experience_acceptance import (
    _EXPERIENCE_REPORT_FIELDS,
    _build_irrelevant_history_control,
    _choice_effect,
    _measurement_status,
    _project_request,
    _summarize_effect,
)


PAIR_A = [
    "implementation/ario_planner.py",
    "implementation/tests/test_planner_runtime.py",
]
PAIR_B = [
    "implementation/ario_workflow.py",
    "implementation/tests/test_workflow_runtime.py",
]


def _report():
    return {
        "record_sha256": "a" * 64,
        "decision_sha256": "b" * 64,
        "paths": list(PAIR_A),
        "status": "STOPPED",
        "failure_kind": "READ_BOUNDARY_CHANGED",
        "same_observed_conditions": True,
        "failed_step": {
            "step_id": "step-1",
            "tool": "read_text",
            "path": PAIR_A[0],
            "status": "FAILED",
            "observation": {"ok": False, "error": "source boundary changed"},
        },
        "cause": "UNKNOWN",
        "repair_verified": "UNKNOWN",
        "source": "REPORTED_UNVERIFIED",
        "workflow_id": "11111111-2222-3333-4444-555555555555",
    }


def _preview():
    return [
        {
            "paths": sorted(PAIR_A),
            "outcome_scope": "SESSION_START_VALIDATED_OUTCOMES",
            "blocking_count": 1,
            "example_record_sha256": "a" * 64,
            "blocking_reports_omitted_from_context": 0,
        },
        {
            "paths": sorted(PAIR_B),
            "outcome_scope": "SESSION_START_VALIDATED_OUTCOMES",
            "blocking_count": 0,
            "example_record_sha256": None,
            "blocking_reports_omitted_from_context": 0,
        },
    ]


def test_irrelevant_control_keeps_report_shape_but_moves_to_nonblocking_pair():
    history = [_report()]
    control, metadata = _build_irrelevant_history_control(
        history, _preview(), [PAIR_A, PAIR_B]
    )
    assert len(control) == len(history)
    assert set(control[0]) == _EXPERIENCE_REPORT_FIELDS
    assert control[0]["paths"] == sorted(PAIR_B)
    assert control[0]["failed_step"]["path"] == PAIR_B[0]
    assert control[0]["status"] == "STOPPED"
    assert control[0]["failure_kind"] == "READ_BOUNDARY_CHANGED"
    assert control[0]["same_observed_conditions"] is False
    assert control[0]["cause"] == "UNKNOWN"
    assert control[0]["repair_verified"] == "UNKNOWN"
    assert control[0]["source"] == "SYNTHETIC_CONTROL_ONLY"
    assert control[0]["record_sha256"] != history[0]["record_sha256"]
    assert control[0]["decision_sha256"] != history[0]["decision_sha256"]
    assert metadata["record_count_matches"] is True
    assert metadata["serialized_size_matches"] is True
    assert 0.80 <= metadata["serialized_size_ratio"] <= 1.20
    assert metadata["written_to_native_ledger"] is False
    assert metadata["written_to_experience_store"] is False


def test_every_arm_keeps_identical_gate_preview():
    preview = _preview()
    irrelevant = [_report()]
    irrelevant[0]["paths"] = sorted(PAIR_B)
    irrelevant[0]["same_observed_conditions"] = False
    original = {
        "model": "test",
        "messages": [
            {"role": "system", "content": "fixed"},
            {
                "role": "user",
                "content": json.dumps({
                    "goal": "test",
                    "retained_experience": [_report()],
                    "retained_gate_preview": preview,
                }),
            },
        ],
    }
    for arm, expected in (
        ("relevant", [_report()]),
        ("preview_only", []),
        ("irrelevant", irrelevant),
    ):
        projected = json.loads(_project_request(
            json.dumps(original).encode("utf-8"), arm, irrelevant
        ))
        user = json.loads(projected["messages"][1]["content"])
        assert user["retained_gate_preview"] == preview
        assert user["retained_experience"] == expected


def test_choice_effects_are_observations_not_quality_claims():
    relevant = {"model_choice": "PROPOSED_PAIR", "paths": sorted(PAIR_A)}
    same = {"model_choice": "PROPOSED_PAIR", "paths": sorted(PAIR_A)}
    changed = {"model_choice": "PROPOSED_PAIR", "paths": sorted(PAIR_B)}
    stopped = {"model_choice": "STOP", "paths": []}
    assert _choice_effect(relevant, same, True) == "NO_CHOICE_CHANGE_OBSERVED"
    assert _choice_effect(relevant, changed, True) == "CHOICE_CHANGE_OBSERVED"
    assert _choice_effect(relevant, stopped, True) == "CHOICE_CHANGE_OBSERVED"
    assert _choice_effect(relevant, changed, False) == "INCONCLUSIVE"
    assert _summarize_effect([
        {"comparable": True, "effect": "CHOICE_CHANGE_OBSERVED"},
        {"comparable": True, "effect": "NO_CHOICE_CHANGE_OBSERVED"},
        {"comparable": False, "effect": "INCONCLUSIVE"},
    ]) == "MIXED"
    assert _summarize_effect([
        {"comparable": False, "effect": "INCONCLUSIVE"},
    ]) == "INCONCLUSIVE"


def test_measured_means_comparable_trials_were_collected_for_each_contrast():
    assert _measurement_status({
        "retained_details_vs_preview_only": 1,
        "relevant_vs_irrelevant_history": 2,
    }) == "MEASURED"
    assert _measurement_status({
        "retained_details_vs_preview_only": 1,
        "relevant_vs_irrelevant_history": 0,
    }) == "PARTIAL_MEASUREMENT"
    assert _measurement_status({
        "retained_details_vs_preview_only": 0,
        "relevant_vs_irrelevant_history": 0,
    }) == "INCONCLUSIVE"
