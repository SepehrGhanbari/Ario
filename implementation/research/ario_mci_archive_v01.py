"""ARIO-MCI archive prototype: immutable LF-delimited byte segments.

Research only. Explicit pinned head; no automatic discovery, writer recovery,
runtime import, trust activation, or action authorization.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from research.w38_receipt_fd_guard import read_bounded_regular

MAX_SEGMENT = 16 * 1024 * 1024
MAX_MANIFEST = 4096
MAX_GENERATIONS = 10000
MAX_PAGE_SEGMENTS = 4
SCHEMA = "ARIO-MCI/SEGMENT/1"
HEX = re.compile(r"[0-9a-f]{64}")
SOURCE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate manifest key")
        result[key] = value
    return result


def _digest(value):
    return type(value) is str and HEX.fullmatch(value) is not None


@dataclass(frozen=True)
class SourceRef:
    source_id: str
    generation: str
    segment_sha256: str
    start: int
    end: int
    record_sha256: str


@dataclass(frozen=True)
class Cursor:
    source_id: str
    head: str
    next_segment: int


@dataclass(frozen=True)
class Segment:
    generation: str
    parent: str | None
    sequence: int
    start: int
    size: int
    events: int
    segment_sha256: str


@dataclass(frozen=True)
class Snapshot:
    source_id: str
    head: str | None
    segments: tuple[Segment, ...]


class Archive:
    """Dedicated local store; one cooperative publisher, explicit head pin.

    Each committed segment is an unchanged byte batch, not a new encoding of
    original records. Immutable metadata is one node per generation, not a
    growing manifest rewritten on each append. No mutable latest pointer.
    """

    def __init__(self, directory, source_id):
        if type(source_id) is not str or not SOURCE.fullmatch(source_id):
            raise ValueError("invalid source identity")
        self.root = Path(directory).absolute()
        if self.root.resolve() != self.root or not self.root.is_dir():
            raise ValueError("archive requires an existing dedicated directory")
        self.source_id = source_id

    def _path(self, kind, digest):
        if kind not in ("segment", "manifest") or not _digest(digest):
            raise ValueError("invalid artifact identity")
        return self.root / (kind + "-" + digest)

    def _read(self, kind, digest, limit):
        raw = read_bounded_regular(self._path(kind, digest), limit)
        if sha(raw) != digest:
            raise ValueError("artifact digest mismatch")
        return raw

    def _publish(self, kind, raw, limit):
        if len(raw) > limit:
            raise ValueError("artifact exceeds bound")
        digest = sha(raw)
        target = self._path(kind, digest)
        if target.exists():
            if self._read(kind, digest, limit) != raw:
                raise ValueError("artifact conflict")
            return digest
        fd, name = tempfile.mkstemp(prefix=".pending-", dir=self.root)
        try:
            with os.fdopen(fd, "wb") as stream:
                if stream.write(raw) != len(raw):
                    raise OSError("short artifact write")
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.link(name, target)
            except FileExistsError:
                if self._read(kind, digest, limit) != raw:
                    raise ValueError("artifact conflict")
        finally:
            Path(name).unlink(missing_ok=True)
        return digest

    def open_snapshot(self, head):
        """Validate metadata chain, not every segment's bytes.

        Missing/corrupt metadata prevents reconstructing the catalog. Missing
        segment bytes are exposed as coverage gaps by scan_original instead.
        """
        if head is not None and not _digest(head):
            raise ValueError("invalid snapshot head")
        nodes = []
        current = head
        seen = set()
        while current is not None:
            if current in seen or len(nodes) >= MAX_GENERATIONS:
                raise ValueError("manifest cycle or catalog budget exhausted")
            seen.add(current)
            raw = self._read("manifest", current, MAX_MANIFEST)
            body = json.loads(raw, object_pairs_hook=_unique)
            expected = {"schema", "source_id", "parent", "sequence", "start",
                        "size", "events", "segment_sha256"}
            if (type(body) is not dict or set(body) != expected or
                    canonical(body) != raw or body["schema"] != SCHEMA or
                    body["source_id"] != self.source_id):
                raise ValueError("invalid manifest")
            parent = body["parent"]
            if parent is not None and not _digest(parent):
                raise ValueError("invalid parent")
            if (not _digest(body["segment_sha256"]) or
                    any(type(body[k]) is not int for k in
                        ("sequence", "start", "size", "events")) or
                    body["start"] < 0 or not 1 <= body["size"] <= MAX_SEGMENT or
                    not 1 <= body["events"] <= body["size"]):
                raise ValueError("invalid segment bounds")
            nodes.append(Segment(current, parent, body["sequence"], body["start"],
                                 body["size"], body["events"], body["segment_sha256"]))
            current = parent
        nodes.reverse()
        offset = 0
        for i, node in enumerate(nodes):
            if node.sequence != i or node.start != offset:
                raise ValueError("noncontiguous manifest history")
            offset += node.size
        return Snapshot(self.source_id, head, tuple(nodes))

    def _checked_snapshot(self, snapshot):
        if type(snapshot) is not Snapshot or snapshot.source_id != self.source_id:
            raise ValueError("snapshot source mismatch")
        verified = self.open_snapshot(snapshot.head)
        if verified != snapshot:
            raise ValueError("snapshot catalog mismatch")
        return verified

    def append_batch(self, snapshot, raw):
        """Publish one complete batch, never modify prior segments.

        A failed publication may leave an orphan content blob. It is not
        visible from the supplied head. Explicit retry with the exact same
        parent and bytes is idempotent; no execution is repeated here.
        """
        snapshot = self._checked_snapshot(snapshot)
        if len(snapshot.segments) >= MAX_GENERATIONS:
            raise ValueError("catalog budget exhausted")
        if type(raw) is not bytes or not 1 <= len(raw) <= MAX_SEGMENT:
            raise ValueError("invalid segment bytes")
        if not raw.endswith(b"\n"):
            raise ValueError("incomplete batch; retain input separately")
        start = (snapshot.segments[-1].start + snapshot.segments[-1].size
                 if snapshot.segments else 0)
        content = self._publish("segment", raw, MAX_SEGMENT)
        body = {"schema": SCHEMA, "source_id": self.source_id,
                "parent": snapshot.head, "sequence": len(snapshot.segments),
                "start": start, "size": len(raw), "events": raw.count(b"\n"),
                "segment_sha256": content}
        head = self._publish("manifest", canonical(body), MAX_MANIFEST)
        return self.open_snapshot(head)

    def _segment(self, node):
        raw = self._read("segment", node.segment_sha256, MAX_SEGMENT)
        if (len(raw) != node.size or raw.count(b"\n") != node.events or
                not raw.endswith(b"\n")):
            raise ValueError("segment metadata mismatch")
        return raw

    def scan_original(self, snapshot, cursor=None, *, max_segments=1):
        """Direct physical LF scan, no derived summaries/index.

        Page limits are in segments; each is <=16 MiB. Complete is a property
        of the requested page only; callers accumulate every page's coverage.
        Bytes of malformed records remain visible, not silently filtered.
        """
        snapshot = self._checked_snapshot(snapshot)
        if type(max_segments) is not int or not 1 <= max_segments <= MAX_PAGE_SEGMENTS:
            raise ValueError("invalid page budget")
        if cursor is None:
            start = 0
        elif (type(cursor) is Cursor and cursor.source_id == self.source_id and
              cursor.head == snapshot.head and type(cursor.next_segment) is int and
              0 <= cursor.next_segment < len(snapshot.segments)):
            start = cursor.next_segment
        else:
            raise ValueError("cursor/snapshot mismatch")
        end = min(start + max_segments, len(snapshot.segments))
        records, coverage = [], []
        for node in snapshot.segments[start:end]:
            try:
                raw = self._segment(node)
            except (OSError, ValueError) as exc:
                coverage.append({"generation": node.generation, "start": node.start,
                                 "end": node.start + node.size,
                                 "status": "UNREADABLE_OR_INVALID",
                                 "error_type": type(exc).__name__})
                continue
            offset = node.start
            # Split on literal LF only, preserving CR and every other byte.
            for part in raw.split(b"\n")[:-1]:
                line = part + b"\n"
                ref = SourceRef(self.source_id, node.generation,
                                node.segment_sha256, offset, offset + len(line), sha(line))
                records.append((ref, line))
                offset += len(line)
            coverage.append({"generation": node.generation, "start": node.start,
                             "end": node.start + node.size, "status": "SEARCHED"})
        next_cursor = Cursor(self.source_id, snapshot.head, end) if end < len(snapshot.segments) else None
        return {"records": records, "coverage": coverage, "continuation": next_cursor,
                "page_complete": all(c["status"] == "SEARCHED" for c in coverage),
                "unsearched_segments_before": start,
                "unsearched_segments_after": len(snapshot.segments) - end}

    def read_original(self, snapshot, ref):
        snapshot = self._checked_snapshot(snapshot)
        if type(ref) is not SourceRef or ref.source_id != self.source_id:
            raise ValueError("source reference mismatch")
        node = next((n for n in snapshot.segments if n.generation == ref.generation), None)
        if (node is None or node.segment_sha256 != ref.segment_sha256 or
                type(ref.start) is not int or type(ref.end) is not int or
                not node.start <= ref.start < ref.end <= node.start + node.size or
                not _digest(ref.record_sha256)):
            raise ValueError("reference outside snapshot")
        raw = self._segment(node)
        a, b = ref.start - node.start, ref.end - node.start
        line = raw[a:b]
        if ((a and raw[a-1:a] != b"\n") or not line.endswith(b"\n") or
                line.count(b"\n") != 1 or sha(line) != ref.record_sha256):
            raise ValueError("record boundary or digest mismatch")
        return line

    def verify_legacy_prefix(self, snapshot, length, expected_sha256):
        """Compare old SHA-256 over concatenated original bytes, no rehash migration."""
        snapshot = self._checked_snapshot(snapshot)
        total = sum(n.size for n in snapshot.segments)
        if type(length) is not int or not 0 <= length <= total or not _digest(expected_sha256):
            raise ValueError("invalid historical prefix reference")
        remaining = length
        h = hashlib.sha256()
        for node in snapshot.segments:
            if not remaining:
                break
            raw = self._segment(node)
            take = min(remaining, len(raw))
            h.update(raw[:take])
            remaining -= take
        return h.hexdigest() == expected_sha256
