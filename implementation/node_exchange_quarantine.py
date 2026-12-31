"""Persistent local quarantine adapter for synthetic-only Node Exchange packages.

This module adds a local SQLite inbox and durable receipts around the offline
validator. It does not provide transport, peer authentication, trust admission,
or integration with Ario's active memory or ledger.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any

from node_exchange_validator import validate_offline_exchange

_SCHEMA_VERSION = 1
_RECEIPT_VERSION = "ario.quarantine-receipt/0.1"
_MAX_RECEIPT_LIST = 500


class QuarantineStorageError(RuntimeError):
    """The local quarantine transaction could not be committed."""


def _canonical_json(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8", errors="strict")


def _sha256(raw: bytes | None) -> str | None:
    if raw is None:
        return None
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def _database_path(value: str | Path) -> Path:
    path = Path(value).expanduser()
    if str(path) == ":memory:":
        raise ValueError("a file-backed database is required for durable receipts")
    if path.is_symlink():
        raise ValueError("refusing a symbolic-link quarantine database")
    if path.exists() and not path.is_file():
        raise ValueError("quarantine database path must be a regular file")
    if path.parent.is_symlink():
        raise ValueError("refusing a symbolic-link quarantine directory")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _initialize_schema(connection: sqlite3.Connection) -> None:
    version = connection.execute("PRAGMA user_version").fetchone()[0]
    if version == 0:
        existing = connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
        if existing:
            raise QuarantineStorageError(
                "unversioned database already contains application tables"
            )
        statements = (
            """
            CREATE TABLE quarantine_records (
                quarantine_id TEXT NOT NULL UNIQUE,
                message_id TEXT NOT NULL PRIMARY KEY,
                message_digest TEXT NOT NULL,
                payload_digest TEXT NOT NULL,
                origin_node_id TEXT NOT NULL,
                destination_node_id TEXT NOT NULL,
                origin_record_id TEXT NOT NULL,
                record_kind TEXT NOT NULL,
                data_class TEXT NOT NULL CHECK(data_class = 'SYNTHETIC_TEST'),
                message_bytes BLOB NOT NULL,
                grant_bytes BLOB NOT NULL,
                validation_time TEXT NOT NULL,
                import_epistemic_status TEXT NOT NULL,
                storage_status TEXT NOT NULL
                    CHECK(storage_status = 'QUARANTINED_UNTRUSTED'),
                admission_status TEXT NOT NULL CHECK(admission_status = 'NOT_ADMITTED'),
                retrieval_status TEXT NOT NULL CHECK(retrieval_status = 'NOT_RETRIEVED'),
                causal_use_status TEXT NOT NULL CHECK(causal_use_status = 'NOT_USED'),
                source_authentication TEXT NOT NULL
                    CHECK(source_authentication = 'UNKNOWN'),
                grant_authentication TEXT NOT NULL
                    CHECK(grant_authentication = 'UNKNOWN'),
                truth_authority TEXT NOT NULL CHECK(truth_authority = 'NONE')
            )
            """,
            """
            CREATE TABLE quarantine_receipts (
                receipt_seq INTEGER PRIMARY KEY,
                receipt_id TEXT NOT NULL UNIQUE,
                receipt_version TEXT NOT NULL,
                validation_time TEXT NOT NULL,
                receiver_node_id TEXT NOT NULL,
                validator_status TEXT NOT NULL,
                validator_reason TEXT,
                message_id TEXT,
                message_digest TEXT,
                payload_digest TEXT,
                raw_message_sha256 TEXT NOT NULL,
                raw_grant_sha256 TEXT,
                storage_status TEXT NOT NULL,
                import_epistemic_status TEXT,
                source_authentication TEXT NOT NULL,
                grant_authentication TEXT NOT NULL,
                truth_authority TEXT NOT NULL,
                quarantine_id TEXT,
                admission_status TEXT NOT NULL CHECK(admission_status = 'NOT_ADMITTED'),
                retrieval_status TEXT NOT NULL CHECK(retrieval_status = 'NOT_RETRIEVED'),
                causal_use_status TEXT NOT NULL CHECK(causal_use_status = 'NOT_USED'),
                previous_receipt_hash TEXT NOT NULL,
                receipt_hash TEXT NOT NULL
            )
            """,
            """
            CREATE TRIGGER quarantine_records_no_update
            BEFORE UPDATE ON quarantine_records
            BEGIN SELECT RAISE(ABORT, 'quarantine records are append-only'); END
            """,
            """
            CREATE TRIGGER quarantine_records_no_delete
            BEFORE DELETE ON quarantine_records
            BEGIN SELECT RAISE(ABORT, 'quarantine records are append-only'); END
            """,
            """
            CREATE TRIGGER quarantine_receipts_no_update
            BEFORE UPDATE ON quarantine_receipts
            BEGIN SELECT RAISE(ABORT, 'quarantine receipts are append-only'); END
            """,
            """
            CREATE TRIGGER quarantine_receipts_no_delete
            BEFORE DELETE ON quarantine_receipts
            BEGIN SELECT RAISE(ABORT, 'quarantine receipts are append-only'); END
            """,
        )
        for statement in statements:
            connection.execute(statement)
        connection.execute(f"PRAGMA user_version = {_SCHEMA_VERSION}")
        return

    if version != _SCHEMA_VERSION:
        raise QuarantineStorageError(
            f"unsupported quarantine database schema version: {version}"
        )

    expected = {
        ("table", "quarantine_records"),
        ("table", "quarantine_receipts"),
        ("trigger", "quarantine_records_no_update"),
        ("trigger", "quarantine_records_no_delete"),
        ("trigger", "quarantine_receipts_no_update"),
        ("trigger", "quarantine_receipts_no_delete"),
    }
    actual = {
        (row[0], row[1])
        for row in connection.execute(
            "SELECT type, name FROM sqlite_master "
            "WHERE type IN ('table', 'trigger')"
        ).fetchall()
    }
    if not expected.issubset(actual):
        raise QuarantineStorageError("quarantine database schema is incomplete")


def _receipt_body(
    *,
    receipt_seq: int,
    receipt_id: str,
    validation_time: str,
    receiver_node_id: str,
    validator_status: str,
    validator_reason: str | None,
    message_id: str | None,
    message_digest: str | None,
    payload_digest: str | None,
    raw_message_sha256: str,
    raw_grant_sha256: str | None,
    storage_status: str,
    import_epistemic_status: str | None,
    source_authentication: str,
    grant_authentication: str,
    truth_authority: str,
    quarantine_id: str | None,
    previous_receipt_hash: str,
) -> dict[str, Any]:
    return {
        "receipt_seq": receipt_seq,
        "receipt_id": receipt_id,
        "receipt_version": _RECEIPT_VERSION,
        "validation_time": validation_time,
        "receiver_node_id": receiver_node_id,
        "validator_status": validator_status,
        "validator_reason": validator_reason,
        "message_id": message_id,
        "message_digest": message_digest,
        "payload_digest": payload_digest,
        "raw_message_sha256": raw_message_sha256,
        "raw_grant_sha256": raw_grant_sha256,
        "storage_status": storage_status,
        "import_epistemic_status": import_epistemic_status,
        "source_authentication": source_authentication,
        "grant_authentication": grant_authentication,
        "truth_authority": truth_authority,
        "quarantine_id": quarantine_id,
        "admission_status": "NOT_ADMITTED",
        "retrieval_status": "NOT_RETRIEVED",
        "causal_use_status": "NOT_USED",
        "previous_receipt_hash": previous_receipt_hash,
    }


def _append_receipt(
    connection: sqlite3.Connection,
    *,
    validation_time: str,
    receiver_node_id: str,
    result: dict[str, Any],
    raw_message_sha256: str,
    raw_grant_sha256: str | None,
    storage_status: str,
    quarantine_id: str | None,
) -> dict[str, Any]:
    previous = connection.execute(
        "SELECT receipt_seq, receipt_hash FROM quarantine_receipts "
        "ORDER BY receipt_seq DESC LIMIT 1"
    ).fetchone()
    receipt_seq = (previous["receipt_seq"] + 1) if previous else 1
    previous_hash = previous["receipt_hash"] if previous else ""
    inner_receipt = result.get("receipt") or {}
    receipt_id = f"R-{receipt_seq:012d}"
    body = _receipt_body(
        receipt_seq=receipt_seq,
        receipt_id=receipt_id,
        validation_time=validation_time,
        receiver_node_id=receiver_node_id,
        validator_status=result["status"],
        validator_reason=result.get("reason"),
        message_id=result.get("message_id"),
        message_digest=result.get("message_digest"),
        payload_digest=result.get("payload_digest"),
        raw_message_sha256=raw_message_sha256,
        raw_grant_sha256=raw_grant_sha256,
        storage_status=storage_status,
        import_epistemic_status=inner_receipt.get("import_epistemic_status"),
        source_authentication=result.get("source_authentication", "UNKNOWN"),
        grant_authentication=result.get("grant_authentication", "UNKNOWN"),
        truth_authority=result.get("truth_authority", "NONE"),
        quarantine_id=quarantine_id,
        previous_receipt_hash=previous_hash,
    )
    receipt_hash = hashlib.sha256(_canonical_json(body)).hexdigest()
    columns = tuple(body.keys()) + ("receipt_hash",)
    placeholders = ", ".join("?" for _ in columns)
    values = tuple(body[name] for name in body) + (receipt_hash,)
    connection.execute(
        f"INSERT INTO quarantine_receipts ({', '.join(columns)}) "
        f"VALUES ({placeholders})",
        values,
    )
    return {**body, "receipt_hash": receipt_hash}


def store_offline_exchange(
    message_bytes: bytes,
    grant_bytes: bytes | None,
    *,
    database_path: str | Path,
    receiver_node_id: str,
    validation_time: str,
) -> dict[str, Any]:
    """Validate and persist one synthetic-only package in local quarantine.

    A successful return means the envelope and grant were structurally accepted
    by the offline validator and the bytes plus a durable receipt were committed
    to this local database. It does not mean the peer or grant was authenticated,
    or that the record was admitted to active memory, retrieved, or used.
    """
    if type(message_bytes) is not bytes:
        raise TypeError("message_bytes must be bytes")
    if grant_bytes is not None and type(grant_bytes) is not bytes:
        raise TypeError("grant_bytes must be bytes or None")
    if type(validation_time) is not str:
        raise TypeError("validation_time must be a string")

    path = _database_path(database_path)
    raw_message_sha256 = _sha256(message_bytes)
    raw_grant_sha256 = _sha256(grant_bytes)
    connection: sqlite3.Connection | None = None
    try:
        connection = sqlite3.connect(str(path), timeout=10, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA synchronous = FULL")
        connection.execute("BEGIN IMMEDIATE")
        _initialize_schema(connection)

        result = validate_offline_exchange(
            message_bytes,
            grant_bytes,
            receiver_node_id=receiver_node_id,
            validation_time=validation_time,
        )

        if result["status"] == "VALIDATED_FOR_QUARANTINE":
            existing = connection.execute(
                "SELECT message_digest FROM quarantine_records WHERE message_id = ?",
                (result["message_id"],),
            ).fetchone()
            if existing is not None:
                result = validate_offline_exchange(
                    message_bytes,
                    grant_bytes,
                    receiver_node_id=receiver_node_id,
                    validation_time=validation_time,
                    seen_message_digests={
                        result["message_id"]: existing["message_digest"]
                    },
                )

        quarantine_id: str | None = None
        storage_status = "NOT_STORED"
        if result["status"] == "VALIDATED_FOR_QUARANTINE":
            envelope = json.loads(message_bytes.decode("utf-8"))
            record = envelope["record"]
            quarantine_id = "Q-" + hashlib.sha256(
                (result["message_id"] + "\n" + result["message_digest"]).encode("utf-8")
            ).hexdigest()[:24]
            inner_receipt = result["receipt"]
            connection.execute(
                """
                INSERT INTO quarantine_records (
                    quarantine_id, message_id, message_digest, payload_digest,
                    origin_node_id, destination_node_id, origin_record_id,
                    record_kind, data_class, message_bytes, grant_bytes,
                    validation_time, import_epistemic_status, storage_status,
                    admission_status, retrieval_status, causal_use_status,
                    source_authentication, grant_authentication, truth_authority
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    quarantine_id,
                    result["message_id"],
                    result["message_digest"],
                    result["payload_digest"],
                    envelope["origin"]["node_id"],
                    envelope["destination"]["node_id"],
                    record["origin_record_id"],
                    record["record_kind"],
                    record["data_class"],
                    message_bytes,
                    grant_bytes,
                    validation_time,
                    inner_receipt["import_epistemic_status"],
                    "QUARANTINED_UNTRUSTED",
                    "NOT_ADMITTED",
                    "NOT_RETRIEVED",
                    "NOT_USED",
                    inner_receipt["source_authentication"],
                    inner_receipt["grant_authentication"],
                    inner_receipt["truth_authority"],
                ),
            )
            storage_status = "QUARANTINED_UNTRUSTED"

        receipt = _append_receipt(
            connection,
            validation_time=validation_time,
            receiver_node_id=receiver_node_id,
            result=result,
            raw_message_sha256=raw_message_sha256,
            raw_grant_sha256=raw_grant_sha256,
            storage_status=storage_status,
            quarantine_id=quarantine_id,
        )
        connection.execute("COMMIT")

        return {
            "status": (
                "QUARANTINED_UNTRUSTED"
                if storage_status == "QUARANTINED_UNTRUSTED"
                else result["status"]
            ),
            "reason": result.get("reason"),
            "quarantine_id": quarantine_id,
            "validator_status": result["status"],
            "receipt": receipt,
        }
    except (sqlite3.Error, OSError, QuarantineStorageError) as exc:
        if connection is not None:
            try:
                connection.execute("ROLLBACK")
            except sqlite3.Error:
                pass
        raise QuarantineStorageError(
            f"local quarantine transaction failed: {type(exc).__name__}"
        ) from exc
    finally:
        if connection is not None:
            connection.close()


def get_quarantine_record(
    database_path: str | Path, message_id: str
) -> dict[str, Any] | None:
    """Return one quarantined synthetic package; never imports it into memory."""
    path = Path(database_path).expanduser()
    if path.is_symlink() or not path.is_file():
        raise FileNotFoundError("quarantine database does not exist as a regular file")
    connection = sqlite3.connect(str(path))
    connection.row_factory = sqlite3.Row
    try:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version != _SCHEMA_VERSION:
            raise QuarantineStorageError("unsupported quarantine database schema")
        row = connection.execute(
            "SELECT * FROM quarantine_records WHERE message_id = ?", (message_id,)
        ).fetchone()
        return dict(row) if row is not None else None
    finally:
        connection.close()


def list_quarantine_receipts(
    database_path: str | Path, *, limit: int = 100
) -> list[dict[str, Any]]:
    """List newest durable receipts, with a bounded result size."""
    if type(limit) is not int or not 1 <= limit <= _MAX_RECEIPT_LIST:
        raise ValueError(f"limit must be an integer from 1 to {_MAX_RECEIPT_LIST}")
    path = Path(database_path).expanduser()
    if path.is_symlink() or not path.is_file():
        raise FileNotFoundError("quarantine database does not exist as a regular file")
    connection = sqlite3.connect(str(path))
    connection.row_factory = sqlite3.Row
    try:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version != _SCHEMA_VERSION:
            raise QuarantineStorageError("unsupported quarantine database schema")
        rows = connection.execute(
            "SELECT * FROM quarantine_receipts ORDER BY receipt_seq DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def verify_receipt_chain(database_path: str | Path) -> dict[str, Any]:
    """Check receipt order and hash linkage; this is not authenticated tamper proofing."""
    path = Path(database_path).expanduser()
    if path.is_symlink() or not path.is_file():
        raise FileNotFoundError("quarantine database does not exist as a regular file")
    connection = sqlite3.connect(str(path))
    connection.row_factory = sqlite3.Row
    try:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version != _SCHEMA_VERSION:
            raise QuarantineStorageError("unsupported quarantine database schema")
        rows = connection.execute(
            "SELECT * FROM quarantine_receipts ORDER BY receipt_seq ASC"
        ).fetchall()
        previous_hash = ""
        expected_seq = 1
        for row in rows:
            body = {
                key: row[key]
                for key in row.keys()
                if key != "receipt_hash"
            }
            if row["receipt_seq"] != expected_seq:
                return {
                    "valid": False,
                    "receipts_checked": expected_seq - 1,
                    "failed_sequence": row["receipt_seq"],
                    "reason": "RECEIPT_SEQUENCE_GAP",
                }
            if row["previous_receipt_hash"] != previous_hash:
                return {
                    "valid": False,
                    "receipts_checked": expected_seq - 1,
                    "failed_sequence": row["receipt_seq"],
                    "reason": "PREVIOUS_HASH_MISMATCH",
                }
            if row["quarantine_id"] is not None:
                stored = connection.execute(
                    "SELECT * FROM quarantine_records WHERE quarantine_id = ?",
                    (row["quarantine_id"],),
                ).fetchone()
                if stored is None:
                    return {
                        "valid": False,
                        "receipts_checked": expected_seq - 1,
                        "failed_sequence": row["receipt_seq"],
                        "reason": "QUARANTINE_RECORD_MISSING",
                    }
                if (
                    _sha256(stored["message_bytes"]) != row["raw_message_sha256"]
                    or _sha256(stored["grant_bytes"]) != row["raw_grant_sha256"]
                ):
                    return {
                        "valid": False,
                        "receipts_checked": expected_seq - 1,
                        "failed_sequence": row["receipt_seq"],
                        "reason": "QUARANTINE_PAYLOAD_HASH_MISMATCH",
                    }
                if (
                    stored["message_id"] != row["message_id"]
                    or stored["message_digest"] != row["message_digest"]
                    or stored["payload_digest"] != row["payload_digest"]
                    or stored["quarantine_id"] != row["quarantine_id"]
                    or stored["storage_status"] != "QUARANTINED_UNTRUSTED"
                ):
                    return {
                        "valid": False,
                        "receipts_checked": expected_seq - 1,
                        "failed_sequence": row["receipt_seq"],
                        "reason": "QUARANTINE_RECORD_METADATA_MISMATCH",
                    }
            expected_hash = hashlib.sha256(_canonical_json(body)).hexdigest()
            if row["receipt_hash"] != expected_hash:
                return {
                    "valid": False,
                    "receipts_checked": expected_seq - 1,
                    "failed_sequence": row["receipt_seq"],
                    "reason": "RECEIPT_HASH_MISMATCH",
                }
            previous_hash = row["receipt_hash"]
            expected_seq += 1
        orphan = connection.execute(
            """
            SELECT q.quarantine_id
            FROM quarantine_records AS q
            LEFT JOIN quarantine_receipts AS r
              ON r.quarantine_id = q.quarantine_id
            WHERE r.receipt_id IS NULL
            LIMIT 1
            """
        ).fetchone()
        if orphan is not None:
            return {
                "valid": False,
                "receipts_checked": len(rows),
                "reason": "QUARANTINE_RECORD_WITHOUT_RECEIPT",
            }
        return {
            "valid": True,
            "receipts_checked": len(rows),
            "head_hash": previous_hash,
            "tamper_resistance": "HASH_CHAIN_ONLY_NOT_AUTHENTICATED",
        }
    finally:
        connection.close()
