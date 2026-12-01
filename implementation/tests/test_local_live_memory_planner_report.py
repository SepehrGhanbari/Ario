"""Planner-memory report events must keep execution, gates, and outcomes distinct."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from ario_workflow import run_workflow
from ario_agent import AgentRequestError, _append_event, bounded_native_append
from core.ledger_memory_bridge import (
    BridgeError, EpistemicLedgerBridge, MAX_LINE_BYTES, MAX_LEDGER_BYTES, MAX_EVENTS,
)
from core.planner_experience import Experience
import core.planner_experience as experience_module
from core.memory_consolidation import ConsolidationEngine
from core.source_monitoring import SourceMonitoringGuard

_PATH = Path(__file__).resolve().parents[1] / "local_live_memory" / "ario_live_v09_1.py"
_SPEC = importlib.util.spec_from_file_location("local_live_memory_v09_1", _PATH)
live = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(live)

_OLD_SPEC = importlib.util.spec_from_file_location(
    "local_live_memory_v09", _PATH.with_name("ario_live_v09.py")
)
old_live = importlib.util.module_from_spec(_OLD_SPEC)
_OLD_SPEC.loader.exec_module(old_live)


def test_execution_outcome_keeps_failure_and_unknowns_separate():
    event = live.planner_event_view({
        "kind": "OUTCOME",
        "outcome_status": "STOPPED",
        "observed_failure": {
            "kind": "READ_BOUNDARY_CHANGED",
            "path": "implementation/example.py",
            "step_id": "step-01-01",
        },
        "decision_sha256": "a" * 64,
        "prior_outcome_sha256": None,
        "native_ledger_binding": "MATCHED_RETAINED_PREFIX_AND_FINISH",
        "historical_condition_comparisons": [
            {"recalled_failure_sha256": "b" * 64,
             "recorded_conditions_comparison": "SAME"}
        ],
    })

    assert event["event_type"] == "EXECUTION_OUTCOME"
    assert event["execution_attempted"] is True
    assert event["execution_outcome"] == "STOPPED"
    assert event["failure_observation_status"] == "RECORDED"
    assert event["observed_failure"]["kind"] == "READ_BOUNDARY_CHANGED"
    assert event["gate_decision"] == "NOT_RECORDED_FOR_THIS_EXECUTION_EVENT"
    assert event["historical_condition_comparisons"] == [
        {"recalled_failure_ref": "b" * 12,
         "recorded_conditions_comparison": "SAME"}
    ]
    assert event["causal_attribution"] == "UNKNOWN"
    assert event["repair_verified"] == event["benefit_verified"] == "UNKNOWN"


def test_gate_choice_is_not_a_new_failure_or_execution():
    event = live.planner_event_view({
        "kind": "CHOICE",
        "execution_gate": "BLOCKED_SAME_OBSERVED_CONDITIONS",
        "recalled_failure_sha256s": ["c" * 64],
        "choice_status": "RETAINED_FAILURE_SAME_CONDITIONS",
        "prior_outcome_sha256": "d" * 64,
        "failure": False,
    })

    assert event["event_type"] == "GATE_DECISION"
    assert event["execution_attempted"] is False
    assert event["gate_decision"] == "BLOCKED_SAME_OBSERVED_CONDITIONS"
    assert event["execution_outcome"] == "NOT_EXECUTED"
    assert event["failure_observation_status"] == "NOT_APPLICABLE_TO_NON_EXECUTION_CHOICE"
    assert event["observed_failure"] is None
    assert event["recalled_failure_refs"] == ["c" * 12]
    assert event["causal_attribution"] == "UNKNOWN"


def test_completed_outcome_does_not_imply_repair_or_no_other_failure():
    event = live.planner_event_view({
        "kind": "OUTCOME",
        "outcome_status": "COMPLETED",
        "observed_failure": None,
        "decision_sha256": "e" * 64,
        "native_ledger_binding": "MATCHED_RETAINED_PREFIX_AND_FINISH",
        "historical_condition_comparisons": [],
    })

    assert event["event_type"] == "EXECUTION_OUTCOME"
    assert event["execution_attempted"] is True
    assert event["execution_outcome"] == "COMPLETED"
    assert event["failure_observation_status"] == "NO_FAILURE_RECORDED_IN_THIS_OUTCOME"
    assert event["observed_failure"] is None
    assert event["repair_verified"] == "UNKNOWN"
    assert event["benefit_verified"] == "UNKNOWN"
    assert event["causal_attribution"] == "UNKNOWN"


def test_decision_without_matched_outcome_remains_unknown():
    event = live.planner_event_view({"kind": "DECISION", "choice": {"intent": "CONTINUE"}})

    assert event["event_type"] == "DECISION_WITHOUT_LINKED_OUTCOME"
    assert event["execution_attempted"] == "UNKNOWN"
    assert event["execution_outcome"] == "UNKNOWN"
    assert event["failure_observation_status"] == "UNKNOWN"
    assert event["observed_failure"] is None
    assert event["native_ledger_binding"] == "NO_MATCHED_OUTCOME"


def test_local_chat_sends_typed_events_and_non_causal_instructions(monkeypatch):
    captured = {}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def readline(self, _limit):
            if getattr(self, "sent", False):
                return b""
            self.sent = True
            return b'{"message":{"content":"Observed execution: STOPPED."},"done":true}\n'

    class Opener:
        def open(self, request, timeout):
            captured["payload"] = json.loads(request.data.decode("utf-8"))
            captured["timeout"] = timeout
            return Response()

    monkeypatch.setattr(live.urllib.request, "build_opener",
                        lambda *args, **kwargs: Opener())
    mod = SimpleNamespace(
        OLLAMA_URL="http://127.0.0.1:11600",
        IDENTITY=None,
        PRINCIPLES=None,
        MODEL="qwen2.5:3b",
        MAX_PREDICT=128,
        OLLAMA_TIMEOUT=30,
    )
    records = [{
        "record_id": "planner:" + "f" * 64,
        "source_line": 10,
        "source_sha256": "f" * 64,
        "status": "RECORDED",
        "source_type": "LEDGER_REPORT",
        "veracity": "REPORTED_UNVERIFIED",
        "planner_experience": {
            "kind": "CHOICE",
            "execution_gate": "BLOCKED_SAME_OBSERVED_CONDITIONS",
            "recalled_failure_sha256s": ["a" * 64],
            "choice_status": "RETAINED_FAILURE_SAME_CONDITIONS",
        },
    }]

    answer = live.local_chat(mod, "What happened in the Planner history?", records)

    assert answer == "Observed execution: STOPPED."
    payload = captured["payload"]
    assert payload["messages"][1]["content"].startswith("Question: What happened in the Planner history?")
    assert "execution=NOT_EXECUTED" in payload["messages"][1]["content"]
    assert [m["role"] for m in payload["messages"]] == ["system", "user"]
    evidence_text = payload["messages"][1]["content"].split(
        "Typed record details (one JSON record per line):\n", 1
    )[1].split("\nEnd of records.", 1)[0]
    evidence = [json.loads(line) for line in evidence_text.splitlines()]
    assert evidence[0]["planner_event"]["event_type"] == "GATE_DECISION"
    assert evidence[0]["planner_event"]["execution_attempted"] is False
    assert "planner_experience" not in evidence[0]
    system = payload["messages"][0]["content"]
    assert "GATE_DECISION is a pre-execution choice" in system
    assert "Never merge these event types" in system
    assert "A later COMPLETED outcome does not establish repair" in system



def test_large_bounded_review_line_survives_all_retained_history_readers(tmp_path):
    # Eight maximum-sized read_text results containing JSON-escaped control
    # bytes produce a valid WORKFLOW_STAGE_OBSERVED line well above 128 KiB.
    implementation_dir = tmp_path / "implementation"
    tests_dir = implementation_dir / "tests"
    tests_dir.mkdir(parents=True)
    source_path = implementation_dir / "ario_planner.py"
    test_path = tests_dir / "test_planner_runtime.py"
    source_path.write_bytes(b"\x01" * 20_000)
    test_path.write_bytes(b"\x01" * 20_000)
    ledger = tmp_path / "events.jsonl"
    actions = [
        {"step_id": f"source-read-{index}", "tool": "read_text",
         "path": "implementation/ario_planner.py"}
        for index in range(4)
    ] + [
        {"step_id": f"test-read-{index}", "tool": "read_text",
         "path": "implementation/tests/test_planner_runtime.py"}
        for index in range(4)
    ]
    workflow = {
        "workflow_id": "large-retained-review",
        "goal": "Exercise the maximum bounded review payload",
        "stages": [{
            "stage_id": "review",
            "task": {
                "task_id": "large-retained-review-task",
                "goal": "Read eight bounded chunks",
                "actions": actions,
            },
        }],
    }

    planner_dir = tmp_path / "planner-experience"
    goal = "Planner large review"
    pair = list(live.PLANNER_PAIRS[0])
    experience = Experience(planner_dir, tmp_path, ledger, goal)
    try:
        decision = experience.begin(workflow, {"state": "CONTINUE"}, pair)
        with experience.execution_budget(decision):
            result = run_workflow(workflow, tmp_path, ledger)
        assert result["status"] == "COMPLETED"
        outcome = experience.finish(decision, result, {})
    finally:
        experience.close()

    raw = ledger.read_bytes()
    stage_lines = [
        line for line in raw.splitlines(keepends=True)
        if json.loads(line).get("event") == "WORKFLOW_STAGE_OBSERVED"
    ]
    assert len(stage_lines) == 1
    assert len(stage_lines[0]) > 128 * 1024
    assert len(stage_lines[0]) <= 2 * 1024 * 1024
    assert len(stage_lines[0]) <= MAX_LINE_BYTES

    # The same native ledger is consumed by both the core bridge used by
    # Experience and the read-only PlannerMemory projection used by chat.
    bridge = EpistemicLedgerBridge()
    parsed, parsed_digest = bridge._parse_agent_ledger(raw)
    assert parsed_digest == live.sha(raw)
    assert any(event.get("event") == "WORKFLOW_STAGE_OBSERVED"
               for _, _, event in parsed)

    # Fresh Experience imports the entire native ledger and recalls the
    # actual saved outcome; both standalone launchers must do the same.
    original_records = {p.name: p.read_bytes()
                        for p in planner_dir.glob("*.experience.json")}
    restarted = Experience(planner_dir, tmp_path, ledger, goal)
    try:
        assert any(r["record_sha256"] == outcome and
                   r["status"] == "COMPLETED" for r in restarted.context)
    finally:
        restarted.close()
    for launcher in (old_live, live):
        memory = launcher.PlannerMemory(
            planner_dir, ledger, ConsolidationEngine, SourceMonitoringGuard
        )
        assert memory.refresh() == 1
        recalled = memory.recall("Planner history")
        assert len(recalled) == 1
        assert recalled[0]["source_sha256"] == outcome
        report = recalled[0]["planner_experience"]
        assert report["decision_sha256"] == decision
        assert report["outcome_status"] == "COMPLETED"
        assert report["native_ledger_binding"] == "MATCHED_RETAINED_PREFIX_AND_FINISH"
        assert report["cause"] == "UNKNOWN"
    # Read a bound source directly before any projection or ranking exists.
    direct = live.PlannerMemory(planner_dir, ledger, None, None)
    original = direct.read_original_outcome(outcome)
    assert original["decision_sha256"] == decision
    assert original["outcome"]["status"] == "COMPLETED"
    assert original["native_events"][-1]["event"] == "WORKFLOW_FINISHED"
    assert original["coverage"] == "BOUND_OUTCOME_SEGMENT"
    assert direct.records == {}
    assert original["goal_verified"] == original["hypothesis_verified"] == "UNKNOWN"
    active_view = memory.records
    memory.read_original_outcome(outcome)
    assert memory.records is active_view
    with pytest.raises(ValueError, match="unavailable or unbound"):
        direct.read_original_outcome("0" * 64)
    assert ledger.read_bytes() == raw
    assert {p.name: p.read_bytes() for p in planner_dir.glob("*.experience.json")} == original_records


def test_native_ledger_bounds_contract_and_oversize_rejection(tmp_path):
    # Standalone launchers deliberately have no new import dependency.
    # Contract parity tests prevent version-specific constants drifting.
    assert MAX_LINE_BYTES == 2 * 1024 * 1024
    for launcher in (old_live, live):
        assert launcher.MAX_PLANNER_LEDGER_LINE_BYTES == MAX_LINE_BYTES
        assert launcher.MAX_BYTES == MAX_LEDGER_BYTES
        assert launcher.MAX_ROWS == MAX_EVENTS
        assert launcher.MAX_LINE == 128 * 1024

    ledger = tmp_path / "events.jsonl"
    directory = tmp_path / "experience"
    directory.mkdir()
    prefix = b'{"event":"TEST_FIXTURE","padding":"'
    suffix = b'"}\n'
    at_limit = prefix + b"x" * (MAX_LINE_BYTES - len(prefix) - len(suffix)) + suffix
    bridge = EpistemicLedgerBridge()
    assert len(bridge._parse_agent_ledger(at_limit)[0]) == 1
    ledger.write_bytes(at_limit)
    for launcher in (old_live, live):
        assert launcher.PlannerMemory(
            directory, ledger, ConsolidationEngine, SourceMonitoringGuard
        ).refresh() == 0

    oversized = at_limit[:-len(suffix)] + b"x" + suffix
    ledger.write_bytes(oversized)
    with pytest.raises(BridgeError, match="exceeds max line bytes"):
        bridge._parse_agent_ledger(oversized)
    for launcher in (old_live, live):
        memory = launcher.PlannerMemory(
            directory, ledger, ConsolidationEngine, SourceMonitoringGuard
        )
        with pytest.raises(ValueError, match="planner native ledger bounds"):
            memory.refresh()
        assert not memory.records
    assert ledger.read_bytes() == oversized


def _write_planner_record(directory, payload):
    stored = {"schema": live.PLANNER_SCHEMA, **payload}
    key = live.sha(live.planner_canonical(stored))
    row = {"payload": stored, "sha256": key}
    (directory / (key + ".experience.json")).write_bytes(
        live.planner_canonical(row) + b"\n"
    )
    return key


def native_read_fixture(workflow_id, goal, path, status, step_id="read"):
    task_id = workflow_id + "-task"
    action = {"step_id": step_id, "tool": "read_text", "path": path}
    workflow = {"workflow_id": workflow_id, "goal": goal, "stages": [
        {"stage_id": "read", "task": {"task_id": task_id, "actions": [action]}}]}
    success = status == "COMPLETED"
    observation = ({"ok": True, "path": path, "start_line": 1, "next_start_line": 2,
                    "truncated": False, "content": "line\n", "bytes": 5}
                   if success else {"ok": False, "error": "read failed"})
    step = {"step_id": step_id, "tool": "read_text",
            "status": "SUCCEEDED" if success else "FAILED", "observation": observation}
    events = [
        {"event": "WORKFLOW_STARTED", "workflow_id": workflow_id, "goal": goal},
        {"event": "TASK_STARTED", "task_id": task_id, "step_ids": [step_id]},
        {"event": "STEP_OBSERVED", "task_id": task_id, **step},
        {"event": "TASK_FINISHED", "task_id": task_id, "status": status},
        {"event": "WORKFLOW_STAGE_OBSERVED", "workflow_id": workflow_id,
         "stage_id": "read", "task_id": task_id, "status": status,
         "task_result": {"task_id": task_id, "status": status, "steps": [step]}},
        {"event": "WORKFLOW_FINISHED", "workflow_id": workflow_id, "status": status},
    ]
    return workflow, b"".join(live.planner_canonical(e) + b"\n" for e in events)


def test_linked_outcome_preserves_decision_context_through_local_chat(
    tmp_path, monkeypatch
):
    experience_dir = tmp_path / "experience"
    experience_dir.mkdir()
    ledger = tmp_path / "native.jsonl"
    workflow_id = "review-workflow-01"
    pair = list(live.PLANNER_PAIRS[0])
    goal = "Review the planner runtime after the retained failure."
    workflow, raw = native_read_fixture(workflow_id, goal, pair[0], "COMPLETED")
    ledger.write_bytes(raw)
    choice = {
        "state": "CONTINUE",
        "reason": "CORRECTION_ACCEPTED",
        "reported_reason": "The earlier review stopped at a changed read boundary.",
        "response_sha256": "a" * 64,
        "deliberation": {
            "kind": "CORRECTION",
            "status": "BASIS_MATCHED_SENT_CONTEXT",
            "basis": {
                "path": pair[0],
                "quote": "# exact retained source excerpt",
                "source_id": "S01",
                "context_sha256": "b" * 64,
            },
            "prior_claim": "Inspect the original pair.",
            "replacement_claim": "Inspect the alternate pair.",
        },
    }
    scope = "c" * 64
    decision = _write_planner_record(experience_dir, {
        "scope": scope,
        "kind": "DECISION",
        "workflow_id": workflow_id,
        "workflow": workflow,
        "choice": choice,
        "paths": pair,
        "ledger_before_bytes": 0,
        "ledger_before_sha256": live.sha(b""),
        "conditions": "d" * 64,
        "prior": None,
        "recalled": [],
    })
    _write_planner_record(experience_dir, {
        "scope": scope,
        "kind": "OUTCOME",
        "decision": decision,
        "workflow_id": workflow_id,
        "status": "COMPLETED",
        "feedback": {},
        "ledger_bytes": len(raw),
        "ledger_sha256": live.sha(raw),
    })

    memory = live.PlannerMemory(
        experience_dir, ledger, ConsolidationEngine, SourceMonitoringGuard
    )
    assert memory.refresh() == 1
    recalled = memory.recall("Planner history")
    assert len(recalled) == 1
    assert recalled[0]["planner_experience"]["kind"] == "OUTCOME"

    captured = {}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def readline(self, _limit):
            if getattr(self, "sent", False):
                return b""
            self.sent = True
            return b'{"message":{"content":"Context preserved."},"done":true}\n'

    class Opener:
        def open(self, request, timeout):
            captured["payload"] = json.loads(request.data.decode("utf-8"))
            captured["timeout"] = timeout
            return Response()

    monkeypatch.setattr(
        live.urllib.request, "build_opener",
        lambda *args, **kwargs: Opener()
    )
    mod = SimpleNamespace(
        OLLAMA_URL="http://127.0.0.1:11600",
        IDENTITY=None,
        PRINCIPLES=None,
        MODEL="qwen2.5:3b",
        MAX_PREDICT=128,
        OLLAMA_TIMEOUT=30,
    )
    assert live.local_chat(
        mod, "Why was the Planner review chosen?", recalled
    ) == "Context preserved."

    payload = captured["payload"]
    assert [m["role"] for m in payload["messages"]] == ["system", "user"]
    evidence_text = payload["messages"][1]["content"].split(
        "Typed record details (one JSON record per line):\n", 1
    )[1].split("\nEnd of records.", 1)[0]
    evidence = [json.loads(line) for line in evidence_text.splitlines()]
    event = evidence[0]["planner_event"]
    context = event["decision_context"]
    assert context["goal"] == goal
    assert context["workflow_id"] == workflow_id
    assert context["selected_paths"] == pair
    assert context["choice"]["kind"] == "CORRECTION"
    assert context["choice"]["basis_status"] == "BASIS_MATCHED_SENT_CONTEXT"
    assert context["choice"]["basis"]["source_id"] == "S01"
    assert context["choice"]["basis"]["quote"] == "# exact retained source excerpt"
    assert context["choice"]["prior_claim"] == "Inspect the original pair."
    assert context["choice"]["replacement_claim"] == "Inspect the alternate pair."
    assert context["choice"]["response_sha256"] == "a" * 64
    assert event["execution_outcome"] == "COMPLETED"
    assert event["causal_attribution"] == "UNKNOWN"


def _small_review_fixture(tmp_path):
    pair = list(live.PLANNER_PAIRS[0])
    for name in pair:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# retained fixture", encoding="utf-8")
    workflow = {
        "workflow_id": "fixture-review", "goal": "Planner history",
        "stages": [{"stage_id": "review", "task": {
            "task_id": "fixture-task", "goal": "Read both files",
            "actions": [{"step_id": "read-" + str(i), "tool": "read_text",
                         "path": path} for i, path in enumerate(pair)],
        }}],
    }
    return pair, workflow


@pytest.mark.parametrize("limit", ["bytes", "events", "records"])
def test_retained_capacity_refusal_preserves_existing_history(tmp_path, monkeypatch, limit):
    pair, workflow = _small_review_fixture(tmp_path)
    ledger = tmp_path / "native.jsonl"
    directory = tmp_path / "experience"
    experience = Experience(directory, tmp_path, ledger, "Planner history")
    try:
        decision = experience.begin(workflow, {}, pair)
        with experience.execution_budget(decision):
            result = run_workflow(workflow, tmp_path, ledger)
        outcome = experience.finish(decision, result, {})
    finally:
        experience.close()
    before = ledger.read_bytes()
    saved = {p.name: p.read_bytes() for p in directory.glob("*.experience.json")}
    restarted = Experience(directory, tmp_path, ledger, "Planner history")
    try:
        assert any(r["record_sha256"] == outcome for r in restarted.context)
        if limit == "bytes":
            monkeypatch.setattr(experience_module, "MAX_LEDGER_BYTES",
                                len(before) + experience_module.REVIEW_LEDGER_RESERVE - 1)
        elif limit == "events":
            monkeypatch.setattr(experience_module, "MAX_EVENTS",
                                before.count(b"\n") + experience_module.REVIEW_EVENT_RESERVE - 1)
        else:
            monkeypatch.setattr(experience_module, "MAX_EXPERIENCE_BYTES",
                                restarted.record_bytes + 2 * experience_module.MAX_RECORD - 1)
        with pytest.raises(ValueError, match="RETAINED_CAPACITY_REQUIRED"):
            restarted.begin(workflow, {}, pair)
    finally:
        restarted.close()
    assert ledger.read_bytes() == before
    assert {p.name: p.read_bytes() for p in directory.glob("*.experience.json")} == saved
    for launcher in (old_live, live):
        memory = launcher.PlannerMemory(directory, ledger, ConsolidationEngine, SourceMonitoringGuard)
        assert memory.refresh() == 1
        assert memory.recall("Planner history")[0]["source_sha256"] == outcome


@pytest.mark.parametrize("failure_point", ["fsync", "link"])
def test_failed_experience_publication_preserves_prior_record(tmp_path, monkeypatch, failure_point):
    ledger = tmp_path / "native.jsonl"
    directory = tmp_path / "experience"
    exp = Experience(directory, tmp_path, ledger, "Planner history")
    try:
        prior = exp.choice_only({"state": "STOP"}, "STOPPED")
        saved = (directory / (prior + ".experience.json")).read_bytes()
        def fail(*args, **kwargs):
            raise OSError("synthetic publication fault")
        with monkeypatch.context() as m:
            m.setattr(experience_module.os, failure_point, fail)
            with pytest.raises(OSError, match="synthetic publication fault"):
                exp.choice_only({"state": "CONTINUE"}, "TEST")
        assert len(exp.rows) == 1
    finally:
        exp.close()
    assert list(directory.glob("*.experience.json")) == [directory / (prior + ".experience.json")]
    assert not list(directory.glob(".pending-*"))
    assert (directory / (prior + ".experience.json")).read_bytes() == saved
    # Simulate abandoned temporary bytes after an interrupted process.
    (directory / ".pending-interrupted").write_bytes(b"{partial")
    restarted = Experience(directory, tmp_path, ledger, "Planner history")
    try:
        assert len(restarted.rows) == 1
    finally:
        restarted.close()
    for launcher in (old_live, live):
        memory = launcher.PlannerMemory(directory, ledger, ConsolidationEngine, SourceMonitoringGuard)
        assert memory.refresh() == 1


def test_gate_references_distinguish_blockers_from_recalled_failures(tmp_path):
    ledger = tmp_path / "native.jsonl"
    directory = tmp_path / "experience"
    directory.mkdir()
    pairs = [list(p) for p in live.PLANNER_PAIRS]
    refs = []
    raw = b""
    for index, pair in enumerate(pairs):
        workflow = "wf-" + str(index)
        step = "step-" + str(index)
        plan, segment = native_read_fixture(workflow, "Planner history", pair[0], "STOPPED", step)
        decision = _write_planner_record(directory, {
            "scope": "a" * 64, "kind": "DECISION", "workflow_id": workflow,
            "workflow": plan, "choice": {},
            "paths": pair, "ledger_before_bytes": len(raw),
            "ledger_before_sha256": live.sha(raw), "conditions": "b" * 64,
        })
        raw += segment
        refs.append(_write_planner_record(directory, {
            "scope": "a" * 64, "kind": "OUTCOME", "workflow_id": workflow,
            "decision": decision, "status": "STOPPED", "ledger_bytes": len(raw),
            "ledger_sha256": live.sha(raw), "feedback": {"failure_kind": "READ_FAILED",
              "observations": [{"step_id": step, "path": pair[0]}]},
        }))
    ledger.write_bytes(raw)
    gate = _write_planner_record(directory, {
        "scope": "a" * 64, "kind": "CHOICE", "choice": {"state": "CONTINUE"},
        "status": "RETAINED_FAILURE_SAME_CONDITIONS", "paths": pairs[0],
        "recalled": refs, "blocked_by": [refs[0]], "failure": False,
    })
    legacy = _write_planner_record(directory, {
        "scope": "a" * 64, "kind": "CHOICE", "choice": {},
        "status": "RETAINED_FAILURE_SAME_CONDITIONS", "recalled": refs,
        "failure": False,
    })
    for launcher in (old_live, live):
        memory = launcher.PlannerMemory(directory, ledger, ConsolidationEngine, SourceMonitoringGuard)
        assert memory.refresh() == 4
        report = memory.records[gate]["planner_experience"]
        assert report["paths"] == pairs[0]
        assert report["blocked_by_sha256s"] == [refs[0]]
        assert report["blocking_reference_status"] == "RECORDED_MATCHED_REFERENCES"
        old = memory.records[legacy]["planner_experience"]
        assert old["blocked_by_sha256s"] == []
        assert old["blocking_reference_status"] == "UNKNOWN"
        if launcher is live:
            event = live.planner_event_view(report)
            assert event["blocking_failure_refs"] == [refs[0]]
            assert set(report["recalled_failure_sha256s"]) == set(refs)
            assert event["execution_attempted"] is False
            assert event["decision_context"]["selected_paths"] == pairs[0]


@pytest.mark.parametrize("limit", ["line", "bytes", "events"])
def test_guarded_native_append_rejects_before_mutating_history(tmp_path, limit):
    ledger = tmp_path / "guarded.jsonl"
    event = {"event": "TEST", "padding": "x" * 100}
    _append_event(ledger, {"event": "FIRST"})
    before = ledger.read_bytes()
    limits = {"max_bytes": 1024, "max_events": 10, "max_line_bytes": 512}
    if limit == "line":
        limits["max_line_bytes"] = 100
    elif limit == "bytes":
        limits["max_bytes"] = len(before) + 100
    else:
        limits["max_events"] = 1
    with bounded_native_append(ledger, initial_bytes=len(before), initial_events=1, **limits):
        with pytest.raises(AgentRequestError, match="RETAINED_CAPACITY_REQUIRED"):
            _append_event(ledger, event)
    assert ledger.read_bytes() == before
    # The guard does not silently impose retained-history limits on the
    # separate, ordinary agent workflow API after its context ends.
    _append_event(ledger, event)
    assert ledger.read_bytes().startswith(before)



def test_latest_success_is_not_displaced_by_lexically_matching_choices(tmp_path):
    directory=tmp_path/"experience"; directory.mkdir()
    ledger=tmp_path/"native.jsonl"
    pair=list(live.PLANNER_PAIRS[0])
    raw=b""
    completed=[]
    for index in range(2):
        wf=f"review-{index}"
        before=raw
        plan, segment = native_read_fixture(wf, "A bounded review", pair[0], "COMPLETED")
        raw += segment
        d=_write_planner_record(directory,{"kind":"DECISION","scope":"a"*64,"workflow_id":wf,
            "paths":pair,"workflow":plan,"choice":{"state":"RUNNING",
            "compact_model_response":{"choice":"P1","question":"Which regression?","reason":"Read both files.","evidence":["S01"]},
            "deliberation":{"decision_context":{"evidence_refs":[{"source_id":"S01","path":pair[0],"quote":"# actual excerpt"}]}}},
            "ledger_before_bytes":len(before),"ledger_before_sha256":live.sha(before)})
        completed.append(_write_planner_record(directory,{"kind":"OUTCOME","scope":"a"*64,
            "workflow_id":wf,"decision":d,"ledger_bytes":len(raw),"ledger_sha256":live.sha(raw),"status":"COMPLETED"}))
    for index in range(6):
        _write_planner_record(directory,{"kind":"CHOICE","scope":"a"*64,"status":"PAUSED_FOR_REVIEW",
            "choice":{"reported_reason":f"latest successful planner execution {index}"}})
    ledger.write_bytes(raw)
    memory=live.PlannerMemory(directory,ledger,ConsolidationEngine,SourceMonitoringGuard)
    assert memory.refresh()==8
    rows=memory.recall("What happened in your latest successful Planner execution?")
    assert rows[0]["source_sha256"]==completed[-1]
    view=live.planner_event_view(rows[0]["planner_experience"])
    assert view["execution_outcome"]=="COMPLETED"
    choice=view["decision_context"]["choice"]
    assert choice["compact_review"]["evidence"]==["S01"]
    assert choice["selected_evidence"][0]["quote"]=="# actual excerpt"
    assert ledger.read_bytes()==raw



def test_planner_conversational_followup_reuses_validated_source_records():
    record={"source_sha256":"a"*64,"record_id":"planner:"+"a"*64}
    other={"source_sha256":"b"*64,"record_id":"planner:"+"b"*64}
    class Planner:
        records={record["source_sha256"]:record}
        def refresh(self):
            return len(self.records)
        def recall(self,query):
            return [record]
    planner=Planner()
    memory=SimpleNamespace(refresh=lambda:None,recall=lambda q:[],records={})
    mod=SimpleNamespace(ask=lambda q:"ordinary chat",append_event=lambda *a:None,
        ollama_generate=lambda q:"ordinary chat",v161_is_trajectory_query=lambda q:False,
        v1547_is_historical_query=lambda q:False,v1542_deterministic_history_answer=lambda q:None)
    calls=[]
    def chat(controller,prompt,records):
        calls.append((prompt,records))
        return "Model response"
    live.connect(mod,memory,"active",chat=chat,planner_memory=planner)
    assert mod.ask("What was your last successful Planner run?")=="Model response"
    planner.records[other["source_sha256"]]=other
    followup="That's right, buddy! Can you tell me a little more about what you actually did during that run?"
    assert mod.ask(followup)=="Model response"
    assert calls[-1][1]==[record]
    assert "continuing the preceding discussion" in calls[-1][0]
    assert mod.ask("What is a bicycle?")=="ordinary chat"
    assert mod.ask(followup)=="ordinary chat"
    assert len(calls)==2
    assert mod.ask("What was your last successful Planner run?")=="Model response"
    planner.records.pop(record["source_sha256"])
    assert "cannot revalidate" in mod.ask(followup)
    assert len(calls)==3

def test_planner_chat_projection_marks_latest_bound_success_not_choice():
    rows = []
    for ident, status, offset, binding in [
        ("old", "COMPLETED", 100, "MATCHED_RETAINED_PREFIX_AND_FINISH"),
        ("last", "COMPLETED", 200, "MATCHED_RETAINED_PREFIX_AND_FINISH"),
        ("failed", "STOPPED", 300, "MATCHED_RETAINED_PREFIX_AND_FINISH"),
        ("unbound", "COMPLETED", 400, "UNKNOWN"),
    ]:
        rows.append({"record_id": ident, "native_ledger_end_byte": offset,
                     "planner_event": live.planner_event_view({
                         "kind": "OUTCOME", "outcome_status": status,
                         "native_ledger_binding": binding})})
    rows.append({"record_id": "choice", "planner_event": live.planner_event_view({"kind": "CHOICE"})})
    message = live.planner_chat_projection(rows, "Hey buddy! Do you remember our last successful Planner run?")
    assert "Latest matching bound outcome: last | EXECUTION_OUTCOME | execution=COMPLETED" in message
    assert message.count("Latest matching bound outcome:") == 1
    assert "choice | CHOICE_ONLY | execution=NOT_EXECUTED" in message
    assert "Causation, repair, benefit and current conditions remain UNKNOWN" in message


@pytest.mark.parametrize("defect", ["missing_start", "duplicate_end", "foreign_workflow",
                                  "wrong_task", "wrong_stage", "wrong_tool", "wrong_path",
                                  "wrong_range", "missing_step", "duplicate_step"])
def test_original_reader_rejects_mismatched_execution(defect):
    from local_live_memory.planner_ledger_reader import bind_outcome

    path = live.PLANNER_PAIRS[0][0]
    plan, raw = native_read_fixture("wf", "review", path, "COMPLETED")
    events = [json.loads(line) for line in raw.splitlines()]
    if defect == "missing_start":
        del events[0]
    elif defect == "duplicate_end":
        events.insert(-1, events[-1])
    elif defect == "foreign_workflow":
        events[0]["workflow_id"] = "other"
    elif defect == "wrong_task":
        events[2]["task_id"] = "other"
    elif defect == "wrong_stage":
        events[-2]["stage_id"] = "other"
    elif defect == "wrong_tool":
        events[2]["tool"] = "git_status"
    elif defect == "wrong_path":
        events[2]["observation"]["path"] = "wrong.py"
        events[-2]["task_result"]["steps"][0]["observation"]["path"] = "wrong.py"
    elif defect == "wrong_range":
        events[2]["observation"]["start_line"] = 20
        events[-2]["task_result"]["steps"][0]["observation"]["start_line"] = 20
    elif defect == "missing_step":
        del events[2]
    else:
        events.insert(2, events[2])
    raw = b"".join(live.planner_canonical(e) + b"\n" for e in events)
    common = {"scope": "scope", "workflow_id": "wf"}
    decision = {**common, "kind": "DECISION", "workflow": plan, "paths": [path],
                "ledger_before_bytes": 0, "ledger_before_sha256": live.sha(b"")}
    outcome = {**common, "kind": "OUTCOME", "decision": "decision", "status": "COMPLETED",
               "ledger_bytes": len(raw), "ledger_sha256": live.sha(raw)}
    with pytest.raises(ValueError):
        bind_outcome(raw, {"decision": decision}, outcome)
