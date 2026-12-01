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
    if (not events or any(type(event) is not dict for event in events) or events[-1].get("event") != "WORKFLOW_FINISHED" or
            events[-1].get("workflow_id") != workflow_id or
            events[-1].get("status") != status):
        raise ValueError("native workflow finish is not bound to retained outcome")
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
    return decision, read_segment(raw, before, end, outcome["workflow_id"], outcome["status"],
                                  decode=decode)


def workflow_stages(events, workflow_id):
    return [event for event in events if event.get("event") == "WORKFLOW_STAGE_OBSERVED"
            and event.get("workflow_id") == workflow_id]
