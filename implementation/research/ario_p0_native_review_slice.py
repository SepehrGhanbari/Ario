"""P0 narrow native report-to-decision binding, research-only.

Port of the four advisory cases in archived p0_decision_feedback worker,
using the already-importable Experience adapter instead of requiring the
unapplied v0.18.2 launchers / P0 pilot. This is NOT the original full P0
worker, cognitive snapshot replay, F6 or a live feedback acceptance result.
"""
from __future__ import annotations

from core.planner_experience import PAIRS, canonical, digest, fingerprint, native_events

LEGACY_SCHEMA = "ARIO-P0/NATIVE-REVIEW-SLICE/1"
SCHEMA = "ARIO-P0/NATIVE-REVIEW-SLICE/2"
MAX_ADVICE = 2
INDUCTION_SCHEMA = "ARIO-P0/NATIVE-REVIEW-SLICE/3"
MAX_INDUCTION_EXAMPLES = 16
_FAILURE_KINDS = ("READ_FAILED", "READ_BOUNDARY_CHANGED")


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


def _induce_revision_rule(examples):
    """Bounded rule grammar: generalize across pairs, then try to refute.

    Training selects two completed disjoint corrections of different failed
    pairs; test cases are later recorded corrections, not independent trials.
    All matching stopped corrections (including earlier ones) are falsifiers.
    No causal inference, statistical generalization or execution authority.
    """
    base = {"status": "INSUFFICIENT_DIVERSE_EXPERIENCE", "rule": None,
            "training_outcomes": [], "later_test_outcomes": [], "counterexamples": []}
    if len({e["prior_outcome_id"] for e in examples}) != len(examples):
        return {**base, "status": "AMBIGUOUS_REPEATED_PRIOR"}
    first = next((e for e in examples if e["status"] == "COMPLETED"), None)
    if first is None:
        return base
    second = next((e for e in examples if e["status"] == "COMPLETED"
                   and e["failed_pair"] != first["failed_pair"]
                   and e["ledger_end"] > first["ledger_end"]), None)
    if second is None:
        return base
    kinds = {first["failure_kind"], second["failure_kind"]}
    antecedent = next(iter(kinds)) if len(kinds) == 1 else "ANY_RECORDED_READ_FAILURE"
    matching = [e for e in examples if antecedent == "ANY_RECORDED_READ_FAILURE"
                or e["failure_kind"] == antecedent]
    later = [e for e in matching if e["ledger_end"] > second["ledger_end"]]
    negative = [e["outcome_id"] for e in matching if e["status"] == "STOPPED"]
    status = ("REFUTED_IN_RETAINED_HISTORY" if negative else
              "SURVIVED_LATER_RECORDED_CASES" if later else "AWAITING_LATER_TEST")
    return {"status": status,
            "rule": {"after": antecedent, "when": "DISJOINT_CORRECTIVE_REVIEW",
                     "predicts": "COMPLETED_READ_ONLY_REVIEW"},
            "training_outcomes": [first["outcome_id"], second["outcome_id"]],
            "later_test_outcomes": [e["outcome_id"] for e in later],
            "counterexamples": negative}


def _induction_projection(raw, reports, rows):
    """Rebuild candidate episodes from already bound originals, outside top-k."""
    pairs = {tuple(sorted(pair)): f"P{i}" for i, pair in enumerate(PAIRS, 1)}
    links = []
    for ident, report in reports.items():
        outcome = rows[ident]
        decision = rows[report["decision_sha256"]]
        prior = decision.get("prior")
        previous = reports.get(prior) if type(prior) is str else None
        choice = decision.get("choice") or {}
        if (not previous or previous["status"] != "STOPPED"
                or previous["failure_kind"] not in _FAILURE_KINDS
                or choice.get("deliberation", {}).get("kind") != "CORRECTION"
                or report["status"] not in ("COMPLETED", "STOPPED")
                or not report["paths"] or not previous["paths"]
                or set(report["paths"]).intersection(previous["paths"])):
            continue
        links.append((ident, report, outcome, decision, prior, previous))
    if not links:
        return None
    count = len(links)
    common = {"scope": "VALIDATED_SAME_SCOPE_EXECUTED_DISJOINT_CORRECTIONS",
              "authority": "NONE", "claim_truth": "UNKNOWN",
              "interpretation": "HISTORICAL_SELECTION_BIASED_NOT_CAUSAL_OR_INDEPENDENT_TEST"}
    if count > MAX_INDUCTION_EXAMPLES:
        return {**common, "eligible_links": count, "unresolved_links": count,
                "coverage": "BUDGET_EXCEEDED", "examples": [], "assessment": None}
    examples = []
    for ident, report, outcome, decision, prior, previous in links:
        facts = _review_facts(decision, outcome, raw, reports, rows)
        if (facts is None or facts["prior_link_status"] != "MATCHED_RETAINED_OUTCOME"
                or facts["prior_outcome_id"] != prior
                or facts["observation_coverage"] != "MATCHED_RECORDED_STEPS"
                or (report["status"] == "STOPPED" and
                    not any(step["status"] == "FAILED" for step in facts["read_observations"]))):
            continue
        examples.append({"prior_outcome_id": prior, "outcome_id": ident,
                         "failed_pair": pairs[tuple(previous["paths"])],
                         "correction_pair": pairs[tuple(report["paths"])],
                         "failure_kind": previous["failure_kind"],
                         "status": report["status"], "ledger_end": outcome["ledger_bytes"]})
    examples.sort(key=lambda e: (e["ledger_end"], e["outcome_id"]))
    missing = count - len(examples)
    # Never upgrade a surviving hypothesis while known linked cases are missing.
    return {**common, "eligible_links": count, "unresolved_links": missing,
            "coverage": "INCOMPLETE_LINKS" if missing else "VALIDATED_LINKS_ONLY",
            "examples": examples,
            "assessment": _induce_revision_rule(examples) if not missing else None}


def _validate_induction(value):
    common = {"scope": "VALIDATED_SAME_SCOPE_EXECUTED_DISJOINT_CORRECTIONS",
              "authority": "NONE", "claim_truth": "UNKNOWN",
              "interpretation": "HISTORICAL_SELECTION_BIASED_NOT_CAUSAL_OR_INDEPENDENT_TEST"}
    keys = set(common) | {"eligible_links", "unresolved_links", "coverage", "examples", "assessment"}
    if (type(value) is not dict or set(value) != keys
            or any(value[k] != v for k, v in common.items())
            or type(value["eligible_links"]) is not int or type(value["unresolved_links"]) is not int
            or not 0 <= value["unresolved_links"] <= value["eligible_links"] <= 1000
            or type(value["examples"]) is not list or len(value["examples"]) > MAX_INDUCTION_EXAMPLES
            or len(value["examples"]) + value["unresolved_links"] != value["eligible_links"]):
        raise ValueError("invalid induction coverage")
    examples = value["examples"]
    pair_ids = {f"P{i}" for i in range(1, len(PAIRS)+1)}
    for e in examples:
        if (type(e) is not dict or set(e) != {"prior_outcome_id","outcome_id","failed_pair",
                "correction_pair","failure_kind","status","ledger_end"}
                or not _hex(e["prior_outcome_id"]) or not _hex(e["outcome_id"])
                or e["prior_outcome_id"] == e["outcome_id"]
                or e["failed_pair"] not in pair_ids or e["correction_pair"] not in pair_ids
                or e["failed_pair"] == e["correction_pair"]
                or e["failure_kind"] not in _FAILURE_KINDS or e["status"] not in ("STOPPED","COMPLETED")
                or type(e["ledger_end"]) is not int or e["ledger_end"] <= 0):
            raise ValueError("invalid induction example")
    if (len({e["outcome_id"] for e in examples}) != len(examples)
            or len({e["ledger_end"] for e in examples}) != len(examples)
            or examples != sorted(examples, key=lambda e: (e["ledger_end"], e["outcome_id"]))):
        raise ValueError("invalid induction example order")
    expected = ("BUDGET_EXCEEDED" if value["eligible_links"] > MAX_INDUCTION_EXAMPLES else
                "INCOMPLETE_LINKS" if value["unresolved_links"] else "VALIDATED_LINKS_ONLY")
    if (value["coverage"] != expected
            or (expected == "BUDGET_EXCEEDED" and examples)
            or value["assessment"] != (_induce_revision_rule(examples)
                                       if expected == "VALIDATED_LINKS_ONLY" else None)):
        raise ValueError("invalid induction assessment")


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
    induction = _induction_projection(experience.raw_ledger, reports, rows)
    if induction is not None:
        body["schema"] = INDUCTION_SCHEMA
        body["induction"] = induction
    return {"record": body, "sha256": digest(canonical(body))}


def validate_review(review, recalled):
    """Validate the bounded report against exactly the sent native recall.

    Report identity is not an independent signature or evidence of model use.
    The caller-side build_review supplies the checked historical binding.
    """
    if type(review) is not dict or set(review) != {"record", "sha256"}:
        raise ValueError("invalid native review envelope")
    body = review["record"]
    keys = {"schema","scope","recall_sha256","advice","authority","cause","benefit"}
    if type(body) is dict and body.get("schema") == INDUCTION_SCHEMA:
        keys.add("induction")
    if (type(body) is not dict or set(body) != keys or body["schema"] not in (LEGACY_SCHEMA, SCHEMA, INDUCTION_SCHEMA)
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
        if body["schema"] in (SCHEMA, INDUCTION_SCHEMA):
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
        if body["schema"] in (SCHEMA, INDUCTION_SCHEMA):
            _validate_review_facts(advice["recorded_review"], source)
        seen.add(advice["outcome_id"])
    if body["schema"] == INDUCTION_SCHEMA:
        _validate_induction(body["induction"])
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
