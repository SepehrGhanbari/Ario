"""Research-only threshold archive for synthetic Ario cognitive-memory snapshots.

This prototype demonstrates cryptographic mechanics over local witness adapters.
It does not prove independent administration, durable external custody, or trust.
See INDEPENDENT_MEMORY_RECOVERY_V0_2.md before using any part of this module.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import tempfile
import threading
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Iterable

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


FORMAT = "ario.federated-memory-recovery"
SCHEMA_VERSION = 2
WITNESS_COUNT = 5
QUORUM = 4
SHARE_THRESHOLD = 3
MAX_SNAPSHOT_BYTES = 16 * 1024 * 1024
MAX_MANIFEST_BYTES = 64 * 1024
MAX_HISTORY_RECORDS = 512
MAX_WITNESS_READ_BYTES = 64 * 1024 * 1024
MAX_SHARE_FILE_BYTES = 512
_PRIME = (1 << 521) - 1
_HEX_64 = re.compile(r"[0-9a-f]{64}\Z")
_MANIFEST_KEYS = frozenset({
    "format", "schema_version", "memory_id", "sequence", "parent_checkpoint_id",
    "encryption_profile", "sharing_profile", "signature_profile", "action",
    "writer_key_id", "writer_public_key", "next_writer_key_id",
    "next_writer_public_key", "witness_set_id", "archive_id", "nonce",
    "ciphertext_sha256", "plaintext_length", "ciphertext_length", "content_mac",
    "share_commitments",
})


class RecoveryProtocolError(RuntimeError):
    """A fail-closed result from the bounded recovery protocol."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class WitnessMember:
    witness_id: str
    endpoint: str
    public_key_hex: str


@dataclass(frozen=True)
class WitnessSet:
    members: tuple[WitnessMember, ...]
    release_authority_public_key_hex: str
    quorum: int = QUORUM

    def __post_init__(self) -> None:
        if type(self.members) is not tuple or len(self.members) != WITNESS_COUNT:
            raise RecoveryProtocolError("HOLD_WITNESS_SET_SIZE")
        if type(self.quorum) is not int or self.quorum != QUORUM:
            raise RecoveryProtocolError("HOLD_UNSUPPORTED_QUORUM")
        if not _hex_bytes(self.release_authority_public_key_hex, 32):
            raise RecoveryProtocolError("HOLD_INVALID_RELEASE_AUTHORITY_KEY")
        ids = [member.witness_id for member in self.members]
        endpoints = [member.endpoint for member in self.members]
        keys = [member.public_key_hex for member in self.members]
        if len(set(ids)) != WITNESS_COUNT or len(set(endpoints)) != WITNESS_COUNT or len(set(keys)) != WITNESS_COUNT:
            raise RecoveryProtocolError("HOLD_DUPLICATE_WITNESS_IDENTITY")
        for member in self.members:
            if not _safe_label(member.witness_id) or not _safe_label(member.endpoint):
                raise RecoveryProtocolError("HOLD_INVALID_WITNESS_DESCRIPTOR")
            if not _hex_bytes(member.public_key_hex, 32):
                raise RecoveryProtocolError("HOLD_INVALID_WITNESS_PUBLIC_KEY")

    @property
    def set_id(self) -> str:
        return _sha256(_canonical({
            "members": [
                {
                    "witness_id": member.witness_id,
                    "endpoint": member.endpoint,
                    "public_key_hex": member.public_key_hex,
                }
                for member in sorted(self.members, key=lambda item: item.witness_id)
            ],
            "release_authority_public_key_hex": self.release_authority_public_key_hex,
        }))

    def member(self, witness_id: str) -> WitnessMember:
        for item in self.members:
            if item.witness_id == witness_id:
                return item
        raise RecoveryProtocolError("HOLD_UNKNOWN_WITNESS")


@dataclass(frozen=True)
class StoredArtifact:
    witness_id: str
    manifest: dict[str, Any]
    signature: bytes | None
    proposal_signature: bytes | None
    ciphertext: bytes | None
    share: tuple[int, int] | None
    prepared: bool
    finalization_signature: bytes | None = None
    certificate_signatures: dict[str, bytes] | None = None
    finalization_bundle_signatures: dict[str, bytes] | None = None
    diagnostic: str | None = None


@dataclass(frozen=True)
class ShareReleaseGrant:
    grant_id: str
    memory_id: str
    checkpoint_id: str
    subject_id: str
    subject_public_key_hex: str
    signature: bytes


@dataclass(frozen=True)
class FreshnessAttestation:
    witness_id: str
    memory_id: str
    nonce: bytes
    manifest: dict[str, Any] | None
    checkpoint_signature: bytes | None
    certificate_signatures: dict[str, bytes] | None
    finalization_signature: bytes | None
    finalization_bundle_signatures: dict[str, bytes] | None
    signature: bytes


@dataclass(frozen=True)
class FreshnessResult:
    status: str
    latest_known_checkpoint_id: str | None
    latest_known_sequence: int
    responders: int
    diagnostics: tuple[str, ...]


@dataclass(frozen=True)
class PublicationResult:
    status: str
    checkpoint_id: str
    sequence: int
    signatures: int
    prepared_witnesses: int
    finalized_witnesses: int = 0
    finalization_votes: int = 0


@dataclass(frozen=True)
class RecoveredSnapshot:
    checkpoint_id: str
    sequence: int
    snapshot: bytes
    diagnostics: tuple[str, ...]
    authenticity_status: str = "AUTHENTIC_HISTORY"
    recoverability_status: str = "RECOVERABLE_HISTORY"
    history_status: str = "LATEST_KNOWN"
    freshness_status: str = "FRESHNESS_UNKNOWN"
    latest_known_checkpoint_id: str | None = None
    latest_known_sequence: int = 0
    current_checkpoint_id: str | None = None
    pending_checkpoint_ids: tuple[str, ...] = ()
    statuses: tuple[str, ...] = ()


@dataclass(frozen=True)
class RecoveredPendingProposal:
    checkpoint_id: str
    sequence: int
    snapshot: bytes
    manifest: dict[str, Any]
    proposal_signature: bytes
    phase: str
    witness_signatures: int
    finalization_votes: int
    finalized_replicas: int


def _safe_label(value: Any, maximum: int = 128) -> bool:
    return (
        type(value) is str
        and 1 <= len(value) <= maximum
        and all(33 <= ord(char) < 127 for char in value)
    )


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=True, allow_nan=False,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeEncodeError, RecursionError) as exc:
        raise RecoveryProtocolError("HOLD_NONCANONICAL_DATA") from exc


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _hex_bytes(value: Any, size: int) -> bool:
    return type(value) is str and len(value) == size * 2 and all(char in "0123456789abcdef" for char in value)


def _read_bounded_file(path: Path, maximum: int, label: str) -> bytes:
    try:
        metadata = path.lstat()
        if not stat.S_ISREG(metadata.st_mode):
            raise RecoveryProtocolError(f"HOLD_WITNESS_{label}_NOT_REGULAR")
        if metadata.st_size > maximum:
            raise RecoveryProtocolError(f"HOLD_WITNESS_{label}_SIZE_LIMIT")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
        with os.fdopen(descriptor, "rb") as stream:
            raw = stream.read(maximum + 1)
    except RecoveryProtocolError:
        raise
    except OSError as exc:
        raise RecoveryProtocolError(f"HOLD_WITNESS_{label}_READ_FAILED") from exc
    if len(raw) > maximum:
        raise RecoveryProtocolError(f"HOLD_WITNESS_{label}_SIZE_LIMIT")
    return raw


def _share_bytes(share: tuple[int, int]) -> bytes:
    x, y = share
    return _canonical({"x": x, "y": str(y)})


def _share_from_bytes(raw: bytes) -> tuple[int, int]:
    try:
        value = json.loads(raw.decode("ascii"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RecoveryProtocolError("HOLD_INVALID_KEY_SHARE") from exc
    if type(value) is not dict or set(value) != {"x", "y"}:
        raise RecoveryProtocolError("HOLD_INVALID_KEY_SHARE")
    x, y_text = value["x"], value["y"]
    if type(x) is not int or not 1 <= x <= WITNESS_COUNT:
        raise RecoveryProtocolError("HOLD_INVALID_KEY_SHARE")
    if type(y_text) is not str or not y_text.isdecimal() or len(y_text) > 157:
        raise RecoveryProtocolError("HOLD_INVALID_KEY_SHARE")
    y = int(y_text)
    if y >= _PRIME:
        raise RecoveryProtocolError("HOLD_INVALID_KEY_SHARE")
    return x, y


def _split_secret(secret: bytes, *, count: int = WITNESS_COUNT, threshold: int = SHARE_THRESHOLD) -> tuple[tuple[int, int], ...]:
    if type(secret) is not bytes or len(secret) != 32:
        raise RecoveryProtocolError("HOLD_INVALID_DATA_KEY")
    if count != WITNESS_COUNT or threshold != SHARE_THRESHOLD:
        raise RecoveryProtocolError("HOLD_UNSUPPORTED_SHARE_PROFILE")
    value = int.from_bytes(secret, "big")
    coefficients = [value] + [secrets.randbelow(_PRIME) for _ in range(threshold - 1)]
    shares = []
    for x in range(1, count + 1):
        y = sum(coefficient * pow(x, degree, _PRIME) for degree, coefficient in enumerate(coefficients)) % _PRIME
        shares.append((x, y))
    return tuple(shares)


def _combine_shares(shares: Iterable[tuple[int, int]]) -> bytes:
    values = tuple(shares)
    if len(values) < SHARE_THRESHOLD or len({x for x, _ in values}) != len(values):
        raise RecoveryProtocolError("HOLD_INSUFFICIENT_OR_DUPLICATE_SHARES")
    if any(type(x) is not int or not 1 <= x <= WITNESS_COUNT or type(y) is not int or not 0 <= y < _PRIME for x, y in values):
        raise RecoveryProtocolError("HOLD_INVALID_KEY_SHARE")
    secret_value = 0
    for index, (x_i, y_i) in enumerate(values):
        numerator = 1
        denominator = 1
        for other_index, (x_j, _) in enumerate(values):
            if index == other_index:
                continue
            numerator = (numerator * -x_j) % _PRIME
            denominator = (denominator * (x_i - x_j)) % _PRIME
        coefficient = numerator * pow(denominator, -1, _PRIME) % _PRIME
        secret_value = (secret_value + y_i * coefficient) % _PRIME
    if secret_value >= 1 << 256:
        raise RecoveryProtocolError("HOLD_RECONSTRUCTED_KEY_OUT_OF_RANGE")
    return secret_value.to_bytes(32, "big")


def _manifest_id(manifest: dict[str, Any]) -> str:
    return _sha256(_canonical(manifest))


def _checkpoint_message(manifest: dict[str, Any]) -> bytes:
    return b"ARIO-RECOVERY-CHECKPOINT-V0.2\x00" + _canonical(manifest)


def _proposal_message(manifest: dict[str, Any]) -> bytes:
    return b"ARIO-RECOVERY-PUBLISHER-PROPOSAL-V0.2\x00" + _canonical(manifest)


def _succession_message(manifest: dict[str, Any]) -> bytes:
    return b"ARIO-RECOVERY-SUCCESSOR-KEY-PROOF-V0.2\x00" + _canonical(manifest)


def _release_grant_payload(grant: ShareReleaseGrant) -> dict[str, str]:
    return {
        "grant_id": grant.grant_id,
        "memory_id": grant.memory_id,
        "checkpoint_id": grant.checkpoint_id,
        "subject_id": grant.subject_id,
        "subject_public_key_hex": grant.subject_public_key_hex,
    }


def _release_grant_message(payload: dict[str, str]) -> bytes:
    return b"ARIO-RECOVERY-SHARE-GRANT-V0.2\x00" + _canonical(payload)


def _release_request_message(grant: ShareReleaseGrant, nonce: bytes) -> bytes:
    return b"ARIO-RECOVERY-SHARE-REQUEST-V0.2\x00" + _canonical({
        "grant_id": grant.grant_id,
        "memory_id": grant.memory_id,
        "checkpoint_id": grant.checkpoint_id,
        "nonce": nonce.hex(),
    })


def issue_share_release_grant(
    *,
    memory_id: str,
    checkpoint_id: str,
    subject_id: str,
    subject_public_key: bytes,
    authority_private_key: Ed25519PrivateKey,
) -> ShareReleaseGrant:
    if (
        not _safe_label(memory_id)
        or not _HEX_64.fullmatch(checkpoint_id if type(checkpoint_id) is str else "")
        or not _safe_label(subject_id)
        or type(subject_public_key) is not bytes
        or len(subject_public_key) != 32
        or not isinstance(authority_private_key, Ed25519PrivateKey)
    ):
        raise RecoveryProtocolError("HOLD_INVALID_SHARE_RELEASE_GRANT")
    unsigned = ShareReleaseGrant(
        uuid.uuid4().hex, memory_id, checkpoint_id, subject_id,
        subject_public_key.hex(), b"",
    )
    signature = authority_private_key.sign(_release_grant_message(_release_grant_payload(unsigned)))
    return ShareReleaseGrant(
        unsigned.grant_id, memory_id, checkpoint_id, subject_id,
        subject_public_key.hex(), signature,
    )


def _quorum_subset(signatures: dict[str, bytes]) -> dict[str, bytes]:
    return dict(sorted(signatures.items())[:QUORUM])


def _checkpoint_certificate_bytes(
    checkpoint_id: str, signatures: dict[str, bytes]
) -> bytes:
    return _canonical({
        "checkpoint_id": checkpoint_id,
        "signatures": {key: value.hex() for key, value in _quorum_subset(signatures).items()},
    })


def _finalization_message(checkpoint_id: str, certificate: bytes, witness_set_id: str) -> bytes:
    return b"ARIO-RECOVERY-FINALIZED-BUNDLE-V0.2\x00" + _canonical({
        "checkpoint_id": checkpoint_id,
        "certificate_sha256": _sha256(certificate),
        "witness_set_id": witness_set_id,
    })


def _freshness_message(
    witness_id: str,
    memory_id: str,
    nonce: bytes,
    checkpoint_id: str | None,
    sequence: int,
) -> bytes:
    return b"ARIO-RECOVERY-FRESHNESS-V0.2\x00" + _canonical({
        "witness_id": witness_id,
        "memory_id": memory_id,
        "nonce": nonce.hex(),
        "checkpoint_id": checkpoint_id,
        "sequence": sequence,
    })


def _valid_checkpoint_signature_map(
    manifest: dict[str, Any], signatures: dict[str, bytes], witness_set: WitnessSet
) -> dict[str, bytes]:
    valid: dict[str, bytes] = {}
    message = _checkpoint_message(manifest)
    for witness_id, signature in signatures.items():
        try:
            member = witness_set.member(witness_id)
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(member.public_key_hex)).verify(
                signature, message
            )
        except Exception:
            continue
        valid[witness_id] = signature
    return dict(sorted(valid.items()))


def _verify_member_checkpoint_signature(
    witness_id: str, manifest: dict[str, Any], signature: bytes, witness_set: WitnessSet
) -> bool:
    try:
        member = witness_set.member(witness_id)
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(member.public_key_hex)).verify(
            signature, _checkpoint_message(manifest)
        )
        return True
    except Exception:
        return False


def _verify_checkpoint_certificate(
    manifest: dict[str, Any], signatures: dict[str, bytes], witness_set: WitnessSet
) -> bool:
    return len(_valid_checkpoint_signature_map(manifest, signatures, witness_set)) >= witness_set.quorum


def _verify_finalization_signature(
    witness_id: str,
    signature: bytes,
    manifest: dict[str, Any],
    certificate: bytes,
    witness_set: WitnessSet,
) -> bool:
    try:
        member = witness_set.member(witness_id)
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(member.public_key_hex)).verify(
            signature,
            _finalization_message(_manifest_id(manifest), certificate, witness_set.set_id),
        )
        return True
    except Exception:
        return False


def _finalization_bundle_bytes(
    checkpoint_id: str,
    checkpoint_signatures: dict[str, bytes],
    finalization_signatures: dict[str, bytes],
) -> bytes:
    return _canonical({
        "checkpoint_id": checkpoint_id,
        "checkpoint_signatures": {key: value.hex() for key, value in _quorum_subset(checkpoint_signatures).items()},
        "finalization_signatures": {key: value.hex() for key, value in _quorum_subset(finalization_signatures).items()},
    })


def _valid_finalization_signature_map(
    manifest: dict[str, Any],
    checkpoint_signatures: dict[str, bytes],
    finalization_signatures: dict[str, bytes],
    witness_set: WitnessSet,
) -> dict[str, bytes]:
    valid_checkpoint_signatures = _valid_checkpoint_signature_map(
        manifest, checkpoint_signatures, witness_set
    )
    if len(valid_checkpoint_signatures) < witness_set.quorum:
        return {}
    certificate = _checkpoint_certificate_bytes(
        _manifest_id(manifest), valid_checkpoint_signatures
    )
    valid = {
        witness_id: signature for witness_id, signature in finalization_signatures.items()
        if _verify_finalization_signature(witness_id, signature, manifest, certificate, witness_set)
    }
    return dict(sorted(valid.items()))


def _verify_finalization_certificate(
    manifest: dict[str, Any],
    checkpoint_signatures: dict[str, bytes],
    finalization_signatures: dict[str, bytes],
    witness_set: WitnessSet,
) -> bool:
    return len(_valid_finalization_signature_map(
        manifest, checkpoint_signatures, finalization_signatures, witness_set
    )) >= witness_set.quorum


def _valid_finalized_artifact(
    artifact: StoredArtifact, witness_set: WitnessSet
) -> bool:
    if (
        artifact.finalization_bundle_signatures is None
        or artifact.certificate_signatures is None
        or artifact.signature is None
        or artifact.prepared
    ):
        return False
    signatures = artifact.certificate_signatures
    return (
        _verify_member_checkpoint_signature(
            artifact.witness_id, artifact.manifest, artifact.signature, witness_set
        )
        and _verify_finalization_certificate(
            artifact.manifest, signatures,
            artifact.finalization_bundle_signatures, witness_set,
        )
    )


def _validate_manifest(manifest: Any, witness_set: WitnessSet) -> dict[str, Any]:
    if type(manifest) is not dict or set(manifest) != _MANIFEST_KEYS:
        raise RecoveryProtocolError("HOLD_INVALID_MANIFEST_SHAPE")
    if manifest["format"] != FORMAT or type(manifest["schema_version"]) is not int or manifest["schema_version"] != SCHEMA_VERSION:
        raise RecoveryProtocolError("HOLD_UNSUPPORTED_MANIFEST")
    if (manifest["encryption_profile"], manifest["sharing_profile"], manifest["signature_profile"]) != (
        "AES-256-GCM", "SHAMIR-3-OF-5-P521", "Ed25519"
    ):
        raise RecoveryProtocolError("HOLD_UNSUPPORTED_CRYPTOGRAPHIC_PROFILE")
    if not _safe_label(manifest["memory_id"]) or not _safe_label(manifest["writer_key_id"]):
        raise RecoveryProtocolError("HOLD_INVALID_MANIFEST_IDENTITY")
    if type(manifest["sequence"]) is not int or not 1 <= manifest["sequence"] < 2**63:
        raise RecoveryProtocolError("HOLD_INVALID_MANIFEST_SEQUENCE")
    parent = manifest["parent_checkpoint_id"]
    if parent is not None and not _HEX_64.fullmatch(parent if type(parent) is str else ""):
        raise RecoveryProtocolError("HOLD_INVALID_PARENT_CHECKPOINT")
    if manifest["action"] not in ("SNAPSHOT", "SUCCESSION"):
        raise RecoveryProtocolError("HOLD_INVALID_MANIFEST_ACTION")
    for key in ("writer_public_key", "next_writer_public_key"):
        value = manifest[key]
        if value is not None and not _hex_bytes(value, 32):
            raise RecoveryProtocolError("HOLD_INVALID_PUBLISHER_KEY")
    next_id = manifest["next_writer_key_id"]
    if next_id is not None and not _safe_label(next_id):
        raise RecoveryProtocolError("HOLD_INVALID_SUCCESSOR_ID")
    if (manifest["action"] == "SNAPSHOT") != (next_id is None and manifest["next_writer_public_key"] is None):
        raise RecoveryProtocolError("HOLD_INVALID_SUCCESSOR_FIELDS")
    if manifest["witness_set_id"] != witness_set.set_id:
        raise RecoveryProtocolError("HOLD_WITNESS_SET_MISMATCH")
    if not _safe_label(manifest["archive_id"]):
        raise RecoveryProtocolError("HOLD_INVALID_ARCHIVE_ID")
    if not _hex_bytes(manifest["nonce"], 12) or not _HEX_64.fullmatch(manifest["ciphertext_sha256"] if type(manifest["ciphertext_sha256"]) is str else ""):
        raise RecoveryProtocolError("HOLD_INVALID_ARCHIVE_DIGEST")
    if not _HEX_64.fullmatch(manifest["content_mac"] if type(manifest["content_mac"]) is str else ""):
        raise RecoveryProtocolError("HOLD_INVALID_CONTENT_COMMITMENT")
    for key in ("plaintext_length", "ciphertext_length"):
        value = manifest[key]
        if type(value) is not int or not 0 <= value <= MAX_SNAPSHOT_BYTES + 16:
            raise RecoveryProtocolError("HOLD_INVALID_ARCHIVE_LENGTH")
    if manifest["ciphertext_length"] != manifest["plaintext_length"] + 16:
        raise RecoveryProtocolError("HOLD_INVALID_ARCHIVE_LENGTH")
    commitments = manifest["share_commitments"]
    if type(commitments) is not dict or set(commitments) != {member.witness_id for member in witness_set.members}:
        raise RecoveryProtocolError("HOLD_INVALID_SHARE_COMMITMENTS")
    if any(not _HEX_64.fullmatch(value if type(value) is str else "") for value in commitments.values()):
        raise RecoveryProtocolError("HOLD_INVALID_SHARE_COMMITMENTS")
    return manifest


def _write_file(path: Path, raw: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except OSError as exc:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise RecoveryProtocolError("HOLD_WITNESS_DURABLE_WRITE_FAILED") from exc


def _fsync_dir(path: Path) -> None:
    if os.name == "nt":
        return
    try:
        descriptor = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(descriptor)
    except OSError:
        pass
    finally:
        os.close(descriptor)


def make_disposable_witnesses(
    root: str | os.PathLike[str],
    release_authority_public_key: bytes,
    witness_ids: tuple[str, ...] = ("lab-a", "lab-b", "lab-c", "lab-d", "lab-e"),
) -> tuple[WitnessSet, tuple["WitnessNode", ...]]:
    """Generate disposable research keys and co-located local witness adapters."""
    if type(witness_ids) is not tuple or len(witness_ids) != WITNESS_COUNT:
        raise RecoveryProtocolError("HOLD_WITNESS_SET_SIZE")
    if type(release_authority_public_key) is not bytes or len(release_authority_public_key) != 32:
        raise RecoveryProtocolError("HOLD_INVALID_RELEASE_AUTHORITY_KEY")
    root_path = Path(root)
    pairs = []
    for witness_id in witness_ids:
        private_key = Ed25519PrivateKey.generate()
        public_bytes = private_key.public_key().public_bytes_raw()
        member = WitnessMember(witness_id, f"local-lab://{witness_id}", public_bytes.hex())
        pairs.append((member, private_key))
    witness_set = WitnessSet(
        tuple(member for member, _ in pairs), release_authority_public_key.hex()
    )
    nodes = tuple(
        WitnessNode(member, private_key, root_path / member.witness_id, witness_set)
        for member, private_key in pairs
    )
    return witness_set, nodes


class WitnessNode:
    """Local adapter for one logical witness; not an independent custodian."""

    def __init__(
        self,
        member: WitnessMember,
        private_key: Ed25519PrivateKey | None,
        root: str | os.PathLike[str],
        witness_set: WitnessSet,
    ) -> None:
        self.member = member
        self.private_key = private_key
        self.witness_set = witness_set
        if member not in witness_set.members:
            raise RecoveryProtocolError("HOLD_UNENROLLED_WITNESS")
        if private_key is not None and private_key.public_key().public_bytes_raw().hex() != member.public_key_hex:
            raise RecoveryProtocolError("HOLD_WITNESS_PRIVATE_KEY_MISMATCH")
        self.root = Path(root)
        self.prepared_dir = self.root / "prepared"
        self.records_dir = self.root / "records"
        self.prepared_dir.mkdir(parents=True, exist_ok=True)
        self.records_dir.mkdir(parents=True, exist_ok=True)
        self.available = True
        self._lock = threading.RLock()

    def _record_path(self, sequence: int, checkpoint_id: str) -> Path:
        return self.records_dir / f"{sequence:020d}-{checkpoint_id}"

    def _prepared_path(self, checkpoint_id: str) -> Path:
        return self.prepared_dir / checkpoint_id

    @contextmanager
    def _critical_section(self):
        with self._lock:
            with (self.root / ".witness.lock").open("a+b") as stream:
                locked = False
                try:
                    if os.name == "nt":
                        import msvcrt
                        stream.seek(0, os.SEEK_END)
                        if stream.tell() == 0:
                            stream.write(b"x")
                            stream.flush()
                        stream.seek(0)
                        msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
                    else:
                        import fcntl
                        fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
                    locked = True
                    yield
                finally:
                    if locked and os.name == "nt":
                        import msvcrt
                        stream.seek(0)
                        msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
                    elif locked:
                        import fcntl
                        fcntl.flock(stream.fileno(), fcntl.LOCK_UN)

    def _artifact_from(
        self, directory: Path, *, prepared: bool, include_secrets: bool = False
    ) -> StoredArtifact | None:
        try:
            if not stat.S_ISDIR(directory.lstat().st_mode):
                return None
            raw_manifest = _read_bounded_file(directory / "manifest.json", MAX_MANIFEST_BYTES, "MANIFEST")
            manifest = json.loads(raw_manifest.decode("ascii"))
            if _canonical(manifest) != raw_manifest:
                return None
            _validate_manifest(manifest, self.witness_set)
            checkpoint_id = _manifest_id(manifest)
            if directory.name not in (checkpoint_id, f"{manifest['sequence']:020d}-{checkpoint_id}"):
                return None
            try:
                signature = _read_bounded_file(directory / "witness.sig", 64, "SIGNATURE")
            except RecoveryProtocolError:
                signature = None
            try:
                proposal_signature = _read_bounded_file(directory / "publisher.sig", 64, "PROPOSAL_SIGNATURE")
            except RecoveryProtocolError:
                proposal_signature = None
            try:
                ciphertext = _read_bounded_file(directory / "ciphertext.bin", MAX_SNAPSHOT_BYTES + 16, "ARCHIVE")
            except RecoveryProtocolError:
                ciphertext = None
            try:
                share = (
                    _share_from_bytes(_read_bounded_file(directory / "share.json", MAX_SHARE_FILE_BYTES, "SHARE"))
                    if include_secrets else None
                )
            except RecoveryProtocolError:
                share = None
            try:
                finalization_signature = _read_bounded_file(directory / "finalization.sig", 64, "FINALIZATION_SIGNATURE")
            except RecoveryProtocolError:
                finalization_signature = None
            try:
                raw_certificate = _read_bounded_file(directory / "checkpoint-certificate.json", MAX_MANIFEST_BYTES, "CERTIFICATE")
                certificate = json.loads(raw_certificate.decode("ascii"))
                if _canonical(certificate) != raw_certificate or set(certificate) != {"checkpoint_id", "signatures"}:
                    certificate_signatures = None
                elif certificate["checkpoint_id"] != checkpoint_id or type(certificate["signatures"]) is not dict:
                    certificate_signatures = None
                else:
                    certificate_signatures = {
                        witness_id: bytes.fromhex(signature_hex)
                        for witness_id, signature_hex in certificate["signatures"].items()
                        if _safe_label(witness_id) and _hex_bytes(signature_hex, 64)
                    }
            except (RecoveryProtocolError, UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError):
                certificate_signatures = None
            try:
                raw_bundle = _read_bounded_file(directory / "final-bundle.json", MAX_MANIFEST_BYTES, "FINAL_BUNDLE")
                bundle = json.loads(raw_bundle.decode("ascii"))
                if _canonical(bundle) != raw_bundle or set(bundle) != {"checkpoint_id", "checkpoint_signatures", "finalization_signatures"}:
                    finalization_bundle_signatures = None
                elif bundle["checkpoint_id"] != checkpoint_id or type(bundle["checkpoint_signatures"]) is not dict or type(bundle["finalization_signatures"]) is not dict:
                    finalization_bundle_signatures = None
                else:
                    bundle_checkpoint_signatures = {
                        witness_id: bytes.fromhex(signature_hex)
                        for witness_id, signature_hex in bundle["checkpoint_signatures"].items()
                        if _safe_label(witness_id) and _hex_bytes(signature_hex, 64)
                    }
                    parsed_finalization_signatures = {
                        witness_id: bytes.fromhex(signature_hex)
                        for witness_id, signature_hex in bundle["finalization_signatures"].items()
                        if _safe_label(witness_id) and _hex_bytes(signature_hex, 64)
                    }
                    finalization_bundle_signatures = (
                        parsed_finalization_signatures
                        if bundle_checkpoint_signatures == certificate_signatures
                        else None
                    )
            except (RecoveryProtocolError, UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError):
                finalization_bundle_signatures = None
            return StoredArtifact(
                witness_id=self.member.witness_id,
                manifest=manifest,
                signature=signature,
                proposal_signature=proposal_signature,
                ciphertext=ciphertext,
                share=share,
                prepared=prepared,
                finalization_signature=finalization_signature,
                certificate_signatures=certificate_signatures,
                finalization_bundle_signatures=finalization_bundle_signatures,
                diagnostic="ARCHIVE_OR_SHARE_MISSING" if ciphertext is None else None,
            )
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, RecoveryProtocolError, RecursionError):
            return None

    def artifacts(self) -> tuple[StoredArtifact, ...]:
        if not self.available:
            raise RecoveryProtocolError("WITNESS_UNAVAILABLE")
        found = []
        with self._lock:
            directories: list[tuple[Path, bool]] = []
            for parent, prepared in ((self.records_dir, False), (self.prepared_dir, True)):
                for directory in sorted(parent.iterdir()):
                    try:
                        if not stat.S_ISDIR(directory.lstat().st_mode):
                            raise RecoveryProtocolError("HOLD_WITNESS_STORE_PATH_TYPE")
                    except OSError as exc:
                        raise RecoveryProtocolError("HOLD_WITNESS_STORE_READ_FAILED") from exc
                    directories.append((directory, prepared))
                    if len(directories) > MAX_HISTORY_RECORDS:
                        raise RecoveryProtocolError("HOLD_WITNESS_HISTORY_LIMIT")
            total_bytes = 0
            for directory, _ in directories:
                for artifact_path in directory.iterdir():
                    try:
                        metadata = artifact_path.lstat()
                    except OSError as exc:
                        raise RecoveryProtocolError("HOLD_WITNESS_STORE_READ_FAILED") from exc
                    if not stat.S_ISREG(metadata.st_mode):
                        raise RecoveryProtocolError("HOLD_WITNESS_STORE_PATH_TYPE")
                    total_bytes += metadata.st_size
                    if total_bytes > MAX_WITNESS_READ_BYTES:
                        raise RecoveryProtocolError("HOLD_WITNESS_STORE_BYTE_LIMIT")
            for directory, prepared in directories:
                artifact = self._artifact_from(directory, prepared=prepared)
                if artifact is not None:
                    found.append(artifact)
        return tuple(found)

    def prepare(
        self,
        manifest: dict[str, Any],
        ciphertext: bytes,
        share: tuple[int, int],
        proposal_signature: bytes | None,
    ) -> None:
        if not self.available:
            raise RecoveryProtocolError("WITNESS_UNAVAILABLE")
        with self._critical_section():
            _validate_manifest(manifest, self.witness_set)
            checkpoint_id = _manifest_id(manifest)
            if _sha256(ciphertext) != manifest["ciphertext_sha256"]:
                raise RecoveryProtocolError("HOLD_ARCHIVE_CIPHERTEXT_DIGEST")
            commitment = _sha256(_share_bytes(share))
            if not hmac.compare_digest(commitment, manifest["share_commitments"][self.member.witness_id]):
                raise RecoveryProtocolError("HOLD_WITNESS_KEY_SHARE_BINDING")
            _verify_proposal(manifest, proposal_signature)
            for artifact in self.artifacts():
                if artifact.manifest["sequence"] == manifest["sequence"] and not artifact.prepared:
                    if _manifest_id(artifact.manifest) != checkpoint_id:
                        raise RecoveryProtocolError("HOLD_WITNESS_EQUIVOCATION_LOCK")
                    return
            target = self._prepared_path(checkpoint_id)
            if target.exists():
                prior = self._artifact_from(target, prepared=True, include_secrets=True)
                if prior is None or prior.ciphertext != ciphertext or prior.share != share or prior.proposal_signature != proposal_signature:
                    raise RecoveryProtocolError("HOLD_PREPARED_ARTIFACT_CONFLICT")
                return
            temporary = self.prepared_dir / f".{checkpoint_id}.{uuid.uuid4().hex}.tmp"
            temporary.mkdir()
            try:
                (temporary / "manifest.json").write_bytes(_canonical(manifest))
                (temporary / "ciphertext.bin").write_bytes(ciphertext)
                (temporary / "share.json").write_bytes(_share_bytes(share))
                (temporary / "publisher.sig").write_bytes(proposal_signature or b"")
                for child in temporary.iterdir():
                    with child.open("r+b" if os.name == "nt" else "rb") as stream:
                        os.fsync(stream.fileno())
                _fsync_dir(temporary)
                os.replace(temporary, target)
                _fsync_dir(self.prepared_dir)
            except OSError as exc:
                shutil.rmtree(temporary, ignore_errors=True)
                raise RecoveryProtocolError("HOLD_WITNESS_PREPARE_FAILED") from exc

    def sign_prepared(self, checkpoint_id: str) -> bytes:
        if not self.available:
            raise RecoveryProtocolError("WITNESS_UNAVAILABLE")
        with self._critical_section():
            if self.private_key is None:
                raise RecoveryProtocolError("WITNESS_SIGNING_KEY_UNAVAILABLE")
            for artifact in self.artifacts():
                if _manifest_id(artifact.manifest) == checkpoint_id and not artifact.prepared and artifact.signature is not None:
                    return artifact.signature
            directory = self._prepared_path(checkpoint_id)
            artifact = self._artifact_from(directory, prepared=True, include_secrets=True)
            if artifact is None or artifact.ciphertext is None or artifact.share is None:
                raise RecoveryProtocolError("HOLD_PREPARED_ARTIFACT_UNAVAILABLE")
            manifest = artifact.manifest
            self._validate_parent(manifest)
            if _sha256(artifact.ciphertext) != manifest["ciphertext_sha256"]:
                raise RecoveryProtocolError("HOLD_ARCHIVE_CIPHERTEXT_DIGEST")
            if _sha256(_share_bytes(artifact.share)) != manifest["share_commitments"][self.member.witness_id]:
                raise RecoveryProtocolError("HOLD_WITNESS_KEY_SHARE_BINDING")
            _verify_proposal(manifest, artifact.proposal_signature)
            signature = self.private_key.sign(_checkpoint_message(manifest))
            signature_path = directory / "witness.sig"
            if signature_path.exists():
                existing = signature_path.read_bytes()
                if existing != signature:
                    raise RecoveryProtocolError("HOLD_WITNESS_SIGNATURE_CONFLICT")
            else:
                _write_file(signature_path, signature)
            final_path = self._record_path(manifest["sequence"], checkpoint_id)
            if final_path.exists():
                existing_artifact = self._artifact_from(final_path, prepared=False)
                if existing_artifact is None or existing_artifact.signature != signature:
                    raise RecoveryProtocolError("HOLD_WITNESS_RECORD_CONFLICT")
                shutil.rmtree(directory, ignore_errors=True)
            else:
                os.replace(directory, final_path)
                _fsync_dir(self.records_dir)
                _fsync_dir(self.prepared_dir)
            return signature

    def finalize(self, checkpoint_id: str, checkpoint_signatures: dict[str, bytes]) -> bytes:
        if not self.available:
            raise RecoveryProtocolError("WITNESS_UNAVAILABLE")
        with self._critical_section():
            if self.private_key is None:
                raise RecoveryProtocolError("WITNESS_SIGNING_KEY_UNAVAILABLE")
            directory = self._record_path_from_id(checkpoint_id)
            artifact = self._artifact_from(directory, prepared=False, include_secrets=True)
            if artifact is None or artifact.signature is None or artifact.ciphertext is None or artifact.share is None:
                raise RecoveryProtocolError("HOLD_FINALIZATION_ARCHIVE_NOT_DURABLE")
            manifest = artifact.manifest
            if _manifest_id(manifest) != checkpoint_id:
                raise RecoveryProtocolError("HOLD_FINALIZATION_CHECKPOINT_MISMATCH")
            checkpoint_signatures = _valid_checkpoint_signature_map(
                manifest, checkpoint_signatures, self.witness_set
            )
            if len(checkpoint_signatures) < self.witness_set.quorum:
                raise RecoveryProtocolError("HOLD_FINALIZATION_WITNESS_QUORUM_MISSING")
            if _sha256(artifact.ciphertext) != manifest["ciphertext_sha256"]:
                raise RecoveryProtocolError("HOLD_FINALIZATION_ARCHIVE_DIGEST")
            if _sha256(_share_bytes(artifact.share)) != manifest["share_commitments"].get(self.member.witness_id):
                raise RecoveryProtocolError("HOLD_FINALIZATION_SHARE_COMMITMENT")
            certificate = _checkpoint_certificate_bytes(checkpoint_id, checkpoint_signatures)
            certificate_path = directory / "checkpoint-certificate.json"
            if certificate_path.exists():
                if _read_bounded_file(certificate_path, MAX_MANIFEST_BYTES, "CERTIFICATE") != certificate:
                    raise RecoveryProtocolError("HOLD_FINALIZATION_CERTIFICATE_CONFLICT")
            else:
                _write_file(certificate_path, certificate)
            message = _finalization_message(checkpoint_id, certificate, self.witness_set.set_id)
            finalization_signature = self.private_key.sign(message)
            signature_path = directory / "finalization.sig"
            if signature_path.exists():
                existing = _read_bounded_file(signature_path, 64, "FINALIZATION_SIGNATURE")
                if existing != finalization_signature:
                    raise RecoveryProtocolError("HOLD_FINALIZATION_SIGNATURE_CONFLICT")
            else:
                _write_file(signature_path, finalization_signature)
            _fsync_dir(directory)
            return finalization_signature

    def commit_bundle(
        self,
        checkpoint_id: str,
        checkpoint_signatures: dict[str, bytes],
        finalization_signatures: dict[str, bytes],
    ) -> None:
        if not self.available:
            raise RecoveryProtocolError("WITNESS_UNAVAILABLE")
        with self._critical_section():
            directory = self._record_path_from_id(checkpoint_id)
            artifact = self._artifact_from(directory, prepared=False, include_secrets=True)
            if artifact is None or artifact.signature is None or artifact.ciphertext is None or artifact.share is None:
                raise RecoveryProtocolError("HOLD_FINALIZATION_ARCHIVE_NOT_DURABLE")
            manifest = artifact.manifest
            checkpoint_signatures = _valid_checkpoint_signature_map(
                manifest, checkpoint_signatures, self.witness_set
            )
            finalization_signatures = _valid_finalization_signature_map(
                manifest, checkpoint_signatures, finalization_signatures, self.witness_set
            )
            if (
                len(checkpoint_signatures) < self.witness_set.quorum
                or len(finalization_signatures) < self.witness_set.quorum
                or not _verify_member_checkpoint_signature(
                    self.member.witness_id, manifest, artifact.signature, self.witness_set
                )
                or _sha256(artifact.ciphertext) != manifest["ciphertext_sha256"]
                or _sha256(_share_bytes(artifact.share)) != manifest["share_commitments"].get(self.member.witness_id)
            ):
                raise RecoveryProtocolError("HOLD_INVALID_FINALIZATION_BUNDLE")
            certificate = _checkpoint_certificate_bytes(checkpoint_id, checkpoint_signatures)
            certificate_path = directory / "checkpoint-certificate.json"
            if certificate_path.exists():
                if _read_bounded_file(certificate_path, MAX_MANIFEST_BYTES, "CERTIFICATE") != certificate:
                    raise RecoveryProtocolError("HOLD_FINALIZATION_CERTIFICATE_CONFLICT")
            else:
                _write_file(certificate_path, certificate)
            bundle = _finalization_bundle_bytes(
                checkpoint_id, checkpoint_signatures, finalization_signatures
            )
            bundle_path = directory / "final-bundle.json"
            if bundle_path.exists():
                if _read_bounded_file(bundle_path, MAX_MANIFEST_BYTES, "FINAL_BUNDLE") != bundle:
                    raise RecoveryProtocolError("HOLD_FINALIZATION_BUNDLE_CONFLICT")
            else:
                _write_file(bundle_path, bundle)
            _fsync_dir(directory)

    def _record_path_from_id(self, checkpoint_id: str) -> Path:
        for artifact in self.artifacts():
            if _manifest_id(artifact.manifest) == checkpoint_id and not artifact.prepared:
                return self._record_path(artifact.manifest["sequence"], checkpoint_id)
        raise RecoveryProtocolError("HOLD_FINALIZATION_RECORD_UNAVAILABLE")

    def release_share(
        self,
        checkpoint_id: str,
        grant: ShareReleaseGrant,
        nonce: bytes,
        requester_signature: bytes,
    ) -> tuple[int, int]:
        if not self.available:
            raise RecoveryProtocolError("WITNESS_UNAVAILABLE")
        if type(grant) is not ShareReleaseGrant:
            raise RecoveryProtocolError("HOLD_SHARE_RELEASE_AUTHORIZATION_REQUIRED")
        if grant.memory_id != self._memory_id_for_checkpoint(checkpoint_id) or grant.checkpoint_id != checkpoint_id:
            raise RecoveryProtocolError("HOLD_SHARE_RELEASE_GRANT_SCOPE")
        if type(nonce) is not bytes or len(nonce) != 32 or type(requester_signature) is not bytes:
            raise RecoveryProtocolError("HOLD_SHARE_RELEASE_PROOF_INVALID")
        try:
            authority_key = Ed25519PublicKey.from_public_bytes(
                bytes.fromhex(self.witness_set.release_authority_public_key_hex)
            )
            authority_key.verify(
                grant.signature, _release_grant_message(_release_grant_payload(grant))
            )
            subject_key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(grant.subject_public_key_hex))
            subject_key.verify(requester_signature, _release_request_message(grant, nonce))
        except Exception as exc:
            raise RecoveryProtocolError("HOLD_SHARE_RELEASE_UNAUTHORIZED") from exc
        artifact = self._artifact_from(
            self._record_path_from_id(checkpoint_id), prepared=False, include_secrets=True
        )
        if artifact is None or artifact.share is None or not _valid_finalized_artifact(artifact, self.witness_set):
            raise RecoveryProtocolError("HOLD_SHARE_RELEASE_CHECKPOINT_NOT_FINALIZED")
        if _sha256(_share_bytes(artifact.share)) != artifact.manifest["share_commitments"].get(self.member.witness_id):
            raise RecoveryProtocolError("HOLD_SHARE_RELEASE_SHARE_CORRUPT")
        return artifact.share

    def release_pending_share(
        self,
        checkpoint_id: str,
        grant: ShareReleaseGrant,
        nonce: bytes,
        requester_signature: bytes,
    ) -> tuple[int, int]:
        """Release a staged proposal share only under its scoped grant and proof."""
        if not self.available:
            raise RecoveryProtocolError("WITNESS_UNAVAILABLE")
        if type(grant) is not ShareReleaseGrant:
            raise RecoveryProtocolError("HOLD_SHARE_RELEASE_AUTHORIZATION_REQUIRED")
        if grant.memory_id != self._memory_id_for_checkpoint(checkpoint_id) or grant.checkpoint_id != checkpoint_id:
            raise RecoveryProtocolError("HOLD_SHARE_RELEASE_GRANT_SCOPE")
        if type(nonce) is not bytes or len(nonce) != 32 or type(requester_signature) is not bytes:
            raise RecoveryProtocolError("HOLD_SHARE_RELEASE_PROOF_INVALID")
        try:
            Ed25519PublicKey.from_public_bytes(
                bytes.fromhex(self.witness_set.release_authority_public_key_hex)
            ).verify(grant.signature, _release_grant_message(_release_grant_payload(grant)))
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(grant.subject_public_key_hex)).verify(
                requester_signature, _release_request_message(grant, nonce)
            )
        except Exception as exc:
            raise RecoveryProtocolError("HOLD_SHARE_RELEASE_UNAUTHORIZED") from exc

        directories: list[tuple[Path, bool]] = [(self._prepared_path(checkpoint_id), True)]
        directories.extend(
            (directory, False)
            for directory in self.records_dir.iterdir()
            if directory.name.endswith(f"-{checkpoint_id}")
        )
        matches = []
        for directory, prepared in directories:
            artifact = self._artifact_from(directory, prepared=prepared, include_secrets=True)
            if artifact is not None and _manifest_id(artifact.manifest) == checkpoint_id:
                matches.append(artifact)
        if not matches:
            raise RecoveryProtocolError("HOLD_PENDING_ARTIFACT_UNAVAILABLE")
        artifacts = [item for item in matches if item.share is not None and item.ciphertext is not None]
        if not artifacts:
            raise RecoveryProtocolError("HOLD_PENDING_ARTIFACT_UNAVAILABLE")
        artifact = artifacts[0]
        if any(
            item.share != artifact.share or item.ciphertext != artifact.ciphertext
            or item.manifest != artifact.manifest
            for item in artifacts[1:]
        ):
            raise RecoveryProtocolError("HOLD_PENDING_ARTIFACT_DISAGREEMENT")
        _verify_proposal(artifact.manifest, artifact.proposal_signature)
        if artifact.signature is not None and not _verify_member_checkpoint_signature(
            self.member.witness_id, artifact.manifest, artifact.signature, self.witness_set
        ):
            raise RecoveryProtocolError("HOLD_PENDING_WITNESS_SIGNATURE_INVALID")
        if _sha256(artifact.ciphertext) != artifact.manifest["ciphertext_sha256"]:
            raise RecoveryProtocolError("HOLD_PENDING_ARCHIVE_DIGEST")
        if _sha256(_share_bytes(artifact.share)) != artifact.manifest["share_commitments"].get(self.member.witness_id):
            raise RecoveryProtocolError("HOLD_SHARE_RELEASE_SHARE_CORRUPT")
        return artifact.share

    def _memory_id_for_checkpoint(self, checkpoint_id: str) -> str:
        for artifact in self.artifacts():
            if _manifest_id(artifact.manifest) == checkpoint_id:
                return artifact.manifest["memory_id"]
        raise RecoveryProtocolError("HOLD_CHECKPOINT_UNAVAILABLE")

    def attest_current_head(self, memory_id: str, nonce: bytes) -> FreshnessAttestation:
        if not self.available:
            raise RecoveryProtocolError("WITNESS_UNAVAILABLE")
        if self.private_key is None:
            raise RecoveryProtocolError("WITNESS_SIGNING_KEY_UNAVAILABLE")
        if not _safe_label(memory_id) or type(nonce) is not bytes or len(nonce) != 32:
            raise RecoveryProtocolError("HOLD_INVALID_FRESHNESS_CHALLENGE")
        candidates = []
        for artifact in self.artifacts():
            if artifact.prepared or artifact.signature is None or artifact.manifest["memory_id"] != memory_id:
                continue
            try:
                Ed25519PublicKey.from_public_bytes(bytes.fromhex(self.member.public_key_hex)).verify(
                    artifact.signature, _checkpoint_message(artifact.manifest)
                )
            except Exception:
                continue
            candidates.append(artifact)
        if not candidates:
            manifest = None
            checkpoint_signature = None
            certificate_signatures = None
            finalization_signature = None
            finalization_bundle_signatures = None
            checkpoint_id = None
            sequence = 0
        else:
            highest_sequence = max(item.manifest["sequence"] for item in candidates)
            highest = [item for item in candidates if item.manifest["sequence"] == highest_sequence]
            highest_ids = {_manifest_id(item.manifest) for item in highest}
            if len(highest_ids) != 1:
                raise RecoveryProtocolError("UNRESOLVED_CONFLICTING_LOCAL_WITNESS_HEADS")
            artifact = highest[0]
            manifest = artifact.manifest
            checkpoint_signature = artifact.signature
            certificate_signatures = artifact.certificate_signatures
            finalization_signature = artifact.finalization_signature
            finalization_bundle_signatures = artifact.finalization_bundle_signatures
            checkpoint_id = _manifest_id(manifest)
            sequence = manifest["sequence"]
        signature = self.private_key.sign(
            _freshness_message(self.member.witness_id, memory_id, nonce, checkpoint_id, sequence)
        )
        return FreshnessAttestation(
            self.member.witness_id, memory_id, nonce, manifest,
            checkpoint_signature, certificate_signatures, finalization_signature,
            finalization_bundle_signatures, signature,
        )

    def _validate_parent(self, manifest: dict[str, Any]) -> None:
        signed = [artifact for artifact in self.artifacts() if not artifact.prepared and artifact.signature is not None]
        if not signed:
            if manifest["sequence"] != 1 or manifest["parent_checkpoint_id"] is not None:
                raise RecoveryProtocolError("HOLD_WITNESS_MISSING_PARENT_HISTORY")
            return
        latest = max(signed, key=lambda item: item.manifest["sequence"])
        expected_sequence = latest.manifest["sequence"] + 1
        if manifest["sequence"] != expected_sequence or manifest["parent_checkpoint_id"] != _manifest_id(latest.manifest):
            raise RecoveryProtocolError("HOLD_WITNESS_STALE_PARENT")
        conflicts = [item for item in signed if item.manifest["sequence"] == manifest["sequence"]]
        if any(_manifest_id(item.manifest) != _manifest_id(manifest) for item in conflicts):
            raise RecoveryProtocolError("HOLD_WITNESS_EQUIVOCATION_LOCK")


def _verify_proposal(manifest: dict[str, Any], signature: bytes | None) -> None:
    if type(signature) is not bytes or len(signature) != 64:
        raise RecoveryProtocolError("HOLD_PUBLISHER_SIGNATURE_MISSING")
    if manifest["action"] == "SUCCESSION":
        if manifest["next_writer_public_key"] is None or manifest["next_writer_key_id"] is None:
            raise RecoveryProtocolError("HOLD_SUCCESSION_TARGET_MISSING")
        public_key = manifest["next_writer_public_key"]
        message = _succession_message(manifest)
    else:
        public_key = manifest["writer_public_key"]
        message = _proposal_message(manifest)
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key)).verify(
            signature, message
        )
    except (ValueError, TypeError) as exc:
        raise RecoveryProtocolError("HOLD_PUBLISHER_SIGNATURE_INVALID") from exc
    except Exception as exc:
        raise RecoveryProtocolError("HOLD_PUBLISHER_SIGNATURE_INVALID") from exc


def _aad(memory_id: str, archive_id: str) -> bytes:
    return _canonical({"format": FORMAT, "memory_id": memory_id, "archive_id": archive_id})


def _encrypt_snapshot(memory_id: str, archive_id: str, snapshot: bytes) -> tuple[bytes, bytes, str]:
    if type(snapshot) is not bytes or len(snapshot) > MAX_SNAPSHOT_BYTES:
        raise RecoveryProtocolError("HOLD_SNAPSHOT_SIZE_LIMIT")
    key = secrets.token_bytes(32)
    nonce = secrets.token_bytes(12)
    ciphertext = AESGCM(key).encrypt(nonce, snapshot, _aad(memory_id, archive_id))
    content_mac = hmac.new(key, b"ARIO-MEMORY-CONTENT-V0.2\x00" + snapshot, hashlib.sha256).hexdigest()
    return key, nonce + ciphertext, content_mac


def _decrypt_snapshot(manifest: dict[str, Any], key: bytes, ciphertext: bytes) -> bytes:
    nonce = bytes.fromhex(manifest["nonce"])
    if len(ciphertext) != manifest["ciphertext_length"]:
        raise RecoveryProtocolError("HOLD_ARCHIVE_CIPHERTEXT_LENGTH")
    if not hmac.compare_digest(_sha256(ciphertext), manifest["ciphertext_sha256"]):
        raise RecoveryProtocolError("HOLD_ARCHIVE_CIPHERTEXT_DIGEST")
    try:
        snapshot = AESGCM(key).decrypt(nonce, ciphertext, _aad(manifest["memory_id"], manifest["archive_id"]))
    except Exception as exc:
        raise RecoveryProtocolError("HOLD_ARCHIVE_AEAD_AUTHENTICATION") from exc
    expected_mac = hmac.new(key, b"ARIO-MEMORY-CONTENT-V0.2\x00" + snapshot, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_mac, manifest["content_mac"]):
        raise RecoveryProtocolError("HOLD_ARCHIVE_CONTENT_COMMITMENT")
    if len(snapshot) != manifest["plaintext_length"]:
        raise RecoveryProtocolError("HOLD_ARCHIVE_PLAINTEXT_LENGTH")
    return snapshot


def _new_manifest(
    *, memory_id: str,
    sequence: int,
    parent_checkpoint_id: str | None,
    action: str,
    writer_key_id: str,
    writer_public_key: bytes,
    next_writer_key_id: str | None,
    next_writer_public_key: bytes | None,
    witness_set: WitnessSet,
    archive_id: str,
    nonce: bytes,
    ciphertext: bytes,
    content_mac: str,
    snapshot_length: int,
    shares: dict[str, tuple[int, int]],
) -> dict[str, Any]:
    manifest = {
        "format": FORMAT,
        "schema_version": SCHEMA_VERSION,
        "memory_id": memory_id,
        "sequence": sequence,
        "parent_checkpoint_id": parent_checkpoint_id,
        "encryption_profile": "AES-256-GCM",
        "sharing_profile": "SHAMIR-3-OF-5-P521",
        "signature_profile": "Ed25519",
        "action": action,
        "writer_key_id": writer_key_id,
        "writer_public_key": writer_public_key.hex(),
        "next_writer_key_id": next_writer_key_id,
        "next_writer_public_key": next_writer_public_key.hex() if next_writer_public_key is not None else None,
        "witness_set_id": witness_set.set_id,
        "archive_id": archive_id,
        "nonce": nonce.hex(),
        "ciphertext_sha256": _sha256(ciphertext),
        "plaintext_length": snapshot_length,
        "ciphertext_length": len(ciphertext),
        "content_mac": content_mac,
        "share_commitments": {key: _sha256(_share_bytes(value)) for key, value in sorted(shares.items())},
    }
    return _validate_manifest(manifest, witness_set)


@dataclass(frozen=True)
class _Chain:
    manifests: tuple[dict[str, Any], ...]
    checkpoint_ids: tuple[str, ...]
    pending_ids: tuple[str, ...]
    superseded_ids: tuple[str, ...]
    diagnostics: tuple[str, ...]

    @property
    def head(self) -> dict[str, Any] | None:
        return self.manifests[-1] if self.manifests else None

    @property
    def head_id(self) -> str | None:
        return self.checkpoint_ids[-1] if self.checkpoint_ids else None


class RecoveryFederation:
    """Client-side coordinator; holds no persistent archive bytes or secret key."""

    def __init__(
        self,
        memory_id: str,
        witness_set: WitnessSet,
        nodes: tuple[WitnessNode, ...],
        initial_writer_key_id: str,
        initial_writer_public_key: bytes,
    ) -> None:
        if not _safe_label(memory_id) or not _safe_label(initial_writer_key_id):
            raise RecoveryProtocolError("HOLD_INVALID_BOOTSTRAP")
        if type(initial_writer_public_key) is not bytes or len(initial_writer_public_key) != 32:
            raise RecoveryProtocolError("HOLD_INVALID_BOOTSTRAP")
        if type(nodes) is not tuple or {node.member.witness_id for node in nodes} != {member.witness_id for member in witness_set.members}:
            raise RecoveryProtocolError("HOLD_WITNESS_ADAPTER_SET_MISMATCH")
        self.memory_id = memory_id
        self.witness_set = witness_set
        self.nodes = tuple(sorted(nodes, key=lambda node: node.member.witness_id))
        self.initial_writer_key_id = initial_writer_key_id
        self.initial_writer_public_key = initial_writer_public_key

    def _artifacts(
        self, *, include_prepared: bool = True,
    ) -> tuple[list[StoredArtifact], tuple[str, ...]]:
        artifacts: list[StoredArtifact] = []
        diagnostics: list[str] = []
        for node in self.nodes:
            try:
                artifacts.extend(
                    item for item in node.artifacts()
                    if include_prepared or not item.prepared
                )
            except RecoveryProtocolError as exc:
                diagnostics.append(f"{node.member.witness_id}:{exc.code}")
        return artifacts, tuple(sorted(diagnostics))

    def _checkpoint_progress(
        self, checkpoint_id: str, artifacts: list[StoredArtifact]
    ) -> dict[str, Any]:
        matching = [item for item in artifacts if _manifest_id(item.manifest) == checkpoint_id]
        if not matching:
            raise RecoveryProtocolError("HOLD_PENDING_ARTIFACT_UNAVAILABLE")
        manifest = matching[0].manifest
        signatures: set[str] = set()
        votes_by_certificate: dict[str, set[str]] = {}
        replicas_by_bundle: dict[str, set[str]] = {}
        for item in matching:
            if item.signature is not None:
                try:
                    member = self.witness_set.member(item.witness_id)
                    Ed25519PublicKey.from_public_bytes(bytes.fromhex(member.public_key_hex)).verify(
                        item.signature, _checkpoint_message(manifest)
                    )
                    signatures.add(item.witness_id)
                except Exception:
                    pass
            if item.finalization_signature is None or not item.certificate_signatures:
                continue
            try:
                certificate_signatures = _valid_checkpoint_signature_map(
                    manifest, item.certificate_signatures, self.witness_set
                )
                if len(certificate_signatures) < self.witness_set.quorum:
                    continue
                certificate = _checkpoint_certificate_bytes(checkpoint_id, certificate_signatures)
                if _verify_finalization_signature(
                    item.witness_id, item.finalization_signature,
                    manifest, certificate, self.witness_set,
                ):
                    certificate_id = _sha256(certificate)
                    votes_by_certificate.setdefault(certificate_id, set()).add(item.witness_id)
                if _valid_finalized_artifact(item, self.witness_set):
                    bundle_id = _sha256(_finalization_bundle_bytes(
                        checkpoint_id,
                        item.certificate_signatures or {},
                        item.finalization_bundle_signatures or {},
                    ))
                    replicas_by_bundle.setdefault(bundle_id, set()).add(item.witness_id)
            except RecoveryProtocolError:
                continue
        finalization_votes = max(
            (len(votes) for votes in votes_by_certificate.values()), default=0
        )
        finalized_replicas = max(
            (len(replicas) for replicas in replicas_by_bundle.values()), default=0
        )
        if finalized_replicas >= self.witness_set.quorum:
            phase = "FINALIZED"
        elif finalized_replicas:
            phase = "PARTIAL_FINALIZED"
        elif finalization_votes >= self.witness_set.quorum:
            phase = "FINALIZATION_QUORUM"
        elif len(signatures) >= self.witness_set.quorum:
            phase = "CERTIFIED"
        elif signatures:
            phase = "PARTIALLY_SIGNED"
        else:
            phase = "PREPARED"
        return {
            "checkpoint_id": checkpoint_id,
            "sequence": manifest["sequence"],
            "phase": phase,
            "prepared_witnesses": len({item.witness_id for item in matching if item.prepared}),
            "signatures": len(signatures),
            "finalization_votes": finalization_votes,
            "finalized_replicas": finalized_replicas,
        }

    def _select_pending_candidate(
        self, checkpoint_ids: tuple[str, ...], artifacts: list[StoredArtifact]
    ) -> str:
        if not checkpoint_ids:
            raise RecoveryProtocolError("NO_PENDING_PUBLICATION")
        progress = [self._checkpoint_progress(item, artifacts) for item in checkpoint_ids]
        certified = [item["checkpoint_id"] for item in progress if item["signatures"] >= self.witness_set.quorum]
        if len(certified) > 1:
            raise RecoveryProtocolError("UNRESOLVED_CONFLICTING_QUORUM_CHECKPOINTS")
        if certified:
            return certified[0]
        if len(checkpoint_ids) == 1:
            return checkpoint_ids[0]
        if all(item["signatures"] == 0 for item in progress):
            return min(checkpoint_ids)
        raise RecoveryProtocolError("UNRESOLVED_CONFLICTING_PENDING_PUBLICATIONS")

    def _resolve_chain(self, *, allow_pending: bool = True) -> _Chain:
        artifacts, diagnostics = self._artifacts()
        grouped: dict[int, dict[str, dict[str, Any]]] = {}
        for artifact in artifacts:
            try:
                manifest = _validate_manifest(artifact.manifest, self.witness_set)
                if manifest["memory_id"] != self.memory_id:
                    continue
            except RecoveryProtocolError:
                continue
            checkpoint_id = _manifest_id(manifest)
            entry = grouped.setdefault(manifest["sequence"], {}).setdefault(checkpoint_id, {
                "manifest": manifest,
                "signatures": {},
                "proposal_signatures": [],
                "finalizations": {},
            })
            if artifact.proposal_signature and artifact.proposal_signature not in entry["proposal_signatures"]:
                entry["proposal_signatures"].append(artifact.proposal_signature)
            if artifact.prepared or artifact.signature is None:
                continue
            try:
                member = self.witness_set.member(artifact.witness_id)
                Ed25519PublicKey.from_public_bytes(bytes.fromhex(member.public_key_hex)).verify(
                    artifact.signature, _checkpoint_message(manifest)
                )
            except Exception:
                continue
            entry["signatures"][artifact.witness_id] = artifact.signature
            if not _valid_finalized_artifact(artifact, self.witness_set):
                continue
            bundle_id = _sha256(_finalization_bundle_bytes(
                checkpoint_id, artifact.certificate_signatures or {},
                artifact.finalization_bundle_signatures or {},
            ))
            finalization = entry["finalizations"].setdefault(bundle_id, {
                "certificate_signatures": artifact.certificate_signatures,
                "finalization_signatures": artifact.finalization_bundle_signatures,
                "replicas": set(),
            })
            finalization["replicas"].add(artifact.witness_id)

        manifests: list[dict[str, Any]] = []
        checkpoint_ids: list[str] = []
        expected_writer_id = self.initial_writer_key_id
        expected_writer_public = self.initial_writer_public_key.hex()
        previous_id: str | None = None
        sequence = 1
        pending_ids: list[str] = []
        superseded_ids: list[str] = []
        while True:
            candidates = grouped.get(sequence, {})
            certified = [
                (checkpoint_id, entry) for checkpoint_id, entry in candidates.items()
                if len(entry["signatures"]) >= self.witness_set.quorum
            ]
            if len(certified) > 1:
                raise RecoveryProtocolError("UNRESOLVED_CONFLICTING_QUORUM_CHECKPOINTS")
            committed = [
                (checkpoint_id, entry) for checkpoint_id, entry in certified
                if any(
                    len(finalization["replicas"]) >= self.witness_set.quorum
                    for finalization in entry["finalizations"].values()
                )
            ]
            if len(committed) > 1:
                raise RecoveryProtocolError("UNRESOLVED_CONFLICTING_QUORUM_CHECKPOINTS")
            if not committed:
                pending_ids.extend(candidates.keys())
                if any(key > sequence for key in grouped):
                    raise RecoveryProtocolError("HOLD_CHECKPOINT_CHAIN_GAP")
                break
            checkpoint_id, entry = committed[0]
            superseded_ids.extend(item for item in candidates if item != checkpoint_id)
            manifest = entry["manifest"]
            if manifest["parent_checkpoint_id"] != previous_id:
                raise RecoveryProtocolError("HOLD_CHECKPOINT_PARENT_MISMATCH")
            if manifest["writer_key_id"] != expected_writer_id or manifest["writer_public_key"] != expected_writer_public:
                raise RecoveryProtocolError("HOLD_PUBLISHER_AUTHORITY_TRANSITION_INVALID")
            proposal_valid = False
            for signature in entry["proposal_signatures"]:
                try:
                    _verify_proposal(manifest, signature)
                    proposal_valid = True
                    break
                except RecoveryProtocolError:
                    continue
            if not proposal_valid:
                raise RecoveryProtocolError("HOLD_CHECKPOINT_PROPOSAL_NOT_VERIFIABLE")
            if manifest["action"] == "SUCCESSION":
                if manifest["next_writer_key_id"] == expected_writer_id or manifest["next_writer_public_key"] == expected_writer_public:
                    raise RecoveryProtocolError("HOLD_INVALID_SUCCESSOR_KEY_REUSE")
                expected_writer_id = manifest["next_writer_key_id"]
                expected_writer_public = manifest["next_writer_public_key"]
            manifests.append(manifest)
            checkpoint_ids.append(checkpoint_id)
            previous_id = checkpoint_id
            sequence += 1
        if pending_ids and not allow_pending:
            raise RecoveryProtocolError("PENDING_PUBLICATION_REQUIRES_RESUMPTION")
        return _Chain(
            tuple(manifests), tuple(checkpoint_ids),
            tuple(sorted(set(pending_ids))), tuple(sorted(set(superseded_ids))), diagnostics,
        )

    def inspect(self) -> dict[str, Any]:
        chain = self._resolve_chain()
        failed_witness_ids = {item.split(":", 1)[0] for item in chain.diagnostics}
        readable_witnesses = sum(node.member.witness_id not in failed_witness_ids for node in self.nodes)
        artifacts, _ = self._artifacts()
        pending_progress = [
            self._checkpoint_progress(item, artifacts) for item in chain.pending_ids
        ]
        superseded_progress = [
            self._checkpoint_progress(item, artifacts) for item in chain.superseded_ids
        ]
        return {
            "status": "PENDING_PUBLICATION" if chain.pending_ids else "LATEST_KNOWN",
            "history_status": "LATEST_KNOWN" if chain.head else "NO_FINALIZED_HISTORY",
            "head_phase": "FINALIZED" if chain.head else "NONE",
            "freshness_status": "FRESHNESS_UNKNOWN",
            "sequence": chain.head["sequence"] if chain.head else 0,
            "checkpoint_id": chain.head_id,
            "pending_checkpoint_ids": chain.pending_ids,
            "pending_publications": pending_progress,
            "superseded_checkpoint_ids": chain.superseded_ids,
            "superseded_publications": superseded_progress,
            "available_witnesses": readable_witnesses,
            "quorum": self.witness_set.quorum,
            "diagnostics": chain.diagnostics,
        }

    def publish(
        self,
        snapshot: bytes,
        *,
        writer_key_id: str,
        writer_private_key: Ed25519PrivateKey,
        available_witness_ids: set[str] | None = None,
        sign_limit: int | None = None,
        finalize_limit: int | None = None,
        commit_limit: int | None = None,
    ) -> PublicationResult:
        chain = self._resolve_chain()
        if chain.pending_ids:
            raise RecoveryProtocolError("PENDING_PUBLICATION_REQUIRES_RESUMPTION")
        current_writer_id = chain.head["next_writer_key_id"] if chain.head and chain.head["action"] == "SUCCESSION" else chain.head["writer_key_id"] if chain.head else self.initial_writer_key_id
        current_writer_pub = chain.head["next_writer_public_key"] if chain.head and chain.head["action"] == "SUCCESSION" else chain.head["writer_public_key"] if chain.head else self.initial_writer_public_key.hex()
        if writer_key_id != current_writer_id or writer_private_key.public_key().public_bytes_raw().hex() != current_writer_pub:
            raise RecoveryProtocolError("HOLD_UNAUTHORIZED_PUBLISHER")
        return self._prepare_and_sign(
            snapshot,
            sequence=(chain.head["sequence"] + 1) if chain.head else 1,
            parent_checkpoint_id=chain.head_id,
            action="SNAPSHOT",
            writer_key_id=writer_key_id,
            writer_public_key=bytes.fromhex(current_writer_pub),
            next_writer_key_id=None,
            next_writer_public_key=None,
            writer_private_key=writer_private_key,
            available_witness_ids=available_witness_ids,
            sign_limit=sign_limit,
            finalize_limit=finalize_limit,
            commit_limit=commit_limit,
        )

    def _prepare_and_sign(
        self,
        snapshot: bytes,
        *,
        sequence: int,
        parent_checkpoint_id: str | None,
        action: str,
        writer_key_id: str,
        writer_public_key: bytes,
        next_writer_key_id: str | None,
        next_writer_public_key: bytes | None,
        writer_private_key: Ed25519PrivateKey | None,
        available_witness_ids: set[str] | None,
        sign_limit: int | None,
        finalize_limit: int | None,
        commit_limit: int | None,
        reused_archive: tuple[str, bytes, bytes, str, dict[str, tuple[int, int]]] | None = None,
    ) -> PublicationResult:
        if sign_limit is not None and (type(sign_limit) is not int or sign_limit < 0):
            raise RecoveryProtocolError("HOLD_INVALID_SIGN_LIMIT")
        if finalize_limit is not None and (type(finalize_limit) is not int or finalize_limit < 0):
            raise RecoveryProtocolError("HOLD_INVALID_FINALIZE_LIMIT")
        if commit_limit is not None and (type(commit_limit) is not int or commit_limit < 0):
            raise RecoveryProtocolError("HOLD_INVALID_COMMIT_LIMIT")
        archive_id = uuid.uuid4().hex
        if reused_archive is None:
            key, nonce_and_ciphertext, content_mac = _encrypt_snapshot(self.memory_id, archive_id, snapshot)
            nonce, ciphertext = nonce_and_ciphertext[:12], nonce_and_ciphertext[12:]
            split = _split_secret(key)
            shares = {member.witness_id: split[index] for index, member in enumerate(sorted(self.witness_set.members, key=lambda item: item.witness_id))}
        else:
            archive_id, nonce, ciphertext, content_mac, shares = reused_archive
            snapshot = b""
            old = self._resolve_chain(allow_pending=False).head
            if old is None:
                raise RecoveryProtocolError("HOLD_NO_ARCHIVE_TO_REUSE")
            manifest = _new_manifest(
                memory_id=self.memory_id, sequence=sequence,
                parent_checkpoint_id=parent_checkpoint_id, action=action,
                writer_key_id=writer_key_id, writer_public_key=writer_public_key,
                next_writer_key_id=next_writer_key_id,
                next_writer_public_key=next_writer_public_key,
                witness_set=self.witness_set, archive_id=archive_id,
                nonce=nonce, ciphertext=ciphertext, content_mac=content_mac,
                snapshot_length=old["plaintext_length"], shares=shares,
            )
            proposal_signature = (
                writer_private_key.sign(_succession_message(manifest))
                if action == "SUCCESSION" and writer_private_key is not None else None
            )
            return self._sign_manifest(
                manifest, ciphertext, shares, proposal_signature,
                available_witness_ids, sign_limit, finalize_limit, commit_limit,
            )
        manifest = _new_manifest(
            memory_id=self.memory_id, sequence=sequence,
            parent_checkpoint_id=parent_checkpoint_id, action=action,
            writer_key_id=writer_key_id, writer_public_key=writer_public_key,
            next_writer_key_id=next_writer_key_id,
            next_writer_public_key=next_writer_public_key,
            witness_set=self.witness_set, archive_id=archive_id,
            nonce=nonce, ciphertext=ciphertext, content_mac=content_mac,
            snapshot_length=len(snapshot), shares=shares,
        )
        if writer_private_key is None:
            proposal_signature = None
        elif action == "SUCCESSION":
            proposal_signature = writer_private_key.sign(_succession_message(manifest))
        else:
            proposal_signature = writer_private_key.sign(_proposal_message(manifest))
        return self._sign_manifest(
            manifest, ciphertext, shares, proposal_signature,
            available_witness_ids, sign_limit, finalize_limit, commit_limit,
        )

    def _sign_manifest(
        self,
        manifest: dict[str, Any],
        ciphertext: bytes,
        shares: dict[str, tuple[int, int]],
        proposal_signature: bytes | None,
        available_witness_ids: set[str] | None,
        sign_limit: int | None,
        finalize_limit: int | None,
        commit_limit: int | None,
    ) -> PublicationResult:
        checkpoint_id = _manifest_id(manifest)
        available = available_witness_ids if available_witness_ids is not None else {node.member.witness_id for node in self.nodes}
        eligible = available.intersection(shares)
        prepared = 0
        for node in self.nodes:
            if node.member.witness_id not in eligible:
                continue
            try:
                node.prepare(manifest, ciphertext, shares[node.member.witness_id], proposal_signature)
                prepared += 1
            except RecoveryProtocolError as exc:
                if exc.code != "WITNESS_UNAVAILABLE":
                    raise
        signed_this_round = 0
        for node in self.nodes:
            if node.member.witness_id not in eligible:
                continue
            if sign_limit is not None and signed_this_round >= sign_limit:
                break
            try:
                node.sign_prepared(checkpoint_id)
                signed_this_round += 1
            except RecoveryProtocolError as exc:
                if exc.code not in ("WITNESS_UNAVAILABLE", "HOLD_WITNESS_STALE_PARENT", "HOLD_WITNESS_EQUIVOCATION_LOCK", "HOLD_WITNESS_MISSING_PARENT_HISTORY"):
                    raise
        artifacts, _ = self._artifacts()
        checkpoint_signatures = {
            item.witness_id: item.signature for item in artifacts
            if not item.prepared and _manifest_id(item.manifest) == checkpoint_id
            and item.signature is not None
        }
        finalization_votes, finalized = self._finalize_checkpoint(
            checkpoint_id, checkpoint_signatures, eligible, finalize_limit, commit_limit
        )
        return PublicationResult(
            self._publication_status(len(checkpoint_signatures), finalization_votes, finalized),
            checkpoint_id, manifest["sequence"], len(checkpoint_signatures), prepared,
            finalized, finalization_votes,
        )

    def _publication_status(
        self, signatures: int, finalization_votes: int, finalized_replicas: int
    ) -> str:
        if signatures < self.witness_set.quorum:
            return "PENDING_WITNESS_QUORUM"
        if finalization_votes < self.witness_set.quorum:
            return "PENDING_FINALIZATION"
        if finalized_replicas < self.witness_set.quorum:
            return "PENDING_FINAL_BUNDLE"
        return "COMMITTED"

    def _finalize_checkpoint(
        self,
        checkpoint_id: str,
        checkpoint_signatures: dict[str, bytes],
        available_witness_ids: set[str],
        finalize_limit: int | None,
        commit_limit: int | None,
    ) -> tuple[int, int]:
        artifacts, _ = self._artifacts()
        manifest = next((item.manifest for item in artifacts if _manifest_id(item.manifest) == checkpoint_id), None)
        if manifest is None:
            return 0, 0
        checkpoint_signatures = _valid_checkpoint_signature_map(
            manifest, checkpoint_signatures, self.witness_set
        )
        if len(checkpoint_signatures) < self.witness_set.quorum:
            return 0, 0
        certificate = _checkpoint_certificate_bytes(checkpoint_id, checkpoint_signatures)
        finalization_votes: dict[str, bytes] = {}
        for item in artifacts:
            if _manifest_id(item.manifest) != checkpoint_id or item.finalization_signature is None:
                continue
            if _verify_finalization_signature(
                item.witness_id, item.finalization_signature, manifest, certificate, self.witness_set
            ):
                finalization_votes[item.witness_id] = item.finalization_signature
        new_votes = 0
        for node in self.nodes:
            witness_id = node.member.witness_id
            if witness_id not in available_witness_ids or witness_id not in checkpoint_signatures or witness_id in finalization_votes:
                continue
            if finalize_limit is not None and new_votes >= finalize_limit:
                break
            try:
                finalization_votes[witness_id] = node.finalize(checkpoint_id, checkpoint_signatures)
                new_votes += 1
            except RecoveryProtocolError as exc:
                if exc.code not in ("WITNESS_UNAVAILABLE", "HOLD_FINALIZATION_RECORD_UNAVAILABLE"):
                    raise
        finalization_votes = _valid_finalization_signature_map(
            manifest, checkpoint_signatures, finalization_votes, self.witness_set
        )
        if len(finalization_votes) < self.witness_set.quorum:
            return len(finalization_votes), 0
        finalized_replicas = {
            item.witness_id for item in artifacts
            if _manifest_id(item.manifest) == checkpoint_id
            and item.finalization_bundle_signatures == _quorum_subset(finalization_votes)
            and _valid_finalized_artifact(item, self.witness_set)
        }
        new_replicas = 0
        for node in self.nodes:
            witness_id = node.member.witness_id
            if witness_id not in available_witness_ids or witness_id not in checkpoint_signatures or witness_id in finalized_replicas:
                continue
            if commit_limit is not None and new_replicas >= commit_limit:
                break
            try:
                node.commit_bundle(checkpoint_id, checkpoint_signatures, finalization_votes)
                finalized_replicas.add(witness_id)
                new_replicas += 1
            except RecoveryProtocolError as exc:
                if exc.code not in ("WITNESS_UNAVAILABLE", "HOLD_FINALIZATION_RECORD_UNAVAILABLE"):
                    raise
        return len(finalization_votes), len(finalized_replicas)

    def resume_pending(
        self,
        *,
        available_witness_ids: set[str] | None = None,
        sign_limit: int | None = None,
        finalize_limit: int | None = None,
        commit_limit: int | None = None,
    ) -> PublicationResult:
        if sign_limit is not None and (type(sign_limit) is not int or sign_limit < 0):
            raise RecoveryProtocolError("HOLD_INVALID_SIGN_LIMIT")
        if finalize_limit is not None and (type(finalize_limit) is not int or finalize_limit < 0):
            raise RecoveryProtocolError("HOLD_INVALID_FINALIZE_LIMIT")
        if commit_limit is not None and (type(commit_limit) is not int or commit_limit < 0):
            raise RecoveryProtocolError("HOLD_INVALID_COMMIT_LIMIT")
        chain = self._resolve_chain()
        if not chain.pending_ids:
            raise RecoveryProtocolError("NO_PENDING_PUBLICATION")
        artifacts, _ = self._artifacts()
        checkpoint_id = self._select_pending_candidate(chain.pending_ids, artifacts)
        candidates = [item for item in artifacts if _manifest_id(item.manifest) == checkpoint_id]
        if not candidates:
            raise RecoveryProtocolError("HOLD_PENDING_ARTIFACT_UNAVAILABLE")
        manifest = candidates[0].manifest
        ciphertexts = {item.ciphertext for item in candidates if item.ciphertext is not None}
        proposals = {item.proposal_signature for item in candidates if item.proposal_signature}
        if len(ciphertexts) > 1 or len(proposals) > 1:
            raise RecoveryProtocolError("HOLD_PENDING_ARTIFACT_DISAGREEMENT")
        available = available_witness_ids if available_witness_ids is not None else {node.member.witness_id for node in self.nodes}
        signed_this_round = 0
        prepared_count = len(candidates)
        for node in self.nodes:
            if node.member.witness_id not in available:
                continue
            if sign_limit is not None and signed_this_round >= sign_limit:
                continue
            try:
                node.sign_prepared(checkpoint_id)
                signed_this_round += 1
            except RecoveryProtocolError as exc:
                if exc.code not in (
                    "WITNESS_UNAVAILABLE", "HOLD_PREPARED_ARTIFACT_UNAVAILABLE",
                    "HOLD_WITNESS_STALE_PARENT", "HOLD_WITNESS_EQUIVOCATION_LOCK",
                    "HOLD_WITNESS_MISSING_PARENT_HISTORY",
                ):
                    raise
        refreshed, _ = self._artifacts()
        checkpoint_signatures = {
            item.witness_id: item.signature for item in refreshed
            if not item.prepared and _manifest_id(item.manifest) == checkpoint_id
            and item.signature is not None
        }
        finalization_votes, finalized = self._finalize_checkpoint(
            checkpoint_id, checkpoint_signatures, available, finalize_limit, commit_limit
        )
        return PublicationResult(
            self._publication_status(len(checkpoint_signatures), finalization_votes, finalized),
            checkpoint_id, manifest["sequence"], len(checkpoint_signatures), prepared_count,
            finalized, finalization_votes,
        )

    def recover_pending_proposal(
        self,
        *,
        checkpoint_id: str | None = None,
        release_grant: ShareReleaseGrant | None = None,
        requester_private_key: Ed25519PrivateKey | None = None,
    ) -> RecoveredPendingProposal:
        """Authenticate and decrypt one unfinished proposal without committing it."""
        chain = self._resolve_chain()
        if not chain.pending_ids:
            raise RecoveryProtocolError("NO_PENDING_PUBLICATION")
        artifacts, _ = self._artifacts()
        if checkpoint_id is None:
            checkpoint_id = self._select_pending_candidate(chain.pending_ids, artifacts)
        elif checkpoint_id not in chain.pending_ids:
            raise RecoveryProtocolError("HOLD_PENDING_CHECKPOINT_UNAVAILABLE")
        candidates = [item for item in artifacts if _manifest_id(item.manifest) == checkpoint_id]
        if not candidates:
            raise RecoveryProtocolError("HOLD_PENDING_ARTIFACT_UNAVAILABLE")
        manifests = {_canonical(item.manifest) for item in candidates}
        proposals = {item.proposal_signature for item in candidates if item.proposal_signature}
        if len(manifests) != 1 or len(proposals) != 1:
            raise RecoveryProtocolError("HOLD_PENDING_ARTIFACT_DISAGREEMENT")
        manifest = candidates[0].manifest
        _validate_manifest(manifest, self.witness_set)
        if manifest["memory_id"] != self.memory_id:
            raise RecoveryProtocolError("HOLD_PENDING_MEMORY_MISMATCH")
        expected_sequence = chain.head["sequence"] + 1 if chain.head else 1
        expected_parent = chain.head_id
        expected_writer_id = (
            chain.head["next_writer_key_id"]
            if chain.head and chain.head["action"] == "SUCCESSION"
            else chain.head["writer_key_id"] if chain.head else self.initial_writer_key_id
        )
        expected_writer_public = (
            chain.head["next_writer_public_key"]
            if chain.head and chain.head["action"] == "SUCCESSION"
            else chain.head["writer_public_key"] if chain.head else self.initial_writer_public_key.hex()
        )
        if (
            manifest["sequence"] != expected_sequence
            or manifest["parent_checkpoint_id"] != expected_parent
            or manifest["writer_key_id"] != expected_writer_id
            or manifest["writer_public_key"] != expected_writer_public
        ):
            raise RecoveryProtocolError("HOLD_PENDING_PARENT_OR_AUTHORITY_MISMATCH")
        proposal_signature = next(iter(proposals))
        _verify_proposal(manifest, proposal_signature)

        ciphertext_by_witness: dict[str, bytes] = {}
        for item in candidates:
            if item.ciphertext is None or _sha256(item.ciphertext) != manifest["ciphertext_sha256"]:
                continue
            previous = ciphertext_by_witness.get(item.witness_id)
            if previous is not None and previous != item.ciphertext:
                raise RecoveryProtocolError("HOLD_PENDING_ARCHIVE_REPLICA_CONFLICT")
            ciphertext_by_witness[item.witness_id] = item.ciphertext
        if len(ciphertext_by_witness) < self.witness_set.quorum:
            raise RecoveryProtocolError("HOLD_PENDING_ARCHIVE_REPLICA_THRESHOLD")
        ciphertext = next(iter(ciphertext_by_witness.values()))
        if any(item != ciphertext for item in ciphertext_by_witness.values()):
            raise RecoveryProtocolError("HOLD_PENDING_ARCHIVE_REPLICA_CONFLICT")

        grant, nonce, proof = self._release_request(
            manifest, checkpoint_id, release_grant, requester_private_key
        )
        nodes = {node.member.witness_id: node for node in self.nodes}
        shares: dict[str, tuple[int, int]] = {}
        for witness_id in sorted(ciphertext_by_witness):
            try:
                share = nodes[witness_id].release_pending_share(
                    checkpoint_id, grant, nonce, proof
                )
            except RecoveryProtocolError as exc:
                if exc.code == "WITNESS_UNAVAILABLE":
                    continue
                raise
            if _sha256(_share_bytes(share)) == manifest["share_commitments"].get(witness_id):
                shares[witness_id] = share
        if len(shares) < SHARE_THRESHOLD:
            raise RecoveryProtocolError("HOLD_INSUFFICIENT_RELEASED_SHARES")
        key = _combine_shares([shares[key] for key in sorted(shares)[:SHARE_THRESHOLD]])
        snapshot = _decrypt_snapshot(manifest, key, ciphertext)
        progress = self._checkpoint_progress(checkpoint_id, artifacts)
        return RecoveredPendingProposal(
            checkpoint_id=checkpoint_id,
            sequence=manifest["sequence"],
            snapshot=snapshot,
            manifest=manifest,
            proposal_signature=proposal_signature,
            phase=progress["phase"],
            witness_signatures=progress["signatures"],
            finalization_votes=progress["finalization_votes"],
            finalized_replicas=progress["finalized_replicas"],
        )

    def probe_currentness(
        self, *, freshness_nodes: tuple[WitnessNode, ...] | None = None
    ) -> FreshnessResult:
        nodes = self.nodes if freshness_nodes is None else freshness_nodes
        if type(nodes) is not tuple:
            raise RecoveryProtocolError("HOLD_INVALID_FRESHNESS_WITNESS_SET")
        if any(node.member not in self.witness_set.members for node in nodes):
            raise RecoveryProtocolError("HOLD_INVALID_FRESHNESS_WITNESS_SET")
        nonce = secrets.token_bytes(32)
        diagnostics: list[str] = []
        responses: list[FreshnessAttestation] = []
        candidates: dict[str, dict[str, Any]] = {}
        for node in nodes:
            try:
                attestation = node.attest_current_head(self.memory_id, nonce)
                member = self.witness_set.member(attestation.witness_id)
                checkpoint_id = _manifest_id(attestation.manifest) if attestation.manifest else None
                sequence = attestation.manifest["sequence"] if attestation.manifest else 0
                Ed25519PublicKey.from_public_bytes(bytes.fromhex(member.public_key_hex)).verify(
                    attestation.signature,
                    _freshness_message(attestation.witness_id, self.memory_id, nonce, checkpoint_id, sequence),
                )
                if attestation.nonce != nonce or attestation.memory_id != self.memory_id:
                    raise RecoveryProtocolError("HOLD_FRESHNESS_RESPONSE_BINDING")
                if attestation.manifest is not None:
                    manifest = _validate_manifest(attestation.manifest, self.witness_set)
                    if manifest["memory_id"] != self.memory_id or attestation.checkpoint_signature is None:
                        raise RecoveryProtocolError("HOLD_FRESHNESS_RESPONSE_BINDING")
                    Ed25519PublicKey.from_public_bytes(bytes.fromhex(member.public_key_hex)).verify(
                        attestation.checkpoint_signature, _checkpoint_message(manifest)
                    )
                    entry = candidates.setdefault(checkpoint_id, {
                        "manifest": manifest,
                        "checkpoint_signatures": {},
                        "finalizations": {},
                    })
                    entry["checkpoint_signatures"][attestation.witness_id] = attestation.checkpoint_signature
                    if attestation.certificate_signatures and attestation.finalization_bundle_signatures:
                        if (
                            attestation.certificate_signatures.get(attestation.witness_id) == attestation.checkpoint_signature
                            and _verify_finalization_certificate(
                                manifest, attestation.certificate_signatures,
                                attestation.finalization_bundle_signatures, self.witness_set,
                            )
                        ):
                            bundle_id = _sha256(_finalization_bundle_bytes(
                                checkpoint_id, attestation.certificate_signatures,
                                attestation.finalization_bundle_signatures,
                            ))
                            entry["finalizations"][bundle_id] = {
                                "certificate_signatures": attestation.certificate_signatures,
                                "finalization_signatures": attestation.finalization_bundle_signatures,
                            }
                responses.append(attestation)
            except (RecoveryProtocolError, ValueError, KeyError, TypeError) as exc:
                diagnostics.append(f"{node.member.witness_id}:{getattr(exc, 'code', 'INVALID_FRESHNESS_RESPONSE')}")
        if not candidates:
            return FreshnessResult("FRESHNESS_UNKNOWN", None, 0, len(responses), tuple(sorted(diagnostics)))
        max_sequence = max(entry["manifest"]["sequence"] for entry in candidates.values())
        highest_ids = [
            checkpoint_id for checkpoint_id, entry in candidates.items()
            if entry["manifest"]["sequence"] == max_sequence
        ]
        if len(highest_ids) != 1:
            diagnostics.append("UNRESOLVED_CONFLICTING_FRESHNESS_HEADS")
            return FreshnessResult("FRESHNESS_UNKNOWN", None, max_sequence, len(responses), tuple(sorted(diagnostics)))
        latest_id = highest_ids[0]
        latest = candidates[latest_id]
        finalized_quorum = any(
            len(item["finalization_signatures"]) >= self.witness_set.quorum
            for item in latest["finalizations"].values()
        )
        current_verified = len({item.witness_id for item in responses}) >= self.witness_set.quorum and finalized_quorum
        status = "CURRENT_VERIFIED" if current_verified else "FRESHNESS_UNKNOWN"
        if not current_verified and len({item.witness_id for item in responses}) < self.witness_set.quorum:
            diagnostics.append("FRESHNESS_WITNESS_QUORUM_UNAVAILABLE")
        elif not current_verified:
            diagnostics.append("LATEST_OBSERVED_CHECKPOINT_NOT_FINALIZED")
        return FreshnessResult(status, latest_id, max_sequence, len(responses), tuple(sorted(diagnostics)))

    def authorize_successor(
        self,
        next_writer_key_id: str,
        next_writer_private_key: Ed25519PrivateKey,
        *,
        available_witness_ids: set[str] | None = None,
        sign_limit: int | None = None,
        finalize_limit: int | None = None,
        commit_limit: int | None = None,
        release_grant: ShareReleaseGrant | None = None,
        requester_private_key: Ed25519PrivateKey | None = None,
    ) -> PublicationResult:
        chain = self._resolve_chain(allow_pending=False)
        if chain.head is None:
            raise RecoveryProtocolError("HOLD_NO_COMMITTED_SNAPSHOT")
        if not _safe_label(next_writer_key_id) or not isinstance(next_writer_private_key, Ed25519PrivateKey):
            raise RecoveryProtocolError("HOLD_INVALID_SUCCESSOR_KEY")
        next_writer_public_key = next_writer_private_key.public_key().public_bytes_raw()
        if chain.head["action"] == "SUCCESSION":
            writer_id = chain.head["next_writer_key_id"]
            writer_public = chain.head["next_writer_public_key"]
        else:
            writer_id = chain.head["writer_key_id"]
            writer_public = chain.head["writer_public_key"]
        if next_writer_key_id == writer_id or next_writer_public_key.hex() == writer_public:
            raise RecoveryProtocolError("HOLD_SUCCESSOR_KEY_MUST_CHANGE")
        recovered, key, old_shares = self._recover_material(
            chain.head, chain.head_id, release_grant=release_grant,
            requester_private_key=requester_private_key,
        )
        del recovered
        descriptor = chain.head
        reuse = (
            descriptor["archive_id"],
            bytes.fromhex(descriptor["nonce"]),
            self._ciphertext_for(chain.head_id),
            descriptor["content_mac"],
            old_shares,
        )
        # Reconstructing the key is a required custody-integrity check even though
        # the same data key and encrypted bytes are retained across this succession.
        if len(key) != 32:
            raise RecoveryProtocolError("HOLD_INVALID_DATA_KEY")
        return self._prepare_and_sign(
            b"", sequence=descriptor["sequence"] + 1,
            parent_checkpoint_id=chain.head_id, action="SUCCESSION",
            writer_key_id=writer_id, writer_public_key=bytes.fromhex(writer_public),
            next_writer_key_id=next_writer_key_id,
            next_writer_public_key=next_writer_public_key,
            writer_private_key=next_writer_private_key, available_witness_ids=available_witness_ids,
            sign_limit=sign_limit, finalize_limit=finalize_limit,
            commit_limit=commit_limit, reused_archive=reuse,
        )

    def _ciphertext_for(self, checkpoint_id: str) -> bytes:
        artifacts, _ = self._artifacts()
        found = [item.ciphertext for item in artifacts if _manifest_id(item.manifest) == checkpoint_id and item.ciphertext is not None]
        if not found:
            raise RecoveryProtocolError("HOLD_ARCHIVE_UNAVAILABLE")
        first = found[0]
        if any(item != first for item in found):
            raise RecoveryProtocolError("HOLD_ARCHIVE_REPLICA_CONFLICT")
        return first

    def _release_request(
        self,
        manifest: dict[str, Any],
        checkpoint_id: str,
        grant: ShareReleaseGrant | None,
        requester_private_key: Ed25519PrivateKey | None,
    ) -> tuple[ShareReleaseGrant, bytes, bytes]:
        if grant is None or requester_private_key is None:
            raise RecoveryProtocolError("HOLD_SHARE_RELEASE_AUTHORIZATION_REQUIRED")
        if type(grant) is not ShareReleaseGrant:
            raise RecoveryProtocolError("HOLD_SHARE_RELEASE_UNAUTHORIZED")
        if grant.memory_id != self.memory_id or grant.checkpoint_id != checkpoint_id:
            raise RecoveryProtocolError("HOLD_SHARE_RELEASE_GRANT_SCOPE")
        if requester_private_key.public_key().public_bytes_raw().hex() != grant.subject_public_key_hex:
            raise RecoveryProtocolError("HOLD_SHARE_RELEASE_UNAUTHORIZED")
        try:
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(self.witness_set.release_authority_public_key_hex)).verify(
                grant.signature, _release_grant_message(_release_grant_payload(grant))
            )
        except Exception as exc:
            raise RecoveryProtocolError("HOLD_SHARE_RELEASE_UNAUTHORIZED") from exc
        nonce = secrets.token_bytes(32)
        proof = requester_private_key.sign(_release_request_message(grant, nonce))
        return grant, nonce, proof

    def _recover_material(
        self,
        manifest: dict[str, Any],
        checkpoint_id: str,
        *,
        release_grant: ShareReleaseGrant | None,
        requester_private_key: Ed25519PrivateKey | None,
    ) -> tuple[bytes, bytes, dict[str, tuple[int, int]]]:
        grant, nonce, proof = self._release_request(
            manifest, checkpoint_id, release_grant, requester_private_key
        )
        artifacts, _ = self._artifacts(include_prepared=False)
        matching = [
            item for item in artifacts
            if _manifest_id(item.manifest) == checkpoint_id
            and item.signature is not None
            and _valid_finalized_artifact(item, self.witness_set)
        ]
        ciphertexts: list[bytes] = []
        replica_ids: set[str] = set()
        for artifact in matching:
            if artifact.ciphertext is not None and _sha256(artifact.ciphertext) == manifest["ciphertext_sha256"]:
                ciphertexts.append(artifact.ciphertext)
                replica_ids.add(artifact.witness_id)
        if len(replica_ids) < self.witness_set.quorum:
            raise RecoveryProtocolError("HOLD_ARCHIVE_REPLICA_THRESHOLD")
        ciphertext = ciphertexts[0]
        if any(candidate != ciphertext for candidate in ciphertexts):
            raise RecoveryProtocolError("HOLD_ARCHIVE_REPLICA_CONFLICT")
        nodes = {node.member.witness_id: node for node in self.nodes}
        shares: dict[str, tuple[int, int]] = {}
        for witness_id in sorted(replica_ids):
            try:
                share = nodes[witness_id].release_share(checkpoint_id, grant, nonce, proof)
            except RecoveryProtocolError as exc:
                if exc.code == "WITNESS_UNAVAILABLE":
                    continue
                raise
            if _sha256(_share_bytes(share)) == manifest["share_commitments"].get(witness_id):
                shares[witness_id] = share
        if len(shares) < SHARE_THRESHOLD:
            raise RecoveryProtocolError("HOLD_INSUFFICIENT_RELEASED_SHARES")
        key = _combine_shares([shares[key] for key in sorted(shares)[:SHARE_THRESHOLD]])
        snapshot = _decrypt_snapshot(manifest, key, ciphertext)
        return snapshot, key, shares

    def recover(
        self,
        *,
        checkpoint_id: str | None = None,
        expected_checkpoint_id: str | None = None,
        release_grant: ShareReleaseGrant | None = None,
        requester_private_key: Ed25519PrivateKey | None = None,
        freshness_nodes: tuple[WitnessNode, ...] | None = None,
    ) -> RecoveredSnapshot:
        chain = self._resolve_chain(allow_pending=True)
        if not chain.manifests or chain.head_id is None:
            raise RecoveryProtocolError("HOLD_NO_QUORUM_CHECKPOINT")
        requested_id = checkpoint_id or expected_checkpoint_id or chain.head_id
        if expected_checkpoint_id is not None and checkpoint_id is not None and expected_checkpoint_id != checkpoint_id:
            raise RecoveryProtocolError("STALE_CHECKPOINT_REFERENCE")
        try:
            target_index = chain.checkpoint_ids.index(requested_id)
        except ValueError as exc:
            raise RecoveryProtocolError("STALE_CHECKPOINT_REFERENCE") from exc
        target_manifest = chain.manifests[target_index]
        target_id = chain.checkpoint_ids[target_index]
        snapshot, _, _ = self._recover_material(
            target_manifest, target_id, release_grant=release_grant,
            requester_private_key=requester_private_key,
        )
        latest_id = chain.head_id
        latest_sequence = chain.head["sequence"]
        if chain.pending_ids:
            pending_artifacts, _ = self._artifacts()
            pending_manifests = [
                item.manifest for item in pending_artifacts
                if _manifest_id(item.manifest) in chain.pending_ids and item.manifest["memory_id"] == self.memory_id
            ]
            if pending_manifests:
                newest_pending = max(pending_manifests, key=lambda item: item["sequence"])
                if newest_pending["sequence"] > latest_sequence:
                    latest_id = _manifest_id(newest_pending)
                    latest_sequence = newest_pending["sequence"]
        freshness = (
            self.probe_currentness(freshness_nodes=freshness_nodes)
            if freshness_nodes is not None
            else FreshnessResult("FRESHNESS_UNKNOWN", latest_id, latest_sequence, 0, ("FRESHNESS_PROBE_NOT_REQUESTED",))
        )
        if freshness.latest_known_checkpoint_id is not None and freshness.latest_known_sequence >= latest_sequence:
            latest_id = freshness.latest_known_checkpoint_id
            latest_sequence = freshness.latest_known_sequence
        target_is_current = (
            freshness.status == "CURRENT_VERIFIED"
            and freshness.latest_known_checkpoint_id == target_id
            and latest_id == target_id
        )
        freshness_status = "CURRENT_VERIFIED" if target_is_current else "FRESHNESS_UNKNOWN"
        diagnostics = list(chain.diagnostics + freshness.diagnostics)
        if chain.pending_ids:
            diagnostics.append("PENDING_PUBLICATION_REQUIRES_RESUMPTION")
        if latest_id != target_id:
            diagnostics.append("RECOVERED_CHECKPOINT_NOT_LATEST_KNOWN")
        artifacts, artifact_diagnostics = self._artifacts(include_prepared=False)
        for item in artifacts:
            if _manifest_id(item.manifest) != target_id:
                continue
            if item.ciphertext is None or _sha256(item.ciphertext) != target_manifest["ciphertext_sha256"]:
                diagnostics.append(f"{item.witness_id}:ARCHIVE_CORRUPT_OR_MISSING")
        diagnostics.extend(artifact_diagnostics)
        history_status = "LATEST_KNOWN" if target_id == latest_id else "HISTORICAL_CHECKPOINT"
        statuses = ["AUTHENTIC_HISTORY", "RECOVERABLE_HISTORY", history_status, freshness_status]
        return RecoveredSnapshot(
            checkpoint_id=target_id,
            sequence=target_manifest["sequence"],
            snapshot=snapshot,
            diagnostics=tuple(sorted(set(diagnostics))),
            authenticity_status="AUTHENTIC_HISTORY",
            recoverability_status="RECOVERABLE_HISTORY",
            history_status=history_status,
            freshness_status=freshness_status,
            latest_known_checkpoint_id=latest_id,
            latest_known_sequence=latest_sequence,
            current_checkpoint_id=freshness.latest_known_checkpoint_id if freshness.status == "CURRENT_VERIFIED" else None,
            pending_checkpoint_ids=chain.pending_ids,
            statuses=tuple(statuses),
        )


def _demo() -> dict[str, Any]:
    from core.memory_consolidation import ConsolidationEngine
    from core.memory_snapshot import encode_cognitive_memory_snapshot, restore_cognitive_memory_snapshot
    from core.source_monitoring import SourceMonitoringGuard

    with tempfile.TemporaryDirectory(prefix="ario-memory-recovery-lab-") as temporary:
        root = Path(temporary)
        release_authority = Ed25519PrivateKey.generate()
        witness_set, nodes = make_disposable_witnesses(
            root / "witnesses", release_authority.public_key().public_bytes_raw()
        )
        writer = Ed25519PrivateKey.generate()
        federation = RecoveryFederation(
            "SYNTHETIC-MEMORY-001", witness_set, nodes, "writer-0",
            writer.public_key().public_bytes_raw(),
        )
        engine = ConsolidationEngine()
        guard = SourceMonitoringGuard(allowlisted_tools={"run_tests"})
        event = {"concept": "recovery-lab", "assertion": "synthetic memory sample"}
        event_hash = _sha256(json.dumps(event, sort_keys=True).encode())
        engine.ingest_event_stream([(event_hash, event)])
        snapshot = encode_cognitive_memory_snapshot(engine, guard)
        first = federation.publish(snapshot, writer_key_id="writer-0", writer_private_key=writer)
        requester = Ed25519PrivateKey.generate()
        grant = issue_share_release_grant(
            memory_id=federation.memory_id,
            checkpoint_id=first.checkpoint_id,
            subject_id="demo-recovery-client",
            subject_public_key=requester.public_key().public_bytes_raw(),
            authority_private_key=release_authority,
        )
        recovered = federation.recover(
            release_grant=grant, requester_private_key=requester,
            freshness_nodes=nodes,
        )
        fresh_engine, fresh_guard = ConsolidationEngine(), SourceMonitoringGuard(allowlisted_tools={"run_tests"})
        restore_cognitive_memory_snapshot(fresh_engine, fresh_guard, recovered.snapshot, expected_sha256=_sha256(recovered.snapshot))
        return {
            "status": "PASS" if first.status == "COMMITTED" and len(fresh_engine.nodes) == 1 else "FAIL",
            "profile": FORMAT,
            "witnesses": WITNESS_COUNT,
            "quorum": QUORUM,
            "snapshot_sha256": _sha256(recovered.snapshot),
            "restored_nodes": len(fresh_engine.nodes),
            "custody_independence": "NOT_ESTABLISHED_LOCAL_ADAPTERS",
            "trust_activation": "NONE",
        }


if __name__ == "__main__":
    print(json.dumps(_demo(), sort_keys=True, indent=2))
