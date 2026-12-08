"""Bounded read-only projection of explicitly pinned synthetic history."""
import argparse
import json
from datetime import datetime
from io import BytesIO
from pathlib import Path
import re

from aec_interchange import import_aec_message
from crypto.ario_file_aead_v1 import sha256
from ledger_observation_adapter import MAX_EVENTS, MAX_LEDGER_BYTES, MAX_LINE_BYTES, observe_ledger
from research.w38_receipt_fd_guard import read_bounded_regular
from research.source_falsification import unique

FIXTURE = Path(__file__).with_name("clock.jsonl")
PIN = "f4fdf2cb76148151767631e80bf6a3e68f6cdb7865bd7659013ec5ed5335a4c6"
SCOPE = "CLOCK-LAB"
KINDS = {"claim", "relay", "counterevidence", "critique", "revision", "question", "source_check"}
CLOCK = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")
ACCESS = {"AVAILABLE", "GONE_410", "DENIED_403", "RATE_LIMITED", "TIMEOUT", "WITHHELD"}


def transmit(path):
    """Transport one byte-exact source row at a time, carrying its original line number."""
    with BytesIO(read_bounded_regular(path, MAX_LEDGER_BYTES)) as stream:
        for number in range(1, MAX_EVENTS + 2):
            raw = stream.readline(MAX_LINE_BYTES + 1)
            if not raw:
                return
            if len(raw) > MAX_LINE_BYTES or number > MAX_EVENTS:
                raise ValueError("delivery limit")
            yield number, raw


def view_row(raw, scope):
    item = json.loads(raw, object_pairs_hook=unique)
    aec = import_aec_message(item["aec"])
    if aec.status != "ACCEPTED_FOR_LOCAL_REVIEW" or aec.scope != scope or item["task_id"] != scope:
        raise ValueError("invalid AEC envelope or scope")
    if item["event"] != "STEP_OBSERVED" or item["kind"] not in KINDS:
        raise ValueError("unexpected record kind")
    for field in ("text", "limitation"):
        if set(item[field]) != {"fa", "en"} or not all(isinstance(v, str) and v.strip() for v in item[field].values()):
            raise ValueError("invalid bilingual content")
    for field in ("timestamp", "occurred_at", "observed_at", "interpreted_at"):
        if item[field] is None and field != "timestamp":
            continue
        if not isinstance(item[field], str) or not CLOCK.fullmatch(item[field]):
            raise ValueError("invalid time")
        datetime.strptime(item[field], "%Y-%m-%dT%H:%M:%SZ")
    observation = item.get("source_observation")
    if observation is not None:
        status = observation["status"]
        digest = observation["sha256"]
        if (status not in ACCESS or (status == "AVAILABLE" and not re.fullmatch("[0-9a-f]{64}", digest or ""))
                or (status != "AVAILABLE" and digest is not None)):
            raise ValueError("invalid source observation")
    return {"id": aec.message_id, "agent": aec.declared_sender_id, "kind": item["kind"],
            "source": aec.observation.provenance_refs[0].reference_id,
            "parents": [p.reference_id for p in aec.parent_references],
            "parents_declared": aec.ancestry_completeness == "DECLARED_ONLY",
            "text": item["text"], "limitation": item["limitation"],
            "occurred": item["occurred_at"], "observed": item["observed_at"],
            "recorded": item["timestamp"], "interpreted": item["interpreted_at"],
            "source_observation": observation}


def project(path, pin, deliveries, scope=SCOPE):
    manifest = observe_ledger(path)
    if manifest["status"] != "OBSERVED" or manifest["sha256"] != pin:
        raise ValueError("source missing, invalid or different from retained pin")
    expected = {r["line"]: r["record_sha256"] for r in manifest["observations"]}
    accepted, rejected, replays = {}, [], []
    for count, delivery in enumerate(deliveries, 1):
        if count > 10000:
            raise ValueError("batch limit")
        if not isinstance(delivery, (list, tuple)) or len(delivery) != 2:
            rejected.append("INVALID_DELIVERY")
            continue
        number, raw = delivery
        if (type(number) is not int or number not in expected or type(raw) is not bytes
                or len(raw) > MAX_LINE_BYTES or sha256(raw) != expected[number]):
            rejected.append("UNBOUND_BYTES")
            continue
        if number in accepted:
            replays.append(number)
            continue
        try:
            accepted[number] = view_row(raw, scope)
        except (ValueError, KeyError, TypeError, RecursionError):
            rejected.append("INVALID_RECORD")
    records = [dict(accepted[n], line=n, record_sha256=expected[n]) for n in sorted(accepted)]
    if len({r["id"] for r in records}) != len(records):
        raise ValueError("ambiguous archive message ID")
    seen, last_digest, access = set(), {}, {}
    for row in records:
        row["unresolved_parents"] = sorted(set(row["parents"]) - seen)
        seen.add(row["id"])
        observation = row["source_observation"]
        if observation:
            source, status = row["source"], observation["status"]
            if status == "AVAILABLE":
                digest = observation["sha256"]
                row["content_change"] = ("FIRST_OBSERVED" if source not in last_digest else
                                         "SAME_BYTES" if last_digest[source] == digest else "CHANGED_BYTES")
                row["returned"] = source in access and access[source] != "AVAILABLE"
                last_digest[source] = digest
            access[source] = status
    return {"scope": scope, "archive_sha256": pin, "records": records, "replays": sorted(replays),
            "rejected": sorted(rejected), "missing_lines": sorted(expected.keys() - accepted.keys()),
            "declared_source_ids": sorted({r["source"] for r in records}),
            "historical_completeness": "UNKNOWN", "independent_support": "NOT_ESTABLISHED",
            "truth": "UNKNOWN"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--omit-line", type=int)
    args = parser.parse_args()
    print(json.dumps(project(FIXTURE, PIN, (p for p in transmit(FIXTURE) if p[0] != args.omit_line)),
                     ensure_ascii=False, indent=2))
