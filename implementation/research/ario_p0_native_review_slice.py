"""P0 narrow native report-to-decision binding, research-only.

Port of the four advisory cases in archived p0_decision_feedback worker,
using the already-importable Experience adapter instead of requiring the
unapplied v0.18.2 launchers / P0 pilot. This is NOT the original full P0
worker, cognitive snapshot replay, F6 or a live feedback acceptance result.
"""
from __future__ import annotations

from core.planner_experience import canonical, digest, fingerprint, native_events

LEGACY_SCHEMA = "ARIO-P0/NATIVE-REVIEW-SLICE/1"
SCHEMA = "ARIO-P0/NATIVE-REVIEW-SLICE/2"
MAX_ADVICE = 2


def _hex(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def recommendation(report):
    if report["failure_kind"] and report["same_observed_conditions"]:
        return "RECONSIDER_REPEAT_SAME_CONDITIONS"
    if report["failure_kind"]:
        return "REASSESS_CHANGED_CONDITIONS"
    if report["status"] == "COMPLETED":
        return "REVIEW_NEW_VALUE_BEFORE_REPEAT"
    return "REVIEW_UNRESOLVED_STOP"


def _review_facts(decision, outcome, raw, validated_reports, rows):
    """Read original bound observations; never turn a completed read into a finding."""
    if not decision.get("paths"):
        return None  # SCM has a separate observation contract.
    before, end = decision["ledger_before_bytes"], outcome["ledger_bytes"]
    if digest(raw[:before]) != decision["ledger_before_sha256"] or digest(raw[:end]) != outcome["ledger_sha256"]:
        raise ValueError("native review prefix mismatch")
    stages = native_events(raw, before, end, decision["workflow_id"], outcome["status"])
    workflow = decision.get("workflow") or {}
    planned_stages = workflow.get("stages") or []
    task = planned_stages[0].get("task", {}) if len(planned_stages) == 1 else {}
    actions = task.get("actions") or []
    goal = task.get("goal")
    goal = goal if type(goal) is str else ""
    choice = decision.get("choice") or {}
    reason = choice.get("reported_reason")
    reason = reason if type(reason) is str else ""
    observed = []
    steps = stages[0].get("task_result", {}).get("steps", []) if len(stages) == 1 else []
    consistent = (len(stages) == len(planned_stages) == 1
                  and stages[0].get("stage_id") == planned_stages[0].get("stage_id")
                  and stages[0].get("task_result", {}).get("task_id") == task.get("task_id")
                  and 0 < len(steps) <= len(actions) <= 8)
    if consistent:
        for step, action in zip(steps, actions):
            status = step.get("status")
            if (step.get("step_id") != action.get("step_id")
                    or step.get("tool") != action.get("tool") or action.get("tool") != "read_text"
                    or action.get("path") not in decision["paths"]
                    or status not in ("SUCCEEDED", "FAILED")
                    or step.get("observation", {}).get("ok") is not (status == "SUCCEEDED")):
                consistent = False
                break
            observed.append({"path": action["path"], "status": status})
    if outcome["status"] == "COMPLETED" and (
            len(observed) != len(actions) or any(x["status"] != "SUCCEEDED" for x in observed)):
        consistent = False
    if not consistent:
        observed = []
    prior = decision.get("prior")
    prior_report = validated_reports.get(prior) if type(prior) is str else None
    prior_row = rows.get(prior) if type(prior) is str else None
    linked = bool(prior_report and prior_row and
                  type(prior_row.get("ledger_bytes")) is int and prior_row["ledger_bytes"] <= before)
    return {
        "task_goal_excerpt": goal[:512], "task_goal_truncated": len(goal) > 512,
        "reported_reason_excerpt": reason[:240], "reported_reason_truncated": len(reason) > 240,
        "ledger_range": [before, end], "ledger_before_sha256": decision["ledger_before_sha256"],
        "read_observations": observed,
        "observation_coverage": "MATCHED_RECORDED_STEPS" if consistent else "UNRESOLVED",
        "prior_outcome_id": prior if linked else None,
        "prior_link_status": "MATCHED_RETAINED_OUTCOME" if linked else
                             "NOT_NOMINATED" if prior is None else "UNRESOLVED",
        "prior_execution_status": prior_report["status"] if linked else "UNKNOWN",
        "answer_verified": "UNKNOWN", "lesson_verified": "UNKNOWN", "repair_verified": "UNKNOWN",
    }


def build_review(experience):
    """Only already-validated, actually selected native recall reports.

    Recheck the native prefix and observed conditions before constructing
    the report. No P0 result is fabricated when the source cannot be bound.
    """
    if experience._ledger_bytes() != experience.raw_ledger:
        raise ValueError("native ledger changed since retained recall")
    rows = {r["sha256"]: r["payload"] for r in experience.rows}
    reports = {r["record_sha256"]: r for r in experience.relevant}
    selected = experience.context
    advice = []
    seen = set()
    for report in selected:
        ident = report["record_sha256"]
        if ident in seen or reports.get(ident) != report:
            raise ValueError("native recall mismatch")
        seen.add(ident)
        p = rows.get(ident)
        d = rows.get(report["decision_sha256"])
        if (not p or not d or p.get("kind") != "OUTCOME" or d.get("kind") != "DECISION"
                or p.get("scope") != experience.scope or d.get("scope") != experience.scope
                or p.get("decision") != report["decision_sha256"]
                or d.get("paths") != report["paths"] or p.get("status") != report["status"]
                or p.get("workflow_id") != report["workflow_id"]
                or d.get("workflow_id") != report["workflow_id"]):
            raise ValueError("native report identity mismatch")
        now = fingerprint(experience.root, report["paths"])
        same = now is not None and now == d.get("conditions")
        if same != report["same_observed_conditions"]:
            raise ValueError("observed conditions changed since recall")
        advice.append({"outcome_id": ident, "decision_id": report["decision_sha256"],
            "source_report_sha256": digest(canonical(report)),
            "ledger_sha256": p["ledger_sha256"],
            "status": report["status"], "same_observed_conditions": same,
            "failure_kind": report["failure_kind"],
            "recommendation": recommendation(report),
            "recorded_review": _review_facts(d, p, experience.raw_ledger, reports, rows)})
        if len(advice) == MAX_ADVICE:
            break
    if not advice:
        return None
    body = {"schema": SCHEMA, "scope": experience.scope,
            "recall_sha256": digest(canonical(selected)), "advice": advice,
            "authority": "NONE", "cause": "UNKNOWN", "benefit": "UNKNOWN"}
    return {"record": body, "sha256": digest(canonical(body))}


def validate_review(review, recalled):
    """Validate the bounded report against exactly the sent native recall.

    Report identity is not an independent signature or evidence of model use.
    The caller-side build_review supplies the checked historical binding.
    """
    if type(review) is not dict or set(review) != {"record", "sha256"}:
        raise ValueError("invalid native review envelope")
    body = review["record"]
    if (type(body) is not dict or set(body) != {"schema","scope","recall_sha256","advice",
            "authority","cause","benefit"} or body["schema"] not in (LEGACY_SCHEMA, SCHEMA)
            or not _hex(body["scope"]) or body["authority"] != "NONE"
            or body["cause"] != "UNKNOWN" or body["benefit"] != "UNKNOWN"
            or digest(canonical(body)) != review["sha256"]
            or type(recalled) is not list or len(recalled) > 4
            or digest(canonical(recalled)) != body["recall_sha256"]
            or type(body["advice"]) is not list
            or not 1 <= len(body["advice"]) <= MAX_ADVICE):
        raise ValueError("native review request binding mismatch")
    if len(body["advice"]) != min(len(recalled), MAX_ADVICE):
        raise ValueError("native review selection mismatch")
    seen = set()
    for advice, source in zip(body["advice"], recalled):
        keys = {"outcome_id","decision_id","source_report_sha256","ledger_sha256","status",
                "same_observed_conditions","failure_kind","recommendation"}
        if body["schema"] == SCHEMA:
            keys.add("recorded_review")
        if (type(advice) is not dict or set(advice) != keys
                or advice["outcome_id"] in seen
                or not _hex(advice["outcome_id"]) or not _hex(advice["decision_id"])
                or not _hex(advice["ledger_sha256"])
                or advice["outcome_id"] != source["record_sha256"]
                or advice["decision_id"] != source["decision_sha256"]
                or advice["source_report_sha256"] != digest(canonical(source))
                or advice["status"] != source["status"]
                or advice["same_observed_conditions"] is not source["same_observed_conditions"]
                or advice["failure_kind"] != source["failure_kind"]
                or advice["recommendation"] != recommendation(source)):
            raise ValueError("native review advice mismatch")
        if body["schema"] == SCHEMA:
            _validate_review_facts(advice["recorded_review"], source)
        seen.add(advice["outcome_id"])
    return body


def _validate_review_facts(facts, source):
    # Request validation checks shape and epistemic boundaries. Only build_review
    # has original ledger bytes; this is not independent verification of the facts.
    if not source["paths"]:
        if facts is not None:
            raise ValueError("unexpected source review facts for SCM")
        return
    keys = {"task_goal_excerpt","task_goal_truncated","reported_reason_excerpt",
            "reported_reason_truncated","ledger_range","ledger_before_sha256",
            "read_observations","observation_coverage","prior_outcome_id",
            "prior_link_status","prior_execution_status","answer_verified","lesson_verified","repair_verified"}
    if type(facts) is not dict or set(facts) != keys:
        raise ValueError("invalid recorded review facts")
    span = facts["ledger_range"]
    if (type(span) is not list or len(span) != 2 or any(type(x) is not int for x in span)
            or not 0 <= span[0] < span[1] or not _hex(facts["ledger_before_sha256"])
            or any(facts[k] != "UNKNOWN" for k in ("answer_verified","lesson_verified","repair_verified"))
            or facts["observation_coverage"] not in ("MATCHED_RECORDED_STEPS","UNRESOLVED")):
        raise ValueError("invalid recorded review bounds")
    for field, limit in (("task_goal",512),("reported_reason",240)):
        if type(facts[field+"_excerpt"]) is not str or len(facts[field+"_excerpt"]) > limit or type(facts[field+"_truncated"]) is not bool:
            raise ValueError("invalid recorded review excerpt")
    observations = facts["read_observations"]
    if (type(observations) is not list or len(observations) > 8
            or any(type(x) is not dict or set(x) != {"path","status"} or x["path"] not in source["paths"]
                   or x["status"] not in ("SUCCEEDED","FAILED") for x in observations)
            or (facts["observation_coverage"] == "UNRESOLVED" and observations)
            or (facts["observation_coverage"] == "MATCHED_RECORDED_STEPS" and not observations)
            or (source["status"] == "COMPLETED" and any(x["status"] != "SUCCEEDED" for x in observations))):
        raise ValueError("invalid recorded read observations")
    if facts["prior_link_status"] == "MATCHED_RETAINED_OUTCOME":
        if not _hex(facts["prior_outcome_id"]) or facts["prior_execution_status"] not in ("COMPLETED","STOPPED"):
            raise ValueError("invalid recorded prior outcome")
    elif (facts["prior_link_status"] not in ("NOT_NOMINATED","UNRESOLVED")
          or facts["prior_outcome_id"] is not None or facts["prior_execution_status"] != "UNKNOWN"):
        raise ValueError("invalid unresolved prior outcome")


def request_with_review(experience, goal, workspace, **kwargs):
    """Opt-in existing Planner request. No workflow execution in this helper."""
    from pathlib import Path
    from ario_planner import request_plan
    if any(k in kwargs for k in ("deliberate", "retained_experience", "retained_gate_preview", "p0_native_review")):
        raise ValueError("reserved native review argument")
    if Path(workspace).resolve() != experience.root:
        raise ValueError("workspace mismatch")
    from core.planner_experience import canonical, digest
    if experience.scope != digest(canonical([str(experience.root), str(experience.ledger), goal])):
        raise ValueError("goal mismatch")
    review = build_review(experience)
    return request_plan(goal, workspace, deliberate=True,
                        retained_experience=experience.context,
                        retained_gate_preview=experience.gate_preview(),
                        p0_native_review=review, **kwargs)
