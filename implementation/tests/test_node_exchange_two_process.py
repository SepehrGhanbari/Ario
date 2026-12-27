"""Subprocess tests for same-host, synthetic-only Node Exchange handoff.

These tests use two separately launched Python processes and one anonymous OS
pipe. They do not start Ario daemons, open network sockets, or import real data.
"""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import pytest

from helpers.node_exchange_process_worker import build_synthetic_package
from node_exchange_quarantine import (
    get_quarantine_record,
    list_quarantine_receipts,
    verify_receipt_chain,
)

IMPLEMENTATION_ROOT = Path(__file__).resolve().parents[1]
WORKER_PATH = Path(__file__).resolve().parent / "helpers" / "node_exchange_process_worker.py"
PROCESS_TIMEOUT_SECONDS = 8.0
CLEANUP_GRACE_SECONDS = 0.5
MAX_RESULT_BYTES = 8_192


class PairTimeout(TimeoutError):
    def __init__(
        self,
        *,
        sender_pid: int | None,
        receiver_pid: int | None,
        sender_returncode: int | None,
        receiver_returncode: int | None,
    ) -> None:
        super().__init__(
            "two-process synthetic exchange exceeded its bounded deadline"
        )
        self.sender_pid = sender_pid
        self.receiver_pid = receiver_pid
        self.sender_returncode = sender_returncode
        self.receiver_returncode = receiver_returncode


def _worker_env() -> dict[str, str]:
    allowed = {
        "PATH",
        "SYSTEMROOT",
        "WINDIR",
        "TEMP",
        "TMP",
        "USERPROFILE",
        "HOMEDRIVE",
        "HOMEPATH",
    }
    return {
        key: value
        for key, value in os.environ.items()
        if key.upper() in allowed
    }


def _tail(handle: Any, limit: int = 4_096) -> bytes:
    handle.flush()
    handle.seek(0, os.SEEK_END)
    size = handle.tell()
    handle.seek(max(0, size - limit), os.SEEK_SET)
    return handle.read(limit)


def _terminate_and_reap(
    processes: tuple[subprocess.Popen[Any] | None, ...]
) -> None:
    # Order matters on timeout: stop the receiver before closing the sender's
    # pipe writer, otherwise EOF could release a complete frame into storage.
    for process in processes:
        if process is None or process.poll() is not None:
            continue
        try:
            process.terminate()
        except OSError:
            pass
        try:
            process.wait(timeout=CLEANUP_GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            try:
                process.kill()
            except OSError:
                pass
            process.wait(timeout=2.0)


def _read_result(handle: Any) -> dict[str, Any]:
    handle.flush()
    handle.seek(0)
    raw = handle.read(MAX_RESULT_BYTES + 1)
    if len(raw) > MAX_RESULT_BYTES:
        raise AssertionError("receiver worker exceeded its bounded JSON result")
    if not raw.endswith(b"\n") or raw.count(b"\n") != 1:
        raise AssertionError(f"receiver worker did not emit exactly one JSON line: {raw!r}")
    value = json.loads(raw.decode("utf-8", errors="strict"))
    if type(value) is not dict:
        raise AssertionError("receiver result root must be an object")
    common = {"worker_version", "pid", "status", "reason"}
    if not common.issubset(value):
        raise AssertionError("receiver result is missing required fields")
    if value["worker_version"] != "0.1" or type(value["pid"]) is not int:
        raise AssertionError("receiver result version or PID is invalid")
    status = value["status"]
    if status in {"FRAME_REJECTED", "RECEIVER_CONFIGURATION_REJECTED"}:
        expected = common
    elif status in {"QUARANTINED_UNTRUSTED", "REJECTED", "DUPLICATE", "HOLD"}:
        expected = common | {
            "validator_status",
            "message_id",
            "storage_status",
            "admission_status",
            "retrieval_status",
            "causal_use_status",
            "source_authentication",
            "grant_authentication",
            "truth_authority",
        }
    else:
        raise AssertionError(f"unexpected receiver status: {status!r}")
    if set(value) != expected:
        raise AssertionError("receiver result has missing or unexpected fields")
    return value


def _run_pair(
    temp_root: Path,
    *,
    origin: str = "NODE_01_DESKTOP",
    destination: str = "NODE_02_LAPTOP",
    receiver_node: str = "NODE_02_LAPTOP",
    fixture_id: str = "P01",
    database_relative: str = "node02/local.sqlite3",
    sender_fault: str = "none",
    wire_case: str = "valid",
    receiver_hold_after_frame: bool = False,
    timeout: float = PROCESS_TIMEOUT_SECONDS,
    preserve_temp_root_argument: bool = False,
) -> tuple[dict[str, Any], dict[str, int]]:
    root = temp_root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    receiver_root = temp_root if preserve_temp_root_argument else root
    environment = _worker_env()
    python = str(Path(sys.executable).resolve())
    common = [python, "-I", str(WORKER_PATH)]
    receiver_command = common + [
        "receiver",
        "--receiver-node",
        receiver_node,
        "--temp-root",
        str(receiver_root),
        "--database-relative",
        database_relative,
    ]
    if receiver_hold_after_frame:
        receiver_command.append("--hold-after-frame")
    sender_command = common + [
        "sender",
        "--origin",
        origin,
        "--destination",
        destination,
        "--fixture-id",
        fixture_id,
        "--sender-fault",
        sender_fault,
        "--wire-case",
        wire_case,
    ]

    read_fd: int | None = None
    write_fd: int | None = None
    receiver: subprocess.Popen[Any] | None = None
    sender: subprocess.Popen[Any] | None = None
    with (
        tempfile.TemporaryFile(mode="w+b") as receiver_output,
        tempfile.TemporaryFile(mode="w+b") as receiver_error,
        tempfile.TemporaryFile(mode="w+b") as sender_error,
    ):
        try:
            read_fd, write_fd = os.pipe()
            receiver = subprocess.Popen(
                receiver_command,
                stdin=read_fd,
                stdout=receiver_output,
                stderr=receiver_error,
                cwd=str(IMPLEMENTATION_ROOT),
                env=environment,
                close_fds=True,
            )
            os.close(read_fd)
            read_fd = None

            # The parent still holds write_fd, so the receiver must remain
            # blocked awaiting a sender rather than interpreting premature EOF.
            if receiver.poll() is not None:
                raise AssertionError("receiver exited before sender launch")

            sender = subprocess.Popen(
                sender_command,
                stdin=subprocess.DEVNULL,
                stdout=write_fd,
                stderr=sender_error,
                cwd=str(IMPLEMENTATION_ROOT),
                env=environment,
                close_fds=True,
            )
            os.close(write_fd)
            write_fd = None

            if sender.pid == receiver.pid:
                raise AssertionError("sender and receiver must have distinct PIDs")

            deadline = time.monotonic() + timeout
            try:
                receiver.wait(timeout=max(0.01, deadline - time.monotonic()))
                sender.wait(timeout=max(0.01, deadline - time.monotonic()))
            except subprocess.TimeoutExpired as exc:
                _terminate_and_reap((receiver, sender))
                raise PairTimeout(
                    sender_pid=sender.pid,
                    receiver_pid=receiver.pid,
                    sender_returncode=sender.returncode,
                    receiver_returncode=receiver.returncode,
                ) from exc

            if sender.returncode != 0 or receiver.returncode != 0:
                raise AssertionError(
                    "worker process failed; "
                    f"sender={sender.returncode}, receiver={receiver.returncode}, "
                    f"sender_stderr={_tail(sender_error)!r}, "
                    f"receiver_stderr={_tail(receiver_error)!r}"
                )

            result = _read_result(receiver_output)
            evidence = {
                "sender_pid": sender.pid,
                "receiver_pid": receiver.pid,
                "sender_returncode": sender.returncode,
                "receiver_returncode": receiver.returncode,
            }
            assert evidence["sender_pid"] != evidence["receiver_pid"]
            assert evidence["sender_returncode"] == 0
            assert evidence["receiver_returncode"] == 0
            return result, evidence
        finally:
            for descriptor in (read_fd, write_fd):
                if descriptor is not None:
                    try:
                        os.close(descriptor)
                    except OSError:
                        pass
            _terminate_and_reap((sender, receiver))


def _database(root: Path, relative: str) -> Path:
    return root / Path(relative)


def _create_symlink_or_skip_on_windows(
    link: Path,
    target: Path,
    *,
    target_is_directory: bool,
    scenario: str,
) -> None:
    try:
        link.symlink_to(target, target_is_directory=target_is_directory)
    except (OSError, NotImplementedError) as exc:
        winerror = getattr(exc, "winerror", None)
        if os.name == "nt" and (
            isinstance(exc, (PermissionError, NotImplementedError))
            or winerror in {5, 50, 1314}
        ):
            pytest.skip(
                f"Windows host policy/privilege does not permit {scenario} "
                f"symlink creation: {exc!r}"
            )
        raise


def _assert_symlink_configuration_rejected(
    result: dict[str, Any],
    evidence: dict[str, int],
    *,
    reason: str,
) -> None:
    assert result["status"] == "RECEIVER_CONFIGURATION_REJECTED"
    assert result["reason"] == reason
    assert result["pid"] == evidence["receiver_pid"]
    # _run_pair waits for both children; these zero return codes are evidence
    # that both processes exited and were reaped after the rejection.
    assert evidence["sender_pid"] != evidence["receiver_pid"]
    assert evidence["sender_returncode"] == 0
    assert evidence["receiver_returncode"] == 0


def _assert_no_quarantine_database(database_path: Path) -> None:
    assert not database_path.exists()


def _assert_only_quarantine_tables(database_path: Path) -> None:
    with sqlite3.connect(database_path) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
    assert tables == {"quarantine_records", "quarantine_receipts"}


def _assert_untrusted_quarantine(result: dict[str, Any]) -> None:
    assert result["status"] == "QUARANTINED_UNTRUSTED"
    assert result["storage_status"] == "QUARANTINED_UNTRUSTED"
    assert result["admission_status"] == "NOT_ADMITTED"
    assert result["retrieval_status"] == "NOT_RETRIEVED"
    assert result["causal_use_status"] == "NOT_USED"
    assert result["source_authentication"] == "UNKNOWN"
    assert result["grant_authentication"] == "UNKNOWN"
    assert result["truth_authority"] == "NONE"


def test_node01_to_node02_runs_in_two_processes_and_quarantines_exact_bytes(tmp_path):
    relative = "node02/local.sqlite3"
    result, evidence = _run_pair(tmp_path, fixture_id="P01", database_relative=relative)
    expected_message, expected_grant, expected_id = build_synthetic_package(
        "NODE_01_DESKTOP", "NODE_02_LAPTOP", "P01"
    )

    _assert_untrusted_quarantine(result)
    assert result["message_id"] == expected_id
    assert evidence["sender_pid"] != evidence["receiver_pid"]

    stored = get_quarantine_record(_database(tmp_path, relative), expected_id)
    assert stored is not None
    assert stored["message_bytes"] == expected_message
    assert stored["grant_bytes"] == expected_grant
    _assert_only_quarantine_tables(_database(tmp_path, relative))
    assert result["pid"] == evidence["receiver_pid"]
    assert verify_receipt_chain(_database(tmp_path, relative))["valid"] is True


def test_node02_to_node01_is_symmetric_and_uses_receiver_local_state(tmp_path):
    node01_relative = "node01/local.sqlite3"
    node02_relative = "node02/local.sqlite3"

    result, _ = _run_pair(
        tmp_path,
        origin="NODE_02_LAPTOP",
        destination="NODE_01_DESKTOP",
        receiver_node="NODE_01_DESKTOP",
        fixture_id="P02",
        database_relative=node01_relative,
    )
    expected_message, expected_grant, expected_id = build_synthetic_package(
        "NODE_02_LAPTOP", "NODE_01_DESKTOP", "P02"
    )
    _assert_untrusted_quarantine(result)
    assert get_quarantine_record(_database(tmp_path, node01_relative), expected_id)["message_bytes"] == expected_message
    assert not _database(tmp_path, node02_relative).exists()
    assert verify_receipt_chain(_database(tmp_path, node01_relative))["valid"] is True


def test_wrong_receiver_label_is_rejected_without_quarantine(tmp_path):
    relative = "wrong-receiver/local.sqlite3"
    result, _ = _run_pair(
        tmp_path,
        receiver_node="UNRELATED_TEST_RECEIVER",
        fixture_id="P03",
        database_relative=relative,
    )
    assert result["status"] == "REJECTED"
    assert result["reason"] == "DESTINATION_NOT_AUTHORIZED"
    assert result["storage_status"] == "NOT_STORED"
    assert get_quarantine_record(_database(tmp_path, relative), "MSG-NODE_01_DESKTOP-TO-NODE_02_LAPTOP-P03") is None
    assert len(list_quarantine_receipts(_database(tmp_path, relative))) == 1
    assert result["storage_status"] == "NOT_STORED"
    assert result["source_authentication"] == "UNKNOWN"
    assert result["grant_authentication"] == "UNKNOWN"
    assert result["truth_authority"] == "NONE"
    assert verify_receipt_chain(_database(tmp_path, relative))["valid"] is True


def test_out_of_scope_record_is_rejected_without_quarantine(tmp_path):
    relative = "out-of-scope/local.sqlite3"
    result, _ = _run_pair(
        tmp_path,
        fixture_id="P04",
        database_relative=relative,
        sender_fault="out_of_scope",
    )
    assert result["status"] == "REJECTED"
    assert result["reason"] == "RECORD_NOT_IN_EXPORT_GRANT"
    assert get_quarantine_record(
        _database(tmp_path, relative), "MSG-NODE_01_DESKTOP-TO-NODE_02_LAPTOP-P04"
    ) is None
    assert len(list_quarantine_receipts(_database(tmp_path, relative))) == 1
    assert result["storage_status"] == "NOT_STORED"
    assert result["source_authentication"] == "UNKNOWN"
    assert result["grant_authentication"] == "UNKNOWN"
    assert result["truth_authority"] == "NONE"
    assert verify_receipt_chain(_database(tmp_path, relative))["valid"] is True


def test_duplicate_is_detected_after_receiver_process_restart(tmp_path):
    relative = "node02/local.sqlite3"
    first, first_evidence = _run_pair(
        tmp_path, fixture_id="P05", database_relative=relative
    )
    second, second_evidence = _run_pair(
        tmp_path, fixture_id="P05", database_relative=relative
    )
    _, _, expected_id = build_synthetic_package(
        "NODE_01_DESKTOP", "NODE_02_LAPTOP", "P05"
    )

    _assert_untrusted_quarantine(first)
    assert second["status"] == "DUPLICATE"
    assert second["storage_status"] == "NOT_STORED"
    assert second["admission_status"] == "NOT_ADMITTED"
    assert second["retrieval_status"] == "NOT_RETRIEVED"
    assert second["causal_use_status"] == "NOT_USED"
    assert second["source_authentication"] == "UNKNOWN"
    assert second["grant_authentication"] == "UNKNOWN"
    assert second["truth_authority"] == "NONE"
    assert first_evidence["receiver_pid"] != second_evidence["receiver_pid"]
    assert get_quarantine_record(_database(tmp_path, relative), expected_id) is not None
    assert len(list_quarantine_receipts(_database(tmp_path, relative), limit=20)) == 2
    assert verify_receipt_chain(_database(tmp_path, relative))["valid"] is True


def test_message_id_collision_is_held_after_receiver_process_restart(tmp_path):
    relative = "node02/local.sqlite3"
    first, _ = _run_pair(tmp_path, fixture_id="P06", database_relative=relative)
    second, second_evidence = _run_pair(
        tmp_path,
        fixture_id="P06",
        database_relative=relative,
        sender_fault="altered_metadata",
    )
    _, _, expected_id = build_synthetic_package(
        "NODE_01_DESKTOP", "NODE_02_LAPTOP", "P06"
    )

    _assert_untrusted_quarantine(first)
    assert second["status"] == "HOLD"
    assert second["reason"] == "HOLD_MESSAGE_ID_COLLISION"
    assert second["storage_status"] == "NOT_STORED"
    assert second["admission_status"] == "NOT_ADMITTED"
    assert second["retrieval_status"] == "NOT_RETRIEVED"
    assert second["causal_use_status"] == "NOT_USED"
    assert second["source_authentication"] == "UNKNOWN"
    assert second["grant_authentication"] == "UNKNOWN"
    assert second["truth_authority"] == "NONE"
    assert get_quarantine_record(_database(tmp_path, relative), expected_id) is not None
    assert len(list_quarantine_receipts(_database(tmp_path, relative), limit=20)) == 2
    assert verify_receipt_chain(_database(tmp_path, relative))["valid"] is True
    assert second_evidence["receiver_returncode"] == 0


@pytest.mark.parametrize(
    ("wire_case", "expected_reason"),
    [
        ("truncated_prefix", "FRAME_LENGTH_PREFIX_TRUNCATED_OR_MISSING"),
        ("truncated_body", "FRAME_BODY_TRUNCATED"),
        ("oversized", "FRAME_LENGTH_OUT_OF_BOUNDS"),
        ("invalid_base64", "FRAME_BASE64_INVALID"),
        ("duplicate_key", "FRAME_DUPLICATE_JSON_KEY"),
        ("trailing_bytes", "FRAME_TRAILING_BYTES"),
        ("invalid_utf8", "FRAME_INVALID_UTF8"),
        ("no_frame", "FRAME_LENGTH_PREFIX_TRUNCATED_OR_MISSING"),
    ],
)
def test_malformed_frames_are_rejected_before_quarantine(
    tmp_path, wire_case: str, expected_reason: str
):
    relative = "malformed/local.sqlite3"
    result, evidence = _run_pair(
        tmp_path,
        fixture_id=f"MALFORMED-{wire_case}",
        database_relative=relative,
        wire_case=wire_case,
    )
    assert evidence["sender_returncode"] == 0
    assert result["pid"] == evidence["receiver_pid"]
    assert result["status"] == "FRAME_REJECTED"
    assert result["reason"] == expected_reason
    assert not _database(tmp_path, relative).exists()


def test_receiver_rejects_database_path_traversal(tmp_path):
    relative = f"../{tmp_path.name}-escaped.sqlite3"
    escaped_path = tmp_path.parent / f"{tmp_path.name}-escaped.sqlite3"
    result, _ = _run_pair(
        tmp_path,
        fixture_id="PATH-ESCAPE",
        database_relative=relative,
    )
    assert result["status"] == "RECEIVER_CONFIGURATION_REJECTED"
    assert result["reason"] == "DATABASE_PATH_TRAVERSAL_REJECTED"
    assert not escaped_path.exists()


def test_receiver_rejects_symlinked_quarantine_root_in_subprocess(tmp_path):
    real_root = tmp_path / "real-quarantine-root"
    real_root.mkdir()
    supplied_root = tmp_path / "quarantine-root-link"
    _create_symlink_or_skip_on_windows(
        supplied_root,
        real_root,
        target_is_directory=True,
        scenario="quarantine-root",
    )

    relative = "node02/local.sqlite3"
    result, evidence = _run_pair(
        supplied_root,
        fixture_id="SYMLINK-ROOT",
        database_relative=relative,
        preserve_temp_root_argument=True,
    )

    _assert_symlink_configuration_rejected(
        result, evidence, reason="TEMP_ROOT_INVALID"
    )
    _assert_no_quarantine_database(_database(real_root, relative))


def test_receiver_rejects_intermediate_directory_symlink_in_subprocess(tmp_path):
    intended_root = tmp_path / "intended-root"
    intended_root.mkdir()
    outside_directory = tmp_path / "outside-directory"
    outside_directory.mkdir()
    _create_symlink_or_skip_on_windows(
        intended_root / "node02",
        outside_directory,
        target_is_directory=True,
        scenario="intermediate-directory",
    )

    relative = "node02/local.sqlite3"
    result, evidence = _run_pair(
        intended_root,
        fixture_id="SYMLINK-DIRECTORY",
        database_relative=relative,
    )

    _assert_symlink_configuration_rejected(
        result, evidence, reason="DATABASE_PATH_SYMLINK_REJECTED"
    )
    _assert_no_quarantine_database(outside_directory / "local.sqlite3")


def test_receiver_rejects_database_file_symlink_without_modifying_target(tmp_path):
    intended_root = tmp_path / "intended-root"
    database_directory = intended_root / "node02"
    database_directory.mkdir(parents=True)
    outside_database = tmp_path / "outside-target.sqlite3"
    with sqlite3.connect(outside_database) as connection:
        connection.execute("CREATE TABLE sentinel (value TEXT NOT NULL)")
        connection.execute("INSERT INTO sentinel(value) VALUES (?)", ("unchanged",))
    original_database_bytes = outside_database.read_bytes()

    _create_symlink_or_skip_on_windows(
        database_directory / "local.sqlite3",
        outside_database,
        target_is_directory=False,
        scenario="database-file",
    )

    relative = "node02/local.sqlite3"
    result, evidence = _run_pair(
        intended_root,
        fixture_id="SYMLINK-DATABASE",
        database_relative=relative,
    )

    _assert_symlink_configuration_rejected(
        result, evidence, reason="DATABASE_PATH_SYMLINK_REJECTED"
    )
    assert outside_database.read_bytes() == original_database_bytes
    with sqlite3.connect(outside_database.as_uri() + "?mode=ro", uri=True) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert tables == {"sentinel"}
        assert connection.execute("SELECT value FROM sentinel").fetchone() == (
            "unchanged",
        )
        assert "quarantine_receipts" not in tables
        assert "quarantine_records" not in tables


def test_timeout_terminates_and_reaps_both_workers(tmp_path):
    with pytest.raises(PairTimeout) as caught:
        _run_pair(
            tmp_path,
            fixture_id="P10",
            database_relative="timeout/local.sqlite3",
            receiver_hold_after_frame=True,
            timeout=4.0,
        )

    error = caught.value
    assert error.sender_pid is not None
    assert error.receiver_pid is not None
    assert error.sender_pid != error.receiver_pid
    assert error.sender_returncode == 0
    assert error.receiver_returncode is not None
    assert not _database(tmp_path, "timeout/local.sqlite3").exists()
