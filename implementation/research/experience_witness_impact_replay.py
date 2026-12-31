"""Opt-in replay on the exact #466 checkout; no production imports this.

Use pytest with implementation/ and implementation/tests/ from #466 on
PYTHONPATH. Native reads run against disposable copies of frozen public code.
Lineage, declared grounds and contradiction are controlled interventions,
not observations of real witness independence or unconstrained model reasoning.
"""
from dataclasses import asdict, replace
from pathlib import Path
import subprocess

from ario_workflow import run_workflow
from core.planner_experience import Experience, PAIRS, canonical, digest
from local_live_memory.planner_ledger_reader import bind_outcome
from test_witness_provenance_experiment import baseline
from witness_provenance_experiment import evaluate_provenance

HEAD = "f8d3d1143c85d7b0bc5b52dd4f631299537eeea7"
GOAL = "Revisit whether the public Planner source review should be scheduled"


def _checkout():
    from core import planner_experience

    root = Path(planner_experience.__file__).resolve().parents[2]
    assert subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"],
                                   text=True).strip() == HEAD
    return root


def _native(exp, label, paths, choice, *, prior=None):
    workflow = {"workflow_id": f"WF-impact-{label}", "goal": GOAL, "stages": [{
        "stage_id": "bounded-source-review",
        "task": {"task_id": f"TASK-impact-{label}", "goal": "Read public source excerpts",
                 "actions": [{"tool": "read_text", "step_id": f"source-{i}", "path": path,
                              "start_line": 1}
                             for i, path in enumerate(paths)]},
    }]}
    key = exp.begin(workflow, choice, paths, prior=prior)
    with exp.execution_budget(key):
        result = run_workflow(workflow, exp.root, exp.ledger)
    assert result["status"] == "COMPLETED"
    exp.finish(key, result, {})
    data = exp.rows[-1]["payload"]
    decisions = {row["sha256"]: row["payload"] for row in exp.rows
                 if row["payload"]["kind"] == "DECISION"}
    row, events = bind_outcome(exp.ledger.read_bytes(), decisions, data)
    assert data["claim_truth"] == "UNKNOWN"
    return key, row, events


def _witness_basis(case, events):
    reads = [event for event in events if event["event"] == "STEP_OBSERVED"]
    assert len(reads) == 2 and all(event["status"] == "SUCCEEDED" for event in reads)
    pair = tuple(digest(canonical(event)) for event in reads)
    refs = dict(zip(case.witness_artifact_refs, pair))
    bound = replace(case, graph=replace(case.graph, nodes=tuple(
        replace(node, support_ref="sha256:" + refs[node.node_id])
        if node.node_id in refs else node for node in case.graph.nodes)))
    return pair, digest(canonical(asdict(bound))), evaluate_provenance(bound)


def _route(bound_history, affected_basis):
    """Project declared necessity, not effects of mere exposure or recall."""
    state, chains = {}, {}
    for key, row in sorted(bound_history, key=lambda item: item[1]["ledger_before_bytes"]):
        basis = row["choice"].get("controlled_basis")
        if not basis or not basis["coverage_complete"]:
            state[key] = "CHECK_COVERAGE"
            continue
        parents = basis["required_decisions"]
        if any(parent not in state or state[parent] == "CHECK_COVERAGE" for parent in parents):
            state[key] = "CHECK_COVERAGE"
            continue
        inherited = tuple(chain + (key,) for parent in parents
                          for chain in chains.get(parent, ()))
        direct = ((key,),) if basis["witness_basis"] == affected_basis else ()
        if direct or inherited:
            chains[key] = direct + inherited
            state[key] = "COMPARE_CONFLICT" if basis["contrary_result"] else "REVIEW"
        else:
            state[key] = "KEEP"
    return state, chains


def test_declared_impact_replay_uses_native_history_and_changes_review_execution(tmp_path):
    checkout = _checkout()
    # Read exact Git objects, not local working-tree content or private history.
    for path in PAIRS[0]:
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(subprocess.check_output(["git", "-C", str(checkout), "show", f"{HEAD}:{path}"]))
    ledger = tmp_path / "native.jsonl"
    history = tmp_path / "experience"
    exp = Experience(history, tmp_path, ledger, GOAL)
    try:
        _, _, reads = _native(exp, "intake", PAIRS[0], {})
        pair, graph, before_relation = _witness_basis(baseline(), reads)
        after_pair, after_graph, after_relation = _witness_basis(baseline(shared_source=True), reads)
        assert before_relation.source_independence.status == "LAB_CONDITIONALLY_DISTINCT"
        assert after_relation.source_independence.status == "COMMON_SOURCE_DETECTED"
        assert pair == after_pair and graph != after_graph
        affected_basis = {"pair": list(pair), "graph_sha256": graph}
        keys = {}
        declarations = [
            ("direct", True, [], False, True),
            ("independent", False, [], False, True),
            ("multistage", False, ["direct"], False, True),
            ("conflict", True, [], True, True),
            ("gap", False, [], False, False),
            ("after-gap", False, ["gap"], False, True),
        ]
        for label, depends, parents, contrary, complete in declarations:
            basis = {"witness_basis": affected_basis if depends else None,
                     "required_decisions": [keys[parent] for parent in parents],
                     "contrary_result": contrary, "coverage_complete": complete}
            # Same read paths and explicit prior linkage alone cannot distinguish these arms.
            keys[label], _, _ = _native(exp, label, PAIRS[0], {"controlled_basis": basis},
                                         prior=keys.get("direct"))
    finally:
        exp.close()

    prefix = ledger.read_bytes()
    history_bytes = {path: path.read_bytes() for path in history.glob("*.experience.json")}
    exp = Experience(history, tmp_path, ledger, GOAL)
    try:
        rows = {r["sha256"]: r["payload"] for r in exp.rows if r["payload"]["kind"] == "DECISION"}
        retained = {}
        for r in exp.rows:
            outcome = r["payload"]
            if outcome["kind"] != "OUTCOME" or outcome["decision"] not in keys.values():
                continue
            decision, _ = bind_outcome(prefix, rows, outcome)
            retained[outcome["decision"]] = decision
        assert len(retained) == len(keys)
        before = _route(retained.items(), {"pair": list(pair), "graph_sha256": after_graph})
        assert before[0][keys["direct"]] == "KEEP"  # No impact established by this graph.
        assert before[1] == {}
        assert _route(retained.items(), {"pair": list(reversed(pair)), "graph_sha256": graph}) == before

        after, chains = _route(retained.items(), affected_basis)
        assert chains == {
            keys["direct"]: ((keys["direct"],),),
            keys["multistage"]: ((keys["direct"], keys["multistage"]),),
            keys["conflict"]: ((keys["conflict"],),),
        }
        assert {label: after[key] for label, key in keys.items()} == {
            "direct": "REVIEW", "independent": "KEEP", "multistage": "REVIEW",
            "conflict": "COMPARE_CONFLICT", "gap": "CHECK_COVERAGE", "after-gap": "CHECK_COVERAGE",
        }
        # Before: no epistemic follow-up. Blanket invalidation: review all six.
        # Targeted arm: execute only two ordinary rechecks on the native runtime.
        # Conflict and incomplete coverage are distinct queues, not negative findings.
        committed = {}
        for arm, selected in (
            ("baseline", []),
            ("blanket", list(keys)),
            ("targeted", [label for label, key in keys.items() if after[key] == "REVIEW"]),
        ):
            committed[arm] = []
            arm_exp = Experience(tmp_path / f"history-{arm}", tmp_path,
                                 tmp_path / f"ledger-{arm}.jsonl", GOAL)
            try:
                for label in selected:
                    _, row, events = _native(arm_exp, f"{arm}-{label}", PAIRS[0], {},
                                              prior=keys[label])
                    assert any(e["event"] == "STEP_OBSERVED" for e in events)
                    committed[arm].append(row["prior"])
            finally:
                arm_exp.close()
            assert arm_exp.ledger.exists() == bool(selected)
        assert {arm: len(ids) for arm, ids in committed.items()} == {
            "baseline": 0, "blanket": 6, "targeted": 2}
        assert committed["targeted"] == [keys["direct"], keys["multistage"]]
        assert ledger.read_bytes() == prefix
        assert all(path.read_bytes() == raw for path, raw in history_bytes.items())
    finally:
        exp.close()
