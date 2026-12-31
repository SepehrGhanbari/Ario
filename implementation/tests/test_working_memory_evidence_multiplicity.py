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
    (root / "sample.txt").write_bytes(b"bounded test fixture\n")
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


def followup_inputs(tmp_path):
    bridge, reports = memory_inputs(tmp_path)
    first = bridge.guard.record_empirical_observation(
        **local_read(tmp_path, "sample.txt"), attribution_id="a")
    second = bridge.guard.record_empirical_observation(
        **local_read(tmp_path, "sample.txt", "second"), attribution_id="b")
    memory = working_memory(bridge.guard, reports, first, second)
    pair = tuple(memory.current_empirical_execution_records())
    records = memory.current_empirical_execution_records()

    def bind(case):
        refs = dict(zip(case.witness_artifact_refs, [record_ref(records[c]) for c in pair]))
        return replace(case, graph=replace(case.graph, nodes=tuple(
            replace(n, support_ref=refs[n.node_id]) if n.node_id in refs else n
            for n in case.graph.nodes)))
    return memory, pair, bind(witness_graph()), bind(witness_graph(shared_source=True))


def test_later_common_source_changes_followup_without_rewriting_real_workflow(tmp_path):
    from research.working_memory_witness_readiness import plan_bounded_followup

    memory, pair, separate, shared = followup_inputs(tmp_path)
    payload = inspection_inputs(tmp_path)
    first_log = tmp_path / "inspection-before.jsonl"
    review_log = tmp_path / "inspection-after.jsonl"
    before = plan_bounded_followup(
        memory, separate, pair, consequence="REVERSIBLE_REVIEW",
        inspection_request=payload, workspace=tmp_path, output_ledger=first_log)
    assert before.disposition == "BOUNDED_REVIEW"
    assert [s["stage_id"] for s in before.workflow["stages"]] == [
        "stage-ledger", "stage-audit", "stage-revision"]
    assert run_workflow(before.workflow, tmp_path, first_log)["status"] == "COMPLETED"
    first_bytes = first_log.read_bytes()
    prior_file = tmp_path / payload["revision"]["prior_path"]
    pinned_bytes = prior_file.read_bytes()

    after = plan_bounded_followup(
        memory, shared, pair, consequence="REVERSIBLE_REVIEW", prior_case=separate,
        inspection_request=payload, workspace=tmp_path, output_ledger=review_log)
    assert after.prior_assessment == "PRIOR_BASIS_CHALLENGED"
    assert after.disposition == "REASSESS_PRIOR_BASIS"
    assert after.current.reason == "COMMON_SOURCE"
    assert after.authority == "NONE"
    assert not review_log.exists()
    assert [s["stage_id"] for s in after.workflow["stages"]] == ["stage-revision"]
    # The separately pinned RERE lab history is inspected with its existing
    # contract; it is not relabeled as proof of the revealed witness relation.
    result = run_workflow(after.workflow, tmp_path, review_log)
    assert result["status"] == "COMPLETED"
    obs = result["stages"][0]["task_result"]["steps"][0]["observation"]
    assert obs["revision_status"] == "VERIFIED_EXTENSION"
    assert obs["withdrawn_assessment_count"] == 1
    assert obs["event_outcome"] == "UNKNOWN"
    assert obs["evidence_authorized_for_real_memory"] is False
    assert first_log.read_bytes() == first_bytes
    assert prior_file.read_bytes() == pinned_bytes
    assert assess_lab_readiness(memory, separate, pair) == before.current


def test_unknown_dependence_is_not_inert_and_protected_decision_is_not_granted(tmp_path):
    from research.working_memory_witness_readiness import plan_bounded_followup
    from source_dependence_diagnostic import assess

    memory, pair, separate, _ = followup_inputs(tmp_path)
    diagnostic = assess({"item_ids": [str(i) for i in range(8)],
        "reference": {"source_id": "reference", "values": ["0"] * 8},
        "sources": {"a": ["1"] * 8, "b": ["1"] * 8}})
    assert diagnostic["pair_results"][0]["signal"] == "SHARED_DISCORDANCE_SIGNAL_NOT_EVIDENCE"
    assert diagnostic["dependence"] == diagnostic["independence"] == "UNKNOWN"
    unknown = replace(separate, complete_source_surface=False)

    payload = inspection_inputs(tmp_path)
    for index, (case, level) in enumerate([
        (unknown, "REVERSIBLE_REVIEW"), (separate, "PROTECTED"),
    ]):
        ledger = tmp_path / f"followup-{index}.jsonl"
        result = plan_bounded_followup(
            memory, case, pair, consequence=level, prior_case=separate,
            inspection_request=payload, workspace=tmp_path, output_ledger=ledger)
        assert result.disposition == "SEEK_INDEPENDENT_EVIDENCE"
        assert result.prior_assessment == (
            "PRIOR_BASIS_NEEDS_RECHECK" if index == 0 else "NO_CHANGE_IN_LAB_BASIS")
        assert [s["stage_id"] for s in result.workflow["stages"]] == ["stage-ledger"]
        assert run_workflow(result.workflow, tmp_path, ledger)["status"] == "COMPLETED"
        assert result.current.independent_confirmation == "NOT_ESTABLISHED"
        assert result.authority == "NONE"

    no_pins = plan_bounded_followup(
        memory, unknown, pair, consequence="PROTECTED",
        inspection_request={"goal": "Find independent evidence"},
        workspace=tmp_path, output_ledger=tmp_path / "untouched.jsonl")
    assert no_pins.workflow is None
    assert no_pins.next_intervention
    assert not (tmp_path / "untouched.jsonl").exists()


@pytest.mark.parametrize("control", ["swapped_pair", "insufficient_coverage"])
def test_native_revision_success_does_not_bind_witness_basis(tmp_path, control):
    """Holding RERE history fixed, vary the evidence needed for a lineage claim."""
    import json

    from ario_agent import AgentRequestError

    memory, pair, separate, shared = followup_inputs(tmp_path)
    revision = inspection_inputs(tmp_path)["revision"]
    request = {"goal": "Inspect a pinned history extension", "revision": revision}
    if control == "swapped_pair":
        baseline = assess_lab_readiness(memory, shared, pair)
        assert baseline.reason == "COMMON_SOURCE"
        proposed_case, proposed_pair = shared, pair[::-1]
        expected = "PAIR_NOT_BOUND"
    else:
        baseline = assess_lab_readiness(memory, separate, pair)
        assert baseline.decision == "RECOMMEND_BOUNDED_READ_ONLY_REVIEW"
        proposed_case = replace(separate, complete_source_surface=False)
        proposed_pair = pair
        expected = "LINEAGE_NOT_ESTABLISHED"
    candidate = assess_lab_readiness(memory, proposed_case, proposed_pair)
    assert candidate.decision == "REVIEW_MORE"
    assert candidate.reason == expected
    assert candidate.source_relation == "UNKNOWN"
    assert candidate.independent_confirmation == "NOT_ESTABLISHED"

    history_files = {tmp_path / revision[key]: (tmp_path / revision[key]).read_bytes()
                     for key in ("prior_path", "path")}
    for label, judgement in (("baseline", baseline), ("control", candidate)):
        output = tmp_path / f"{label}.jsonl"
        workflow = plan_inspections(request, tmp_path, output)
        result = run_workflow(workflow, tmp_path, output)
        assert result["status"] == "COMPLETED"
        observation = result["stages"][0]["task_result"]["steps"][0]["observation"]
        assert observation["revision_status"] == "VERIFIED_EXTENSION"
        assert observation["withdrawn_assessment_count"] == 1
        assert observation["evidence_authorized_for_real_memory"] is False
        assert "source_relation" not in observation
        if label == "baseline":
            baseline_observation = observation
        else:
            assert observation == baseline_observation

        # A real observed result can be persisted yet still have no causal link
        # to the two working-memory observations evaluated above.
        assert any(json.loads(line).get("observation") == observation
                   for line in output.read_text(encoding="utf-8").splitlines())
        assert judgement.authority == "NONE"

    assert all(path.read_bytes() == original for path, original in history_files.items())

    unmapped_output = tmp_path / "unmapped.jsonl"
    with pytest.raises(AgentRequestError, match="revision has an invalid shape"):
        plan_inspections({**request, "revision": {
            **revision, "witness_pair_refs": [
                record_ref(memory.current_empirical_execution_records()[chunk_id])
                for chunk_id in proposed_pair],
        }}, tmp_path, unmapped_output)
    assert not unmapped_output.exists()
