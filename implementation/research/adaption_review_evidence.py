"""Append-only local review receipts and fakeable publication verification."""
from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from research.reviewer_provider import canonical_json_bytes, sha256_bytes, utc_now


class EvidenceError(RuntimeError):
    pass


@dataclass(frozen=True)
class ArtifactReceipt:
    path: str
    byte_length: int
    sha256: str


@dataclass(frozen=True)
class PublicationReceipt:
    object_id: str
    byte_length: int
    sha256: str


@dataclass(frozen=True)
class VerificationResult:
    verified: bool
    reason: str


class Publisher(Protocol):
    def put(self, object_id: str, data: bytes) -> PublicationReceipt: ...
    def get(self, object_id: str) -> bytes: ...


class ReviewEvidence:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _safe_id(review_id: str) -> str:
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,128}", review_id):
            raise ValueError("unsafe review ID")
        return review_id

    def append_event(self, review_id: str, event: str, data: dict[str, Any]) -> bool:
        rid = self._safe_id(review_id)
        path = self.root / f"{rid}.events.jsonl"
        if event == "SEND_INTENT_DURABLE":
            # Exclusive marker is the local at-most-once barrier. If the
            # process crashes after creating it but before appending the event,
            # recovery still refuses a second send.
            marker = self.root / f"{rid}.send-intent"
            try:
                marker_fd = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            except FileExistsError:
                return False
            with os.fdopen(marker_fd, "wb") as marker_stream:
                marker_stream.write(canonical_json_bytes(data))
                marker_stream.flush()
                os.fsync(marker_stream.fileno())
        record = {"review_id": rid, "event": event, "at_utc": utc_now(), "data": data}
        encoded = canonical_json_bytes(record) + b"\n"
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "ab") as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        return True

    def persist_raw_response(self, review_id: str, raw: bytes) -> ArtifactReceipt:
        rid = self._safe_id(review_id)
        if not isinstance(raw, bytes):
            raise TypeError("raw response must be bytes")
        target = self.root / f"{rid}.response.bin"
        fd, temporary_name = tempfile.mkstemp(
            prefix=f".{rid}.", suffix=".tmp", dir=self.root
        )
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            # Atomic no-overwrite commit: an existing response is immutable.
            # A hard link in the same directory publishes the completed temp file
            # atomically and fails if another response already owns this review ID.
            os.link(temporary_name, target)
            os.unlink(temporary_name)
            try:
                directory_fd = os.open(self.root, os.O_RDONLY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
            except OSError:
                pass
        except Exception:
            try:
                os.unlink(temporary_name)
            except OSError:
                pass
            raise
        return ArtifactReceipt(str(target), len(raw), sha256_bytes(raw))

    def publish(
        self, receipt: ArtifactReceipt, publisher: Publisher, *, object_id: str
    ) -> PublicationReceipt:
        raw = Path(receipt.path).read_bytes()
        if len(raw) != receipt.byte_length or sha256_bytes(raw) != receipt.sha256:
            raise EvidenceError("local evidence digest/length mismatch")
        result = publisher.put(object_id, raw)
        if result.byte_length != receipt.byte_length or result.sha256 != receipt.sha256:
            raise EvidenceError("publisher acknowledgement differs from local artifact")
        return result

    @staticmethod
    def verify_remote(
        receipt: ArtifactReceipt, publication: PublicationReceipt, publisher: Publisher,
    ) -> VerificationResult:
        try:
            remote = publisher.get(publication.object_id)
        except Exception as exc:
            return VerificationResult(False, f"readback_failed:{type(exc).__name__}")
        valid = (
            len(remote) == receipt.byte_length
            and sha256_bytes(remote) == receipt.sha256
            and publication.byte_length == receipt.byte_length
            and publication.sha256 == receipt.sha256
        )
        return VerificationResult(
            valid, "verified" if valid else "remote_digest_or_length_mismatch"
        )
