"""Synthetic-only Node 01 / Node 02 in-memory handoff integration tests.

These tests pass serialized fixture bytes directly between test functions.
They do not instantiate live Ario nodes or use sockets, HTTP, VPN, SSH,
filesystem watchers, credentials, signatures, or active-memory adapters.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3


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


def _package(origin: str, destination: str, *, suffix: str = "001"):
    record_id = f"FIXTURE-{suffix}"
    grant_id = f"GRANT-{origin}-TO-{destination}-{suffix}"
    message_id = f"MSG-{origin}-TO-{destination}-{suffix}"
    record = {
        "origin_record_id": record_id,
        "record_kind": "MEMORY_ASSERTION",
        "data_class": "SYNTHETIC_TEST",
        "content_type": "text/plain; charset=utf-8",
        "content": f"Synthetic fixture {suffix}; no real memory.",
        "origin_source_type": "EXTERNAL_TESTIMONY",
        "origin_reported_status": "EXTERNAL_ASSERTION",
        "source_refs": [
            {
                "reference_id": f"SYNTHETIC-SOURCE-{suffix}",
                "reference_type": "SYNTHETIC",
            }
        ],
        "parent_refs": [],
    }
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
            "payload_digest": "sha256:" + hashlib.sha256(_canonical(record)).hexdigest(),
        },
        "authentication": {
            "status": "NOT_AUTHENTICATED",
            "method": "NONE",
            "key_reference": None,
            "signature": None,
        },
    }
    grant = {
        "grant_version": "ario.export-grant/0.1",
        "grant_id": grant_id,
        "grantor_node_id": origin,
        "grantee_node_id": destination,
        "purpose": "SYNTHETIC_NODE_PAIR_HANDOFF_TEST",
        "record_scope": {"mode": "EXACT_RECORD_IDS", "record_ids": [record_id]},
        "allowed_operations": ["RECEIVE_ONE_EXPORT"],
        "allow_onward_sharing": False,
        "max_payload_bytes": 12288,
        "issued_at": "2026-12-26T19:00:00Z",
        "expires_at": "2026-12-26T21:00:00Z",
        "revocation": {"status": "NOT_REVOKED", "future_exports_only": True},
        "authentication": {"status": "NOT_AUTHENTICATED", "method": "NONE"},
    }
    return _canonical(message), _canonical(grant), message_id, record_id


def _receive(database_path, receiver, package):
    message_bytes, grant_bytes, _, _ = package
    return store_offline_exchange(
        message_bytes,
        grant_bytes,
        database_path=database_path,
        receiver_node_id=receiver,
        validation_time=NOW,
    )


def test_node01_to_node02_synthetic_handoff_quarantines_only_at_receiver(tmp_path):
    node01_db = tmp_path / "node01" / "local.sqlite3"
    node02_db = tmp_path / "node02" / "local.sqlite3"
    package = _package("NODE_01_DESKTOP", "NODE_02_LAPTOP")

    result = _receive(node02_db, "NODE_02_LAPTOP", package)

    assert result["status"] == "QUARANTINED_UNTRUSTED"
    assert result["receipt"]["storage_status"] == "QUARANTINED_UNTRUSTED"
    assert result["receipt"]["source_authentication"] == "UNKNOWN"
    assert result["receipt"]["grant_authentication"] == "UNKNOWN"
    assert result["receipt"]["truth_authority"] == "NONE"
    assert result["receipt"]["admission_status"] == "NOT_ADMITTED"
    assert not node01_db.exists()

    stored = get_quarantine_record(node02_db, package[2])
    assert stored is not None
    assert stored["origin_node_id"] == "NODE_01_DESKTOP"
    assert stored["destination_node_id"] == "NODE_02_LAPTOP"
    assert stored["message_bytes"] == package[0]
    assert verify_receipt_chain(node02_db)["valid"] is True


def test_node02_to_node01_synthetic_handoff_is_symmetric(tmp_path):
    node01_db = tmp_path / "node01" / "local.sqlite3"
    node02_db = tmp_path / "node02" / "local.sqlite3"
    package = _package("NODE_02_LAPTOP", "NODE_01_DESKTOP", suffix="002")

    result = _receive(node01_db, "NODE_01_DESKTOP", package)

    assert result["status"] == "QUARANTINED_UNTRUSTED"
    node01_record = get_quarantine_record(node01_db, package[2])
    assert node01_record is not None
    assert node01_record["origin_node_id"] == "NODE_02_LAPTOP"
    assert node01_record["destination_node_id"] == "NODE_01_DESKTOP"
    assert not node02_db.exists()
    assert verify_receipt_chain(node01_db)["valid"] is True


def test_wrong_receiver_cannot_store_node01_to_node02_package(tmp_path):
    package = _package("NODE_01_DESKTOP", "NODE_02_LAPTOP", suffix="003")
    unexpected_receiver_db = tmp_path / "unexpected-receiver" / "local.sqlite3"

    result = _receive(unexpected_receiver_db, "UNRELATED_TEST_RECEIVER", package)

    assert result["status"] == "REJECTED"
    assert result["reason"] == "DESTINATION_NOT_AUTHORIZED"
    assert result["receipt"]["storage_status"] == "NOT_STORED"
    assert get_quarantine_record(unexpected_receiver_db, package[2]) is None
    assert len(list_quarantine_receipts(unexpected_receiver_db)) == 1


def test_exact_record_grant_does_not_allow_a_second_fixture_record(tmp_path):
    package = _package("NODE_01_DESKTOP", "NODE_02_LAPTOP", suffix="004")
    message = json.loads(package[0].decode("utf-8"))
    grant = json.loads(package[1].decode("utf-8"))
    message["record"]["origin_record_id"] = "FIXTURE-UNGRANTED"
    message["integrity"]["payload_digest"] = (
        "sha256:" + hashlib.sha256(_canonical(message["record"])).hexdigest()
    )
    result = _receive(
        tmp_path / "node02" / "local.sqlite3",
        "NODE_02_LAPTOP",
        (_canonical(message), _canonical(grant), package[2], package[3]),
    )
    assert result["status"] == "REJECTED"
    assert result["reason"] == "RECORD_NOT_IN_EXPORT_GRANT"
    assert get_quarantine_record(
        tmp_path / "node02" / "local.sqlite3", package[2]
    ) is None


def test_pair_simulation_keeps_two_receiver_databases_independent(tmp_path):
    node01_db = tmp_path / "node01" / "local.sqlite3"
    node02_db = tmp_path / "node02" / "local.sqlite3"
    package_for_node02 = _package(
        "NODE_01_DESKTOP", "NODE_02_LAPTOP", suffix="005A"
    )
    package_for_node01 = _package(
        "NODE_02_LAPTOP", "NODE_01_DESKTOP", suffix="005B"
    )

    _receive(node02_db, "NODE_02_LAPTOP", package_for_node02)
    _receive(node01_db, "NODE_01_DESKTOP", package_for_node01)

    node01_record = get_quarantine_record(node01_db, package_for_node01[2])
    node02_record = get_quarantine_record(node02_db, package_for_node02[2])
    assert node01_record is not None and node02_record is not None
    assert get_quarantine_record(node01_db, package_for_node02[2]) is None
    assert get_quarantine_record(node02_db, package_for_node01[2]) is None

    for database_path in (node01_db, node02_db):
        connection = sqlite3.connect(database_path)
        try:
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
        finally:
            connection.close()
        assert "quarantine_records" in tables
        assert "quarantine_receipts" in tables
        assert "active_memory" not in tables
        assert "cognitive_memory" not in tables
        assert "ledger" not in tables
        assert verify_receipt_chain(database_path)["valid"] is True


def test_pair_simulation_second_delivery_is_durable_duplicate(tmp_path):
    package = _package("NODE_01_DESKTOP", "NODE_02_LAPTOP", suffix="006")
    receiver_db = tmp_path / "node02" / "local.sqlite3"

    first = _receive(receiver_db, "NODE_02_LAPTOP", package)
    second = _receive(receiver_db, "NODE_02_LAPTOP", package)

    assert first["status"] == "QUARANTINED_UNTRUSTED"
    assert second["status"] == "DUPLICATE"
    assert second["receipt"]["storage_status"] == "NOT_STORED"
    assert len(list_quarantine_receipts(receiver_db, limit=20)) == 2
    assert verify_receipt_chain(receiver_db)["valid"] is True


def test_handoff_contract_is_explicitly_unauthenticated_and_not_transport(tmp_path):
    package = _package("NODE_01_DESKTOP", "NODE_02_LAPTOP", suffix="007")
    result = _receive(
        tmp_path / "node02" / "local.sqlite3",
        "NODE_02_LAPTOP",
        package,
    )

    assert result["status"] == "QUARANTINED_UNTRUSTED"
    assert result["receipt"]["source_authentication"] == "UNKNOWN"
    assert result["receipt"]["grant_authentication"] == "UNKNOWN"
    assert result["receipt"]["truth_authority"] == "NONE"
    assert result["receipt"]["admission_status"] == "NOT_ADMITTED"
    assert result["receipt"]["retrieval_status"] == "NOT_RETRIEVED"
    assert result["receipt"]["causal_use_status"] == "NOT_USED"
