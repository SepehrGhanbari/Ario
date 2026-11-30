"""P0 narrow native report-to-decision binding, research-only.

Port of the four advisory cases in archived p0_decision_feedback worker,
using the already-importable Experience adapter instead of requiring the
unapplied v0.18.2 launchers / P0 pilot. This is NOT the original full P0
worker, cognitive snapshot replay, F6 or a live feedback acceptance result.
"""
from __future__ import annotations

from core.planner_experience import canonical, digest, fingerprint

SCHEMA = "ARIO-P0/NATIVE-REVIEW-SLICE/1"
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
            "recommendation": recommendation(report)})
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
            "authority","cause","benefit"} or body["schema"] != SCHEMA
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
        if (type(advice) is not dict or set(advice) != {"outcome_id","decision_id",
                "source_report_sha256","ledger_sha256","status","same_observed_conditions",
                "failure_kind","recommendation"}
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
        seen.add(advice["outcome_id"])
    return body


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
