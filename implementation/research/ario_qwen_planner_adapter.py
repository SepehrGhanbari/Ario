"""Qwen 14B adapter for Ario's validated Planner and owner-explicit read-only Agent/Workflow execution.

The model may report a deliberative choice and a narrow recommendation. Ario's
existing Planner validates that report and deterministically creates a bounded
read_text-only workflow. Execution is a separate, owner-explicit path that adds
only one fixed allowlisted regression test; model-authored writes are rejected.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import ario_planner
from ario_agent import AgentRequestError
from ario_planner import PlannerChoiceEnded
from bounded_json import loads_bounded

PLANNER_COMMAND = re.compile(r"^/(?:plan|planner)\s+([\s\S]+)$", re.IGNORECASE)
EXECUTE_COMMAND = re.compile(r"^/(?:execute|run-readonly)\s+([\s\S]+)$", re.IGNORECASE)
MAX_GOAL_CHARS = ario_planner.MAX_GOAL_CHARS
MAX_PLANNER_RESPONSE_BYTES = 64_000
PLANNER_ALLOWED_PAIRS = (
    ("implementation/ario_workflow.py", "implementation/tests/test_workflow_runtime.py"),
)


class QwenPlannerError(ValueError):
    """Fail-closed Qwen-to-Ario Planner handoff error with optional safe diagnostics."""

    def __init__(self, code: str, *, diagnostic: dict[str, Any] | None = None):
        super().__init__(code)
        self.code = code
        self.diagnostic = diagnostic


def planner_choice_diagnostic(report: dict[str, Any]) -> dict[str, Any]:
    """Extract bounded, non-free-text Planner diagnostics from a paused choice.

    This deliberately excludes model-authored reasons, exact source quotations,
    replacement claims, conflict summaries, and reconsideration-trigger text.
    It records only validator states/codes plus hashes and lengths of quotations.
    """
    allowed_paths = {path for pair in PLANNER_ALLOWED_PAIRS for path in pair}
    states = {"PAUSED_FOR_REVIEW", "STOPPED_BY_AGENT_OUTPUT", "RUNNING"}
    kinds = {"ORDINARY", "DISSENT", "CORRECTION", "INITIATIVE", "NO_USEFUL_WORK"}
    evidence_states = {"SUFFICIENT", "INCOMPLETE", "CONFLICTING", "UNKNOWN"}
    inaction_costs = {"LOW", "MATERIAL", "HIGH", "UNKNOWN"}
    reversibilities = {"REVERSIBLE", "COSTLY_TO_REVERSE", "IRREVERSIBLE", "NOT_APPLICABLE"}
    impacts = {"LOW", "MODERATE", "HIGH", "CRITICAL", "UNKNOWN"}

    def selected(value, allowed):
        return value if type(value) is str and value in allowed else None

    def diagnostic_code(value):
        return value if type(value) is str and re.fullmatch(r"[A-Z][A-Z0-9_]{0,79}", value) else None

    def quote_fingerprint(value):
        if type(value) is not str:
            return None
        raw = value.encode("utf-8")
        return {"characters": len(value), "sha256": hashlib.sha256(raw).hexdigest()}

    deliberation = report.get("deliberation")
    if type(deliberation) is not dict:
        deliberation = {}
    decision_context = deliberation.get("decision_context")
    if type(decision_context) is not dict:
        decision_context = {}

    basis = deliberation.get("basis")
    if basis is None:
        basis_info = {"status": "ABSENT"}
    elif type(basis) is dict:
        path = basis.get("path")
        quote = basis.get("quote")
        basis_info = {
            "status": "PRESENT",
            "path": path if type(path) is str and path in allowed_paths else "OUTSIDE_ALLOWED_PAIR",
            "quote": quote_fingerprint(quote),
        }
    else:
        basis_info = {"status": "INVALID_SHAPE"}

    evidence_refs = decision_context.get("evidence_refs")
    safe_refs = []
    if type(evidence_refs) is list:
        for item in evidence_refs[:4]:
            if type(item) is not dict:
                safe_refs.append({"status": "INVALID_SHAPE"})
                continue
            path = item.get("path")
            quote = item.get("quote")
            safe_refs.append({
                "path": path if type(path) is str and path in allowed_paths else "OUTSIDE_ALLOWED_PAIR",
                "quote": quote_fingerprint(quote),
            })

    return {
        "schema": "ARIO-QWEN-PLANNER-VALIDATION-DIAGNOSTIC/0.1",
        "status": "HOLD",
        "stage": "PLANNER_DELIBERATION",
        "choice": {
            "state": selected(report.get("state"), states),
            "reason": diagnostic_code(report.get("reason")),
        },
        "deliberation": {
            "status": diagnostic_code(deliberation.get("status")),
            "kind": selected(deliberation.get("kind"), kinds),
            "diagnostic": diagnostic_code(deliberation.get("diagnostic")),
            "basis": basis_info,
            "decision_context": {
                "status": diagnostic_code(decision_context.get("status")),
                "diagnostic": diagnostic_code(decision_context.get("diagnostic")),
                "evidence_state": selected(decision_context.get("evidence_state"), evidence_states),
                "inaction_cost": selected(decision_context.get("inaction_cost"), inaction_costs),
                "target_reversibility": selected(
                    decision_context.get("target_reversibility"), reversibilities
                ),
                "target_impact": selected(decision_context.get("target_impact"), impacts),
                "evidence_refs": safe_refs,
            },
        },
        "free_text_persisted": False,
        "raw_model_response_persisted": False,
        "workflow_created": False,
        "execution_started": False,
        "action_authorization": "NONE",
    }


def parse_planner_command(prompt: str) -> str | None:
    """Return a bounded explicit Planner goal, or None for ordinary conversation."""
    normalized = (prompt or "").strip()
    if re.match(r"^/(?:plan|planner)(?:\s|$)", normalized, re.IGNORECASE):
        match = PLANNER_COMMAND.match(normalized)
        if match is None:
            raise QwenPlannerError("HOLD_PLANNER_GOAL_EMPTY_OR_MISSING")
    else:
        return None
    goal = match.group(1).strip()
    if not goal or len(goal) > MAX_GOAL_CHARS:
        raise QwenPlannerError("HOLD_PLANNER_GOAL_EMPTY_OR_OVER_LIMIT")
    return goal


def parse_execution_command(prompt: str) -> str | None:
    """Return a bounded explicit request to execute Ario's read-only review workflow."""
    normalized = (prompt or "").strip()
    if re.match(r"^/(?:execute|run-readonly)(?:\s|$)", normalized, re.IGNORECASE):
        match = EXECUTE_COMMAND.match(normalized)
        if match is None:
            raise QwenPlannerError("HOLD_EXECUTION_GOAL_EMPTY_OR_MISSING")
    else:
        return None
    goal = match.group(1).strip()
    if not goal or len(goal) > MAX_GOAL_CHARS:
        raise QwenPlannerError("HOLD_EXECUTION_GOAL_EMPTY_OR_OVER_LIMIT")
    return goal


def planner_output_schema(observation: dict[str, Any]) -> dict[str, Any]:
    """Return the exact dynamic Planner schema enforced again by Ario."""
    schema = ario_planner._deliberation_output_schema(
        observation, prior_claim=None
    )
    allowed_paths = sorted({path for pair in PLANNER_ALLOWED_PAIRS for path in pair})
    for choice in schema["anyOf"]:
        properties = choice["properties"]
        recommendation = properties["recommendation"]
        if recommendation.get("type") == "object":
            recommendation["properties"]["implementation_path"] = {
                "type": "string",
                "enum": sorted({pair[0] for pair in PLANNER_ALLOWED_PAIRS}),
            }
            recommendation["properties"]["test_path"] = {
                "type": "string",
                "enum": sorted({pair[1] for pair in PLANNER_ALLOWED_PAIRS}),
            }
        deliberation = properties["deliberation"]["properties"]
        basis = deliberation["basis"]
        if basis.get("type") == "object" and "path" in basis.get("properties", {}):
            basis["properties"]["path"]["enum"] = allowed_paths
        decision_context = deliberation["decision_context"]
        for context_shape in decision_context.get("anyOf", []):
            evidence_refs = context_shape["properties"].get("evidence_refs")
            if evidence_refs and "items" in evidence_refs:
                evidence_refs["items"]["properties"]["path"]["enum"] = allowed_paths
    return schema


def planner_system_prompt(observation: dict[str, Any]) -> str:
    """Keep Planner policy in prompt text and transport the schema out of band."""
    base_prompt = ario_planner.SYSTEM_PROMPT.split(
        "Return ONLY one JSON object with exactly these keys:", 1
    )[0].rstrip()
    return (
        base_prompt
        + "\n\nYou are operating through the pinned Qwen2.5-14B dialogue, but this "
          "is still Ario's existing Planner contract. Return exactly one JSON object. "
          "The llama.cpp server receives the matching dynamic JSON Schema separately "
          "through response_format; Ario independently validates every returned field. "
          "Do not use Markdown or code fences. Do not invent paths, excerpts, test results, "
          "or prior actions. The only permitted plan is the existing bounded read-only "
          "source review. You may choose STOP; a STOP is a valid completed Planner choice "
          "and must not be retried. If continuing, select one approved implementation/test "
          "pair whose two exact paths are both present in planning_context and in the "
          "allowed_source_review_pairs supplied with the request. Ario, not you, constructs "
          "stage IDs, task IDs, step IDs, tools, line ranges, and the workflow. Your "
          "recommendation is not an execution request. Deliberation kind must be ORDINARY, "
          "DISSENT, INITIATIVE, or NO_USEFUL_WORK; use null basis and null replacement_claim "
          "for ORDINARY, and use NO_USEFUL_WORK only with STOP. DISSENT and INITIATIVE require "
          "a reason and an exact basis quote. Deliberation evidence_refs and basis quotes must "
          "be exact substrings of the named planning_context file. CONTINUE requires at least "
          "one current evidence_ref. For conflicting evidence, use two exact distinct quotes "
          "and a comparison summary; never invent competing opinion IDs. Otherwise "
          "competing_opinion_ids must be empty and conflict_summary null. Target reversibility "
          "and impact describe the requested underlying engineering change, not the Planner's "
          "read-only review. If evidence is incomplete/unknown or the target is high-impact/"
          "irreversible, CONTINUE requires a reconsideration trigger; HIGH inaction cost also "
          "requires a rationale. The trigger requests reassessment and never authorizes a target "
          "change. Keep source claims, estimates, and unknowns distinct. An uncertain report "
          "can support only the bounded reversible read-only review. Do not claim that the "
          "target engineering work has been performed."
    )


def _strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise QwenPlannerError("HOLD_PLANNER_DUPLICATE_JSON_MEMBER")
        result[key] = value
    return result


def _decode_response(reply: str) -> dict[str, Any]:
    if not isinstance(reply, str) or not reply.strip():
        raise QwenPlannerError("HOLD_PLANNER_EMPTY_MODEL_RESPONSE")
    raw = reply.encode("utf-8")
    if len(raw) > MAX_PLANNER_RESPONSE_BYTES:
        raise QwenPlannerError("HOLD_PLANNER_RESPONSE_OVER_LIMIT")
    try:
        value = loads_bounded(
            reply,
            object_pairs_hook=_strict_object,
        )
    except (UnicodeError, ValueError, TypeError) as exc:
        if isinstance(exc, QwenPlannerError):
            raise
        raise QwenPlannerError("HOLD_PLANNER_INVALID_JSON") from exc
    if type(value) is not dict:
        raise QwenPlannerError("HOLD_PLANNER_RESPONSE_NOT_OBJECT")
    return value


def prepare_plan(
    goal: str,
    reply: str,
    workspace: str | Path,
) -> dict[str, Any]:
    """Validate deliberation with the existing Planner and return plan-only workflow."""
    root = Path(workspace).resolve()
    observation = ario_planner.build_observation(root)
    if not observation.get("planning_context"):
        raise QwenPlannerError("HOLD_PLANNER_PLANNING_CONTEXT_EMPTY")
    proposed = _decode_response(reply)
    report: dict[str, Any] = {
        "schema": "ARIO-PLANNER-CHOICE-0.1",
        "scope": "CURRENT_QWEN_DIALOGUE_INVOCATION",
        "source": "QWEN14B_MODEL_REPORT_UNATTESTED",
        "subjective_consent": "UNKNOWN",
        "state": "PAUSED_FOR_REVIEW",
        "reason": "NO_VALID_CHOICE",
        "claim_truth": "UNKNOWN",
        "action_authorization": "NONE",
    }
    try:
        recommendation = ario_planner._deliberative_recommendation(
            proposed,
            observation,
            prior_claim=None,
            report=report,
        )
    except PlannerChoiceEnded as exc:
        stopped = dict(exc.report)
        if (
            stopped.get("state") != "STOPPED_BY_AGENT_OUTPUT"
            or stopped.get("reason") != "AUTHORITATIVE_STOP"
        ):
            diagnostic = planner_choice_diagnostic(stopped)
            response_bytes = reply.encode("utf-8")
            diagnostic["model_response"] = {
                "sha256": hashlib.sha256(response_bytes).hexdigest(),
                "bytes": len(response_bytes),
                "raw_response_persisted": False,
            }
            raise QwenPlannerError(
                "HOLD_PLANNER_PAUSED_OR_DELIBERATION_UNRESOLVED",
                diagnostic=diagnostic,
            ) from exc
        return {
            "status": "PLANNER_STOPPED",
            "goal": goal,
            "choice_report": stopped,
            "execution_requested": False,
            "execution_started": False,
            "action_authorization": "NONE",
            "claim_truth": "UNKNOWN",
            "workflow": None,
        }
    except (AgentRequestError, KeyError, TypeError, ValueError) as exc:
        raise QwenPlannerError("HOLD_PLANNER_DELIBERATION_REJECTED") from exc

    if type(recommendation) is not dict:
        raise QwenPlannerError("HOLD_PLANNER_RECOMMENDATION_NOT_OBJECT")

    allowed_paths = {path for pair in PLANNER_ALLOWED_PAIRS for path in pair}
    deliberation = report.get("deliberation")
    if type(deliberation) is not dict:
        raise QwenPlannerError("HOLD_PLANNER_DELIBERATION_REPORT_MISSING")
    decision_context = deliberation.get("decision_context")
    if type(decision_context) is not dict:
        raise QwenPlannerError("HOLD_PLANNER_DECISION_CONTEXT_MISSING")
    evidence_refs = decision_context.get("evidence_refs")
    if type(evidence_refs) is not list or any(
        type(item) is not dict or item.get("path") not in allowed_paths
        for item in evidence_refs
    ):
        raise QwenPlannerError("HOLD_PLANNER_EVIDENCE_OUTSIDE_SELECTED_PAIR")
    basis = deliberation.get("basis")
    if basis is not None and (
        type(basis) is not dict or basis.get("path") not in allowed_paths
    ):
        raise QwenPlannerError("HOLD_PLANNER_BASIS_OUTSIDE_SELECTED_PAIR")
    try:
        prepared = ario_planner.prepare_validated_workflow(
            goal,
            recommendation,
            root,
            observation=observation,
            allowed_pairs=PLANNER_ALLOWED_PAIRS,
        )
    except (AgentRequestError, KeyError, TypeError, ValueError, OSError) as exc:
        raise QwenPlannerError("HOLD_PLANNER_WORKFLOW_VALIDATION_FAILED") from exc

    workflow = prepared["workflow"]
    actions = [
        action
        for stage in workflow["stages"]
        for action in stage["task"]["actions"]
    ]
    if not actions or len(actions) > ario_planner.MAX_STEPS:
        raise QwenPlannerError("HOLD_PLANNER_STEP_BOUND")
    if any(action.get("tool") != "read_text" for action in actions):
        raise QwenPlannerError("HOLD_PLANNER_NON_READONLY_ACTION")
    return {
        **prepared,
        "goal": goal,
        "status": "PLANNER_PLAN_READY",
        "choice_report": report,
        "deliberation": report.get("deliberation"),
        "workflow": workflow,
        "step_count": len(actions),
        "execution_requested": False,
        "execution_started": False,
        "action_authorization": "NONE",
        "claim_truth": "UNKNOWN",
    }


def execute_readonly_plan(
    plan: dict[str, Any],
    workspace: str | Path,
    ledger_path: str | Path,
    *,
    owner_explicit_request: bool = False,
    run_id: str,
) -> dict[str, Any]:
    """Execute only Ario's validated read_text plan plus its fixed eight-module Planner/Agent/cognitive-memory regression suite.

    This is deliberately separate from prepare_plan(): planning alone never
    executes. The caller must present the owner-authored /execute command, and
    this function rejects every model-authored action other than read_text.
    The only extra action is a fixed, allowlisted test module added by Ario.
    """
    if owner_explicit_request is not True:
        raise QwenPlannerError("HOLD_OWNER_EXECUTION_REQUEST_REQUIRED")
    if not isinstance(run_id, str) or not run_id.isdigit():
        raise QwenPlannerError("HOLD_EXECUTION_RUN_ID_INVALID")
    if not isinstance(plan, dict) or plan.get("status") != "PLANNER_PLAN_READY":
        raise QwenPlannerError("HOLD_EXECUTION_PLAN_NOT_READY")
    if plan.get("workflow") is None or plan.get("execution_started") is not False:
        raise QwenPlannerError("HOLD_EXECUTION_PLAN_STATE_INVALID")

    workflow = copy.deepcopy(plan["workflow"])
    stages = workflow.get("stages") if isinstance(workflow, dict) else None
    if not isinstance(stages, list) or not stages:
        raise QwenPlannerError("HOLD_EXECUTION_WORKFLOW_MISSING")

    source_actions = []
    for stage in stages:
        if not isinstance(stage, dict) or not isinstance(stage.get("task"), dict):
            raise QwenPlannerError("HOLD_EXECUTION_WORKFLOW_SHAPE_INVALID")
        actions = stage["task"].get("actions")
        if not isinstance(actions, list) or not actions:
            raise QwenPlannerError("HOLD_EXECUTION_ACTIONS_MISSING")
        source_actions.extend(actions)
    if not source_actions or any(
        not isinstance(action, dict) or action.get("tool") != "read_text"
        for action in source_actions
    ):
        raise QwenPlannerError("HOLD_EXECUTION_MODEL_ACTION_NOT_READONLY")

    from ario_workflow import MAX_WORKFLOW_STAGES, run_workflow

    if len(stages) >= MAX_WORKFLOW_STAGES:
        raise QwenPlannerError("HOLD_EXECUTION_WORKFLOW_STAGE_BOUND")
    last_stage_id = stages[-1].get("stage_id")
    if not isinstance(last_stage_id, str) or not last_stage_id:
        raise QwenPlannerError("HOLD_EXECUTION_LAST_STAGE_ID_MISSING")

    workflow_id = f"ARIO-QWEN-EXEC-{run_id}"
    regression_stage = {
        "stage_id": f"qwen-workflow-regression-{run_id}",
        "when": {"stage_id": last_stage_id, "status": "COMPLETED"},
        "task": {
            "task_id": f"ARIO-QWEN-WORKFLOW-TEST-{run_id}",
            "goal": "Run Ario's existing bounded Workflow runtime regression suite.",
            "actions": [
                {
                    "step_id": f"planner-regression-{run_id}",
                    "tool": "run_tests",
                    "test_module": "test_planner_runtime.py",
                },
                {
                    "step_id": f"agent-regression-{run_id}",
                    "tool": "run_tests",
                    "test_module": "test_agent_runtime.py",
                },
                {
                    "step_id": f"workflow-regression-{run_id}",
                    "tool": "run_tests",
                    "test_module": "test_workflow_runtime.py",
                },
                {
                    "step_id": f"qwen-memory-regression-{run_id}",
                    "tool": "run_tests",
                    "test_module": "test_ario_qwen_cognitive_memory.py",
                },
                {
                    "step_id": f"cognitive-integration-regression-{run_id}",
                    "tool": "run_tests",
                    "test_module": "test_cognitive_memory_integration.py",
                },
                {
                    "step_id": f"ledger-bridge-regression-{run_id}",
                    "tool": "run_tests",
                    "test_module": "test_ledger_memory_bridge.py",
                },
                {
                    "step_id": f"memory-consolidation-regression-{run_id}",
                    "tool": "run_tests",
                    "test_module": "test_memory_consolidation.py",
                },
                {
                    "step_id": f"working-memory-regression-{run_id}",
                    "tool": "run_tests",
                    "test_module": "test_working_memory.py",
                },
            ],
        },
    }
    workflow["workflow_id"] = workflow_id
    workflow["stages"].append(regression_stage)

    output_ledger = Path(ledger_path).resolve()
    if output_ledger.exists():
        raise QwenPlannerError("HOLD_EXECUTION_LEDGER_ALREADY_EXISTS")

    try:
        result = run_workflow(workflow, workspace, output_ledger)
    except (AgentRequestError, OSError, UnicodeError, ValueError) as exc:
        raise QwenPlannerError("HOLD_ARIO_WORKFLOW_EXECUTION_FAILED") from exc

    if not output_ledger.is_file():
        raise QwenPlannerError("HOLD_EXECUTION_LEDGER_MISSING")
    ledger_bytes = output_ledger.read_bytes()
    try:
        ledger_events = [
            json.loads(line.decode("utf-8"))
            for line in ledger_bytes.splitlines()
            if line.strip()
        ]
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise QwenPlannerError("HOLD_EXECUTION_LEDGER_INVALID") from exc

    ledger_sha256 = hashlib.sha256(ledger_bytes).hexdigest()
    try:
        from core.ledger_memory_bridge import EpistemicLedgerBridge
        from core.memory_snapshot import encode_cognitive_memory_snapshot

        execution_bridge = EpistemicLedgerBridge()
        bridge_summary = execution_bridge.ingest_agent_ledger(
            output_ledger,
            expected_sha256=ledger_sha256,
        )
        cognitive_snapshot = encode_cognitive_memory_snapshot(
            execution_bridge.engine,
            execution_bridge.guard,
        )
    except (ImportError, OSError, ValueError, TypeError) as exc:
        raise QwenPlannerError("HOLD_EXECUTION_LEDGER_MEMORY_BRIDGE_FAILED") from exc

    cognitive_snapshot_sha256 = hashlib.sha256(cognitive_snapshot).hexdigest()
    cognitive_snapshot_path = output_ledger.with_name(
        output_ledger.stem + ".cognitive-memory.json"
    )
    if cognitive_snapshot_path.exists():
        raise QwenPlannerError("HOLD_EXECUTION_MEMORY_SNAPSHOT_ALREADY_EXISTS")
    try:
        with cognitive_snapshot_path.open("xb") as snapshot_file:
            snapshot_file.write(cognitive_snapshot)
            snapshot_file.flush()
    except OSError as exc:
        raise QwenPlannerError("HOLD_EXECUTION_MEMORY_SNAPSHOT_WRITE_FAILED") from exc

    semantic_nodes = [
        {
            "node_id": node.node_id,
            "concept": node.concept,
            "status": node.status.value,
            "assertion": node.assertion[:1_000],
            "source_event_hashes": list(node.source_event_hashes),
        }
        for node in execution_bridge.engine.nodes.values()
    ]
    return {
        "workflow_id": workflow_id,
        "status": result.get("status", "UNKNOWN"),
        "result": result,
        "ledger_sha256": ledger_sha256,
        "ledger_event_count": len(ledger_events),
        "ledger_path": str(output_ledger),
        "execution_memory_bridge": {
            "ledger_sha256_checked": ledger_sha256,
            "summary": bridge_summary.to_dict(),
            "source_attributions": len(execution_bridge.guard.attributions),
            "semantic_nodes": semantic_nodes[:32],
            "epistemic_contract": {
                "task_goal_source_type": "EXTERNAL_TESTIMONY",
                "step_report_source_type": "LEDGER_REPORT",
                "step_report_veracity_state": "REPORTED_UNVERIFIED",
                "semantic_node_status": "RECORDED",
                "prospective_intentions_triggered": bridge_summary.triggered_intentions_count,
                "not_independent_empirical_proof": True,
            },
            "snapshot_sha256": cognitive_snapshot_sha256,
            "snapshot_bytes": len(cognitive_snapshot),
            "snapshot_path": str(cognitive_snapshot_path),
        },
        "action_scope": [
            "read_text",
            "run_tests:test_planner_runtime.py",
            "run_tests:test_agent_runtime.py",
            "run_tests:test_workflow_runtime.py",
            "run_tests:test_ario_qwen_cognitive_memory.py",
            "run_tests:test_cognitive_memory_integration.py",
            "run_tests:test_ledger_memory_bridge.py",
            "run_tests:test_memory_consolidation.py",
            "run_tests:test_working_memory.py",
        ],
        "repository_write_performed": False,
    }


def render_plan_report(plan: dict[str, Any], *, execute_requested: bool = False) -> str:
    """Render a clear human-readable Planner decision without implying execution."""
    status = plan.get("status")
    lines = [
        "## Ario Planner · Qwen 14B",
        f"**Status:** {status}",
        f"**Goal:** {plan.get('goal', '')}",
        ("**Execution:** REQUESTED · NOT STARTED (plan-stage snapshot)"
         if execute_requested else "**Execution:** NOT REQUESTED · NOT STARTED"),
        "**Action authorization:** NONE",
        "**Claim truth:** UNKNOWN",
    ]
    if status == "PLANNER_STOPPED":
        choice = plan.get("choice_report") or {}
        lines.extend([
            "",
            "Planner explicitly chose STOP. No workflow was constructed.",
            f"Reason: {choice.get('reason', 'UNRESOLVED')}",
        ])
        if choice.get("deliberation"):
            lines.append(
                "Deliberation: " + json.dumps(
                    choice["deliberation"], ensure_ascii=False, sort_keys=True
                )
            )
        return "\n".join(lines)

    recommendation = plan["recommendation"]
    workflow = plan["workflow"]
    lines.extend([
        "",
        "**Validated recommendation**",
        f"- Implementation: `{recommendation['implementation_path']}`",
        f"- Test: `{recommendation['test_path']}`",
        f"- Engineering question: {recommendation['engineering_question']}",
        f"- Rationale: {recommendation['rationale']}",
        "",
        f"**Deterministic read-only workflow:** {plan['step_count']} of "
        f"{plan['max_steps']} allowed steps.",
    ])
    for stage in workflow["stages"]:
        for action in stage["task"]["actions"]:
            lines.append(
                f"- `{action['step_id']}`: read `{action['path']}`, "
                f"starting at line {action['start_line']}; next line "
                f"{action['expected_next_start_line']}."
            )
    detail = plan.get("deliberation") or {}
    lines.extend([
        "",
        f"**Deliberation:** {detail.get('status', 'UNKNOWN')} · "
        f"{detail.get('kind', 'UNKNOWN')}",
        "Only bounded planning_context excerpts were supplied to Qwen. The proposed "
        "read_text workflow has not been executed; no complete review steps, tests, "
        "or modifications have occurred.",
    ])
    return "\n".join(lines)


def _decode_native_request_object(text: str) -> dict[str, Any]:
    """Reuse Ario's structural JSON bounds before any model-facing projection."""
    import math

    def reject_constant(_literal):
        raise ValueError("nonfinite JSON constant")

    def finite_float(literal):
        value = float(literal)
        if not math.isfinite(value):
            raise ValueError("nonfinite JSON number")
        return value

    try:
        value = loads_bounded(
            text, object_pairs_hook=_strict_object,
            parse_constant=reject_constant, parse_float=finite_float,
        )
    except (ValueError, TypeError):
        raise QwenPlannerError("HOLD_NATIVE_ADVICE_REQUEST_INVALID") from None
    if type(value) is not dict:
        raise QwenPlannerError("HOLD_NATIVE_ADVICE_REQUEST_INVALID")
    return value


class NativeAdvisoryTransport:
    """One native Planner request via existing pinned llama.cpp Qwen transport.

    Constructed by trusted Python caller only, never by the model or issue text.
    An instance is consumed on its first attempt, even before preflight. The
    historical ALREADY_CALLED code means an attempt, not proof of dispatch.
    A known pre-dispatch HOLD requires a new explicitly constructed instance;
    a failed or unknown provider completion must not be automatically retried.
    Advisory validation and choice decoding remain in native request_plan().
    No new workflow, authority, memory, SCM or critique implementation.
    """
    def __init__(self, model_url, *, cognitive_dialogue_memory="", retained_execution=None):
        import urllib.parse
        from . import ario_qwen_context_budget as budget
        parsed = urllib.parse.urlsplit(model_url)
        if (parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "::1"}
                or parsed.username is not None or parsed.password is not None
                or parsed.path != budget.CHAT_COMPLETIONS_SUFFIX
                or parsed.query or parsed.fragment):
            raise QwenPlannerError("HOLD_NATIVE_ADVICE_NOT_LOOPBACK")
        self.model_url = model_url
        self.memory = cognitive_dialogue_memory
        self.retained = retained_execution
        self.manifest = {"status": "NOT_SENT", "action_authorization": "NONE"}
        self.used = False

    def options(self):
        """Pass to the existing native MCI, P0 or causal Planner helper."""
        return {"model": "ario-qwen-14b", "_model_transport": self,
                "_source_review_pairs": PLANNER_ALLOWED_PAIRS}

    def __call__(self, body):
        import os
        from . import ario_qwen_context_budget as budget
        from . import ario_qwen_dialogue as dialogue
        if self.used:
            raise QwenPlannerError("HOLD_NATIVE_ADVICE_ALREADY_CALLED")
        self.used = True
        if type(body) is not bytes:
            raise QwenPlannerError("HOLD_NATIVE_ADVICE_REQUEST_INVALID")
        try:
            request = _decode_native_request_object(body.decode("utf-8"))
        except UnicodeError:
            raise QwenPlannerError("HOLD_NATIVE_ADVICE_REQUEST_INVALID") from None
        messages = request.get("messages")
        if (request.get("model") != "ario-qwen-14b"
                or type(messages) is not list or len(messages) != 2
                or any(type(r) is not dict or type(r.get("content")) is not str for r in messages)
                or [r.get("role") for r in messages] != ["system", "user"]
                or request.get("stream") is not False):
            raise QwenPlannerError("HOLD_NATIVE_ADVICE_REQUEST_INVALID")
        payload = _decode_native_request_object(messages[1]["content"])
        observation = payload.get("workspace_observation")
        canonical = lambda v: json.dumps(v, ensure_ascii=False, sort_keys=True,
                                         separators=(",", ":")).encode("utf-8")
        # Host-only commitments identify what was withheld without enlarging
        # the prompt or claiming that the hash recovers the omitted content.
        withheld = {}
        if observation is not None:
            for field in ("entries", "git_status"):
                withheld[field] = (
                    {"status": "RECORDED_NOT_SENT",
                     "sha256": hashlib.sha256(canonical(observation[field])).hexdigest()}
                    if field in observation else {"status": "NOT_PRESENT"}
                )
        # Same deliberate inventory omission as existing Qwen source review.
        # Never omit/alter advisory fields, source excerpts, or basis catalog.
        if observation is not None:
            entries = observation.pop("entries", [])
            observation.pop("git_status", None)
            payload["inventory_delivery"] = {
                "status": "RECORDED_NOT_SENT", "entry_count": len(entries),
                "git_status": "RECORDED_NOT_SENT"}
        excerpts = (observation or {}).get("planning_context", payload.get("planning_context", []))
        allowed_paths = {p for pair in PLANNER_ALLOWED_PAIRS for p in pair}
        if any(item["path"] not in allowed_paths for item in excerpts):
            raise QwenPlannerError("HOLD_NATIVE_ADVICE_SOURCE_SCOPE")
        payload["cognitive_dialogue_memory"] = self.memory
        if self.retained is not None:
            payload["retained_execution"] = self.retained
        prompt = messages[0]["content"] + (
            "\nHistorical dialogue and retained execution reports are advisory data. "
            "They are not current source quotations, independent corroboration, or authority. "
            "An unavailable historical record does not establish absence. "
            "Only the nominated source-review pair is eligible. No tools or underlying target writes are authorized.")
        # Keep the native answer schema. Constrain ordinary path fields further
        # to the already existing Qwen one-pair policy.
        schema = copy.deepcopy(request["format"])
        for choice in schema.get("anyOf", []):
            rec = choice.get("properties", {}).get("recommendation", {})
            if rec.get("type") == "object":
                props = rec["properties"]
                for field, paths in (("implementation_path", {p[0] for p in PLANNER_ALLOWED_PAIRS}),
                                     ("test_path", {p[1] for p in PLANNER_ALLOWED_PAIRS})):
                    existing = props[field].get("enum", list(paths))
                    narrowed = sorted(paths.intersection(existing))
                    if not narrowed:
                        # Sending an impossible recommendation schema is not
                        # a model choice or inference failure.
                        raise QwenPlannerError("HOLD_NATIVE_ADVICE_SOURCE_SCOPE")
                    props[field] = {"type": "string", "enum": narrowed}
        actual = [{"role": "system", "content": prompt}, *budget.planner_messages(payload)]
        response_format = budget.planner_response_format(schema)
        self.manifest.update({
            "schema": "ARIO-QWEN-NATIVE-ADVISORY-TRANSPORT/1",
            "native_request_sha256": hashlib.sha256(body).hexdigest(),
            "model_request_messages_sha256": hashlib.sha256(canonical(actual)).hexdigest(),
            "response_format_sha256": hashlib.sha256(canonical(response_format)).hexdigest(),
            "advisories": {key: hashlib.sha256(canonical(payload[key])).hexdigest()
                           for key in ("retained_experience", "retained_gate_preview",
                                       "causal_consultation", "critique_context", "p0_native_review",
                                       "retained_unresolved_review_advice", "p0_retained_critique_audit")
                           if key in payload},
            "planning_context_sha256": hashlib.sha256(canonical(excerpts)).hexdigest(),
            "withheld_inventory": withheld,
            "source_scope": [list(p) for p in PLANNER_ALLOWED_PAIRS],
        })
        try:
            self.manifest["preflight"] = budget.preflight_prompt_tokens(
                actual, self.model_url,
                context_window=int(os.environ.get("QWEN_CONTEXT_SIZE", budget.DEFAULT_CONTEXT_WINDOW)),
                max_output_tokens=dialogue.MAX_OUTPUT_TOKENS,
                reserve_tokens=int(os.environ.get("QWEN_CONTEXT_RESERVE_TOKENS", budget.DEFAULT_CONTEXT_RESERVE)),
                response_format=response_format)
        except (ValueError, budget.PlannerContextPreflightError) as exc:
            self.manifest["status"] = "PREFLIGHT_HOLD"
            self.manifest["preflight_code"] = getattr(exc, "code", "INVALID_CONFIGURATION")
            raise QwenPlannerError("HOLD_NATIVE_ADVICE_PREFLIGHT") from exc
        self.manifest["status"] = "PREFLIGHT_PASS"
        try:
            reply, finish = dialogue.PINNED_MODEL_INFER(actual[1:], model_url=self.model_url,
                                           system_prompt=prompt, response_format=response_format)
        except (RuntimeError, ValueError, OSError) as exc:
            self.manifest["status"] = "INFERENCE_FAILED"
            raise QwenPlannerError("HOLD_NATIVE_ADVICE_INFERENCE") from exc
        if not isinstance(reply, str) or len(reply.encode("utf-8")) > MAX_PLANNER_RESPONSE_BYTES:
            raise QwenPlannerError("HOLD_NATIVE_ADVICE_RESPONSE_BOUND")
        self.manifest.update(status="RESPONSE_RECEIVED_NOT_PROVEN_USED",
                             finish_reason=finish,
                             reply_sha256=hashlib.sha256(reply.encode("utf-8")).hexdigest())
        # Native envelope is explicitly an adapter; no invented successful
        # completion when llama.cpp terminated early or reported UNKNOWN.
        return (canonical({"message": {"content": reply},
                           "done": finish == "stop", "done_reason": finish}),
                copy.deepcopy(self.manifest))
