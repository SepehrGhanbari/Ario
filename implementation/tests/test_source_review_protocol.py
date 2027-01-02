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
    # Byte write keeps the LF budget exact. Path.write_text translates "\\n"
    # to CRLF on Windows and turns a 20000-byte line into 20001 bytes.
    path.write_bytes(text.encode("utf-8"))


def _chunk_line() -> str:
    # One physical line that fills exactly one read budget.
    return ("x" * (MAX_READ_BYTES - 1)) + "\n"


def _file_with_chunks(n: int) -> str:
    return _chunk_line() * n


def test_chunk_fixture_is_one_lf_line_at_the_read_budget(tmp_path):
    path = tmp_path / "budget.txt"
    _write(path, _chunk_line())
    raw = path.read_bytes()
    assert raw == (b"x" * (MAX_READ_BYTES - 1)) + b"\n"
    assert b"\r" not in raw
    assert len(raw) == MAX_READ_BYTES

def test_fixture_writer_preserves_exact_read_byte_boundary(tmp_path):
    exact_path = "exact/at-limit.py"
    exact_line = _chunk_line()
    assert len(exact_line.encode("utf-8")) == MAX_READ_BYTES
    _write(tmp_path / exact_path, exact_line)
    assert len((tmp_path / exact_path).read_bytes()) == MAX_READ_BYTES
    assert len(ario_planner._read_action_chunks(tmp_path, exact_path, "step-exact")) == 1

    oversized_path = "oversized/over-limit.py"
    oversized_line = ("x" * MAX_READ_BYTES) + "\n"
    assert len(oversized_line.encode("utf-8")) == MAX_READ_BYTES + 1
    _write(tmp_path / oversized_path, oversized_line)
    assert len((tmp_path / oversized_path).read_bytes()) == MAX_READ_BYTES + 1
    with pytest.raises(AgentRequestError, match="cannot chunk a line longer"):
        ario_planner._read_action_chunks(tmp_path, oversized_path, "step-oversized")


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
        "Review alternate", _recommendation(other), tmp_path, allowed_pairs=eligible)
    assert prepared["workflow"]["stages"][0]["task"]["actions"][0]["path"] == other[0]


def test_parse_task_still_rejects_nine_actions():
    actions = [
        {"step_id": f"s{i}", "tool": "read_text", "path": "x.py", "start_line": i}
        for i in range(1, 10)
    ]
    with pytest.raises(AgentRequestError):
        parse_task({
            "task_id": "TASK-X",
            "goal": "read",
            "actions": actions,
        })


def test_stage_two_condition_requires_stage_one_completed(tmp_path):
    pair = _pair_workspace(tmp_path, 1, 1)
    workflow = ario_planner.prepare_validated_workflow(
        "Review", _recommendation(pair), tmp_path)["workflow"]
    assert workflow["stages"][1]["when"] == {
        "stage_id": ario_planner.STAGE_READ_IMPLEMENTATION, "status": "COMPLETED"}


def test_stage_one_failure_skips_stage_two(tmp_path):
    pair = _pair_workspace(tmp_path, 1, 1)
    workflow = ario_planner.prepare_validated_workflow(
        "Review", _recommendation(pair), tmp_path)["workflow"]
    path = tmp_path / workflow["stages"][0]["task"]["actions"][0]["path"]
    before = path.read_bytes()
    path.write_bytes(before + b"# changed after plan\n")
    ledger = tmp_path / "events.jsonl"
    outcome = run_workflow(workflow, tmp_path, ledger)
    assert outcome["status"] == "STOPPED"
    assert outcome["stages"][0]["status"] == "STOPPED"
    assert outcome["stages"][1]["status"] == "SKIPPED"
    feedback = ario_planner._failed_review_feedback(workflow, outcome)
    assert feedback is not None
    assert feedback["stage_status"][ario_planner.STAGE_READ_IMPLEMENTATION] == "STOPPED"
    assert feedback["stage_status"][ario_planner.STAGE_READ_TESTS] == "SKIPPED"
    assert feedback["read_coverage"] == "PARTIAL"
    assert set(feedback["excluded_paths"]) == set(pair)


def test_stage_two_failure_stops_workflow(tmp_path):
    pair = _pair_workspace(tmp_path, 1, 1)
    workflow = ario_planner.prepare_validated_workflow(
        "Review", _recommendation(pair), tmp_path)["workflow"]
    # Mutate the test file only after stage 1 would plan against the original bytes.
    test_path = tmp_path / workflow["stages"][1]["task"]["actions"][0]["path"]
    real = run_workflow

    def execute(wf, workspace, ledger):
        # Force boundary change on the second file after the plan is fixed.
        before = test_path.read_bytes()
        test_path.write_bytes(before + b"# boundary\n")
        assert test_path.read_bytes() == before + b"# boundary\n"
        return real(wf, workspace, ledger)

    # Mutate before execution so stage 2 sees the mismatch; stage 1 file unchanged.
    outcome = execute(workflow, tmp_path, tmp_path / "events.jsonl")
    assert outcome["status"] == "STOPPED"
    assert outcome["stages"][0]["status"] == "COMPLETED"
    assert outcome["stages"][1]["status"] == "STOPPED"
    feedback = ario_planner._failed_review_feedback(workflow, outcome)
    assert feedback is not None
    assert feedback["stage_status"][ario_planner.STAGE_READ_TESTS] == "STOPPED"
    assert feedback["read_coverage"] == "PARTIAL"
    assert set(feedback["excluded_paths"]) == set(pair)


def test_stage_two_does_not_run_after_failed_stage_one(tmp_path):
    pair = _pair_workspace(tmp_path, 1, 1)
    workflow = ario_planner.prepare_validated_workflow(
        "Review", _recommendation(pair), tmp_path)["workflow"]
    impl = tmp_path / workflow["stages"][0]["task"]["actions"][0]["path"]
    before = impl.read_bytes()
    impl.write_bytes(before + b"# changed\n")
    assert impl.read_bytes() == before + b"# changed\n"
    outcome = run_workflow(workflow, tmp_path, tmp_path / "events.jsonl")
    assert outcome["stages"][1]["status"] == "SKIPPED"
    events = [json.loads(line) for line in (tmp_path / "events.jsonl").read_text().splitlines()]
    task_ids = [e.get("task_id") for e in events if e.get("event") == "TASK_STARTED"]
    assert task_ids == [workflow["stages"][0]["task"]["task_id"]]


def test_plan_only_creates_no_ledger_and_no_executor(tmp_path, monkeypatch):
    pair = _pair_workspace(tmp_path, 1, 1)
    response = MagicMock()
    response.__enter__.return_value.read.return_value = json.dumps({
        "message": {"content": json.dumps(_recommendation(pair))}
    }).encode()
    monkeypatch.setattr(ario_planner, "_open_local_ollama", MagicMock(return_value=response))
    called = []

    def forbidden(*args, **kwargs):
        called.append(True)
        raise AssertionError("executor must not run in plan-only mode")

    monkeypatch.setattr(ario_planner, "run_workflow", forbidden)
    plan = ario_planner.request_plan("Review the planner", tmp_path)
    assert len(plan["stages"]) == 2
    assert not called
    assert not (tmp_path / "events.jsonl").exists()


def test_execute_two_task_lifecycle_readonly(tmp_path):
    pair = _pair_workspace(tmp_path, 2, 1)
    workflow = ario_planner.prepare_validated_workflow(
        "Review", _recommendation(pair), tmp_path)["workflow"]
    before = {
        path: (tmp_path / path).read_bytes()
        for path in pair
    }
    ledger = tmp_path / "events.jsonl"
    outcome = run_workflow(workflow, tmp_path, ledger)
    assert outcome["status"] == "COMPLETED"
    assert [s["status"] for s in outcome["stages"]] == ["COMPLETED", "COMPLETED"]
    events = [json.loads(line) for line in ledger.read_text().splitlines()]
    kinds = [e["event"] for e in events]
    assert kinds[0] == "WORKFLOW_STARTED"
    assert kinds.count("TASK_STARTED") == 2
    assert kinds.count("TASK_FINISHED") == 2
    assert kinds.count("WORKFLOW_STAGE_OBSERVED") == 2
    assert kinds[-1] == "WORKFLOW_FINISHED"
    for e in events:
        if e["event"] == "STEP_OBSERVED":
            assert e["tool"] == "read_text"
    for path, content in before.items():
        assert (tmp_path / path).read_bytes() == content


def test_experience_capacity_refuses_before_first_task(tmp_path):
    pair = _pair_workspace(tmp_path, 1, 1)
    workflow = ario_planner.prepare_validated_workflow(
        "Review", _recommendation(pair), tmp_path)["workflow"]
    assert REVIEW_EVENT_RESERVE == 24
    assert SOURCE_REVIEW_MAX_READS == 16
    assert REVIEW_LEDGER_RESERVE == 2 * 16 * MAX_READ_BYTES * 6 + 1024 * 1024
    directory = tmp_path / "experience"
    ledger = tmp_path / "events.jsonl"
    # Near the event ceiling so the reservation cannot fit.
    from core.ledger_memory_bridge import MAX_EVENTS
    filler = b'{"event":"PAD"}\n' * (MAX_EVENTS - REVIEW_EVENT_RESERVE + 1)
    ledger.write_bytes(filler)
    exp = Experience(directory, tmp_path, ledger, "Review")
    try:
        with pytest.raises(ValueError, match="RETAINED_CAPACITY_REQUIRED"):
            exp.begin(workflow, {"intent": "CONTINUE"}, list(pair))
        assert not any(directory.glob("*.experience.json"))
    finally:
        exp.close()


def test_live_memory_round_trips_two_stage_ledger(tmp_path):
    pair = _pair_workspace(tmp_path, 1, 1)
    workflow = ario_planner.prepare_validated_workflow(
        "Review", _recommendation(pair), tmp_path)["workflow"]
    ledger = tmp_path / "events.jsonl"
    outcome = run_workflow(workflow, tmp_path, ledger)
    raw = ledger.read_bytes()
    events = [json.loads(line) for line in raw.splitlines()]
    validate_read_stages(workflow, events, sorted(pair))
    assert outcome["status"] == "COMPLETED"


def test_qwen_adapter_keeps_narrow_allowlist_and_total_step_cap(tmp_path):
    assert qwen_adapter.PLANNER_ALLOWED_PAIRS == (
        ("implementation/ario_workflow.py", "implementation/tests/test_workflow_runtime.py"),
    )
    pair = qwen_adapter.PLANNER_ALLOWED_PAIRS[0]
    other = ario_planner.SOURCE_REVIEW_PAIRS[0]
    _write(tmp_path / pair[0], _file_with_chunks(5))
    _write(tmp_path / pair[1], _file_with_chunks(5))
    _write(tmp_path / other[0], _file_with_chunks(1))
    _write(tmp_path / other[1], _file_with_chunks(1))
    # Public planner accepts 5+5 under the two-stage protocol.
    public = ario_planner.prepare_validated_workflow(
        "Review", _recommendation(pair), tmp_path)
    total = sum(len(s["task"]["actions"]) for s in public["workflow"]["stages"])
    assert total == 10
    # Adapter still refuses a total above MAX_STEPS on its own route.
    observation = ario_planner.build_observation(tmp_path)
    response = {
        "intent": "CONTINUE",
        "reason": "A bounded read-only source review is useful.",
        "recommendation": _recommendation(pair),
        "deliberation": {
            "kind": "ORDINARY",
            "basis": None,
            "replacement_claim": None,
            "decision_context": {
                "evidence_state": "SUFFICIENT",
                "inaction_cost": "LOW",
                "inaction_rationale": None,
                "target_reversibility": "NOT_APPLICABLE",
                "target_impact": "LOW",
                "evidence_refs": [{
                    "path": pair[0],
                    "quote": (tmp_path / pair[0]).read_text(encoding="utf-8").splitlines()[0][:80],
                }],
                "competing_opinion_ids": [],
                "conflict_summary": None,
                "reconsideration_trigger": None,
            },
        },
    }
    with pytest.raises(qwen_adapter.QwenPlannerError, match="HOLD_PLANNER_STEP_BOUND"):
        qwen_adapter.prepare_plan("Review planner runtime safety", json.dumps(response), tmp_path)
