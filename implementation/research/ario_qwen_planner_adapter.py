"""Qwen 14B adapter for Ario's existing plan-only engineering Planner.

The model may report a deliberative choice and a narrow recommendation. Ario's
existing Planner validates that report and deterministically creates a bounded
read_text-only workflow. This adapter never executes a workflow or authorizes a
write, repair, merge, or production action.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import ario_planner
from ario_agent import AgentRequestError
from ario_planner import PlannerChoiceEnded
from bounded_json import loads_bounded

PLANNER_COMMAND = re.compile(r"^/(?:plan|planner)\s+([\s\S]+)$", re.IGNORECASE)
MAX_GOAL_CHARS = ario_planner.MAX_GOAL_CHARS
MAX_PLANNER_RESPONSE_BYTES = 64_000
PLANNER_ALLOWED_PAIRS = (
    ("implementation/ario_workflow.py", "implementation/tests/test_workflow_runtime.py"),
)


class QwenPlannerError(ValueError):
    """Fail-closed Qwen-to-Ario Planner handoff error."""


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


def planner_system_prompt(observation: dict[str, Any]) -> str:
    """Use Ario's Planner contract and its own structured deliberation validator."""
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
    base_prompt = ario_planner.SYSTEM_PROMPT.split(
        "Return ONLY one JSON object with exactly these keys:", 1
    )[0].rstrip()
    return (
        base_prompt
        + "\n\nYou are operating through the pinned Qwen2.5-14B dialogue, but this "
          "is still Ario's existing Planner contract. Return exactly one JSON object "
          "matching the JSON schema below. Do not use Markdown or code fences. "
          "Do not invent paths, excerpts, test results, or prior actions. "
          "The only permitted plan is the existing bounded read-only source review. "
          "You may choose STOP; a STOP is a valid completed Planner choice and must "
          "not be retried. If continuing, select one approved implementation/test "
          "pair whose two exact paths are both present in planning_context and in "
          "the allowed_source_review_pairs supplied with the request. "
          "Ario, not you, constructs stage IDs, task IDs, step IDs, tools, line ranges, "
          "and the workflow. Your recommendation is not an execution request. "
          "Deliberation kind must be ORDINARY, DISSENT, INITIATIVE, or NO_USEFUL_WORK; "
          "use null basis and null replacement_claim for ORDINARY, and use NO_USEFUL_WORK "
          "only with STOP. DISSENT and INITIATIVE require a reason and an exact basis quote. "
          "Deliberation evidence_refs and basis quotes must be exact substrings of "
          "the named planning_context file. CONTINUE requires at least one current evidence_ref. "
          "For conflicting evidence, use two exact distinct quotes and a comparison summary; "
          "never invent competing opinion IDs. Otherwise competing_opinion_ids must be empty "
          "and conflict_summary null. Target reversibility and impact describe the requested "
          "underlying engineering change, not the Planner's read-only review. If evidence is "
          "incomplete/unknown or the target is high-impact/irreversible, CONTINUE requires a "
          "reconsideration trigger; HIGH inaction cost also requires a rationale. "
          "The trigger requests reassessment and never authorizes a target change. "
          "Keep source claims, estimates, and unknowns distinct. An uncertain report can "
          "support only the bounded reversible read-only review. Do not claim that the "
          "target engineering work has been performed. "
        + "\n\nRequired JSON schema (data only; Ario revalidates every field):\n"
        + json.dumps(schema, ensure_ascii=False, separators=(",", ":"))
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
            raise QwenPlannerError(
                "HOLD_PLANNER_PAUSED_OR_DELIBERATION_UNRESOLVED"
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


def render_plan_report(plan: dict[str, Any]) -> str:
    """Render a clear human-readable Planner decision without implying execution."""
    status = plan.get("status")
    lines = [
        "## Ario Planner · Qwen 14B",
        f"**Status:** {status}",
        f"**Goal:** {plan.get('goal', '')}",
        "**Execution:** NOT REQUESTED · NOT STARTED",
        "**Action authorization:** NONE",
        "**Claim truth:** UNKNOWN",
    ]
    if status == "PLANNER_STOPPED":
        choice = plan.get("choice_report") or {}
        lines.extend([
            "",
            "Planner chose to stop or pause. No workflow was constructed.",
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
