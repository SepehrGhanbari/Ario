"""Test-only worker for the same-host synthetic Node Exchange process test.

This module is not a node daemon or production transport. Sender stdout is
reserved for one bounded frame; receiver stdout is reserved for one JSON result.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import os
import struct
import sys
import time
from pathlib import Path
from typing import Any, BinaryIO

IMPLEMENTATION_ROOT = Path(__file__).resolve().parents[2]
if str(IMPLEMENTATION_ROOT) not in sys.path:
    sys.path.insert(0, str(IMPLEMENTATION_ROOT))

from node_exchange_quarantine import store_offline_exchange  # noqa: E402

FRAME_VERSION = "ario.synthetic-process-frame/0.1"
MAX_ENVELOPE_BYTES = 16_384
MAX_GRANT_BYTES = 16_384
MAX_FRAME_BODY_BYTES = 49_152
MAX_RESULT_BYTES = 8_192
VALIDATION_TIME = "2026-12-26T20:00:00Z"
HOLD_TEST_DELAY_SECONDS = 10.0
ALLOWED_NODE_LABELS = {"NODE_01_DESKTOP", "NODE_02_LAPTOP"}
ALLOWED_RECEIVER_LABELS = ALLOWED_NODE_LABELS | {"UNRELATED_TEST_RECEIVER"}


class WorkerProtocolError(ValueError):
    """A malformed or out-of-scope test frame."""


def _canonical_json(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8", errors="strict")


def build_synthetic_package(
    origin: str,
    destination: str,
    fixture_id: str,
    *,
    sender_fault: str = "none",
) -> tuple[bytes, bytes, str]:
    """Build deterministic, disposable fixture bytes for the process tests."""
    if origin not in ALLOWED_NODE_LABELS or destination not in ALLOWED_NODE_LABELS:
        raise ValueError("sender fixture is limited to Node 01 and Node 02")
    if origin == destination:
        raise ValueError("sender and destination labels must be different")
    if sender_fault not in {"none", "out_of_scope", "altered_metadata"}:
        raise ValueError("unsupported sender fault")
    if not fixture_id or len(fixture_id.encode("utf-8")) > 48:
        raise ValueError("fixture_id must be a short non-empty string")

    record_id = f"FIXTURE-{fixture_id}"
    grant_id = f"GRANT-{origin}-TO-{destination}-{fixture_id}"
    message_id = f"MSG-{origin}-TO-{destination}-{fixture_id}"
    record = {
        "origin_record_id": record_id,
        "record_kind": "MEMORY_ASSERTION",
        "data_class": "SYNTHETIC_TEST",
        "content_type": "text/plain; charset=utf-8",
        "content": f"Synthetic process fixture {fixture_id}; no real memory.",
        "origin_source_type": "EXTERNAL_TESTIMONY",
        "origin_reported_status": "EXTERNAL_ASSERTION",
        "source_refs": [
            {
                "reference_id": f"SYNTHETIC-SOURCE-{fixture_id}",
                "reference_type": "SYNTHETIC",
            }
        ],
        "parent_refs": [],
    }
    grant_record_id = record_id
    if sender_fault == "out_of_scope":
        record["origin_record_id"] = f"UNGRANTED-{fixture_id}"

    message = {
        "protocol": "ario.node-exchange",
        "schema_version": "0.1",
        "message_id": message_id,
        "message_kind": "MEMORY_RECORD_EXPORT",
        "origin": {
            "node_id": origin,
            "operator_label": "SYNTHETIC_TEST_OPERATOR",
        },
        "destination": {"node_id": destination},
        "origin_created_at": "2026-12-26T19:30:00Z",
        "export_grant_ref": grant_id,
        "record": record,
        "integrity": {
            "algorithm": "SHA-256",
            "payload_digest": "sha256:"
            + hashlib.sha256(_canonical_json(record)).hexdigest(),
        },
        "authentication": {
            "status": "NOT_AUTHENTICATED",
            "method": "NONE",
            "key_reference": None,
            "signature": None,
        },
    }
    if sender_fault == "altered_metadata":
        # Keep message_id and record digest fixed while changing the full-envelope
        # digest, exercising durable message-ID collision handling.
        message["origin_created_at"] = "2026-12-26T19:31:00Z"

    grant = {
        "grant_version": "ario.export-grant/0.1",
        "grant_id": grant_id,
        "grantor_node_id": origin,
        "grantee_node_id": destination,
        "purpose": "SYNTHETIC_TWO_PROCESS_HANDOFF_TEST",
        "record_scope": {
            "mode": "EXACT_RECORD_IDS",
            "record_ids": [grant_record_id],
        },
        "allowed_operations": ["RECEIVE_ONE_EXPORT"],
        "allow_onward_sharing": False,
        "max_payload_bytes": 12_288,
        "issued_at": "2026-12-26T19:00:00Z",
        "expires_at": "2026-12-26T21:00:00Z",
        "revocation": {"status": "NOT_REVOKED", "future_exports_only": True},
        "authentication": {"status": "NOT_AUTHENTICATED", "method": "NONE"},
    }
    message_bytes = _canonical_json(message)
    grant_bytes = _canonical_json(grant)
    if len(message_bytes) > MAX_ENVELOPE_BYTES or len(grant_bytes) > MAX_GRANT_BYTES:
        raise ValueError("synthetic fixture exceeds the validator's byte limits")
    return message_bytes, grant_bytes, message_id


def _frame_body(message_bytes: bytes, grant_bytes: bytes) -> bytes:
    body = {
        "frame_version": FRAME_VERSION,
        "message_b64": base64.b64encode(message_bytes).decode("ascii"),
        "grant_b64": base64.b64encode(grant_bytes).decode("ascii"),
    }
    raw = _canonical_json(body)
    if len(raw) > MAX_FRAME_BODY_BYTES:
        raise ValueError("encoded synthetic frame exceeds its byte limit")
    return raw


def _length_prefix(body: bytes) -> bytes:
    return struct.pack(">I", len(body))


def _sender_frame(
    origin: str,
    destination: str,
    fixture_id: str,
    *,
    sender_fault: str,
    wire_case: str,
) -> bytes:
    message_bytes, grant_bytes, _ = build_synthetic_package(
        origin, destination, fixture_id, sender_fault=sender_fault
    )
    body = _frame_body(message_bytes, grant_bytes)
    framed = _length_prefix(body) + body

    if wire_case == "valid":
        return framed
    if wire_case == "truncated_prefix":
        return framed[:2]
    if wire_case == "truncated_body":
        return _length_prefix(body + b"x") + body
    if wire_case == "oversized":
        return struct.pack(">I", MAX_FRAME_BODY_BYTES + 1)
    if wire_case == "invalid_base64":
        malformed = _canonical_json(
            {
                "frame_version": FRAME_VERSION,
                "message_b64": "!",
                "grant_b64": base64.b64encode(grant_bytes).decode("ascii"),
            }
        )
        return _length_prefix(malformed) + malformed
    if wire_case == "duplicate_key":
        malformed = (
            b'{"frame_version":"' + FRAME_VERSION.encode("ascii")
            + b'","frame_version":"' + FRAME_VERSION.encode("ascii")
            + b'","message_b64":"'
            + base64.b64encode(message_bytes)
            + b'","grant_b64":"'
            + base64.b64encode(grant_bytes)
            + b'"}'
        )
        return _length_prefix(malformed) + malformed
    if wire_case == "trailing_bytes":
        return framed + b"x"
    if wire_case == "invalid_utf8":
        return _length_prefix(b"\xff") + b"\xff"
    if wire_case == "no_frame":
        return b""
    if wire_case == "hold_open":
        return framed
    raise ValueError("unsupported wire case")


def _read_exact(stream: BinaryIO, count: int, *, error_code: str) -> bytes:
    chunks: list[bytes] = []
    remaining = count
    while remaining:
        chunk = stream.read(remaining)
        if not chunk:
            raise WorkerProtocolError(error_code)
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    output: dict[str, Any] = {}
    for key, value in pairs:
        if key in output:
            raise WorkerProtocolError("FRAME_DUPLICATE_JSON_KEY")
        output[key] = value
    return output


def _read_frame(stream: BinaryIO) -> tuple[bytes, bytes]:
    prefix = _read_exact(
        stream, 4, error_code="FRAME_LENGTH_PREFIX_TRUNCATED_OR_MISSING"
    )
    body_length = struct.unpack(">I", prefix)[0]
    if not 1 <= body_length <= MAX_FRAME_BODY_BYTES:
        raise WorkerProtocolError("FRAME_LENGTH_OUT_OF_BOUNDS")
    body = _read_exact(
        stream, body_length, error_code="FRAME_BODY_TRUNCATED"
    )
    if stream.read(1):
        raise WorkerProtocolError("FRAME_TRAILING_BYTES")

    try:
        text = body.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise WorkerProtocolError("FRAME_INVALID_UTF8") from exc
    if text.startswith("\ufeff"):
        raise WorkerProtocolError("FRAME_UTF8_BOM_NOT_ALLOWED")
    try:
        frame = json.loads(text, object_pairs_hook=_reject_duplicate_keys)
    except WorkerProtocolError:
        raise
    except (json.JSONDecodeError, RecursionError, ValueError) as exc:
        raise WorkerProtocolError("FRAME_INVALID_JSON") from exc
    if type(frame) is not dict:
        raise WorkerProtocolError("FRAME_ROOT_MUST_BE_OBJECT")
    expected_keys = {"frame_version", "message_b64", "grant_b64"}
    if set(frame) != expected_keys:
        raise WorkerProtocolError("FRAME_FIELDS_INVALID")
    if frame["frame_version"] != FRAME_VERSION:
        raise WorkerProtocolError("FRAME_VERSION_UNSUPPORTED")
    if type(frame["message_b64"]) is not str or type(frame["grant_b64"]) is not str:
        raise WorkerProtocolError("FRAME_BASE64_FIELDS_MUST_BE_STRINGS")
    try:
        message_bytes = base64.b64decode(frame["message_b64"], validate=True)
        grant_bytes = base64.b64decode(frame["grant_b64"], validate=True)
    except (binascii.Error, ValueError) as exc:
        raise WorkerProtocolError("FRAME_BASE64_INVALID") from exc
    if not 1 <= len(message_bytes) <= MAX_ENVELOPE_BYTES:
        raise WorkerProtocolError("FRAME_ENVELOPE_SIZE_OUT_OF_BOUNDS")
    if not 1 <= len(grant_bytes) <= MAX_GRANT_BYTES:
        raise WorkerProtocolError("FRAME_GRANT_SIZE_OUT_OF_BOUNDS")
    return message_bytes, grant_bytes


def _safe_database_path(temp_root_value: str, relative_value: str) -> Path:
    supplied_root = Path(temp_root_value)
    if supplied_root.is_symlink() or not supplied_root.is_dir():
        raise WorkerProtocolError("TEMP_ROOT_INVALID")
    root = supplied_root.resolve(strict=True)
    relative = Path(relative_value)
    if relative.is_absolute() or relative.drive or not relative.parts:
        raise WorkerProtocolError("DATABASE_PATH_MUST_BE_RELATIVE")
    if any(part in {"", ".", ".."} for part in relative.parts):
        raise WorkerProtocolError("DATABASE_PATH_TRAVERSAL_REJECTED")

    candidate = root / relative
    cursor = root
    for part in relative.parts:
        cursor = cursor / part
        if cursor.is_symlink():
            raise WorkerProtocolError("DATABASE_PATH_SYMLINK_REJECTED")
    resolved = candidate.resolve(strict=False)
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise WorkerProtocolError("DATABASE_PATH_OUTSIDE_TEMP_ROOT") from exc
    if resolved == root:
        raise WorkerProtocolError("DATABASE_PATH_MUST_NAME_A_FILE")
    return resolved


def _write_result(value: dict[str, Any]) -> None:
    raw = _canonical_json(value) + b"\n"
    if len(raw) > MAX_RESULT_BYTES:
        raise RuntimeError("worker result exceeded its output limit")
    sys.stdout.buffer.write(raw)
    sys.stdout.buffer.flush()


def _run_sender(args: argparse.Namespace) -> int:
    wire = _sender_frame(
        args.origin,
        args.destination,
        args.fixture_id,
        sender_fault=args.sender_fault,
        wire_case=args.wire_case,
    )
    if wire:
        sys.stdout.buffer.write(wire)
        sys.stdout.buffer.flush()
    if args.wire_case == "hold_open":
        time.sleep(HOLD_TEST_DELAY_SECONDS)
    return 0


def _run_receiver(args: argparse.Namespace) -> int:
    try:
        message_bytes, grant_bytes = _read_frame(sys.stdin.buffer)
    except WorkerProtocolError as exc:
        _write_result(
            {
                "worker_version": "0.1",
                "pid": os.getpid(),
                "status": "FRAME_REJECTED",
                "reason": str(exc),
            }
        )
        return 0

    try:
        if args.hold_after_frame:
        # Test-only pause after a complete frame is received but before any
        # path access or quarantine call. Used to exercise timeout cleanup.
        time.sleep(HOLD_TEST_DELAY_SECONDS)

    database_path = _safe_database_path(args.temp_root, args.database_relative)
    except WorkerProtocolError as exc:
        _write_result(
            {
                "worker_version": "0.1",
                "pid": os.getpid(),
                "status": "RECEIVER_CONFIGURATION_REJECTED",
                "reason": str(exc),
            }
        )
        return 0

    result = store_offline_exchange(
        message_bytes,
        grant_bytes,
        database_path=database_path,
        receiver_node_id=args.receiver_node,
        validation_time=VALIDATION_TIME,
    )
    receipt = result.get("receipt") or {}
    _write_result(
        {
            "worker_version": "0.1",
            "pid": os.getpid(),
            "status": result["status"],
            "reason": result.get("reason"),
            "validator_status": result.get("validator_status"),
            "message_id": receipt.get("message_id"),
            "storage_status": receipt.get("storage_status"),
            "admission_status": receipt.get("admission_status"),
            "retrieval_status": receipt.get("retrieval_status"),
            "causal_use_status": receipt.get("causal_use_status"),
            "source_authentication": receipt.get("source_authentication"),
            "grant_authentication": receipt.get("grant_authentication"),
            "truth_authority": receipt.get("truth_authority"),
        }
    )
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="mode", required=True)

    sender = subparsers.add_parser("sender")
    sender.add_argument("--origin", required=True)
    sender.add_argument("--destination", required=True)
    sender.add_argument("--fixture-id", required=True)
    sender.add_argument(
        "--sender-fault",
        choices=("none", "out_of_scope", "altered_metadata"),
        default="none",
    )
    sender.add_argument(
        "--wire-case",
        choices=(
            "valid",
            "truncated_prefix",
            "truncated_body",
            "oversized",
            "invalid_base64",
            "duplicate_key",
            "trailing_bytes",
            "invalid_utf8",
            "no_frame",
            "hold_open",
        ),
        default="valid",
    )

    receiver = subparsers.add_parser("receiver")
    receiver.add_argument(
        "--receiver-node",
        choices=(
            "NODE_01_DESKTOP",
            "NODE_02_LAPTOP",
            "UNRELATED_TEST_RECEIVER",
        ),
        required=True,
    )
    receiver.add_argument("--temp-root", required=True)
    receiver.add_argument("--database-relative", required=True)
    receiver.add_argument("--hold-after-frame", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.mode == "sender":
        return _run_sender(args)
    if args.mode == "receiver":
        return _run_receiver(args)
    raise RuntimeError("unreachable worker mode")


if __name__ == "__main__":
    raise SystemExit(main())
