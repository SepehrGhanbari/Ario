"""Opt-in finite research cycle using existing Planner/Experience/SCM adapters.

One explicit planning invocation per call. Never runs a causal intervention;
only the existing validated native read-only source review can execute.
A later revision is explicit, uses fresh retained recall, and is linked by
the original outcome key. No live integration or model-use claim.
"""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

import ario_planner as planner
from core.planner_experience import Experience, canonical, digest
from research import ario_mci_causal_bridge as causal
from research import ario_p0_native_review_slice as p0
from research import ario_mci_critique as critique
from research.ario_mci_archive_v02 import decode


def _prior(experience, key):
    if key is None:
        return None, None
    if not p0._hex(key):
        raise ValueError("invalid prior outcome identity")
    matches = [r for r in experience.relevant if r["record_sha256"] == key]
    if len(matches) != 1:
        raise ValueError("prior outcome not bound to current native ledger and scope")
    prior = matches[0]
    rows = {r["sha256"]: r["payload"] for r in experience.rows}
    outcome = rows[key]
    decision = rows[prior["decision_sha256"]]
    # Explicitly nominated prior may be outside the ordinary four-chunk focus.
    # Keep existing retrieval and bounded focus, without deleting other reports.
    experience.context = [prior] + [r for r in experience.context
                                   if r["record_sha256"] != key][:3]
    return outcome, decision


def _consultation(original, original_snapshot, reports, report_snapshot, report_ref):
    supplied = (original, original_snapshot, reports, report_snapshot, report_ref)
    if all(x is None for x in supplied):
        return None, None
    if any(x is None for x in supplied):
        raise ValueError("incomplete consultation reference")
    if reports.source_id == original.source_id or reports.root == original.root:
        raise ValueError("consultation stream must be separate from originals")
    raw = reports.read_original(report_snapshot, report_ref)
    if len(raw) > causal.MAX_WIRE + 1:
        raise ValueError("consultation report exceeds bound")
    value = decode(raw)
    causal.rebind_consultation(original, original_snapshot, value)
    return value, {"report_head": report_snapshot.head, "source_ref": asdict(report_ref)}


def _related_query(goal, observation):
    pieces = [goal]
    for item in observation.get("planning_context", []):
        pieces.extend((item["path"], item["content"]))
    return "\n".join(pieces)[:critique.MAX_QUERY_CHARS]


def run_step(*, goal, workspace, ledger, experience_dir,
             original=None, original_snapshot=None, reports=None,
             report_snapshot=None, report_ref=None, prior_outcome=None,
             critique_store=None, critique_snapshot=None, critique_subject=None,
             critique_refs=None, critique_query=None, prior_critique_choice=None, prior_critique_choices=(),
             revise=False, model=planner.DEFAULT_MODEL,
             ollama_url=planner.DEFAULT_OLLAMA_URL, timeout=300):
    """One bounded native attempt; return explicit choice/decision/outcome IDs.

    Caller explicitly nominates the report snapshot and prior outcome. A
    failure after begin is unresolved; this function never retries execution.
    Consultation is optional, and missing/invalid nominated evidence raises
    before calling the model. Report publication is separate from execution.
    """
    if type(revise) is not bool or (revise and prior_outcome is None):
        raise ValueError("revision requires explicit prior outcome")
    root = Path(workspace).resolve()
    value, link = _consultation(original, original_snapshot, reports, report_snapshot, report_ref)
    critique_bundle = None
    related_query = None
    planning_observation = None
    auto_related_query = False
    critique_supplied = critique_store is not None or critique_snapshot is not None
    if critique_supplied:
        if critique_store is None or critique_snapshot is None:
            raise ValueError("incomplete critique archive nomination")
        if critique_subject is not None:
            if critique_query is not None:
                raise ValueError("subject and related query are mutually exclusive")
        elif critique_query is None:
            auto_related_query = True
        else:
            related_query = critique_query
    elif any(x is not None for x in (critique_subject,critique_refs,critique_query)):
        raise ValueError("critique query requires a pinned critique archive")
    exp = Experience(experience_dir, root, ledger, goal)
    try:
        if critique_supplied:
            if critique_subject is not None:
                critique_bundle = critique.context(critique_store,critique_snapshot,
                    critique_subject,root,selected=critique_refs)
            else:
                if auto_related_query:
                    planning_observation = planner.build_observation(root)
                    related_query = _related_query(goal,planning_observation)
                critique_bundle = critique.related_context(critique_store,critique_snapshot,
                    related_query,root,selected=critique_refs)
        previous, previous_decision = _prior(exp, prior_outcome)
        previous_assessment = None
        if (type(prior_critique_choices) is not tuple
                or len(prior_critique_choices)>critique.MAX_PRIOR_PER_OPINION
                or (prior_critique_choice is not None and prior_critique_choices)):
            raise ValueError("invalid prior critique choices")
        nominated = ((prior_critique_choice,) if prior_critique_choice is not None
                     else prior_critique_choices)
        if not nominated and previous is not None and critique_bundle is not None:
            nominated = (previous["decision"],)
        if nominated:
            if (critique_bundle is None or any(not p0._hex(k) for k in nominated)
                    or len(set(nominated))!=len(nominated)):
                raise ValueError("invalid prior critique choice")
            allowed = {o["id"] for o in critique_bundle["record"]["opinions"]}
            items = []
            for choice_id in nominated:
                matched = [r["payload"] for r in exp.rows if r["sha256"]==choice_id
                           and r["payload"].get("scope")==exp.scope
                           and r["payload"].get("kind") in ("CHOICE","DECISION")]
                if len(matched)!=1:
                    raise ValueError("prior critique choice not in scope")
                prior = matched[0].get("choice", {}).get("critique_assessment", {})
                if prior.get("status") in ("REPORTED_EVALUATION","PARTIAL_ASSESSMENT"):
                    items.extend({**item,"prior_choice_sha256":choice_id}
                                 for item in prior["items"] if item["id"] in allowed)
            previous_assessment = critique.historical_assessment(critique_bundle["record"], items)
        feedback = None
        prior_claim = None
        if revise:
            if previous["status"] != "STOPPED":
                raise ValueError("revision requires a failed prior review")
            feedback = previous.get("feedback")
            prior = next(r for r in exp.relevant if r["record_sha256"] == prior_outcome)
            if (not prior["failure_kind"] or type(feedback) is not dict
                    or feedback.get("failure_kind") != prior["failure_kind"]
                    or feedback.get("workflow_id") != previous["workflow_id"]
                    or feedback.get("excluded_paths") != previous_decision["paths"]):
                raise ValueError("no bound concrete failure to revise")
            if any(r["payload"].get("scope") == exp.scope
                   and r["payload"].get("prior") == prior_outcome
                   and r["payload"].get("choice", {}).get("research_cycle", {}).get("revise") is True
                   for r in exp.rows):
                raise ValueError("revision already recorded for this outcome")
            prior_claim = previous_decision["workflow"]["stages"][0]["task"]["goal"]
        review = p0.build_review(exp)
        gate_preview = exp.gate_preview()
        choice = {}
        result = {"status": "UNKNOWN", "choice": choice, "decision": None,
                  "outcome": None, "choice_record": None, "prior_outcome": prior_outcome,
                  "execution_started": False, "claim_truth": "UNKNOWN",
                  "repair_verified": "UNKNOWN", "causal_action_authorized": False}

        def bind_choice():
            choice["research_cycle"] = {"schema": "ARIO-MCI/CYCLE/1",
                "revise": revise, "prior_outcome": prior_outcome,
                "consultation_ref": link, "model_use": "UNKNOWN"}

        def save_choice(status, paths=None, blocked=None):
            bind_choice()
            result["status"] = status
            result["choice_record"] = exp.choice_only(choice, status, prior=prior_outcome,
                                                       paths=paths, blocked_by=blocked)
            return result

        try:
            workflow = planner.request_plan(goal, root, model, ollama_url, timeout,
                deliberate=True, choice_report=choice, prior_claim=prior_claim,
                execution_feedback=feedback, retained_experience=exp.context,
                retained_gate_preview=gate_preview,
                p0_native_review=review, causal_consultation=value,
                critique_context=critique_bundle, prior_critique_assessment=previous_assessment,
                _planning_observation=planning_observation)
        except planner.PlannerChoiceEnded as exc:
            choice.update(exc.report)
            return save_choice(exc.report["state"])
        except (planner.AgentRequestError, OSError, UnicodeError, ValueError) as exc:
            choice["planning_error"]={"type":type(exc).__name__,"message":str(exc)[:512]}
            return save_choice("PLANNING_UNAVAILABLE")
        bind_choice()
        paths = planner._source_review_paths(workflow)
        if revise:
            rejection = planner.revision_choice_status(workflow, choice, feedback)
            if rejection:
                return save_choice(rejection)
        if not paths:
            return save_choice("NO_BOUNDED_SOURCE_REVIEW")
        # The session-start preview is advisory; the live per-pair gate
        # supersedes it if observable conditions changed during planning.
        blocked = exp.blocks(paths)
        if blocked:
            return save_choice("RETAINED_FAILURE_SAME_CONDITIONS", paths, blocked)
        # Refuse stale native advisory evidence before starting an attempt.
        # A changed source is not itself a failed execution.
        try:
            if p0.build_review(exp) != review:
                return save_choice("NATIVE_REVIEW_CHANGED_DURING_PLANNING")
        except (OSError, ValueError):
            return save_choice("NATIVE_REVIEW_CHANGED_DURING_PLANNING")
        # Recheck nominated originals after the model response, before any
        # native execution. Source changes are not silently credited as evidence.
        if value is not None:
            causal.rebind_consultation(original, original_snapshot, value)
            if reports.read_original(report_snapshot, report_ref) != canonical(value) + b"\n":
                raise ValueError("consultation report changed during planning")
        if critique_bundle is not None:
            if related_query is not None:
                if planning_observation is not None:
                    current_observation = planner.build_observation(root)
                    if current_observation != planning_observation:
                        return save_choice("PLANNING_CONTEXT_CHANGED_DURING_CRITIQUE_RECALL")
                    current_query = _related_query(goal,current_observation)
                else:
                    current_query = critique_query
                if current_query != related_query:
                    return save_choice("CRITIQUE_QUERY_CHANGED_DURING_PLANNING")
                refreshed = critique.related_context(critique_store,critique_snapshot,
                    current_query,root,selected=critique_refs)
            else:
                refreshed = critique.context(critique_store,critique_snapshot,
                    critique_subject,root,selected=critique_refs)
            if refreshed != critique_bundle:
                return save_choice("CRITIQUE_CONTEXT_CHANGED_DURING_PLANNING")
        decision_context = choice.get("deliberation", {}).get("decision_context")
        if type(decision_context) is dict and decision_context.get("status") == "VALIDATED_REPORTED":
            decision_context["native_action_scope"] = "BOUNDED_READ_ONLY_SOURCE_REVIEW"
            decision_context["native_action_authority"] = "EXISTING_NATIVE_EXECUTOR_GATES"
        decision = exp.begin(workflow, choice, paths, prior=prior_outcome)
        result["decision"] = decision
        try:
            with exp.execution_budget(decision):
                result["execution_started"] = True
                outcome = planner.run_workflow(workflow, root, ledger)
            result["outcome"] = exp.finish(decision, outcome,
                                           planner._failed_review_feedback(workflow, outcome))
            result["status"] = outcome["status"]
        except (planner.AgentRequestError, OSError, UnicodeError, ValueError):
            # A persisted decision without a valid bound outcome is unresolved.
            # Do not manufacture a failure, rerun, or mark repair as verified.
            result["status"] = "EXECUTION_OR_RETENTION_UNRESOLVED"
        return result
    finally:
        exp.close()
