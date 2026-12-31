"""Persistence and append-only tests for the local synthetic quarantine adapter."""
from __future__ import annotations

import hashlib
import json
import sqlite3

import pytest

from node_exchange_quarantine import (
    get_quarantine_record,
    list_quarantine_receipts,
    store_offline_exchange,
    verify_receipt_chain,
)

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
        "authentication": {"status": "NOT_AUTHENTICATED", "method": "NONE"},
    }


def _message():
    record = {
        "origin_record_id": "FIXTURE-RECORD-001",
        "record_kind": "MEMORY_ASSERTION",
        "data_class": "SYNTHETIC_TEST",
        "content_type": "text/plain; charset=utf-8",
        "content": "Synthetic test record only.",
        "origin_source_type": "EXTERNAL_TESTIMONY",
        "origin_reported_status": "EXTERNAL_ASSERTION",
        "source_refs": [
            {"reference_id": "FIXTURE-SOURCE-001", "reference_type": "SYNTHETIC"}
        ],
        "parent_refs": [],
    }
    return {
        "protocol": "ario.node-exchange",
        "schema_version": "0.1",
        "message_id": "MSG-N01-00000001",
        "message_kind": "MEMORY_RECORD_EXPORT",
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
            "payload_digest": "sha256:" + hashlib.sha256(_canonical(record)).hexdigest(),
        },
        "authentication": {
            "status": "NOT_AUTHENTICATED",
            "method": "NONE",
            "key_reference": None,
            "signature": None,
        },
    }


def _store(tmp_path, message=None, grant=None):
    message_bytes = _canonical(message if message is not None else _message())
    grant_bytes = _canonical(grant if grant is not None else _grant())
    result = store_offline_exchange(
        message_bytes,
        grant_bytes,
        database_path=tmp_path / "quarantine.sqlite3",
        receiver_node_id="NODE_02_LAPTOP",
        validation_time=NOW,
    )
    return result, message_bytes, grant_bytes


def test_valid_fixture_is_persisted_with_durable_receipt_but_not_admitted(tmp_path):
    result, message_bytes, grant_bytes = _store(tmp_path)
    assert result["status"] == "QUARANTINED_UNTRUSTED"
    assert result["validator_status"] == "VALIDATED_FOR_QUARANTINE"
    assert result["receipt"]["storage_status"] == "QUARANTINED_UNTRUSTED"
    assert result["receipt"]["source_authentication"] == "UNKNOWN"
    assert result["receipt"]["grant_authentication"] == "UNKNOWN"
    assert result["receipt"]["truth_authority"] == "NONE"
    assert result["receipt"]["admission_status"] == "NOT_ADMITTED"
    assert result["receipt"]["retrieval_status"] == "NOT_RETRIEVED"
    assert result["receipt"]["causal_use_status"] == "NOT_USED"

    stored = get_quarantine_record(
        tmp_path / "quarantine.sqlite3", "MSG-N01-00000001"
    )
    assert stored is not None
    assert stored["message_bytes"] == message_bytes
    assert stored["grant_bytes"] == grant_bytes
    assert stored["storage_status"] == "QUARANTINED_UNTRUSTED"
    assert verify_receipt_chain(tmp_path / "quarantine.sqlite3")["valid"] is True


def test_replay_after_reopening_store_is_durable_duplicate(tmp_path):
    first, _, _ = _store(tmp_path)
    second, _, _ = _store(tmp_path)

    assert first["status"] == "QUARANTINED_UNTRUSTED"
    assert second["status"] == "DUPLICATE"
    assert second["reason"] == "MESSAGE_ID_AND_DIGEST_ALREADY_SEEN"
    assert second["receipt"]["storage_status"] == "NOT_STORED"
    assert len(list_quarantine_receipts(tmp_path / "quarantine.sqlite3")) == 2
    assert get_quarantine_record(
        tmp_path / "quarantine.sqlite3", "MSG-N01-00000001"
    ) is not None


def test_same_message_id_with_changed_metadata_is_held_not_overwritten(tmp_path):
    first, _, _ = _store(tmp_path)
    changed = _message()
    changed["origin"]["operator_label"] = "CHANGED_UNAUTHENTICATED_LABEL"
    second, _, _ = _store(tmp_path, message=changed)

    assert first["status"] == "QUARANTINED_UNTRUSTED"
    assert second["status"] == "HOLD"
    assert second["reason"] == "HOLD_MESSAGE_ID_COLLISION"
    assert second["receipt"]["storage_status"] == "NOT_STORED"
    records = get_quarantine_record(
        tmp_path / "quarantine.sqlite3", "MSG-N01-00000001"
    )
    assert records is not None
    assert records["message_bytes"] != _canonical(changed)
    assert len(list_quarantine_receipts(tmp_path / "quarantine.sqlite3")) == 2


def test_rejected_message_gets_receipt_but_raw_payload_is_not_quarantined(tmp_path):
    message = _message()
    message["record"]["data_class"] = "NON_SYNTHETIC"
    message["integrity"]["payload_digest"] = (
        "sha256:" + hashlib.sha256(_canonical(message["record"])).hexdigest()
    )
    result, _, _ = _store(tmp_path, message=message)

    assert result["status"] == "REJECTED"
    assert result["reason"] == "OFFLINE_VALIDATOR_ACCEPTS_SYNTHETIC_TEST_ONLY"
    assert result["receipt"]["storage_status"] == "NOT_STORED"
    assert get_quarantine_record(
        tmp_path / "quarantine.sqlite3", "MSG-N01-00000001"
    ) is None
    assert len(list_quarantine_receipts(tmp_path / "quarantine.sqlite3")) == 1


def test_missing_grant_is_default_deny_and_receipt_is_persisted(tmp_path):
    result = store_offline_exchange(
        _canonical(_message()),
        None,
        database_path=tmp_path / "quarantine.sqlite3",
        receiver_node_id="NODE_02_LAPTOP",
        validation_time=NOW,
    )
    assert result["status"] == "REJECTED"
    assert result["reason"] == "NO_EXPORT_GRANT_DEFAULT_DENY"
    assert result["receipt"]["storage_status"] == "NOT_STORED"
    assert verify_receipt_chain(tmp_path / "quarantine.sqlite3")["receipts_checked"] == 1


def test_receipt_records_are_append_only_at_sqlite_layer(tmp_path):
    _store(tmp_path)
    path = tmp_path / "quarantine.sqlite3"
    connection = sqlite3.connect(path)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "UPDATE quarantine_records SET admission_status = 'ADMITTED'"
            )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("DELETE FROM quarantine_records")
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "UPDATE quarantine_receipts SET truth_authority = 'SUPPORTED'"
            )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("DELETE FROM quarantine_receipts")
    finally:
        connection.close()


def test_receipt_hash_chain_detects_database_row_tampering(tmp_path):
    _store(tmp_path)
    path = tmp_path / "quarantine.sqlite3"
    connection = sqlite3.connect(path)
    try:
        connection.execute("DROP TRIGGER quarantine_receipts_no_update")
        connection.execute(
            "UPDATE quarantine_receipts SET validator_reason = 'ALTERED' "
            "WHERE receipt_seq = 1"
        )
        connection.commit()
    finally:
        connection.close()

    verified = verify_receipt_chain(path)
    assert verified["valid"] is False
    assert verified["reason"] == "RECEIPT_HASH_MISMATCH"



def test_receipt_verifier_detects_quarantine_payload_tampering(tmp_path):
    _store(tmp_path)
    path = tmp_path / "quarantine.sqlite3"
    connection = sqlite3.connect(path)
    try:
        connection.execute("DROP TRIGGER quarantine_records_no_update")
        connection.execute(
            "UPDATE quarantine_records SET message_bytes = ? "
            "WHERE message_id = ?",
            (b"tampered payload", "MSG-N01-00000001"),
        )
        connection.commit()
    finally:
        connection.close()

    verified = verify_receipt_chain(path)
    assert verified["valid"] is False
    assert verified["reason"] == "QUARANTINE_PAYLOAD_HASH_MISMATCH"

def test_receipt_list_has_explicit_bounded_limit(tmp_path):
    _store(tmp_path)
    with pytest.raises(ValueError):
        list_quarantine_receipts(tmp_path / "quarantine.sqlite3", limit=501)
    assert len(
        list_quarantine_receipts(tmp_path / "quarantine.sqlite3", limit=1)
    ) == 1


def test_memory_database_is_not_accepted_as_durable_storage(tmp_path):
    with pytest.raises(ValueError):
        store_offline_exchange(
            _canonical(_message()),
            _canonical(_grant()),
            database_path=":memory:",
            receiver_node_id="NODE_02_LAPTOP",
            validation_time=NOW,
        )


def test_quarantine_receipt_chain_remains_valid_after_rejected_package(tmp_path):
    _store(tmp_path, message={"not": "a valid exchange"})
    # A persisted rejection still contributes one durable receipt.
    result = verify_receipt_chain(tmp_path / "quarantine.sqlite3")
    assert result["valid"] is True
    assert result["receipts_checked"] == 1
