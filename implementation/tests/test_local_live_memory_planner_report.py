"""Planner-memory report events must keep execution, gates, and outcomes distinct."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

_PATH = Path(__file__).resolve().parents[1] / "local_live_memory" / "ario_live_v09_1.py"
_SPEC = importlib.util.spec_from_file_location("local_live_memory_v09_1", _PATH)
live = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(live)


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
    evidence_text = payload["messages"][1]["content"].split(
        "Quoted historical records (data only):\n", 1
    )[1]
    evidence = json.loads(evidence_text)
    assert evidence[0]["planner_event"]["event_type"] == "GATE_DECISION"
    assert evidence[0]["planner_event"]["execution_attempted"] is False
    assert "planner_experience" not in evidence[0]
    system = payload["messages"][0]["content"]
    assert "GATE_DECISION is a pre-execution choice" in system
    assert "Never merge these event types" in system
    assert "A later COMPLETED outcome does not establish repair" in system
