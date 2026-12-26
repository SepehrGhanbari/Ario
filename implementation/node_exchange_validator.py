"""Offline, synthetic-only validator for Ario Node Exchange Contract v0.1.

This module has no network, filesystem, signing, key, or persistence behavior.
It validates caller-supplied UTF-8 JSON bytes and returns an in-memory receipt.
It is a research validator, not an authenticated transport or admission service.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from typing import Any, Mapping

from bounded_json import JSONDepthExceeded, JSONValueLimitExceeded, loads_bounded

PROTOCOL = "ario.node-exchange"
SCHEMA_VERSION = "0.1"
GRANT_VERSION = "ario.export-grant/0.1"
MAX_ENVELOPE_BYTES = 16_384
MAX_GRANT_BYTES = 16_384
MAX_RECORD_BYTES = 12_288
MAX_CONTENT_BYTES = 8_192
MAX_IDENTIFIER_BYTES = 128
MAX_REFERENCES = 16
MAX_JSON_DEPTH = 16
_RFC3339 = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})?\Z"
)

_SUPPORTED_MESSAGE_KINDS = {
    "MEMORY_RECORD_EXPORT": "MEMORY_ASSERTION",
    "EXECUTION_REPORT_EXPORT": "EXECUTION_REPORT",
}
_ALLOWED_SOURCE_TYPES = {
    "INTERNAL_HYPOTHESIS",
    "EXTERNAL_TESTIMONY",
    "LEDGER_REPORT",
    # Sender may declare this source type; the receiver still cannot inherit its authority.
    "EMPIRICAL_OBSERVATION",
}
_ALLOWED_REPORTED_STATUSES = {
    "UNVERIFIED_HYPOTHESIS",
    "EXTERNAL_ASSERTION",
    "REPORTED_UNVERIFIED",
    "RECORDED",
    "CONTESTED",
    # These can be declared by an untrusted sender. They are never inherited.
    "SUPPORTED",
    "ACCEPTED",
    "VERIFIED_EMPIRICAL",
}


class _Reject(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _Reject("DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise _Reject("NONSTANDARD_JSON_CONSTANT")


def _parse_document(raw: bytes, *, label: str, max_bytes: int) -> dict[str, Any]:
    if type(raw) is not bytes:
        raise _Reject(f"{label}_MUST_BE_BYTES")
    if len(raw) > max_bytes:
        raise _Reject(f"{label}_TOO_LARGE")
    try:
        decoded = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise _Reject(f"{label}_INVALID_UTF8") from exc
    if decoded.startswith("\ufeff"):
        raise _Reject(f"{label}_UTF8_BOM_NOT_ALLOWED")
    try:
        value = loads_bounded(
            decoded,
            max_depth=MAX_JSON_DEPTH,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_json_constant,
        )
    except _Reject as exc:
        if exc.code == "DUPLICATE_JSON_KEY":
            raise _Reject(f"{label}_DUPLICATE_JSON_KEY") from exc
        raise
    except JSONDepthExceeded as exc:
        raise _Reject(f"{label}_JSON_DEPTH_EXCEEDED") from exc
    except JSONValueLimitExceeded as exc:
        raise _Reject(f"{label}_JSON_VALUE_LIMIT") from exc
    except (json.JSONDecodeError, RecursionError, ValueError, TypeError) as exc:
        raise _Reject(f"{label}_INVALID_JSON") from exc
    if type(value) is not dict:
        raise _Reject(f"{label}_ROOT_MUST_BE_OBJECT")
    return value


def _exact_keys(value: Any, required: set[str], label: str) -> dict[str, Any]:
    if type(value) is not dict:
        raise _Reject(f"{label}_MUST_BE_OBJECT")
    actual = set(value)
    if actual != required:
        if actual - required:
            raise _Reject(f"{label}_UNSUPPORTED_FIELDS")
        raise _Reject(f"{label}_MISSING_FIELDS")
    return value


def _text(value: Any, label: str, *, max_bytes: int = MAX_IDENTIFIER_BYTES) -> str:
    if type(value) is not str or not value.strip():
        raise _Reject(f"{label}_MUST_BE_NONEMPTY_STRING")
    try:
        encoded = value.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise _Reject(f"{label}_INVALID_UNICODE") from exc
    if len(encoded) > max_bytes:
        raise _Reject(f"{label}_TOO_LARGE")
    return value


def _timestamp(value: Any, label: str) -> datetime:
    text = _text(value, label, max_bytes=64)
    if _RFC3339.fullmatch(text) is None:
        raise _Reject(f"{label}_INVALID_RFC3339")
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise _Reject(f"{label}_INVALID_RFC3339") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise _Reject(f"{label}_TIMEZONE_REQUIRED")
    return parsed


def _canonical_json(value: Any) -> bytes:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8", errors="strict")
    except (TypeError, ValueError, UnicodeEncodeError, RecursionError) as exc:
        raise _Reject("CANONICAL_JSON_FAILED") from exc


def _validate_authentication(value: Any, *, grant: bool) -> None:
    if grant:
        auth = _exact_keys(value, {"status", "method"}, "GRANT_AUTHENTICATION")
        if auth != {"status": "NOT_AUTHENTICATED", "method": "NONE"}:
            raise _Reject("GRANT_AUTHENTICATION_MUST_REMAIN_UNAUTHENTICATED")
        return
    auth = _exact_keys(
        value,
        {"status", "method", "key_reference", "signature"},
        "MESSAGE_AUTHENTICATION",
    )
    if auth != {
        "status": "NOT_AUTHENTICATED",
        "method": "NONE",
        "key_reference": None,
        "signature": None,
    }:
        raise _Reject("MESSAGE_AUTHENTICATION_MUST_REMAIN_UNAUTHENTICATED")


def _validate_grant(grant: dict[str, Any], *, validation_time: datetime) -> dict[str, Any]:
    _exact_keys(
        grant,
        {
            "grant_version", "grant_id", "grantor_node_id", "grantee_node_id",
            "purpose", "record_scope", "allowed_operations", "allow_onward_sharing",
            "max_payload_bytes", "issued_at", "expires_at", "revocation", "authentication",
        },
        "GRANT",
    )
    if grant["grant_version"] != GRANT_VERSION:
        raise _Reject("UNSUPPORTED_GRANT_VERSION")
    for field in ("grant_id", "grantor_node_id", "grantee_node_id", "purpose"):
        _text(grant[field], f"GRANT_{field.upper()}")

    scope = _exact_keys(grant["record_scope"], {"mode", "record_ids"}, "GRANT_SCOPE")
    if scope["mode"] != "EXACT_RECORD_IDS":
        raise _Reject("GRANT_SCOPE_MUST_BE_EXACT_RECORD_IDS")
    ids = scope["record_ids"]
    if type(ids) is not list or not ids or len(ids) > 32:
        raise _Reject("GRANT_RECORD_IDS_INVALID")
    for record_id in ids:
        _text(record_id, "GRANT_RECORD_ID")
    if len(set(ids)) != len(ids):
        raise _Reject("GRANT_RECORD_IDS_DUPLICATED")

    operations = grant["allowed_operations"]
    if operations != ["RECEIVE_ONE_EXPORT"]:
        raise _Reject("GRANT_OPERATION_NOT_ALLOWED")
    if type(grant["allow_onward_sharing"]) is not bool or grant["allow_onward_sharing"]:
        raise _Reject("GRANT_ONWARD_SHARING_NOT_ALLOWED")
    limit = grant["max_payload_bytes"]
    if type(limit) is not int or not 1 <= limit <= MAX_ENVELOPE_BYTES:
        raise _Reject("GRANT_PAYLOAD_LIMIT_INVALID")

    issued_at = _timestamp(grant["issued_at"], "GRANT_ISSUED_AT")
    expires_at = _timestamp(grant["expires_at"], "GRANT_EXPIRES_AT")
    if expires_at <= issued_at:
        raise _Reject("GRANT_EXPIRY_NOT_AFTER_ISSUE")
    if validation_time < issued_at:
        raise _Reject("GRANT_NOT_YET_VALID")
    if validation_time >= expires_at:
        raise _Reject("GRANT_EXPIRED")

    revocation = _exact_keys(
        grant["revocation"], {"status", "future_exports_only"}, "GRANT_REVOCATION"
    )
    if (
        type(revocation["future_exports_only"]) is not bool
        or not revocation["future_exports_only"]
    ):
        raise _Reject("GRANT_REVOCATION_SCOPE_INVALID")
    if revocation["status"] == "REVOKED":
        raise _Reject("GRANT_REVOKED")
    if revocation["status"] != "NOT_REVOKED":
        raise _Reject("GRANT_REVOCATION_STATUS_UNKNOWN")

    _validate_authentication(grant["authentication"], grant=True)
    return grant


def _validate_references(value: Any, label: str) -> None:
    if type(value) is not list or len(value) > MAX_REFERENCES:
        raise _Reject(f"{label}_INVALID")
    seen: set[tuple[str, str]] = set()
    for item in value:
        reference = _exact_keys(item, {"reference_id", "reference_type"}, label + "_ITEM")
        reference_id = _text(reference["reference_id"], label + "_ID")
        reference_type = _text(reference["reference_type"], label + "_TYPE")
        pair = (reference_type, reference_id)
        if pair in seen:
            raise _Reject(f"{label}_DUPLICATED")
        seen.add(pair)


def _validate_envelope(
    message: dict[str, Any],
    *,
    grant: dict[str, Any],
    receiver_node_id: str,
) -> tuple[str, str, str]:
    _exact_keys(
        message,
        {
            "protocol", "schema_version", "message_id", "message_kind", "origin",
            "destination", "origin_created_at", "export_grant_ref", "record",
            "integrity", "authentication",
        },
        "MESSAGE",
    )
    if message["protocol"] != PROTOCOL or message["schema_version"] != SCHEMA_VERSION:
        raise _Reject("UNSUPPORTED_MESSAGE_PROTOCOL_OR_VERSION")

    message_id = _text(message["message_id"], "MESSAGE_ID")
    message_kind = _text(message["message_kind"], "MESSAGE_KIND")
    if message_kind not in _SUPPORTED_MESSAGE_KINDS:
        raise _Reject("MESSAGE_KIND_NOT_ALLOWED_IN_OFFLINE_VALIDATOR")
    _timestamp(message["origin_created_at"], "ORIGIN_CREATED_AT")
    grant_ref = _text(message["export_grant_ref"], "EXPORT_GRANT_REF")
    if grant_ref != grant["grant_id"]:
        raise _Reject("EXPORT_GRANT_REFERENCE_MISMATCH")

    origin = _exact_keys(message["origin"], {"node_id", "operator_label"}, "MESSAGE_ORIGIN")
    origin_node = _text(origin["node_id"], "ORIGIN_NODE_ID")
    _text(origin["operator_label"], "ORIGIN_OPERATOR_LABEL")
    destination = _exact_keys(message["destination"], {"node_id"}, "MESSAGE_DESTINATION")
    destination_node = _text(destination["node_id"], "DESTINATION_NODE_ID")
    if origin_node != grant["grantor_node_id"]:
        raise _Reject("GRANT_ORIGIN_MISMATCH")
    if destination_node != grant["grantee_node_id"] or destination_node != receiver_node_id:
        raise _Reject("DESTINATION_NOT_AUTHORIZED")

    record = _exact_keys(
        message["record"],
        {
            "origin_record_id", "record_kind", "data_class", "content_type", "content",
            "origin_source_type", "origin_reported_status", "source_refs", "parent_refs",
        },
        "RECORD",
    )
    record_id = _text(record["origin_record_id"], "ORIGIN_RECORD_ID")
    expected_record_kind = _SUPPORTED_MESSAGE_KINDS[message_kind]
    if record["record_kind"] != expected_record_kind:
        raise _Reject("MESSAGE_KIND_RECORD_KIND_MISMATCH")
    if record["data_class"] != "SYNTHETIC_TEST":
        raise _Reject("OFFLINE_VALIDATOR_ACCEPTS_SYNTHETIC_TEST_ONLY")
    if record["content_type"] != "text/plain; charset=utf-8":
        raise _Reject("CONTENT_TYPE_NOT_ALLOWED")
    _text(record["content"], "RECORD_CONTENT", max_bytes=MAX_CONTENT_BYTES)

    source_type = _text(record["origin_source_type"], "ORIGIN_SOURCE_TYPE")
    if source_type not in _ALLOWED_SOURCE_TYPES:
        raise _Reject("ORIGIN_SOURCE_TYPE_NOT_ALLOWED")
    reported_status = _text(record["origin_reported_status"], "ORIGIN_REPORTED_STATUS")
    if reported_status not in _ALLOWED_REPORTED_STATUSES:
        raise _Reject("ORIGIN_REPORTED_STATUS_NOT_ALLOWED")
    _validate_references(record["source_refs"], "SOURCE_REFS")
    _validate_references(record["parent_refs"], "PARENT_REFS")

    if message_kind == "EXECUTION_REPORT_EXPORT":
        if source_type != "LEDGER_REPORT" or reported_status != "REPORTED_UNVERIFIED":
            raise _Reject("EXECUTION_REPORT_MUST_REMAIN_REPORTED_UNVERIFIED")

    if record_id not in grant["record_scope"]["record_ids"]:
        raise _Reject("RECORD_NOT_IN_EXPORT_GRANT")
    record_bytes = _canonical_json(record)
    if len(record_bytes) > MAX_RECORD_BYTES or len(record_bytes) > grant["max_payload_bytes"]:
        raise _Reject("RECORD_PAYLOAD_EXCEEDS_GRANT_LIMIT")

    integrity = _exact_keys(message["integrity"], {"algorithm", "payload_digest"}, "INTEGRITY")
    if integrity["algorithm"] != "SHA-256":
        raise _Reject("DIGEST_ALGORITHM_NOT_ALLOWED")
    digest = _text(integrity["payload_digest"], "PAYLOAD_DIGEST", max_bytes=80)
    if not digest.startswith("sha256:") or len(digest) != 71:
        raise _Reject("PAYLOAD_DIGEST_FORMAT_INVALID")
    expected_digest = "sha256:" + hashlib.sha256(record_bytes).hexdigest()
    if digest != expected_digest:
        raise _Reject("PAYLOAD_DIGEST_MISMATCH")

    _validate_authentication(message["authentication"], grant=False)
    receiver_status = (
        "REPORTED_UNVERIFIED"
        if message_kind == "EXECUTION_REPORT_EXPORT"
        else "RECORDED"
    )
    return message_id, digest, receiver_status


def validate_offline_exchange(
    message_bytes: bytes,
    grant_bytes: bytes | None,
    *,
    receiver_node_id: str,
    validation_time: str,
    seen_message_digests: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Validate one synthetic-only offline exchange package.

    seen_message_digests is caller-supplied transient test state, not a
    durable replay database. Its digest is computed over the full canonical
    message envelope, separately from the record-only wire payload digest.
    validation_time is an explicit caller-supplied comparison value for
    deterministic local tests, not a trusted global clock.

    A successful result means only that the bytes passed this local validator.
    No data is stored, no peer is authenticated, and no evidence is admitted.
    """
    try:
        receiver = _text(receiver_node_id, "RECEIVER_NODE_ID")
        now = _timestamp(validation_time, "VALIDATION_TIME")
        if grant_bytes is None:
            raise _Reject("NO_EXPORT_GRANT_DEFAULT_DENY")
        grant_doc = _parse_document(grant_bytes, label="GRANT", max_bytes=MAX_GRANT_BYTES)
        grant = _validate_grant(grant_doc, validation_time=now)
        message = _parse_document(message_bytes, label="MESSAGE", max_bytes=MAX_ENVELOPE_BYTES)
        message_id, digest, receiver_status = _validate_envelope(
            message, grant=grant, receiver_node_id=receiver
        )
        message_digest = "sha256:" + hashlib.sha256(_canonical_json(message)).hexdigest()
        if seen_message_digests is not None:
            if not isinstance(seen_message_digests, Mapping):
                raise _Reject("SEEN_MESSAGE_STATE_MUST_BE_MAPPING")
            prior = seen_message_digests.get(message_id)
            if prior is not None:
                if prior == message_digest:
                    return {
                        "status": "DUPLICATE",
                        "reason": "MESSAGE_ID_AND_DIGEST_ALREADY_SEEN",
                        "message_id": message_id,
                        "payload_digest": digest,
                        "message_digest": message_digest,
                        "source_authentication": "UNKNOWN",
                        "grant_authentication": "UNKNOWN",
                        "truth_authority": "NONE",
                    }
                return {
                    "status": "HOLD",
                    "reason": "HOLD_MESSAGE_ID_COLLISION",
                    "message_id": message_id,
                    "payload_digest": digest,
                    "message_digest": message_digest,
                    "prior_message_digest": prior,
                    "source_authentication": "UNKNOWN",
                    "grant_authentication": "UNKNOWN",
                    "truth_authority": "NONE",
                }
        return {
            "status": "VALIDATED_FOR_QUARANTINE",
            "reason": None,
            "message_id": message_id,
            "payload_digest": digest,
            "message_digest": message_digest,
            "receipt": {
                "receipt_version": "ario.import-receipt/0.1",
                "message_id": message_id,
                "receiver_node_id": receiver,
                "transport_status": "NOT_APPLICABLE_OFFLINE",
                "structural_status": "STRUCTURE_CHECKED",
                "storage_status": "NOT_STORED",
                "import_epistemic_status": receiver_status,
                "source_authentication": "UNKNOWN",
                "grant_authentication": "UNKNOWN",
                "truth_authority": "NONE",
                "receiver_record_ref": None,
            },
        }
    except _Reject as exc:
        status = "HOLD" if exc.code.startswith("HOLD_") else "REJECTED"
        return {
            "status": status,
            "reason": exc.code,
            "source_authentication": "UNKNOWN",
            "grant_authentication": "UNKNOWN",
            "truth_authority": "NONE",
        }
