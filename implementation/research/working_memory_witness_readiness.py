"""LAB-only composition of working-memory readiness and TB-003 source/control lineage.

A result can recommend only a bounded read-only review in the test harness.
An exact record binding preserves scope; the laboratory graph is not externally
authenticated and no result is confirmation of a phenomenon or tool authority.
"""
from dataclasses import dataclass
import hashlib
import json

from core.working_memory import MetacognitiveVerdict, WorkingMemoryBuffer
from witness_provenance_experiment import (
    LAB, ProvenanceCase, evaluate_provenance,
)


@dataclass(frozen=True)
class LabReadiness:
    decision: str
    reason: str
    source_relation: str = "UNKNOWN"
    control_relation: str = "UNKNOWN"
    independent_confirmation: str = "NOT_ESTABLISHED"
    authority: str = "NONE"


def record_ref(execution_record):
    return "sha256:" + hashlib.sha256(
        json.dumps(execution_record, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    ).hexdigest()


def assess_lab_readiness(
    memory: WorkingMemoryBuffer, case: ProvenanceCase, pair: tuple[str, str],
) -> LabReadiness:
    """Evaluate one explicitly nominated, ordered pair; never search for a winning pair."""
    def defer(reason, source="UNKNOWN", control="UNKNOWN"):
        return LabReadiness("REVIEW_MORE", reason, source, control)

    if (type(pair) is not tuple or len(pair) != 2 or
            any(type(chunk_id) is not str for chunk_id in pair) or pair[0] == pair[1]):
        return defer("INVALID_PAIR")
    records = memory.current_empirical_execution_records()
    if any(chunk_id not in records for chunk_id in pair):
        return defer("CURRENT_RECORD_NOT_ESTABLISHED")

    # Run the existing bounded graph validator before traversing its fields.
    if type(case) is not ProvenanceCase:
        return defer("INVALID_CASE")
    report = evaluate_provenance(case)
    source = report.source_independence.status
    control = report.administrative_separation.status
    if source == control == "UNKNOWN":
        return defer("LINEAGE_NOT_ESTABLISHED")
    refs = dict(zip(case.witness_artifact_refs, (record_ref(records[c]) for c in pair)))
    if len(refs) != 2 or any(not any(
        node.kind == "ARTIFACT" and node.node_id == artifact_id and
        node.origin == LAB and node.support_ref == expected
        for node in case.graph.nodes
    ) for artifact_id, expected in refs.items()):
        return defer("PAIR_NOT_BOUND")
    if records[pair[0]] == records[pair[1]]:
        return defer("REPEATED_EXECUTION")

    if source == "COMMON_SOURCE_DETECTED":
        return defer("COMMON_SOURCE", source, control)
    if control == "COMMON_CONTROL_DETECTED":
        return defer("COMMON_CONTROL", source, control)
    if source != "LAB_CONDITIONALLY_DISTINCT" or control != "LAB_CONDITIONALLY_SEPARATE":
        return defer("LINEAGE_NOT_ESTABLISHED", source, control)
    if memory.metacognitive_assessment().verdict != MetacognitiveVerdict.FOCUSED_SUFFICIENCY:
        return defer("MEMORY_NOT_READY", source, control)
    return LabReadiness("RECOMMEND_BOUNDED_READ_ONLY_REVIEW", "LAB_PAIR_CONDITIONALLY_DISTINCT",
                        source, control)


@dataclass(frozen=True)
class BoundedFollowup:
    disposition: str
    current: LabReadiness
    prior_assessment: str
    workflow: dict | None
    next_intervention: str | None
    authority: str = "NONE"


def plan_bounded_followup(
    memory: WorkingMemoryBuffer, case: ProvenanceCase, pair: tuple[str, str],
    *, consequence: str, inspection_request: dict, workspace, output_ledger,
    prior_case: ProvenanceCase | None = None,
) -> BoundedFollowup:
    """Opt-in lab adapter to the normal Planner compiler; never executes a workflow.

    Consequence and the pinned inspection inputs are supplied by the caller, not
    by a witness or model. No graph status permits substantive protected actions.
    A prior lab graph is re-evaluated for the same current pair; this is not
    proof of what some other assistant did, or a history mutation API.
    """
    from ario_planner import plan_inspections

    if type(consequence) is not str or consequence not in ("REVERSIBLE_REVIEW", "PROTECTED"):
        raise ValueError("explicit consequence class required")
    if (type(inspection_request) is not dict
            or set(inspection_request) - {"goal", "ledger", "audit", "revision"}):
        raise ValueError("existing Planner inspection fields only")
    ordinary = "RECOMMEND_BOUNDED_READ_ONLY_REVIEW"
    now = assess_lab_readiness(memory, case, pair)
    prior = "NOT_COMPARED"
    if prior_case is not None:
        previous = assess_lab_readiness(memory, prior_case, pair)
        if previous.decision == ordinary:
            if now.reason in {"COMMON_SOURCE", "COMMON_CONTROL"}:
                prior = "PRIOR_BASIS_CHALLENGED"
            elif now.decision != ordinary:
                prior = "PRIOR_BASIS_NEEDS_RECHECK"
            else:
                prior = "NO_CHANGE_IN_LAB_BASIS"

    if now.decision == ordinary and consequence == "REVERSIBLE_REVIEW" and prior not in {
        "PRIOR_BASIS_CHALLENGED", "PRIOR_BASIS_NEEDS_RECHECK",
    }:
        workflow = plan_inspections(inspection_request, workspace, output_ledger)
        return BoundedFollowup("BOUNDED_REVIEW", now, prior, workflow, None)

    # Keep moving without taking the substantive step. A pinned read to find
    # better evidence or audit past history is not itself independent evidence.
    name = ("revision" if prior == "PRIOR_BASIS_CHALLENGED" and "revision" in inspection_request
            else "ledger")
    workflow = None
    if name in inspection_request:
        workflow = plan_inspections(
            {"goal": inspection_request.get("goal"), name: inspection_request[name]},
            workspace, output_ledger)
    action = "REASSESS_PRIOR_BASIS" if prior == "PRIOR_BASIS_CHALLENGED" else "SEEK_INDEPENDENT_EVIDENCE"
    return BoundedFollowup(
        action, now, prior, workflow,
        "Blind-calibrate both evidence channels on held-out, known-outcome cases."
        " Cross the candidate shared input or control path where safely possible;"
        " record expected contrasts before observing results.",
    )
