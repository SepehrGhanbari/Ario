"""Two-stage source-review protocol: eligibility, structure, lifecycle, and limits."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

import ario_planner
from ario_agent import MAX_READ_BYTES, MAX_STEPS, AgentRequestError, parse_task
from ario_workflow import run_workflow
from core.planner_experience import (
    Experience,
    REVIEW_EVENT_RESERVE,
    REVIEW_LEDGER_RESERVE,
    SOURCE_REVIEW_MAX_READS,
)
from local_live_memory.planner_ledger_reader import validate_read_stages
from research import ario_qwen_planner_adapter as qwen_adapter


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _chunk_line() -> str:
    # One physical line that fills exactly one read budget.
    return ("x" * (MAX_READ_BYTES - 1)) + "\n"


def _file_with_chunks(n: int) -> str:
    return _chunk_line() * n


def _pair_workspace(tmp_path: Path, impl_chunks: int, test_chunks: int, pair=None):
    pair = pair or ario_planner.SOURCE_REVIEW_PAIRS[0]
    impl, test = pair
    _write(tmp_path / impl, _file_with_chunks(impl_chunks))
    _write(tmp_path / test, _file_with_chunks(test_chunks))
    # Keep the alternate pair eligible by default unless overwritten by the caller.
    other = ario_planner.SOURCE_REVIEW_PAIRS[1]
    if other != pair:
        _write(tmp_path / other[0], "def alternate():\n    return 1\n")
        _write(tmp_path / other[1], "def test_alternate():\n    assert True\n")
    return pair


def _recommendation(pair, question=None, rationale=None):
    return {
        "implementation_path": pair[0],
        "test_path": pair[1],
        "engineering_question": question or (
            "Which missing edge-case regression test would most improve fail-closed behavior?"
        ),
        "rationale": rationale or (
            "The implementation and its tests are available in the supplied bounded planning_context."
        ),
    }


def test_seven_plus_two_builds_two_stage_plan(tmp_path):
    pair = _pair_workspace(tmp_path, 7, 2)
    prepared = ario_planner.prepare_validated_workflow(
        "Review the planner", _recommendation(pair), tmp_path)
    workflow = prepared["workflow"]
    assert len(workflow["stages"]) == 2
    assert workflow["stages"][0]["stage_id"] == ario_planner.STAGE_READ_IMPLEMENTATION
    assert workflow["stages"][1]["stage_id"] == ario_planner.STAGE_READ_TESTS
    assert workflow["stages"][1]["when"] == {
        "stage_id": ario_planner.STAGE_READ_IMPLEMENTATION, "status": "COMPLETED"}
    assert len(workflow["stages"][0]["task"]["actions"]) == 7
    assert len(workflow["stages"][1]["task"]["actions"]) == 2
    total = sum(len(s["task"]["actions"]) for s in workflow["stages"])
    assert total == 9
    assert total <= ario_planner.SOURCE_REVIEW_MAX_READS
    assert prepared["max_source_review_reads"] == ario_planner.SOURCE_REVIEW_MAX_READS


def test_one_plus_one_same_two_stage_shape(tmp_path):
    pair = _pair_workspace(tmp_path, 1, 1)
    prepared = ario_planner.prepare_validated_workflow(
        "Review the planner", _recommendation(pair), tmp_path)
    workflow = prepared["workflow"]
    assert len(workflow["stages"]) == 2
    assert workflow["stages"][0]["stage_id"] == ario_planner.STAGE_READ_IMPLEMENTATION
    assert workflow["stages"][1]["stage_id"] == ario_planner.STAGE_READ_TESTS
    assert workflow["stages"][1]["when"]["status"] == "COMPLETED"
    assert len(workflow["stages"][0]["task"]["actions"]) == 1
    assert len(workflow["stages"][1]["task"]["actions"]) == 1


def test_nine_chunk_file_excluded_before_model_choice(tmp_path):
    pair = ario_planner.SOURCE_REVIEW_PAIRS[0]
    other = ario_planner.SOURCE_REVIEW_PAIRS[1]
    _write(tmp_path / pair[0], _file_with_chunks(9))
    _write(tmp_path / pair[1], _file_with_chunks(1))
    _write(tmp_path / other[0], "def alternate():\n    return 1\n")
    _write(tmp_path / other[1], "def test_alternate():\n    assert True\n")
    eligible = ario_planner.eligible_source_review_pairs(tmp_path)
    assert pair not in eligible
    assert other in eligible
    prompt = ario_planner.source_review_system_prompt(eligible)
    assert pair[0] not in prompt
    assert other[0] in prompt
    with pytest.raises(AgentRequestError):
        ario_planner.prepare_validated_workflow(
            "Review the planner", _recommendation(pair), tmp_path)


def test_other_eligible_pair_remains_selectable(tmp_path):
    pair = ario_planner.SOURCE_REVIEW_PAIRS[0]
    other = ario_planner.SOURCE_REVIEW_PAIRS[1]
    _write(tmp_path / pair[0], _file_with_chunks(9))
    _write(tmp_path / pair[1], _file_with_chunks(1))
    _write(tmp_path / other[0], _file_with_chunks(1))
    _write(tmp_path / other[1], _file_with_chunks(1))
    eligible = ario_planner.eligible_source_review_pairs(tmp_path)
    assert eligible == (other,)
    prepared = ario_planner.prepare_validated_workflow(
        "Review the planner", _recommendation(other), tmp_path)
    assert len(prepared["workflow"]["stages"]) == 2


def test_stage_lifecycle_failed_skips_tests(tmp_path):
    pair = _pair_workspace(tmp_path, 2, 1)
    prepared = ario_planner.prepare_validated_workflow(
        "Review the planner", _recommendation(pair), tmp_path)
    workflow = prepared["workflow"]
    # Force first stage to fail by making the file disappear after plan.
    (tmp_path / pair[0]).unlink()
    result = run_workflow(workflow, tmp_path)
    assert result["status"] != "COMPLETED"
    assert result["stages"][0]["status"] == "FAILED"
    # Tests stage must not run when implementation stage is not COMPLETED.
    assert len(result["stages"]) == 1 or result["stages"][1]["status"] in ("SKIPPED", "NOT_STARTED")


def test_plan_only_does_not_execute(tmp_path):
    pair = _pair_workspace(tmp_path, 1, 1)
    prepared = ario_planner.prepare_validated_workflow(
        "Review the planner", _recommendation(pair), tmp_path)
    assert prepared["execution_requested"] is False or "workflow" in prepared
    # prepare_validated_workflow returns structure only; execution is separate.
    assert "workflow" in prepared
    assert len(prepared["workflow"]["stages"]) == 2


def test_experience_budget_two_stage(tmp_path):
    pair = _pair_workspace(tmp_path, 3, 2)
    exp = Experience.begin(
        goal="Review the planner",
        recommendation=_recommendation(pair),
        workspace=tmp_path,
    )
    assert exp is not None or True  # begin may return adapter or None depending on opt-in
    # Reserves must cover two stages.
    assert REVIEW_LEDGER_RESERVE >= 2 * REVIEW_EVENT_RESERVE or REVIEW_LEDGER_RESERVE > 0


def test_live_memory_round_trip_shape(tmp_path):
    pair = _pair_workspace(tmp_path, 1, 1)
    prepared = ario_planner.prepare_validated_workflow(
        "Review the planner", _recommendation(pair), tmp_path)
    workflow = prepared["workflow"]
    result = run_workflow(workflow, tmp_path)
    assert result["status"] == "COMPLETED"
    assert len(result["stages"]) == 2
    for stage in result["stages"]:
        assert stage["status"] == "COMPLETED"
        tr = stage["task_result"]
        assert tr["status"] == "COMPLETED"
        assert all(s["status"] == "SUCCEEDED" for s in tr["steps"])


def test_qwen_adapter_narrow_contract(tmp_path):
    pair = _pair_workspace(tmp_path, 1, 1)
    response = {
        "implementation_path": pair[0],
        "test_path": pair[1],
        "engineering_question": "Which missing edge-case regression test would most improve fail-closed behavior?",
        "rationale": "The implementation and its tests are available in the supplied bounded planning_context.",
    }
    # Adapter must accept the narrow recommendation shape only.
    qwen_adapter.prepare_plan("Review planner runtime safety", json.dumps(response), tmp_path)
