"""Read-only binding of retained Planner records to original ledger bytes."""
import hashlib
import json


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate native event field")
        result[key] = value
    return result


def decode_event(line):
    return json.loads(line, object_pairs_hook=_unique)


def read_segment(raw, before, end, workflow_id, status, *, decode=decode_event):
    if (type(before) is not int or type(end) is not int or
            not 0 <= before < end <= len(raw)):
        raise ValueError("invalid native ledger range")
    if (before and raw[before-1:before] != b"\n") or raw[end-1:end] != b"\n":
        raise ValueError("incomplete native ledger range")
    events = [decode(line)
              for line in raw[before:end].splitlines() if line.strip()]
    if not events or any(type(event) is not dict for event in events):
        raise ValueError("invalid native events")
    boundaries = [event for event in events if event.get("event") in
                  ("WORKFLOW_STARTED", "WORKFLOW_FINISHED")]
    if (len(boundaries) != 2 or boundaries[0] is not events[0]
            or boundaries[1] is not events[-1]
            or events[0].get("event") != "WORKFLOW_STARTED"
            or events[-1].get("event") != "WORKFLOW_FINISHED"
            or events[-1].get("status") != status
            or any(event.get("workflow_id") != workflow_id for event in events
                   if "workflow_id" in event or str(event.get("event", "")).startswith("WORKFLOW_"))):
        raise ValueError("invalid native workflow boundaries")
    return events


def bind_outcome(raw, decisions, outcome, *, decode=decode_event):
    """Return original decision and native events when the entire binding holds."""
    reference = outcome.get("decision")
    decision = decisions.get(reference) if isinstance(reference, str) else None
    if (outcome.get("kind") != "OUTCOME" or not decision
            or decision.get("kind") != "DECISION"
            or decision.get("scope") != outcome.get("scope")
            or decision.get("workflow_id") != outcome.get("workflow_id")):
        raise ValueError("unmatched retained decision")
    before, end = decision.get("ledger_before_bytes"), outcome.get("ledger_bytes")
    if type(before) is not int or type(end) is not int or not 0 <= before < end <= len(raw):
        raise ValueError("invalid native ledger range")
    if (hashlib.sha256(raw[:before]).hexdigest() != decision.get("ledger_before_sha256")
            or hashlib.sha256(raw[:end]).hexdigest() != outcome.get("ledger_sha256")):
        raise ValueError("native ledger prefix mismatch")
    events = read_segment(raw, before, end, outcome["workflow_id"], outcome["status"], decode=decode)
    workflow = decision.get("workflow")
    if (not isinstance(workflow, dict) or workflow.get("workflow_id") != outcome["workflow_id"]
            or events[0].get("goal") != workflow.get("goal")):
        raise ValueError("native workflow does not match the retained decision")
    if decision.get("paths"):
        validate_read_stages(workflow, events, decision["paths"])
    return decision, events


def workflow_stages(events, workflow_id):
    return [event for event in events if event.get("event") == "WORKFLOW_STAGE_OBSERVED"
            and event.get("workflow_id") == workflow_id]

def validate_read_stages(workflow, events, paths):
    """Check declared bounded reads against stage and task observations."""
    declared = workflow.get("stages", [])
    observed = workflow_stages(events, workflow["workflow_id"])
    if not declared or [s["stage_id"] for s in declared] != [s.get("stage_id") for s in observed]:
        raise ValueError("stage coverage mismatch")
    if len({s["stage_id"] for s in declared}) != len(declared):
        raise ValueError("duplicate declared stage")
    cursor = 1
    for stage, record in zip(declared, observed):
        stop = next((i for i in range(cursor, len(events)) if events[i] is record), None)
        if stop is None:
            raise ValueError("out-of-order stage")
        task_events = events[cursor:stop]
        cursor = stop + 1
        if record.get("status") == "SKIPPED":
            if task_events:
                raise ValueError("skipped stage contains observations")
            continue
        task = stage["task"]
        task_id = task["task_id"]
        if record.get("task_id") != task_id:
            raise ValueError("stage task mismatch")
        result = record.get("task_result")
        if result is None and record.get("status") == "STOPPED" and not task_events and record.get("error"):
            continue
        if (not isinstance(result, dict) or result.get("task_id") != task_id
                or result.get("status") != record.get("status")
                or len(task_events) < 2 or any(e.get("task_id") != task_id for e in task_events)
                or task_events[0].get("event") != "TASK_STARTED"
                or task_events[-1].get("event") != "TASK_FINISHED"
                or task_events[-1].get("status") != record.get("status")
                or task_events[0].get("step_ids") != [a["step_id"] for a in task["actions"]]):
            raise ValueError("incomplete or unrelated task events")
        steps = result.get("steps", [])
        native_steps = task_events[1:-1]
        actions = task["actions"]
        if (not steps or len(steps) != len(native_steps) or len(steps) > len(actions)
                or len({a["step_id"] for a in actions}) != len(actions)
                or (record["status"] == "COMPLETED" and
                    (len(steps) != len(actions) or any(s.get("status") != "SUCCEEDED" for s in steps)))
                or (record["status"] == "STOPPED" and
                    (steps[-1].get("status") != "FAILED" or any(s.get("status") != "SUCCEEDED" for s in steps[:-1])))):
            raise ValueError("incomplete or duplicate read observations")
        for action, step, native in zip(actions, steps, native_steps):
            if (native.get("event") != "STEP_OBSERVED"
                    or any(native.get(k) != step.get(k) for k in ("step_id", "tool", "status", "observation"))
                    or step.get("step_id") != action["step_id"]
                    or step.get("tool") != action["tool"] or action["tool"] != "read_text"
                    or action.get("path") not in paths):
                raise ValueError("read observation does not match the decision")
            obs = step.get("observation")
            if not isinstance(obs, dict):
                raise ValueError("missing read observation")
            start = action.get("start_line", 1)
            if step["status"] == "FAILED":
                if (obs.get("ok") is not False
                        or obs.get("path", action["path"]) != action["path"]
                        or obs.get("start_line", start) != start):
                    raise ValueError("missing read error")
                continue
            end = obs.get("next_start_line")
            if (obs.get("ok") is not True or obs.get("path") != action["path"]
                    or type(obs.get("start_line")) is not int or obs["start_line"] != start
                    or type(end) is not int or end < start
                    or not isinstance(obs.get("content"), str)
                    or type(obs.get("bytes")) is not int or obs["bytes"] < 0
                    or ("expected_next_start_line" in action and end != action["expected_next_start_line"])
                    or type(obs.get("truncated")) is not bool
                    or ("expected_truncated" in action and obs["truncated"] != action["expected_truncated"])):
                raise ValueError("read path or range mismatch")
    if cursor != len(events) - 1:
        raise ValueError("unassociated native observations")
    statuses = [stage.get("status") for stage in observed]
    if (any(status not in ("COMPLETED", "STOPPED", "SKIPPED") for status in statuses)
            or events[-1]["status"] != ("STOPPED" if "STOPPED" in statuses else "COMPLETED")):
        raise ValueError("workflow completion disagrees with stage outcomes")
