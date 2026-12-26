"""Offline negative controls for the synthetic-only Node Exchange validator."""
from __future__ import annotations

import hashlib
import json
from copy import deepcopy

import pytest

from node_exchange_validator import validate_offline_exchange

NOW = "2026-12-26T20:00:00Z"


def _canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def _grant():
    return {
        "grant_version": "ario.export-grant/0.1",
        "grant_id": "GRANT-N01-TO-N02-0001",
        "grantor_node_id": "NODE_01_DESKTOP",
        "grantee_node_id": "NODE_02_LAPTOP",
        "purpose": "SYNTHETIC_INTERCHANGE_TEST",
        "record_scope": {
            "mode": "EXACT_RECORD_IDS",
            "record_ids": ["FIXTURE-RECORD-001"],
        },
        "allowed_operations": ["RECEIVE_ONE_EXPORT"],
        "allow_onward_sharing": False,
        "max_payload_bytes": 12288,
        "issued_at": "2026-12-26T19:00:00Z",
        "expires_at": "2026-12-26T21:00:00Z",
        "revocation": {
            "status": "NOT_REVOKED",
            "future_exports_only": True,
        },
        "authentication": {
            "status": "NOT_AUTHENTICATED",
            "method": "NONE",
        },
    }


def _message(
    *,
    reported_status="RECORDED",
    message_id="MSG-N01-00000001",
    kind="MEMORY_RECORD_EXPORT",
):
    record = {
        "origin_record_id": "FIXTURE-RECORD-001",
        "record_kind": (
            "MEMORY_ASSERTION"
            if kind == "MEMORY_RECORD_EXPORT"
            else "EXECUTION_REPORT"
        ),
        "data_class": "SYNTHETIC_TEST",
        "content_type": "text/plain; charset=utf-8",
        "content": "Synthetic test record only.",
        "origin_source_type": (
            "EXTERNAL_TESTIMONY"
            if kind == "MEMORY_RECORD_EXPORT"
            else "LEDGER_REPORT"
        ),
        "origin_reported_status": (
            reported_status
            if kind == "MEMORY_RECORD_EXPORT"
            else "REPORTED_UNVERIFIED"
        ),
        "source_refs": [
            {
                "reference_id": "FIXTURE-SOURCE-001",
                "reference_type": "SYNTHETIC",
            }
        ],
        "parent_refs": [],
    }
    return {
        "protocol": "ario.node-exchange",
        "schema_version": "0.1",
        "message_id": message_id,
        "message_kind": kind,
        "origin": {
            "node_id": "NODE_01_DESKTOP",
            "operator_label": "FOUNDER_OPERATOR",
        },
        "destination": {"node_id": "NODE_02_LAPTOP"},
        "origin_created_at": "2026-12-26T19:30:00Z",
        "export_grant_ref": "GRANT-N01-TO-N02-0001",
        "record": record,
        "integrity": {
            "algorithm": "SHA-256",
            "payload_digest": (
                "sha256:" + hashlib.sha256(_canonical(record)).hexdigest()
            ),
        },
        "authentication": {
            "status": "NOT_AUTHENTICATED",
            "method": "NONE",
            "key_reference": None,
            "signature": None,
        },
    }


def _validate(message=None, grant=None, **kwargs):
    return validate_offline_exchange(
        _canonical(_message() if message is None else message),
        None if grant is False else _canonical(_grant() if grant is None else grant),
        receiver_node_id="NODE_02_LAPTOP",
        validation_time=NOW,
        **kwargs,
    )


def test_valid_synthetic_fixture_is_validated_but_not_stored():
    result = _validate()
    assert result["status"] == "VALIDATED_FOR_QUARANTINE"
    assert result["receipt"]["structural_status"] == "STRUCTURE_CHECKED"
    assert result["receipt"]["storage_status"] == "NOT_STORED"
    assert result["receipt"]["transport_status"] == "NOT_APPLICABLE_OFFLINE"
    assert result["receipt"]["source_authentication"] == "UNKNOWN"
    assert result["receipt"]["grant_authentication"] == "UNKNOWN"
    assert result["receipt"]["truth_authority"] == "NONE"


def test_default_deny_without_explicit_grant():
    assert _validate(grant=False)["reason"] == "NO_EXPORT_GRANT_DEFAULT_DENY"


def test_destination_must_match_grant_and_receiver():
    message = _message()
    message["destination"]["node_id"] = "NODE_03_PING"
    assert _validate(message)["reason"] == "DESTINATION_NOT_AUTHORIZED"


def test_origin_must_match_grantor():
    message = _message()
    message["origin"]["node_id"] = "NODE_03_PING"
    assert _validate(message)["reason"] == "GRANT_ORIGIN_MISMATCH"


def test_grant_is_bound_to_exact_record_id():
    grant = _grant()
    grant["record_scope"]["record_ids"] = ["OTHER-RECORD"]
    assert _validate(grant=grant)["reason"] == "RECORD_NOT_IN_EXPORT_GRANT"


def test_grant_must_be_unexpired_and_not_revoked():
    expired = _grant()
    expired["expires_at"] = "2026-12-26T19:59:59Z"
    assert _validate(grant=expired)["reason"] == "GRANT_EXPIRED"
    revoked = _grant()
    revoked["revocation"]["status"] = "REVOKED"
    assert _validate(grant=revoked)["reason"] == "GRANT_REVOKED"


def test_onward_sharing_is_rejected():
    grant = _grant()
    grant["allow_onward_sharing"] = True
    assert _validate(grant=grant)["reason"] == "GRANT_ONWARD_SHARING_NOT_ALLOWED"


def test_query_scope_is_not_accepted():
    grant = _grant()
    grant["record_scope"]["mode"] = "QUERY"
    assert _validate(grant=grant)["reason"] == "GRANT_SCOPE_MUST_BE_EXACT_RECORD_IDS"


def test_non_synthetic_data_is_rejected():
    message = _message()
    message["record"]["data_class"] = "PROJECT_INTERNAL"
    message["integrity"]["payload_digest"] = (
        "sha256:" + hashlib.sha256(_canonical(message["record"])).hexdigest()
    )
    assert _validate(message)["reason"] == "OFFLINE_VALIDATOR_ACCEPTS_SYNTHETIC_TEST_ONLY"


def test_sender_claimed_supported_or_verified_status_never_promotes_receiver():
    for claimed in ("SUPPORTED", "ACCEPTED", "VERIFIED_EMPIRICAL"):
        result = _validate(_message(reported_status=claimed))
        assert result["status"] == "VALIDATED_FOR_QUARANTINE"
        assert result["receipt"]["import_epistemic_status"] == "RECORDED"


def test_execution_report_stays_reported_unverified():
    message = _message(kind="EXECUTION_REPORT_EXPORT")
    result = _validate(message)
    assert result["status"] == "VALIDATED_FOR_QUARANTINE"
    assert result["receipt"]["import_epistemic_status"] == "REPORTED_UNVERIFIED"


def test_execution_report_cannot_claim_empirical_source_or_status():
    message = _message(kind="EXECUTION_REPORT_EXPORT")
    message["record"]["origin_source_type"] = "EMPIRICAL_OBSERVATION"
    message["integrity"]["payload_digest"] = (
        "sha256:" + hashlib.sha256(_canonical(message["record"])).hexdigest()
    )
    assert _validate(message)["reason"] == "EXECUTION_REPORT_MUST_REMAIN_REPORTED_UNVERIFIED"


def test_payload_digest_mismatch_rejected():
    message = _message()
    message["integrity"]["payload_digest"] = "sha256:" + ("0" * 64)
    assert _validate(message)["reason"] == "PAYLOAD_DIGEST_MISMATCH"


def test_unknown_fields_rejected():
    message = _message()
    message["admin"] = True
    assert _validate(message)["reason"] == "MESSAGE_UNSUPPORTED_FIELDS"


def test_duplicate_json_keys_rejected_before_dictionary_collapse():
    message = _canonical(_message()).decode("utf-8")
    duplicate = message[:-1] + ',"message_id":"ATTACKER-REPLACEMENT"}'
    result = validate_offline_exchange(
        duplicate.encode(),
        _canonical(_grant()),
        receiver_node_id="NODE_02_LAPTOP",
        validation_time=NOW,
    )
    assert result["reason"] == "MESSAGE_DUPLICATE_JSON_KEY"


def test_oversized_invalid_utf8_and_deep_json_rejected():
    oversized = b" " * 16_385
    too_large = validate_offline_exchange(
        oversized,
        _canonical(_grant()),
        receiver_node_id="NODE_02_LAPTOP",
        validation_time=NOW,
    )
    assert too_large["reason"] == "MESSAGE_TOO_LARGE"

    invalid_utf8 = validate_offline_exchange(
        b"\xff",
        _canonical(_grant()),
        receiver_node_id="NODE_02_LAPTOP",
        validation_time=NOW,
    )
    assert invalid_utf8["reason"] == "MESSAGE_INVALID_UTF8"

    deep = (b"{" * 18) + b'"x":1' + (b"}" * 18)
    too_deep = validate_offline_exchange(
        deep,
        _canonical(_grant()),
        receiver_node_id="NODE_02_LAPTOP",
        validation_time=NOW,
    )
    assert too_deep["reason"] == "MESSAGE_JSON_DEPTH_EXCEEDED"


def test_replay_with_same_id_and_digest_is_duplicate():
    message = _message()
    digest = "sha256:" + hashlib.sha256(_canonical(message)).hexdigest()
    result = _validate(
        message,
        seen_message_digests={message["message_id"]: digest},
    )
    assert result["status"] == "DUPLICATE"


def test_reused_message_id_with_different_digest_is_held():
    message = _message()
    result = _validate(
        message,
        seen_message_digests={
            message["message_id"]: "sha256:" + ("f" * 64)
        },
    )
    assert result["status"] == "HOLD"
    assert result["reason"] == "HOLD_MESSAGE_ID_COLLISION"


def test_sender_label_and_digest_do_not_authenticate_peer():
    result = _validate()
    assert result["receipt"]["source_authentication"] == "UNKNOWN"
    assert result["receipt"]["grant_authentication"] == "UNKNOWN"
    assert result["receipt"]["truth_authority"] == "NONE"


def test_non_utf8_bom_and_timezone_free_timestamps_rejected():
    message = _message()
    message["origin_created_at"] = "2026-12-26T19:30:00"
    assert _validate(message)["reason"] == "ORIGIN_CREATED_AT_TIMEZONE_REQUIRED"

    grant = _grant()
    grant["issued_at"] = "2026-12-26T19:00:00"
    assert _validate(grant=grant)["reason"] == "GRANT_ISSUED_AT_TIMEZONE_REQUIRED"


def test_grant_must_match_message_grant_reference():
    message = _message()
    message["export_grant_ref"] = "OTHER-GRANT"
    assert _validate(message)["reason"] == "EXPORT_GRANT_REFERENCE_MISMATCH"


def test_same_payload_but_changed_message_metadata_is_held_as_collision():
    original = _message()
    original_digest = "sha256:" + hashlib.sha256(_canonical(original)).hexdigest()
    altered = deepcopy(original)
    altered["origin_created_at"] = "2026-12-26T19:31:00Z"
    result = _validate(
        altered,
        seen_message_digests={original["message_id"]: original_digest},
    )
    assert result["status"] == "HOLD"
    assert result["reason"] == "HOLD_MESSAGE_ID_COLLISION"


def test_malformed_json_and_utf8_bom_rejected():
    malformed = validate_offline_exchange(
        b"{not-json",
        _canonical(_grant()),
        receiver_node_id="NODE_02_LAPTOP",
        validation_time=NOW,
    )
    assert malformed["reason"] == "MESSAGE_INVALID_JSON"

    bom = validate_offline_exchange(
        b"\xef\xbb\xbf" + _canonical(_message()),
        _canonical(_grant()),
        receiver_node_id="NODE_02_LAPTOP",
        validation_time=NOW,
    )
    assert bom["reason"] == "MESSAGE_UTF8_BOM_NOT_ALLOWED"


def test_source_status_types_must_be_strings_not_unhashable_values():
    message = _message()
    message["record"]["origin_source_type"] = ["EXTERNAL_TESTIMONY"]
    message["integrity"]["payload_digest"] = (
        "sha256:" + hashlib.sha256(_canonical(message["record"])).hexdigest()
    )
    assert _validate(message)["reason"] == "ORIGIN_SOURCE_TYPE_MUST_BE_NONEMPTY_STRING"


def test_grant_cannot_expire_before_issuance_or_be_not_yet_valid():
    grant = _grant()
    grant["expires_at"] = "2026-12-26T18:59:59Z"
    assert _validate(grant=grant)["reason"] == "GRANT_EXPIRY_NOT_AFTER_ISSUE"

    grant = _grant()
    grant["issued_at"] = "2026-12-26T20:00:01Z"
    assert _validate(grant=grant)["reason"] == "GRANT_NOT_YET_VALID"


def test_signature_or_key_metadata_is_rejected_in_this_phase():
    message = _message()
    message["authentication"]["signature"] = "not-a-real-signature"
    assert _validate(message)["reason"] == "MESSAGE_AUTHENTICATION_MUST_REMAIN_UNAUTHENTICATED"


def test_sender_empirical_source_declaration_stays_local_recorded():
    message = _message(reported_status="VERIFIED_EMPIRICAL")
    message["record"]["origin_source_type"] = "EMPIRICAL_OBSERVATION"
    message["integrity"]["payload_digest"] = (
        "sha256:" + hashlib.sha256(_canonical(message["record"])).hexdigest()
    )
    result = _validate(message)
    assert result["status"] == "VALIDATED_FOR_QUARANTINE"
    assert result["receipt"]["import_epistemic_status"] == "RECORDED"


def test_grant_payload_limit_is_enforced():
    grant = _grant()
    grant["max_payload_bytes"] = 8
    assert _validate(grant=grant)["reason"] == "RECORD_PAYLOAD_EXCEEDS_GRANT_LIMIT"


def test_duplicate_grant_json_keys_are_rejected():
    grant_text = _canonical(_grant()).decode("utf-8")
    duplicate = grant_text[:-1] + ',"grant_id":"REPLACED-GRANT"}'
    result = validate_offline_exchange(
        _canonical(_message()),
        duplicate.encode(),
        receiver_node_id="NODE_02_LAPTOP",
        validation_time=NOW,
    )
    assert result["reason"] == "GRANT_DUPLICATE_JSON_KEY"


def test_non_bytes_grant_and_nonstandard_json_constants_rejected():
    result = validate_offline_exchange(
        _canonical(_message()),
        "not-bytes",
        receiver_node_id="NODE_02_LAPTOP",
        validation_time=NOW,
    )
    assert result["reason"] == "GRANT_MUST_BE_BYTES"

    nonstandard = b'{"not_finite":NaN}'
    result = validate_offline_exchange(
        nonstandard,
        _canonical(_grant()),
        receiver_node_id="NODE_02_LAPTOP",
        validation_time=NOW,
    )
    assert result["reason"] == "NONSTANDARD_JSON_CONSTANT"


def test_content_utf8_byte_limit_is_enforced():
    message = _message()
    message["record"]["content"] = "é" * 4097
    message["integrity"]["payload_digest"] = (
        "sha256:" + hashlib.sha256(_canonical(message["record"])).hexdigest()
    )
    assert _validate(message)["reason"] == "RECORD_CONTENT_TOO_LARGE"
