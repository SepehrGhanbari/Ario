import json
import hashlib

import pytest
from pathlib import Path

import ario_planner

from research import ario_qwen_dialogue as dialogue
from research import ario_qwen_repository_dialogue as repository_dialogue


ROOT = Path(__file__).resolve().parents[2]


def _planner_response():
    observation = ario_planner.build_observation(ROOT)
    source = next(
        item for item in observation["planning_context"]
        if item["path"] == "implementation/ario_workflow.py"
    )
    quote = next(line.strip() for line in source["content"].splitlines() if len(line.strip()) >= 8)
    return json.dumps({
        "intent": "CONTINUE",
        "reason": "A bounded read-only workflow review is useful.",
        "recommendation": {
            "implementation_path": "implementation/ario_workflow.py",
            "test_path": "implementation/tests/test_workflow_runtime.py",
            "engineering_question": (
                "Which missing branch-condition regression should be added to "
                "the existing bounded workflow execution contract?"
            ),
            "rationale": (
                "The workflow implementation and its corresponding runtime tests "
                "are both available in the bounded Planner context."
            ),
        },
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
                    "path": "implementation/ario_workflow.py",
                    "quote": quote,
                }],
                "competing_opinion_ids": [],
                "conflict_summary": None,
                "reconsideration_trigger": None,
            },
        },
    }, ensure_ascii=False)


def test_explicit_qwen_plan_route_calls_existing_planner_and_keeps_memory(monkeypatch):
    captured = {}
    preflight_capture = {}

    def fake_preflight(messages, model_url, **kwargs):
        preflight_capture["messages"] = messages
        preflight_capture["model_url"] = model_url
        preflight_capture["kwargs"] = kwargs
        return {"status": "WITHIN_BUDGET", "prompt_tokens": 100}

    monkeypatch.setattr(
        repository_dialogue.context_budget,
        "preflight_prompt_tokens",
        fake_preflight,
    )
    monkeypatch.setattr(
        repository_dialogue,
        "ORIGINAL_INFER",
        lambda messages, model_url, *, system_prompt, response_format=None: (
            captured.update(messages=messages, model_url=model_url,
                            system_prompt=system_prompt, response_format=response_format)
            or (_planner_response(), "stop")
        ),
    )
    old_memory = dialogue.CURRENT_COGNITIVE_MEMORY_CONTEXT
    old_system = dialogue.SYSTEM_PROMPT
    dialogue.CURRENT_COGNITIVE_MEMORY_CONTEXT = "MEMORY_CONTEXT_SENTINEL"
    try:
        reply, reason = repository_dialogue.infer_with_repository(
            [{"role": "user", "content": "/plan Review the workflow planner"}],
            model_url="http://127.0.0.1:18080/v1/chat/completions",
        )
    finally:
        dialogue.CURRENT_COGNITIVE_MEMORY_CONTEXT = old_memory

    assert reason == "stop"
    assert "PLANNER_PLAN_READY" in reply
    assert "read-only workflow" in reply
    assert "NOT REQUESTED" in reply
    assert captured["model_url"] == "http://127.0.0.1:18080/v1/chat/completions"
    planner_payload = json.loads(captured["messages"][0]["content"])
    assert planner_payload["cognitive_dialogue_memory"] == "MEMORY_CONTEXT_SENTINEL"
    assert "workspace_observation" not in planner_payload
    assert len(planner_payload["planning_context"]) == 4
    assert captured["response_format"]["type"] == "json_schema"
    assert '"intent"' not in captured["system_prompt"]
    assert len(preflight_capture["messages"]) == 2
    assert preflight_capture["messages"][0] == {
        "role": "system", "content": captured["system_prompt"]
    }
    assert preflight_capture["messages"][1] == captured["messages"][0]
    assert preflight_capture["model_url"] == captured["model_url"]
    assert dialogue.SYSTEM_PROMPT == old_system


def test_regular_repository_dialogue_uses_per_call_retrieval_prompt(monkeypatch):
    captured = {}
    monkeypatch.setattr(
        repository_dialogue.reader,
        "build_repository_context",
        lambda *args, **kwargs: ("READ_ONLY_SOURCE_BUNDLE", {"selected_chunks": 1}),
    )
    monkeypatch.setattr(
        repository_dialogue,
        "ORIGINAL_INFER",
        lambda messages, model_url, *, system_prompt: (
            captured.update(messages=messages, model_url=model_url, system_prompt=system_prompt)
            or ("A source-grounded answer.", "stop")
        ),
    )
    old_memory = dialogue.CURRENT_COGNITIVE_MEMORY_CONTEXT
    old_system = dialogue.SYSTEM_PROMPT
    dialogue.CURRENT_COGNITIVE_MEMORY_CONTEXT = "MEMORY_CONTEXT_SENTINEL"
    try:
        reply, reason = repository_dialogue.infer_with_repository(
            [{"role": "user", "content": "Explain the working memory bound"}]
        )
    finally:
        dialogue.CURRENT_COGNITIVE_MEMORY_CONTEXT = old_memory

    assert (reply, reason) == ("A source-grounded answer.", "stop")
    assert captured["system_prompt"] == repository_dialogue.REPOSITORY_SYSTEM_PROMPT
    assert "MEMORY_CONTEXT_SENTINEL" in captured["messages"][-1]["content"]
    assert "READ_ONLY_SOURCE_BUNDLE" in captured["messages"][-1]["content"]
    assert dialogue.SYSTEM_PROMPT == old_system


def test_planner_output_limit_fails_closed_without_workflow(monkeypatch):
    monkeypatch.setattr(
        repository_dialogue.context_budget,
        "preflight_prompt_tokens",
        lambda *args, **kwargs: {"status": "WITHIN_BUDGET", "prompt_tokens": 100},
    )
    monkeypatch.setattr(
        repository_dialogue,
        "ORIGINAL_INFER",
        lambda messages, model_url, *, system_prompt, response_format=None: ("{}", "length"),
    )
    reply, reason = repository_dialogue._run_ario_planner(
        "Review the workflow planner",
        "http://127.0.0.1:18080/v1/chat/completions",
    )
    assert reason == "length"
    assert "HOLD" in reply
    assert "No workflow was built" in reply
    assert "NOT STARTED" in reply


def test_planner_hold_diagnostic_is_persisted_without_raw_model_text(monkeypatch, tmp_path):
    from research import ario_qwen_planner_adapter as planner_adapter

    monkeypatch.setattr(
        repository_dialogue.context_budget,
        "preflight_prompt_tokens",
        lambda *args, **kwargs: {"status": "WITHIN_BUDGET", "prompt_tokens": 100},
    )
    monkeypatch.setattr(
        repository_dialogue,
        "ORIGINAL_INFER",
        lambda messages, model_url, *, system_prompt, response_format=None: (
            _planner_response(), "stop"
        ),
    )
    synthetic_diagnostic = {
        "schema": "ARIO-QWEN-PLANNER-VALIDATION-DIAGNOSTIC/0.1",
        "status": "HOLD",
        "stage": "PLANNER_DELIBERATION",
        "choice": {"state": "PAUSED_FOR_REVIEW", "reason": "UNRESOLVED_DECISION_CONTEXT"},
        "deliberation": {
            "status": "UNRESOLVED",
            "kind": "ORDINARY",
            "diagnostic": None,
            "basis": {"status": "ABSENT"},
            "decision_context": {
                "status": "UNRESOLVED",
                "diagnostic": "DECISION_CONTEXT_EVIDENCE_NOT_IN_SENT_CONTEXT",
            },
        },
        "free_text_persisted": False,
        "raw_model_response_persisted": False,
        "workflow_created": False,
        "execution_started": False,
        "action_authorization": "NONE",
    }

    def fail_validation(*args, **kwargs):
        raise planner_adapter.QwenPlannerError(
            "HOLD_PLANNER_PAUSED_OR_DELIBERATION_UNRESOLVED",
            diagnostic=synthetic_diagnostic,
        )

    monkeypatch.setattr(planner_adapter, "prepare_plan", fail_validation)
    monkeypatch.setattr(
        planner_adapter,
        "execute_readonly_plan",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("Plan-only validation must never execute a workflow")
        ),
    )
    monkeypatch.setenv("GITHUB_RUN_ID", "987654")
    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path))

    reply, reason = repository_dialogue._run_ario_planner(
        "Review the workflow planner",
        "http://127.0.0.1:18080/v1/chat/completions",
    )

    manifest_path = tmp_path / "ario-planner-context-987654.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert reason == "stop"
    assert "HOLD_PLANNER_PAUSED_OR_DELIBERATION_UNRESOLVED" in reply
    assert "detailed bounded diagnostics" in reply.lower()
    assert manifest["planner_validation"]["choice"]["reason"] == (
        "UNRESOLVED_DECISION_CONTEXT"
    )
    assert manifest["planner_validation"]["deliberation"]["decision_context"]["diagnostic"] == (
        "DECISION_CONTEXT_EVIDENCE_NOT_IN_SENT_CONTEXT"
    )
    assert manifest["planner_validation"]["raw_model_response_persisted"] is False
    assert manifest["planner_validation"]["model_response"]["raw_response_persisted"] is False
    assert manifest["planner_validation"]["workflow_created"] is False
    assert manifest["planner_validation"]["execution_started"] is False
    assert "HOLD_PLANNER_PLAN_READY" not in json.dumps(manifest)


def test_planner_preflight_failure_holds_before_any_inference_or_execution(monkeypatch):
    def fail_preflight(*args, **kwargs):
        raise repository_dialogue.context_budget.PlannerContextPreflightError(
            "HOLD_PLANNER_CONTEXT_BUDGET",
            {"prompt_tokens": 8_977, "context_window": 12_288},
        )

    def unexpected_infer(*args, **kwargs):
        raise AssertionError("Inference must not run when preflight fails")

    monkeypatch.setattr(
        repository_dialogue.context_budget,
        "preflight_prompt_tokens",
        fail_preflight,
    )
    monkeypatch.setattr(repository_dialogue, "ORIGINAL_INFER", unexpected_infer)
    reply, reason = repository_dialogue._run_ario_planner(
        "Review the workflow planner",
        "http://127.0.0.1:18080/v1/chat/completions",
        execute_requested=True,
    )

    assert reason == "stop"
    assert "HOLD_PLANNER_CONTEXT_BUDGET" in reply
    assert "No chat-completion inference request was sent" in reply
    assert "NOT STARTED" in reply



def test_fast_memory_issue_only_route_skips_repository_retrieval_and_keeps_issue_memory(monkeypatch):
    captured = {}

    def unexpected_repository_retrieval(*args, **kwargs):
        raise AssertionError("Fast Memory issue-only mode must not scan the repository")

    monkeypatch.setattr(
        repository_dialogue.reader,
        "build_repository_context",
        unexpected_repository_retrieval,
    )
    monkeypatch.setattr(
        repository_dialogue,
        "ORIGINAL_INFER",
        lambda messages, model_url, *, system_prompt: (
            captured.update(messages=messages, model_url=model_url, system_prompt=system_prompt)
            or ("A bounded issue-and-memory answer.", "stop")
        ),
    )
    old_memory = dialogue.CURRENT_COGNITIVE_MEMORY_CONTEXT
    dialogue.CURRENT_COGNITIVE_MEMORY_CONTEXT = "ARIO_MEMORY_CONTEXT_SENTINEL"
    try:
        reply, reason = repository_dialogue.infer_with_repository(
            [
                {"role": "assistant", "content": "Earlier Qwen reply from the Issue #574 ledger."},
                {
                    "role": "user",
                    "content": (
                        repository_dialogue.FAST_MEMORY_ISSUE_ONLY_MARKER
                        + "\nUse the two supplied Fast Memory records as historical evidence."
                    ),
                },
            ],
            model_url="http://127.0.0.1:18080/v1/chat/completions",
        )
    finally:
        dialogue.CURRENT_COGNITIVE_MEMORY_CONTEXT = old_memory

    assert (reply, reason) == ("A bounded issue-and-memory answer.", "stop")
    assert captured["model_url"] == "http://127.0.0.1:18080/v1/chat/completions"
    assert captured["system_prompt"] == repository_dialogue.FAST_MEMORY_ISSUE_ONLY_SYSTEM_PROMPT
    assert "Use the two supplied Fast Memory records" in captured["messages"][-1]["content"]
    assert "ARIO_MEMORY_CONTEXT_SENTINEL" in captured["messages"][-1]["content"]
    assert "Earlier Qwen reply from the Issue #574 ledger." in captured["messages"][0]["content"]



def test_fast_memory_ablation_on_and_off_differ_only_by_explicit_records(monkeypatch):
    captured = []

    def unexpected_repository_retrieval(*args, **kwargs):
        raise AssertionError("Ablation arms must not scan the repository")

    monkeypatch.setattr(
        repository_dialogue.reader,
        "build_repository_context",
        unexpected_repository_retrieval,
    )

    def fake_infer(messages, model_url, *, system_prompt):
        captured.append({
            "messages": messages,
            "model_url": model_url,
            "system_prompt": system_prompt,
        })
        return ("Controlled ablation response.", "stop")

    monkeypatch.setattr(repository_dialogue, "ORIGINAL_INFER", fake_infer)
    old_memory = dialogue.CURRENT_COGNITIVE_MEMORY_CONTEXT
    dialogue.CURRENT_COGNITIVE_MEMORY_CONTEXT = "MUST_NOT_REACH_EITHER_ARM"
    task = (
        "Answer in Persian. Assess identity and the self-in-time account. "
        "Separate explicit source statements, inference, critique, and unknowns."
    )
    memory_records = (
        "\n\n----- BEGIN EXPLICIT FAST MEMORY RECORDS -----\n"
        "[QWEN comment_id=8012038533 epistemic_status=RECORDED_NOT_VERIFIED]\n"
        "Identity may be updated through past experience and interpretation of inputs.\n"
        "[QWEN comment_id=8028529358 epistemic_status=RECORDED_NOT_VERIFIED]\n"
        "The self-in-time account describes past causal influence and possible futures."
        "\n----- END EXPLICIT FAST MEMORY RECORDS -----"
    )
    try:
        on_reply, on_reason = repository_dialogue.infer_with_repository(
            [
                {"role": "assistant", "content": "A prior turn that must be discarded."},
                {
                    "role": "user",
                    "content": repository_dialogue.FAST_MEMORY_ABLATION_ON_MARKER + "\n" + task + memory_records,
                },
            ],
            model_url="http://127.0.0.1:18080/v1/chat/completions",
        )
        off_reply, off_reason = repository_dialogue.infer_with_repository(
            [
                {"role": "assistant", "content": "A different prior turn that must also be discarded."},
                {
                    "role": "user",
                    "content": repository_dialogue.FAST_MEMORY_ABLATION_OFF_MARKER + "\n" + task,
                },
            ],
            model_url="http://127.0.0.1:18080/v1/chat/completions",
        )
    finally:
        dialogue.CURRENT_COGNITIVE_MEMORY_CONTEXT = old_memory

    assert (on_reply, on_reason) == ("Controlled ablation response.", "stop")
    assert (off_reply, off_reason) == ("Controlled ablation response.", "stop")
    assert len(captured) == 2
    assert all(len(item["messages"]) == 1 for item in captured)
    assert all(item["messages"][0]["role"] == "user" for item in captured)
    assert all(item["system_prompt"] == repository_dialogue.FAST_MEMORY_ABLATION_SYSTEM_PROMPT for item in captured)
    assert "MEMORY PROVENANCE OUTPUT CONTRACT" in repository_dialogue.FAST_MEMORY_ABLATION_SYSTEM_PROMPT
    assert "RECORDED_NOT_VERIFIED" in repository_dialogue.FAST_MEMORY_ABLATION_SYSTEM_PROMPT
    assert "## منابع حافظه و ادعاهای صریح" in repository_dialogue.FAST_MEMORY_ABLATION_SYSTEM_PROMPT
    assert "[evidence: «verbatim contiguous excerpt copied from that same record»]" in repository_dialogue.FAST_MEMORY_ABLATION_SYSTEM_PROMPT
    assert "never attach a quote from one record to another record's ID" in repository_dialogue.FAST_MEMORY_ABLATION_SYSTEM_PROMPT
    assert all(item["model_url"] == "http://127.0.0.1:18080/v1/chat/completions" for item in captured)
    assert captured[0]["messages"][0]["content"].startswith(task)
    assert captured[1]["messages"][0]["content"] == task
    assert "8012038533" in captured[0]["messages"][0]["content"]
    assert "8028529358" in captured[0]["messages"][0]["content"]
    assert "8012038533" not in captured[1]["messages"][0]["content"]
    assert "8028529358" not in captured[1]["messages"][0]["content"]
    assert all("MUST_NOT_REACH_EITHER_ARM" not in item["messages"][0]["content"] for item in captured)
    assert all("prior turn" not in item["messages"][0]["content"] for item in captured)


@pytest.mark.parametrize("mode", ["success", "token_hold", "character_hold", "inference_hold", "completion_hold"])
def test_explicit_execute_route_runs_ario_agent_then_returns_to_qwen(monkeypatch, tmp_path, mode):
    from research import ario_qwen_planner_adapter as planner_adapter

    captured = []
    preflights = []
    calls = []
    def fake_preflight(messages, *args, **kwargs):
        preflights.append((messages, kwargs))
        if len(preflights) == 2 and mode == "token_hold":
            raise repository_dialogue.context_budget.PlannerContextPreflightError(
                "HOLD_PLANNER_CONTEXT_BUDGET", {"prompt_tokens": 99999}
            )
        return {"status": "WITHIN_BUDGET", "prompt_tokens": 100}
    monkeypatch.setattr(repository_dialogue.context_budget, "preflight_prompt_tokens", fake_preflight)
    execution = {
        "workflow_id": "ARIO-QWEN-EXEC-123",
        "status": "COMPLETED",
        "ledger_event_count": 8,
        "ledger_sha256": "a" * 64,
        "repository_write_performed": False,
        "execution_memory_bridge": {
            "ledger_sha256_checked": "a" * 64,
            "summary": {
                "total_events_read": 8,
                "steps_observed": 4,
                "reported_task_finishes_count": 3,
                "triggered_intentions_count": 0,
            },
            "source_attributions": 7,
            "semantic_nodes": [{"node_id": "node-1", "status": "RECORDED"}],
            "epistemic_contract": {
                "step_report_source_type": "LEDGER_REPORT",
                "step_report_veracity_state": "REPORTED_UNVERIFIED",
                "semantic_node_status": "RECORDED",
                "prospective_intentions_triggered": 0,
                "not_independent_empirical_proof": True,
            },
            "snapshot_sha256": "b" * 64,
            "snapshot_bytes": 2048,
            "snapshot_path": "agent-events.cognitive-memory.json",
        },
        "result": {
            "status": "COMPLETED",
            "stages": [
                {
                    "stage_id": "source-review",
                    "status": "COMPLETED",
                    "task_result": {
                        "steps": [{
                            "step_id": "source",
                            "tool": "read_text",
                            "status": "COMPLETED",
                            "observation": {
                                "path": "implementation/ario_workflow.py",
                                "start_line": 1,
                                "next_start_line": 3,
                                "truncated": False,
                                "content": "def specimen():\n    return 1\n" if mode != "character_hold" else "x" * 30_001,
                            },
                        }]
                    },
                },
                {
                    "stage_id": "workflow-regression",
                    "status": "COMPLETED",
                    "task_result": {
                        "steps": [{
                            "step_id": "regression",
                            "tool": "run_tests",
                            "status": "COMPLETED",
                            "observation": {"exit_code": 0, "stdout": "8 passed"},
                        }]
                    },
                },
            ],
        },
    }

    def fake_infer(messages, model_url, *, system_prompt, response_format=None):
        captured.append({
            "messages": messages,
            "model_url": model_url,
            "system_prompt": system_prompt,
            "response_format": response_format,
        })
        if len(captured) == 1:
            return _planner_response(), "stop"
        if mode == "inference_hold":
            raise RuntimeError("simulated review transport failure")
        return "The executed workflow and its test result support a bounded review.", ("length" if mode == "completion_hold" else "stop")

    monkeypatch.setattr(repository_dialogue, "ORIGINAL_INFER", fake_infer)
    monkeypatch.setattr(
        planner_adapter,
        "execute_readonly_plan",
        lambda *args, **kwargs: (calls.append(True) or execution),
    )
    monkeypatch.setenv("GITHUB_RUN_ID", "123")
    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path))
    old_memory = dialogue.CURRENT_COGNITIVE_MEMORY_CONTEXT
    dialogue.CURRENT_COGNITIVE_MEMORY_CONTEXT = "ARIO_MEMORY_SENTINEL"
    try:
        reply, reason = repository_dialogue.infer_with_repository(
            [{"role": "user", "content": "/execute review the Ario workflow runtime"}],
            model_url="http://127.0.0.1:18080/v1/chat/completions",
        )
    finally:
        dialogue.CURRENT_COGNITIVE_MEMORY_CONTEXT = old_memory

    assert reason == "stop"
    assert len(calls) == 1
    assert len(captured) == (2 if mode in ("success", "inference_hold", "completion_hold") else 1)
    assert len(preflights) == (1 if mode == "character_hold" else 2)
    manifest = json.loads((tmp_path / "ario-planner-context-123.json").read_text())
    if mode != "success":
        assert "Qwen post-execution review · HOLD" in reply
        assert "Ario Agent / Workflow execution receipt" in reply
        assert "COMPLETED" in reply
        assert "NOT REQUESTED" not in reply
        assert manifest["execution_review"]["status"] == "HOLD"
        return
    assert manifest["execution_review"]["status"] == "RESPONSE_RECEIVED"
    assert manifest["execution_review"]["completion_integrity"] == "PASS"
    assert preflights[1][0] == [
        {"role": "system", "content": captured[1]["system_prompt"]}, *captured[1]["messages"]
    ]
    assert "prior_dialogue_memory" in manifest["execution_review"]
    assert "ARIO_MEMORY_SENTINEL" not in captured[1]["messages"][0]["content"]
    assert "def specimen():\n    return 1\n" in captured[1]["messages"][0]["content"]
    planner_payload = json.loads(captured[0]["messages"][0]["content"])
    assert planner_payload["cognitive_dialogue_memory"] == "ARIO_MEMORY_SENTINEL"
    assert planner_payload["limits"]["owner_execution_request"] == "EXPLICIT_READ_ONLY_EXECUTION"
    assert captured[1]["system_prompt"] == repository_dialogue.EXECUTION_REVIEW_SYSTEM_PROMPT
    assert "actual_ario_execution" in captured[1]["messages"][0]["content"]
    assert "execution_memory_bridge" in captured[1]["messages"][0]["content"]
    assert "LEDGER_REPORT" in captured[1]["messages"][0]["content"]
    assert "8 passed" in captured[1]["messages"][0]["content"]
    assert "EpistemicLedgerBridge audit" in reply
    assert "Ario Agent / Workflow execution receipt" in reply
    assert "ARIO-QWEN-EXEC-123" in reply
    assert "Ledger SHA-256" in reply
    assert "Repository writes: NONE" in reply


def test_execution_review_preserves_source_framing_and_unknown_fields():
    read = {"step_id": "read", "tool": "read_text", "status": "SUCCEEDED",
            "observation": {"path": "implementation/ario_workflow.py", "start_line": 9,
                            "next_start_line": 10, "truncated": True, "content": "line\n"}}
    test = {"step_id": "test", "tool": "run_tests", "status": "FAILED",
            "observation": {"exit_code": 1, "stdout": "private prefix\n1 failed\n", "stderr": ""}}
    execution = {"workflow_id": "ARIO-QWEN-EXEC-42", "status": "STOPPED",
                 "result": {"stages": [{"stage_id": "stage", "status": "STOPPED",
                                        "task_result": {"steps": [read, test]}}]}}
    packet, manifest = repository_dialogue._execution_review_packet("review", execution)
    assert packet.endswith("\n[S1]\nline\n")
    assert "STOPPED" in packet and '"FAILED",1,"1 failed",0' in packet
    assert "private prefix" not in packet
    assert manifest["source_spans"][0][-1] == hashlib.sha256(b"line\n").hexdigest()
    assert manifest["test_stream_bindings"][0][2] == hashlib.sha256(b"private prefix\n1 failed\n").hexdigest()
    assert manifest["ledger_sha256"] is None
    read["observation"]["content"] = "[S1]"
    with pytest.raises(ValueError, match="HOLD_EXECUTION_REVIEW_SOURCE_MARKER_COLLISION"):
        repository_dialogue._execution_review_packet("review", execution)
    del read["observation"]["content"]
    with pytest.raises(ValueError, match="HOLD_EXECUTION_REVIEW_SOURCE_CONTENT_MISSING"):
        repository_dialogue._execution_review_packet("review", execution)
