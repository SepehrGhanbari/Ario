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


def test_planner_system_prompt_uses_choice_and_deliberation_schema_without_conflicting_shape(tmp_path):
    root = make_workspace(tmp_path)
    observation = ario_planner.build_observation(root)
    prompt = adapter.planner_system_prompt(observation)

    assert "matching the JSON schema below" in prompt
    assert "deliberation" in prompt
    assert "reconsideration trigger" in prompt
    assert "Return ONLY one JSON object with exactly these keys" not in prompt
    assert '"intent"' in prompt
    schema = json.loads(prompt.split("Required JSON schema (data only; Ario revalidates every field):\\n", 1)[1])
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
