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
