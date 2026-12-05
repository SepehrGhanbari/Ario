"""Public, exact-byte bridge for a completed, isolated Planner source review."""
import argparse
import sys
from pathlib import Path

from epoch_transition import Rejected, canonical, hexbytes, need, sha
from protected_payload_preflight import MAX_ARTIFACT_BYTES, prepare_payload
from unified_journal import PLANNER_OP

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from ario_planner import (_inspection_unique_pairs, _parse_recommendation, source_review_goal)
from ario_workflow import parse_workflow
from bounded_json import loads_bounded
from ethics_dispatch_synthetic_v0_1 import termination_decision
from research.w38_receipt_fd_guard import read_bounded_regular


def _object(raw):
    def nonfinite(_):
        raise Rejected("NONFINITE")
    obj = loads_bounded(raw.decode("utf-8"), object_pairs_hook=_inspection_unique_pairs,
                        parse_constant=nonfinite)
    need(type(obj) is dict, "PLANNER_OBJECT")
    return obj


def _match_rows(workflow, result, ledger, recommendation):
    wid = workflow["workflow_id"]
    need(result["workflow_id"] == wid and result["goal"] == workflow["goal"] and
         result["status"] == "COMPLETED", "WORKFLOW_RESULT")
    stage, = workflow["stages"]
    observed, = result["stages"]
    task = stage["task"]
    tid = task["task_id"]
    tr = observed["task_result"]
    need(set(stage) == {"task", "stage_id"} and stage["stage_id"] == "stage-source-review" and
         set(task) == {"task_id", "goal", "actions"} and observed["stage_id"] == stage["stage_id"]
         and observed["task_id"] == tid and tr["task_id"] == tid and tr["goal"] == task["goal"]
         and observed["status"] == tr["status"] == "COMPLETED", "STAGE_RESULT")
    actions, steps = task["actions"], tr["steps"]
    paths = tuple(dict.fromkeys(a["path"] for a in actions))
    recommendation = _parse_recommendation(recommendation, {"planning_context": [{"path": p} for p in paths]})
    need(len(steps) == len(actions) and task["goal"] == source_review_goal(recommendation) and
         paths == (recommendation["implementation_path"], recommendation["test_path"]), "SOURCE_REVIEW")
    expected = [
        dict(event="WORKFLOW_STARTED", workflow_id=wid, goal=workflow["goal"], timestamp=result["started_at"]),
        dict(event="TASK_STARTED", task_id=tid, goal=task["goal"], step_ids=[a["step_id"] for a in actions],
             success_criteria_ids=[], timestamp=tr["started_at"]),
    ]
    last_path, next_line, truncated = None, 1, False
    seen_paths = set()
    for action, step in zip(actions, steps):
        obs = step["observation"]
        if action["path"] != last_path:
            need(not truncated and action["path"] not in seen_paths, "CHUNK_SEQUENCE")
            seen_paths.add(action["path"])
            last_path, next_line = action["path"], 1
        else:
            need(truncated, "CHUNK_SEQUENCE")
        need(action["tool"] == step["tool"] == "read_text" and action["step_id"] == step["step_id"]
             and step["status"] == "SUCCEEDED" and obs["ok"] is True and obs["path"] == action["path"]
             and type(obs["start_line"]) is int and obs["start_line"] == action["start_line"] == next_line
             and type(obs["next_start_line"]) is int and obs["next_start_line"] == action["expected_next_start_line"]
             and obs["truncated"] is action["expected_truncated"], "STEP_RESULT")
        content = obs["content"]
        need(type(content) is str and type(obs["bytes"]) is int, "CHUNK_CONTENT")
        length = len(content.encode("utf-8"))
        # read_text strips a leading UTF-8 BOM in the first chunk.
        valid_sizes = (length, length + 3) if next_line == 1 else (length,)
        line_count = content.count("\n") + int(bool(content) and not content.endswith("\n"))
        # An otherwise empty BOM-only line is still a physical line.
        if next_line == 1 and not content and obs["bytes"] == 3:
            line_count = 1
        need(obs["bytes"] in valid_sizes and obs["next_start_line"] == next_line + line_count,
             "CHUNK_CONTENT")
        next_line, truncated = obs["next_start_line"], obs["truncated"]
        expected.append(dict(event="STEP_OBSERVED", task_id=tid, **step))
    need(not truncated, "INCOMPLETE_REVIEW")
    expected.extend([
        dict(event="TASK_FINISHED", task_id=tid, status="COMPLETED", timestamp=tr["finished_at"]),
        dict(event="WORKFLOW_STAGE_OBSERVED", workflow_id=wid, **observed),
        dict(event="WORKFLOW_FINISHED", workflow_id=wid, status="COMPLETED", timestamp=result["finished_at"]),
    ])
    lines = ledger.split(b"\n", len(expected) + 1)
    need(len(lines) == len(expected) + 1 and lines[-1] == b"", "LEDGER_SEQUENCE")
    for want, line in zip(expected, lines):
        actual = _object(line)
        timestamp = actual.get("timestamp")
        need(type(timestamp) is str and bool(timestamp.strip()), "LEDGER_TIMESTAMP")
        want.setdefault("timestamp", timestamp)
        need(canonical(actual) == canonical(want), "LEDGER_EVENT")


def planner_artifacts(report_raw, ledger_raw):
    for raw in (report_raw, ledger_raw):
        need(type(raw) is bytes and 0 < len(raw) <= MAX_ARTIFACT_BYTES, "PLANNER_SIZE")
    try:
        report = _object(report_raw)
        need(set(report) == {"choice", "workflow", "execution_result", "execution_requested", "status"}
             and report["execution_requested"] is True and report["status"] == "COMPLETED", "PLANNER_STATUS")
        choice = report["choice"]
        positive = termination_decision("STRUCTURED_REQUIRED", structured="CONTINUE")
        need(choice["schema"] == "ARIO-PLANNER-CHOICE-0.1" and
             choice["scope"] == "CURRENT_PLANNING_INVOCATION" and choice["state"] == positive.state
             and choice["reason"] == positive.reason and choice["source"] == "LOCAL_MODEL_RESPONSE_UNATTESTED"
             and choice["subjective_consent"] == "UNKNOWN", "PLANNER_CHOICE")
        hexbytes(choice["response_sha256"], 32)
        response = choice["response_utf8"].encode("utf-8")
        need(sha(response) == choice["response_sha256"], "MODEL_RESPONSE_DIGEST")
        envelope = _object(response)
        need(envelope.get("done") is not False and envelope.get("done_reason") != "length", "MODEL_INCOMPLETE")
        proposal = _object(envelope["message"]["content"].encode("utf-8"))
        need(set(proposal) == {"intent", "reason", "recommendation"} and proposal["intent"] == "CONTINUE"
             and proposal["reason"] == choice["reported_reason"] and
             (proposal["reason"] is None or type(proposal["reason"]) is str and len(proposal["reason"]) <= 2000),
             "MODEL_CHOICE")
        workflow = parse_workflow(report["workflow"])
        action = canonical(workflow)
        need(action == canonical(report["workflow"]) and len(action) <= MAX_ARTIFACT_BYTES, "WORKFLOW_SCHEMA")
        _match_rows(workflow, report["execution_result"], ledger_raw, proposal["recommendation"])
        return action, report_raw, ledger_raw
    except Rejected:
        raise
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError) as exc:
        raise Rejected("PLANNER_ARTIFACT") from exc


def planner_payload(report_raw, ledger_raw):
    return prepare_payload(*planner_artifacts(report_raw, ledger_raw))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("ledger", type=Path)
    args = parser.parse_args()
    try:
        payload = planner_payload(*(read_bounded_regular(p, MAX_ARTIFACT_BYTES) for p in (args.report, args.ledger)))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Rejected: {exc}\n")
    print(canonical({"profile": PLANNER_OP, "payload_sha256": sha(payload), "authority": "NONE"}).decode())
