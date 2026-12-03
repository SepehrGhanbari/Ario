"""Paired integration of real report-only ledger reads and scoped source records."""
from dataclasses import replace
import hashlib
import subprocess
import sys

import pytest

from ario_agent import run_task
from ario_planner import plan_inspections
from ario_workflow import run_workflow
from core.ledger_memory_bridge import EpistemicLedgerBridge
from core.memory_consolidation import ConsolidationEngine
from core.memory_snapshot import (
    decode_cognitive_memory_snapshot,
    encode_cognitive_memory_snapshot,
)
from core.source_monitoring import SourceType
from core.working_memory import MetacognitiveVerdict, WorkingMemoryBuffer
from research.working_memory_witness_readiness import assess_lab_readiness, record_ref
from test_planner_inspections import inputs as inspection_inputs
from test_witness_provenance_experiment import baseline as witness_graph
from witness_provenance_experiment import CANDIDATE


def memory_inputs(root):
    ledger = root / "agent.jsonl"
    (root / "sample.txt").write_text("bounded test fixture\n", encoding="utf-8")
    result = run_task({"task_id": "report-controls", "goal": "Observe two read results", "actions": [
        {"step_id": "read-a", "tool": "file_fingerprint", "path": "sample.txt"},
        {"step_id": "read-b", "tool": "file_fingerprint", "path": "sample.txt"},
    ]}, root, ledger)
    assert result["status"] == "COMPLETED"
    raw = ledger.read_bytes()
    bridge = EpistemicLedgerBridge()
    assert bridge.ingest_agent_ledger(ledger).steps_observed == 2
    reports = tuple(r for r in bridge.guard.attributions.values()
                    if r.source_type == SourceType.LEDGER_REPORT)
    assert len(reports) == 2
    assert all(r.source_type == SourceType.LEDGER_REPORT for r in reports)
    assert not bridge.guard.filter_working_memory_candidates(
        [r.attribution_id for r in reports], require_verified=True)
    assert ledger.read_bytes() == raw
    return bridge, reports


def local_read(root, name, run_id="first", expected=b"bounded test fixture\n"):
    p = subprocess.run(
        [sys.executable, "-I", "-c",
         "from pathlib import Path; import sys; sys.stdout.buffer.write(Path(sys.argv[1]).read_bytes())",
         name], cwd=root, capture_output=True, check=False,
    )
    assert p.returncode == 0
    assert p.stdout == expected
    return dict(assertion=f"tool_exit:read_file_pinned:{name}:0",
                tool="read_file_pinned", target=name, exit_code=p.returncode,
                stdout=p.stdout, execution_lock=f"local-test-read:{name}:{run_id}")


def working_memory(guard, reports, first, second):
    wm = WorkingMemoryBuffer(source_guard=guard)
    for name, record in zip(("report-a", "report-b", "observation-a", "observation-b"),
                            (*reports, first, second)):
        wm.ingest(name, record.assertion, record, salience=0.8)
    return wm


def focus(guard, reports, first, second):
    return working_memory(guard, reports, first, second).metacognitive_assessment()


@pytest.mark.parametrize("second_kind", ["same-attribution", "renamed-attribution", "distinct-execution"])
def test_equal_attention_only_distinct_execution_adds_grounding(tmp_path, second_kind):
    bridge, reports = memory_inputs(tmp_path)
    original = local_read(tmp_path, "sample.txt")
    first = bridge.guard.record_empirical_observation(**original, attribution_id="original")
    if second_kind == "same-attribution":
        second = first
    elif second_kind == "renamed-attribution":
        second = bridge.guard.record_empirical_observation(**original, attribution_id="alias")
    else:
        # Same tool, path, status and stdout; change only the scoped execution
        # identity while actually performing the second local read.
        other = local_read(tmp_path, "sample.txt", run_id="second")
        assert {k for k in original if original[k] != other[k]} == {"execution_lock"}
        second = bridge.guard.record_empirical_observation(**other, attribution_id="separate")
    result = focus(bridge.guard, reports, first, second)
    assert result.active_chunk_count == 4
    assert result.average_salience == 0.8
    assert result.contradiction_count == 0
    if second_kind == "distinct-execution":
        assert result.empirical_ratio == 0.5
        assert result.verdict == MetacognitiveVerdict.FOCUSED_SUFFICIENCY
    else:
        assert result.empirical_ratio == 0.25
        assert result.verdict == MetacognitiveVerdict.PARTIAL_NEEDS_RECALL
        assert "DUPLICATE_EMPIRICAL_OBSERVATIONS: 1" in result.diagnostics


def test_snapshot_keeps_labels_but_does_not_restore_current_grounding(tmp_path):
    bridge, reports = memory_inputs(tmp_path)
    original = local_read(tmp_path, "sample.txt")
    first = bridge.guard.record_empirical_observation(**original, attribution_id="original")
    second = bridge.guard.record_empirical_observation(**original, attribution_id="alias")
    raw = encode_cognitive_memory_snapshot(bridge.engine, bridge.guard)
    recovered, sources = decode_cognitive_memory_snapshot(
        ConsolidationEngine, raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
        allowlisted_tools={"read_file_pinned", "file_fingerprint"})
    restored = sources.attributions
    result = focus(sources, [restored[r.attribution_id] for r in reports],
                   restored[first.attribution_id], restored[second.attribution_id])
    assert result.empirical_ratio == 0.0
    assert result.verdict == MetacognitiveVerdict.UNGROUNDED_HYPOTHESIS
    assert encode_cognitive_memory_snapshot(recovered, sources) == raw


@pytest.mark.parametrize("case_kind, expected", [
    ("independent-same-output", "LAB_PAIR_CONDITIONALLY_DISTINCT"),
    ("different-outputs-independent", "LAB_PAIR_CONDITIONALLY_DISTINCT"),
    ("different-outputs-common-source", "COMMON_SOURCE"),
    ("different-outputs-common-control", "COMMON_CONTROL"),
    ("different-outputs-incomplete", "LINEAGE_NOT_ESTABLISHED"),
    ("different-outputs-self-declared", "LINEAGE_NOT_ESTABLISHED"),
    ("same-execution", "REPEATED_EXECUTION"),
    ("republished-native-report", "CURRENT_RECORD_NOT_ESTABLISHED"),
    ("swapped-record-binding", "PAIR_NOT_BOUND"),
])
def test_witness_relation_changes_actual_bounded_planner_routing(tmp_path, case_kind, expected):
    bridge, reports = memory_inputs(tmp_path)
    orig = local_read(tmp_path, "sample.txt")
    first = bridge.guard.record_empirical_observation(**orig, attribution_id="original")
    if case_kind == "same-execution":
        second_data = orig
    elif case_kind.startswith("different-outputs"):
        changed = b"another bounded observation\n"
        (tmp_path / "other.txt").write_bytes(changed)
        second_data = local_read(tmp_path, "other.txt", "second", expected=changed)
        assert second_data["stdout"] != orig["stdout"]
    else:
        second_data = local_read(tmp_path, "sample.txt", "second")
        assert second_data["stdout"] == orig["stdout"]
    second = bridge.guard.record_empirical_observation(**second_data, attribution_id="second")
    memory = working_memory(bridge.guard, reports, first, second)
    case = witness_graph(shared_source=case_kind == "different-outputs-common-source",
                         shared_admin=case_kind == "different-outputs-common-control")
    if case_kind == "different-outputs-incomplete":
        case = replace(case, complete_source_surface=False)
    if case_kind == "different-outputs-self-declared":
        case = replace(case, graph=replace(case.graph, origin=CANDIDATE))
    pair = tuple(chunk.chunk_id for chunk in memory.active_chunks
                 if chunk.concept.startswith("observation-"))
    records = memory.current_empirical_execution_records()
    refs = dict(zip(case.witness_artifact_refs, [record_ref(records[c]) for c in pair]))
    case = replace(case, graph=replace(case.graph, nodes=tuple(
        replace(node, support_ref=refs[node.node_id]) if node.node_id in refs else node
        for node in case.graph.nodes
    )))
    if case_kind == "swapped-record-binding":
        pair = pair[::-1]
    elif case_kind == "republished-native-report":
        pair = (pair[0], next(c.chunk_id for c in memory.active_chunks if c.concept == "report-a"))

    result = assess_lab_readiness(memory, case, pair)
    assert result.reason == expected
    assert result.independent_confirmation == "NOT_ESTABLISHED"
    assert result.authority == "NONE"

    workspace = tmp_path / "review"
    workspace.mkdir()
    payload = inspection_inputs(workspace)
    score_only_output = workspace / "score-only-ledger.jsonl"
    # Counterfactual routing policy, using the same inputs and native executor:
    # the local readiness score alone would submit the bounded review.
    if memory.metacognitive_assessment().verdict == MetacognitiveVerdict.FOCUSED_SUFFICIENCY:
        score_only_workflow = plan_inspections(payload, workspace, score_only_output)
        score_only_result = run_workflow(score_only_workflow, workspace, score_only_output)
        assert score_only_result["status"] == "COMPLETED"

    output = workspace / "review-ledger.jsonl"
    # This is the explicit, supervised lab routing point, not the deployed Planner.
    if result.decision == "RECOMMEND_BOUNDED_READ_ONLY_REVIEW":
        assert expected == "LAB_PAIR_CONDITIONALLY_DISTINCT"
        workflow = plan_inspections(payload, workspace, output)
        execution = run_workflow(workflow, workspace, output)
        assert execution["status"] == "COMPLETED"
        assert len(execution["stages"]) == 3
        assert output.is_file()
    else:
        assert expected != "LAB_PAIR_CONDITIONALLY_DISTINCT"
        assert not output.exists()
        if case_kind.startswith("different-outputs"):
            assert score_only_output.is_file()  # Graph, not score, changed the run decision.
