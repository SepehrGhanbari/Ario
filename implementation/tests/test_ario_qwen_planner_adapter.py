from pathlib import Path
import json

import ario_planner

from research import ario_qwen_planner_adapter as adapter


def make_workspace(tmp_path: Path):
    implementation = tmp_path / "implementation"
    tests = implementation / "tests"
    implementation.mkdir()
    tests.mkdir()
    (implementation / "ario_planner.py").write_text(
        "\n".join(
            [
                '"""Planner source fixture."""',
                "def request_plan(goal, workspace):",
                "    return build_observation(workspace)",
                "def build_observation(workspace):",
                "    return {'planning_context': []}",
                "# deterministic bounded read-only workflow",
            ]
        ),
        encoding="utf-8",
    )
    (tests / "test_planner_runtime.py").write_text(
        "\n".join(
            [
                "def test_plan_is_deterministic():",
                "    assert 1 + 1 == 2",
            ]
        ),
        encoding="utf-8",
    )
    (implementation / "ario_workflow.py").write_text(
        "def run_workflow(payload):\n    return payload\n",
        encoding="utf-8",
    )
    (tests / "test_workflow_runtime.py").write_text(
        "def test_workflow_is_bounded():\n    assert True\n",
        encoding="utf-8",
    )
    return tmp_path


def recommendation():
    return {
        "implementation_path": "implementation/ario_workflow.py",
        "test_path": "implementation/tests/test_workflow_runtime.py",
        "engineering_question": (
            "Which missing malformed-observation case should be rejected before "
            "the Planner creates deterministic read-only workflow steps?"
        ),
        "rationale": (
            "The selected Planner source and its runtime test are both present in "
            "the bounded planning context for a source-grounded review."
        ),
    }


def context_for(goal, rec=None, *, intent="CONTINUE", kind="ORDINARY"):
    rec = recommendation() if rec is None else rec
    observation = ario_planner.build_observation(goal)
    source = next(
        row for row in observation["planning_context"]
        if row["path"] == "implementation/ario_workflow.py"
    )
    quote = source["content"].splitlines()[0][:100]
    if len(quote) < 8:
        quote = "def request_plan"
    return {
        "intent": intent,
        "reason": "A bounded read-only source review is useful." if intent == "CONTINUE" else "No useful review is needed now.",
        "recommendation": rec if intent == "CONTINUE" else None,
        "deliberation": {
            "kind": kind,
            "basis": None,
            "replacement_claim": None,
            "decision_context": {
                "evidence_state": "SUFFICIENT",
                "inaction_cost": "LOW",
                "inaction_rationale": None,
                "target_reversibility": "NOT_APPLICABLE",
                "target_impact": "LOW",
                "evidence_refs": (
                    [{"path": source["path"], "quote": quote}]
                    if intent == "CONTINUE" else []
                ),
                "competing_opinion_ids": [],
                "conflict_summary": None,
                "reconsideration_trigger": None,
            },
        },
    }


def test_explicit_plan_command_is_separate_from_normal_chat():
    assert adapter.parse_planner_command("/plan review planner") == "review planner"
    assert adapter.parse_planner_command("/PLANNER inspect workflow safety") == "inspect workflow safety"
    assert adapter.parse_planner_command("Please plan a research agenda.") is None
    for incomplete in ("/plan", "/planner", "/plan   "):
        with __import__("pytest").raises(adapter.QwenPlannerError, match="GOAL_EMPTY_OR_MISSING"):
            adapter.parse_planner_command(incomplete)


def test_qwen_planner_uses_ario_deliberation_and_bounded_readonly_workflow(tmp_path):
    root = make_workspace(tmp_path)
    response = json.dumps(context_for(root), ensure_ascii=False)

    plan = adapter.prepare_plan("Review planner runtime safety", response, root)

    assert plan["status"] == "PLANNER_PLAN_READY"
    assert plan["execution_requested"] is False
    assert plan["execution_started"] is False
    assert plan["action_authorization"] == "NONE"
    assert plan["deliberation"]["status"] == "ORDINARY_CHOICE"
    assert plan["deliberation"]["decision_context"]["status"] == "VALIDATED_REPORTED"
    actions = [
        action
        for stage in plan["workflow"]["stages"]
        for action in stage["task"]["actions"]
    ]
    assert 1 <= len(actions) <= ario_planner.MAX_STEPS
    assert all(action["tool"] == "read_text" for action in actions)
    assert {action["path"] for action in actions} == {
        "implementation/ario_workflow.py",
        "implementation/tests/test_workflow_runtime.py",
    }
    assert not (root / "events.jsonl").exists()


def test_qwen_planner_stop_is_valid_and_builds_no_workflow(tmp_path):
    root = make_workspace(tmp_path)
    response = json.dumps(
        context_for(root, intent="STOP", kind="NO_USEFUL_WORK"),
        ensure_ascii=False,
    )

    plan = adapter.prepare_plan("Review planner runtime safety", response, root)

    assert plan["status"] == "PLANNER_STOPPED"
    assert plan["workflow"] is None
    assert plan["execution_started"] is False
    assert plan["action_authorization"] == "NONE"


def test_qwen_planner_rejects_unapproved_path_and_never_builds_workflow(tmp_path):
    root = make_workspace(tmp_path)
    rec = recommendation()
    rec["implementation_path"] = "../outside.py"
    response = json.dumps(context_for(root, rec=rec), ensure_ascii=False)

    try:
        adapter.prepare_plan("Review planner runtime safety", response, root)
    except adapter.QwenPlannerError:
        pass
    else:
        raise AssertionError("unapproved planner path must fail closed")


def test_qwen_planner_rejects_evidence_from_outside_selected_pair(tmp_path):
    root = make_workspace(tmp_path)
    proposal = context_for(root)
    source = next(
        row for row in ario_planner.build_observation(root)["planning_context"]
        if row["path"] == "implementation/ario_planner.py"
    )
    proposal["deliberation"]["decision_context"]["evidence_refs"] = [{
        "path": source["path"],
        "quote": source["content"].splitlines()[0],
    }]
    with __import__("pytest").raises(
        adapter.QwenPlannerError, match="EVIDENCE_OUTSIDE_SELECTED_PAIR"
    ):
        adapter.prepare_plan(
            "Review planner runtime safety",
            json.dumps(proposal, ensure_ascii=False),
            root,
        )


def test_planner_choice_diagnostic_preserves_codes_without_free_text():
    report = {
        "state": "PAUSED_FOR_REVIEW",
        "reason": "UNRESOLVED_DECISION_CONTEXT",
        "reported_reason": "MODEL_PRIVATE_REASON_SHOULD_NOT_BE_STORED",
        "deliberation": {
            "status": "UNRESOLVED",
            "kind": "ORDINARY",
            "diagnostic": None,
            "basis": None,
            "decision_context": {
                "status": "UNRESOLVED",
                "diagnostic": "DECISION_CONTEXT_EVIDENCE_NOT_IN_SENT_CONTEXT",
                "evidence_state": "SUFFICIENT",
                "inaction_cost": "LOW",
                "target_reversibility": "NOT_APPLICABLE",
                "target_impact": "LOW",
                "evidence_refs": [{
                    "path": "implementation/ario_workflow.py",
                    "quote": "MODEL_PRIVATE_EXACT_QUOTE_SHOULD_NOT_BE_STORED",
                }],
                "conflict_summary": "MODEL_PRIVATE_CONFLICT_TEXT_SHOULD_NOT_BE_STORED",
            },
        },
    }

    diagnostic = adapter.planner_choice_diagnostic(report)
    serialized = json.dumps(diagnostic, ensure_ascii=False)

    assert diagnostic["choice"]["reason"] == "UNRESOLVED_DECISION_CONTEXT"
    assert diagnostic["deliberation"]["status"] == "UNRESOLVED"
    assert diagnostic["deliberation"]["decision_context"]["diagnostic"] == (
        "DECISION_CONTEXT_EVIDENCE_NOT_IN_SENT_CONTEXT"
    )
    assert diagnostic["deliberation"]["decision_context"]["evidence_refs"][0]["quote"]["sha256"]
    assert diagnostic["free_text_persisted"] is False
    assert diagnostic["raw_model_response_persisted"] is False
    assert "MODEL_PRIVATE_REASON_SHOULD_NOT_BE_STORED" not in serialized
    assert "MODEL_PRIVATE_EXACT_QUOTE_SHOULD_NOT_BE_STORED" not in serialized
    assert "MODEL_PRIVATE_CONFLICT_TEXT_SHOULD_NOT_BE_STORED" not in serialized


def test_prepare_plan_attaches_bounded_diagnostic_when_deliberation_pauses(tmp_path, monkeypatch):
    root = make_workspace(tmp_path)
    diagnostic_report = {
        "state": "PAUSED_FOR_REVIEW",
        "reason": "UNRESOLVED_DECISION_CONTEXT",
        "deliberation": {
            "status": "UNRESOLVED",
            "kind": "ORDINARY",
            "basis": None,
            "diagnostic": None,
            "decision_context": {
                "status": "UNRESOLVED",
                "diagnostic": "DECISION_CONTEXT_EVIDENCE_NOT_IN_SENT_CONTEXT",
                "evidence_state": "SUFFICIENT",
                "inaction_cost": "LOW",
                "target_reversibility": "NOT_APPLICABLE",
                "target_impact": "LOW",
                "evidence_refs": [],
            },
        },
    }

    def pause(*args, report, **kwargs):
        report.update(diagnostic_report)
        raise ario_planner.PlannerChoiceEnded(dict(report))

    monkeypatch.setattr(ario_planner, "_deliberative_recommendation", pause)
    with __import__("pytest").raises(
        adapter.QwenPlannerError, match="HOLD_PLANNER_PAUSED_OR_DELIBERATION_UNRESOLVED"
    ) as caught:
        adapter.prepare_plan(
            "Review planner runtime safety",
            json.dumps({"intent": "CONTINUE", "reason": "Use current evidence."}),
            root,
        )

    assert caught.value.code == "HOLD_PLANNER_PAUSED_OR_DELIBERATION_UNRESOLVED"
    assert caught.value.diagnostic["choice"]["reason"] == "UNRESOLVED_DECISION_CONTEXT"
    assert caught.value.diagnostic["deliberation"]["decision_context"]["diagnostic"] == (
        "DECISION_CONTEXT_EVIDENCE_NOT_IN_SENT_CONTEXT"
    )
    assert caught.value.diagnostic["workflow_created"] is False
    assert caught.value.diagnostic["execution_started"] is False


def test_qwen_planner_rejects_missing_current_source_quote(tmp_path):
    root = make_workspace(tmp_path)
    proposal = context_for(root)
    proposal["deliberation"]["decision_context"]["evidence_refs"] = [{
        "path": "implementation/ario_workflow.py",
        "quote": "quote not present in the source context",
    }]
    with __import__("pytest").raises(
        adapter.QwenPlannerError, match="PAUSED_OR_DELIBERATION_UNRESOLVED"
    ):
        adapter.prepare_plan(
            "Review planner runtime safety",
            json.dumps(proposal, ensure_ascii=False),
            root,
        )


def test_qwen_planner_rejects_malformed_or_duplicate_json_members(tmp_path):
    root = make_workspace(tmp_path)
    for raw in (
        "{not-json}",
        '{"intent":"STOP","intent":"CONTINUE"}',
    ):
        with __import__("pytest").raises(adapter.QwenPlannerError):
            adapter.prepare_plan("Review planner runtime safety", raw, root)


def test_planner_system_prompt_and_dynamic_schema_are_separate(tmp_path):
    root = make_workspace(tmp_path)
    observation = ario_planner.build_observation(root)
    prompt = adapter.planner_system_prompt(observation)
    schema = adapter.planner_output_schema(observation)

    assert "deliberation" in json.dumps(schema)
    assert "reconsideration trigger" in prompt
    assert "response_format" in prompt
    assert "matching the JSON schema below" not in prompt
    assert "Required JSON schema" not in prompt
    assert '"intent"' not in prompt

    for choice in schema["anyOf"]:
        recommendation_schema = choice["properties"]["recommendation"]
        if recommendation_schema.get("type") == "object":
            assert recommendation_schema["properties"]["implementation_path"]["enum"] == [
                "implementation/ario_workflow.py"
            ]
            assert recommendation_schema["properties"]["test_path"]["enum"] == [
                "implementation/tests/test_workflow_runtime.py"
            ]
    for choice in schema["anyOf"]:
        for context_shape in choice["properties"]["deliberation"]["properties"]["decision_context"].get("anyOf", []):
            evidence_refs = context_shape["properties"].get("evidence_refs")
            if evidence_refs and "items" in evidence_refs:
                assert evidence_refs["items"]["properties"]["path"]["enum"] == [
                    "implementation/ario_workflow.py",
                    "implementation/tests/test_workflow_runtime.py",
                ]

def test_explicit_execution_command_is_distinct_from_plan_and_normal_chat():
    assert adapter.parse_execution_command("/execute review workflow runtime") == "review workflow runtime"
    assert adapter.parse_execution_command("/RUN-READONLY inspect workflow tests") == "inspect workflow tests"
    assert adapter.parse_execution_command("Please execute a read-only review.") is None
    for incomplete in ("/execute", "/run-readonly", "/execute   "):
        with __import__("pytest").raises(adapter.QwenPlannerError, match="EXECUTION_GOAL_EMPTY_OR_MISSING"):
            adapter.parse_execution_command(incomplete)


def test_execute_readonly_plan_runs_ario_workflow_and_fixed_regression_test(tmp_path, monkeypatch):
    import ario_workflow

    root = make_workspace(tmp_path)
    response = json.dumps(context_for(root), ensure_ascii=False)
    plan = adapter.prepare_plan("Review planner runtime safety", response, root)
    captured = {}

    def fake_run_workflow(payload, workspace, ledger_path):
        captured["payload"] = ario_workflow.parse_workflow(payload)
        captured["workspace"] = Path(workspace)
        captured["ledger_path"] = Path(ledger_path)
        ledger_events = [
            {"event": "WORKFLOW_STARTED", "workflow_id": payload["workflow_id"]},
            {
                "event": "TASK_STARTED",
                "task_id": "source-review",
                "goal": "Read the bounded workflow implementation source.",
            },
            {
                "event": "STEP_OBSERVED",
                "task_id": "source-review",
                "step_id": "read-source",
                "tool": "read_text",
                "status": "SUCCEEDED",
                "observation": {
                    "ok": True,
                    "path": "implementation/ario_workflow.py",
                    "content": "def run_workflow(payload): pass",
                },
            },
            {
                "event": "TASK_FINISHED",
                "task_id": "source-review",
                "status": "COMPLETED",
                "exit_code": 0,
            },
            {"event": "WORKFLOW_FINISHED", "workflow_id": payload["workflow_id"]},
        ]
        captured["ledger_path"].write_text(
            "".join(json.dumps(event, sort_keys=True) + "\n" for event in ledger_events),
            encoding="utf-8",
        )
        return {
            "workflow_id": payload["workflow_id"],
            "status": "COMPLETED",
            "stages": [
                {
                    "stage_id": "source-review",
                    "status": "COMPLETED",
                    "task_result": {
                        "steps": [{
                            "step_id": "read-source",
                            "tool": "read_text",
                            "status": "COMPLETED",
                        }]
                    },
                },
                {
                    "stage_id": "qwen-workflow-regression-123",
                    "status": "COMPLETED",
                    "task_result": {
                        "steps": [{
                            "step_id": "workflow-regression-123",
                            "tool": "run_tests",
                            "status": "COMPLETED",
                            "observation": {"exit_code": 0, "stdout": "8 passed"},
                        }]
                    },
                },
            ],
        }

    monkeypatch.setattr(ario_workflow, "run_workflow", fake_run_workflow)
    ledger = tmp_path / "agent-events.jsonl"
    execution = adapter.execute_readonly_plan(
        plan,
        root,
        ledger,
        owner_explicit_request=True,
        run_id="123",
    )

    assert execution["status"] == "COMPLETED"
    assert execution["workflow_id"] == "ARIO-QWEN-EXEC-123"
    assert execution["ledger_event_count"] == 5
    assert len(execution["ledger_sha256"]) == 64
    assert execution["repository_write_performed"] is False
    bridge = execution["execution_memory_bridge"]
    assert bridge["summary"]["steps_observed"] == 1
    assert bridge["summary"]["reported_task_finishes_count"] == 1
    assert bridge["summary"]["triggered_intentions_count"] == 0
    assert bridge["epistemic_contract"]["step_report_source_type"] == "LEDGER_REPORT"
    assert bridge["epistemic_contract"]["step_report_veracity_state"] == "REPORTED_UNVERIFIED"
    assert bridge["epistemic_contract"]["semantic_node_status"] == "RECORDED"
    assert bridge["epistemic_contract"]["not_independent_empirical_proof"] is True
    assert len(bridge["snapshot_sha256"]) == 64
    snapshot = Path(bridge["snapshot_path"]).read_bytes()
    assert len(snapshot) == bridge["snapshot_bytes"]
    assert __import__("hashlib").sha256(snapshot).hexdigest() == bridge["snapshot_sha256"]
    stages = captured["payload"]["stages"]
    assert all(
        action["tool"] == "read_text"
        for stage in stages[:-1]
        for action in stage["task"]["actions"]
    )
    regression = stages[-1]
    assert regression["when"]["status"] == "COMPLETED"
    assert regression["task"]["actions"] == [
        {
            "step_id": "planner-regression-123",
            "tool": "run_tests",
            "test_module": "test_planner_runtime.py",
        },
        {
            "step_id": "agent-regression-123",
            "tool": "run_tests",
            "test_module": "test_agent_runtime.py",
        },
        {
            "step_id": "workflow-regression-123",
            "tool": "run_tests",
            "test_module": "test_workflow_runtime.py",
        },
        {
            "step_id": "qwen-memory-regression-123",
            "tool": "run_tests",
            "test_module": "test_ario_qwen_cognitive_memory.py",
        },
        {
            "step_id": "cognitive-integration-regression-123",
            "tool": "run_tests",
            "test_module": "test_cognitive_memory_integration.py",
        },
        {
            "step_id": "ledger-bridge-regression-123",
            "tool": "run_tests",
            "test_module": "test_ledger_memory_bridge.py",
        },
        {
            "step_id": "memory-consolidation-regression-123",
            "tool": "run_tests",
            "test_module": "test_memory_consolidation.py",
        },
        {
            "step_id": "working-memory-regression-123",
            "tool": "run_tests",
            "test_module": "test_working_memory.py",
        },
    ]
    assert plan["execution_started"] is False
    assert all(
        action["tool"] == "read_text"
        for stage in plan["workflow"]["stages"]
        for action in stage["task"]["actions"]
    )


def test_execute_readonly_plan_requires_owner_explicit_request(tmp_path):
    root = make_workspace(tmp_path)
    plan = adapter.prepare_plan(
        "Review planner runtime safety",
        json.dumps(context_for(root), ensure_ascii=False),
        root,
    )
    with __import__("pytest").raises(
        adapter.QwenPlannerError, match="OWNER_EXECUTION_REQUEST_REQUIRED"
    ):
        adapter.execute_readonly_plan(
            plan,
            root,
            tmp_path / "agent-events.jsonl",
            owner_explicit_request=False,
            run_id="123",
        )


def test_execute_readonly_plan_rejects_model_authored_write_action(tmp_path):
    root = make_workspace(tmp_path)
    plan = adapter.prepare_plan(
        "Review planner runtime safety",
        json.dumps(context_for(root), ensure_ascii=False),
        root,
    )
    plan["workflow"]["stages"][0]["task"]["actions"][0]["tool"] = "replace_text"
    with __import__("pytest").raises(
        adapter.QwenPlannerError, match="MODEL_ACTION_NOT_READONLY"
    ):
        adapter.execute_readonly_plan(
            plan,
            root,
            tmp_path / "agent-events.jsonl",
            owner_explicit_request=True,
            run_id="123",
        )
