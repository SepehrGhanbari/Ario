"""ARIO-MCI v0.2: offline import, explicit adoption and disposable lookup.

No live migration, automatic recovery, model calls, or execution authority.
Single cooperative publisher; process interruption, not power-loss assurance.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, asdict
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import tempfile

from research import ario_mci_archive_v01 as v1
from research.w38_receipt_fd_guard import read_bounded_regular

MAX_RECORD = 256 * 1024
MAX_RECORDS = 1000
MAX_EXPERIENCE = 16 * 1024 * 1024
MAX_CONTROL = 2 * 1024 * 1024
MAX_INDEX_ROWS = 100000
PARSER = "ARIO-MCI/LF-NATIVE-EVENT/1"


def decode(raw):
    def reject(value):
        raise ValueError("nonfinite JSON constant")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=v1._unique,
                      parse_constant=reject)


def _stat_key(info):
    return (info.st_dev, info.st_ino, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


@dataclass(frozen=True)
class FilePin:
    path: str
    size: int
    sha256: str


@dataclass(frozen=True)
class ImportPlan:
    ledger: FilePin
    experience: tuple[FilePin, ...] = ()
    split_bytes: int = v1.MAX_SEGMENT


def _validate_pin(pin, root):
    if (type(pin) is not FilePin or type(pin.path) is not str
            or type(pin.size) is not int or pin.size < 0
            or not v1._digest(pin.sha256)):
        raise ValueError("invalid source pin")
    path = Path(pin.path)
    if (not path.is_absolute() or path.resolve() != path
            or path == root or root in path.parents or not path.is_file()):
        raise ValueError("source must be a separate pinned regular offline file")
    return path


def _envelope(name, raw):
    try:
        row = decode(raw)
        if (type(row) is not dict or set(row) != {"payload", "sha256"}
                or type(row["payload"]) is not dict
                or not v1._digest(row["sha256"])
                or v1.sha(v1.canonical(row["payload"])) != row["sha256"]
                or name != row["sha256"] + ".experience.json"):
            return None
        p = row["payload"]
        if (p.get("schema") != "ARIO-LOCAL-PLANNER-EXPERIENCE-1"
                or not v1._digest(p.get("scope"))
                or p.get("kind") not in ("DECISION", "OUTCOME", "CHOICE")):
            return None
        return row
    except (ValueError, UnicodeError, TypeError, RecursionError):
        return None


def _finish(line):
    try:
        obj = decode(line)
        if (type(obj) is dict and obj.get("event") == "WORKFLOW_FINISHED"
                and type(obj.get("workflow_id")) is str
                and obj.get("status") in ("COMPLETED", "STOPPED")):
            return (obj["workflow_id"], obj["status"])
    except (ValueError, UnicodeError, RecursionError):
        pass
    return None


class Repository(v1.Archive):
    """Extends the existing immutable store, not the live Memory engine."""

    def _path(self, kind, digest):
        if kind in ("opaque", "receipt", "intent", "adoption"):
            if not v1._digest(digest):
                raise ValueError("invalid artifact identity")
            return self.root / (kind + "-" + digest)
        return super()._path(kind, digest)

    def _document(self, kind, key, schema):
        raw = self._read(kind, key, MAX_CONTROL)
        obj = decode(raw)
        if (type(obj) is not dict or obj.get("schema") != schema
                or obj.get("source_id") != self.source_id
                or v1.canonical(obj) != raw):
            raise ValueError("invalid control artifact")
        return obj

    def _store_doc(self, kind, value):
        return self._publish(kind, v1.canonical(value), MAX_CONTROL)

    def import_legacy(self, plan):
        """Deterministic bootstrap from offline pins; explicit retry from start.

        The original files are never rewritten. Failure before a receipt can
        leave unadopted artifacts. Oversized records or tails explicitly fail;
        the original input remains intact. A receipt is not an adoption.
        """
        if (type(plan) is not ImportPlan or type(plan.experience) is not tuple
                or type(plan.split_bytes) is not int
                or not 1 <= plan.split_bytes <= v1.MAX_SEGMENT
                or len(plan.experience) > MAX_RECORDS):
            raise ValueError("invalid import plan")
        source = _validate_pin(plan.ledger, self.root)
        files = []
        total = 0
        for pin in plan.experience:
            path = _validate_pin(pin, self.root)
            if path == source or not path.name.endswith(".experience.json"):
                raise ValueError("invalid experience file")
            if any(x["name"] == path.name for x in files):
                raise ValueError("duplicate experience filename")
            raw = read_bounded_regular(path, MAX_RECORD)
            if len(raw) != pin.size or v1.sha(raw) != pin.sha256:
                raise ValueError("experience pin mismatch")
            total += len(raw)
            if total > MAX_EXPERIENCE:
                raise ValueError("experience import budget")
            blob = self._publish("opaque", raw, MAX_RECORD)
            files.append({"name": path.name, "size": len(raw), "blob": blob})
        files.sort(key=lambda row: row["name"])
        snapshot = self.open_snapshot(None)
        full = hashlib.sha256()
        batch = bytearray()
        pending = bytearray()
        count = 0
        with source.open("rb") as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode) or before.st_size != plan.ledger.size:
                raise ValueError("ledger pin length mismatch")
            while True:
                chunk = stream.read(min(64 * 1024, plan.split_bytes))
                if not chunk:
                    break
                count += len(chunk)
                if count > plan.ledger.size:
                    raise ValueError("ledger pin length mismatch")
                full.update(chunk)
                cursor = 0
                while cursor < len(chunk):
                    end = chunk.find(b"\n", cursor)
                    stop = len(chunk) if end == -1 else end + 1
                    pending.extend(chunk[cursor:stop])
                    if len(pending) > plan.split_bytes:
                        raise ValueError("oversized original record or tail; source retained")
                    cursor = stop
                    if end == -1:
                        break
                    if len(batch) + len(pending) > plan.split_bytes:
                        snapshot = self.append_batch(snapshot, bytes(batch))
                        batch.clear()
                    batch.extend(pending)
                    pending.clear()
            after = os.fstat(stream.fileno())
        if (_stat_key(before) != _stat_key(after)
                or count != plan.ledger.size or full.hexdigest() != plan.ledger.sha256):
            raise ValueError("ledger source pin mismatch")
        if batch:
            snapshot = self.append_batch(snapshot, bytes(batch))
        tail = None
        if pending:
            tail = {"offset": count - len(pending), "size": len(pending),
                    "blob": self._publish("opaque", bytes(pending), v1.MAX_SEGMENT)}
        value = {"schema": "ARIO-MCI/IMPORT/1", "source_id": self.source_id,
                 "plan_sha256": v1.sha(v1.canonical(asdict(plan))),
                 "head": snapshot.head, "size": count, "sha256": full.hexdigest(),
                 "split_bytes": plan.split_bytes, "files": files, "tail": tail,
                 "status": "INCOMPLETE_TAIL" if tail else "COMPLETE"}
        return self._store_doc("receipt", value)

    def verify_receipt(self, key):
        receipt = self._document("receipt", key, "ARIO-MCI/IMPORT/1")
        expected = {"schema", "source_id", "plan_sha256", "head", "size",
                    "sha256", "split_bytes", "files", "tail", "status"}
        if (set(receipt) != expected or not v1._digest(receipt["plan_sha256"])
                or not v1._digest(receipt["sha256"])
                or type(receipt["size"]) is not int or receipt["size"] < 0
                or type(receipt["split_bytes"]) is not int
                or not 1 <= receipt["split_bytes"] <= v1.MAX_SEGMENT
                or type(receipt["files"]) is not list
                or len(receipt["files"]) > MAX_RECORDS):
            raise ValueError("invalid import receipt")
        snapshot = self.open_snapshot(receipt["head"])
        h = hashlib.sha256()
        count = 0
        for node in snapshot.segments:
            raw = self._segment(node)
            if len(raw) > receipt["split_bytes"]:
                raise ValueError("receipt split policy mismatch")
            count += len(raw)
            h.update(raw)
        tail = receipt["tail"]
        if tail is not None:
            if (type(tail) is not dict or set(tail) != {"offset", "size", "blob"}
                    or type(tail["offset"]) is not int or tail["offset"] != count
                    or type(tail["size"]) is not int
                    or not 1 <= tail["size"] <= receipt["split_bytes"]):
                raise ValueError("invalid tail receipt")
            raw = self._read("opaque", tail["blob"], v1.MAX_SEGMENT)
            if len(raw) != tail["size"] or b"\n" in raw:
                raise ValueError("tail identity mismatch")
            count += len(raw)
            h.update(raw)
        if (count != receipt["size"] or h.hexdigest() != receipt["sha256"]
                or receipt["status"] != ("INCOMPLETE_TAIL" if tail else "COMPLETE")):
            raise ValueError("receipt source identity mismatch")
        seen = set()
        total = 0
        for row in receipt["files"]:
            if (type(row) is not dict or set(row) != {"name", "size", "blob"}
                    or type(row["name"]) is not str
                    or not row["name"].endswith(".experience.json")
                    or "/" in row["name"] or "\\" in row["name"]
                    or row["name"] in seen or type(row["size"]) is not int):
                raise ValueError("invalid retained file reference")
            seen.add(row["name"])
            raw = self._read("opaque", row["blob"], MAX_RECORD)
            if len(raw) != row["size"]:
                raise ValueError("retained file size mismatch")
            total += len(raw)
            if total > MAX_EXPERIENCE:
                raise ValueError("retained file budget")
        return receipt, snapshot

    def _prefix_facts(self, snapshot, lengths):
        """One additional bounded streaming pass for all historical offsets."""
        targets = sorted(set(x for x in lengths if type(x) is int and x >= 0))
        h = hashlib.sha256()
        facts = {}
        index = 0
        if targets and targets[0] == 0:
            facts[0] = (h.hexdigest(), True, None)
            index = 1
        for node in snapshot.segments:
            raw = self._segment(node)
            cursor = 0
            while index < len(targets) and targets[index] <= node.start + len(raw):
                absolute = targets[index]
                local = absolute - node.start
                h.update(raw[cursor:local])
                boundary = local > 0 and raw[local-1:local] == b"\n"
                event = None
                if boundary:
                    prior = raw.rfind(b"\n", 0, local - 1)
                    event = _finish(raw[prior+1:local])
                facts[absolute] = (h.hexdigest(), boundary, event)
                cursor = local
                index += 1
            h.update(raw[cursor:])
        return facts

    def iter_legacy_pairs(self, key):
        """Attributed reports only; preserve stored scope and unresolved rows."""
        receipt, snapshot = self.verify_receipt(key)
        rows, unresolved = {}, []
        for item in receipt["files"]:
            raw = self._read("opaque", item["blob"], MAX_RECORD)
            row = _envelope(item["name"], raw)
            if row is None:
                unresolved.append({"file": item["name"], "blob": item["blob"],
                                   "status": "INVALID_ENVELOPE"})
                continue
            rows[row["sha256"]] = row["payload"]
        lengths = []
        for p in rows.values():
            if p["kind"] == "DECISION":
                lengths.append(p.get("ledger_before_bytes"))
            if p["kind"] == "OUTCOME":
                lengths.append(p.get("ledger_bytes"))
        facts = self._prefix_facts(snapshot, lengths)
        matched = set()
        for item in unresolved:
            yield item
        for ident, p in rows.items():
            if p["kind"] != "OUTCOME":
                continue
            ref = p.get("decision")
            d = rows.get(ref) if type(ref) is str else None
            status = "UNRESOLVED"
            if d and d["kind"] == "DECISION":
                before, end = d.get("ledger_before_bytes"), p.get("ledger_bytes")
                wf = p.get("workflow_id")
                if (d["scope"] == p["scope"] and type(wf) is str
                        and wf == d.get("workflow_id")
                        and type(before) is int and type(end) is int and 0 <= before < end
                        and before in facts and end in facts
                        and facts[before][:2] == (d.get("ledger_before_sha256"), True)
                        and facts[end][:2] == (p.get("ledger_sha256"), True)
                        and facts[end][2] == (wf, p.get("status"))):
                    status = "MATCHED_RETAINED_PREFIX_AND_FINISH"
                    matched.add(ref)
            yield {"kind": "OUTCOME", "record_sha256": ident,
                   "decision_sha256": ref, "scope": p["scope"],
                   "status": status, "claim_truth": "UNKNOWN"}
        for ident, p in rows.items():
            if p["kind"] == "CHOICE" or (p["kind"] == "DECISION" and ident not in matched):
                yield {"kind": p["kind"], "record_sha256": ident, "scope": p["scope"],
                       "status": "NO_EXECUTION_CLAIM" if p["kind"] == "CHOICE"
                                 else "NO_MATCHED_OUTCOME", "claim_truth": "UNKNOWN"}

    @contextmanager
    def _adoption_lock(self):
        lock = self.root / ".adoption-active"
        lock.mkdir()
        try:
            yield
        finally:
            lock.rmdir()

    def initialize_current(self):
        """Explicit empty pointer. Never reconstruct missing CURRENT by age."""
        with self._adoption_lock():
            if any(self.root.glob("adoption-*")) or any(self.root.glob("intent-*")):
                raise ValueError("existing adoption history; recovery required")
            target = self.root / "CURRENT"
            if target.exists():
                raise ValueError("CURRENT already initialized")
            self._write_current(None, initialize=True)

    def _write_current(self, key, *, initialize=False):
        raw = v1.canonical({"schema": "ARIO-MCI/CURRENT/1",
                            "source_id": self.source_id, "adoption": key})
        fd, name = tempfile.mkstemp(prefix=".current-", dir=self.root)
        try:
            with os.fdopen(fd, "wb") as stream:
                if stream.write(raw) != len(raw):
                    raise OSError("short pointer write")
                stream.flush()
                os.fsync(stream.fileno())
            if initialize:
                os.link(name, self.root / "CURRENT")
            else:
                os.replace(name, self.root / "CURRENT")
        finally:
            Path(name).unlink(missing_ok=True)

    def current(self):
        raw = read_bounded_regular(self.root / "CURRENT", v1.MAX_MANIFEST)
        body = decode(raw)
        if (type(body) is not dict or set(body) != {"schema", "source_id", "adoption"}
                or body["schema"] != "ARIO-MCI/CURRENT/1"
                or body["source_id"] != self.source_id or v1.canonical(body) != raw
                or (body["adoption"] is not None and not v1._digest(body["adoption"]))):
            raise ValueError("invalid CURRENT; recovery required")
        return body["adoption"]

    def _previous_head(self, expected):
        if expected is None:
            return None
        old = self._document("adoption", expected, "ARIO-MCI/ADOPTION/1")
        receipt, snapshot = self.verify_receipt(old["receipt"])
        if old.get("head") != snapshot.head or receipt["status"] != "COMPLETE":
            raise ValueError("prior adoption mismatch")
        return snapshot.head

    def _candidate(self, expected, receipt_id):
        receipt, snapshot = self.verify_receipt(receipt_id)
        if receipt["status"] != "COMPLETE":
            raise ValueError("incomplete source; adoption refused")
        old_head = self._previous_head(expected)
        old = self.open_snapshot(old_head)
        if snapshot.segments[:len(old.segments)] != old.segments:
            raise ValueError("candidate does not extend nominated head")
        if expected is not None:
            prior = self._document("adoption", expected, "ARIO-MCI/ADOPTION/1")
            old_receipt, _ = self.verify_receipt(prior["receipt"])
            previous_files = {f["name"]: f for f in old_receipt["files"]}
            current_files = {f["name"]: f for f in receipt["files"]}
            if any(current_files.get(name) != row for name, row in previous_files.items()):
                raise ValueError("candidate omits or changes retained original file")
            if prior["receipt"] == receipt_id:
                raise ValueError("receipt already adopted")
        return snapshot.head

    def prepare_adoption(self, expected, receipt_id):
        with self._adoption_lock():
            if self.current() != expected:
                raise ValueError("stale adoption ID")
            head = self._candidate(expected, receipt_id)
            return self._store_doc("intent", {"schema": "ARIO-MCI/INTENT/1",
                "source_id": self.source_id, "expected": expected,
                "receipt": receipt_id, "head": head})

    def _intent(self, expected, intent_id):
        intent = self._document("intent", intent_id, "ARIO-MCI/INTENT/1")
        if intent.get("expected") != expected:
            raise ValueError("intent expectation mismatch")
        head = self._candidate(expected, intent["receipt"])
        if head != intent.get("head"):
            raise ValueError("intent candidate mismatch")
        return {"schema": "ARIO-MCI/ADOPTION/1", "source_id": self.source_id,
                "expected": expected, "intent": intent_id,
                "receipt": intent["receipt"], "head": head}

    def commit_adoption(self, expected, intent_id):
        with self._adoption_lock():
            if self.current() != expected:
                raise ValueError("stale adoption ID")
            record = self._intent(expected, intent_id)
            key = self._store_doc("adoption", record)
            self._write_current(key)
            return key

    def recover_adoption(self, expected, intent_id):
        """No pointer writes, lock removal, election, or execution on recovery."""
        try:
            record = self._intent(expected, intent_id)
            key = v1.sha(v1.canonical(record))
            current = self.current()
            if current == expected:
                return {"status": "PREPARED_NOT_ADOPTED", "adoption": key}
            if current == key:
                stored = self._document("adoption", key, "ARIO-MCI/ADOPTION/1")
                if stored == record:
                    return {"status": "ADOPTED", "adoption": key}
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            pass
        return {"status": "RECOVERY_REQUIRED", "adoption": None}


class ScanSession:
    """Pinned catalog once; one verified segment retained in memory."""
    def __init__(self, archive, head):
        self.archive = archive
        self.snapshot = archive.open_snapshot(head)
        self.index = 0
        self.offset = 0
        self.raw = None

    def page(self, *, max_records=256, max_bytes=v1.MAX_PAGE_BYTES,
             max_segments=4):
        if (type(max_records) is not int or not 1 <= max_records <= v1.MAX_PAGE_RECORDS
                or type(max_bytes) is not int or not 1 <= max_bytes <= v1.MAX_PAGE_BYTES
                or type(max_segments) is not int or not 1 <= max_segments <= v1.MAX_PAGE_SEGMENTS):
            raise ValueError("invalid scan budget")
        rows, gaps, coverage = [], [], []
        used = 0
        visited = 0
        nodes = self.snapshot.segments
        while self.index < len(nodes) and visited < max_segments and len(rows) < max_records:
            node = nodes[self.index]
            visited += 1
            if self.raw is None:
                try:
                    self.raw = self.archive._segment(node)
                except (ValueError, OSError):
                    gaps.append((node.start + self.offset, node.start + node.size))
                    self.index += 1
                    self.offset = 0
                    continue
            start = self.offset
            while self.offset < node.size and len(rows) < max_records:
                end = self.raw.index(b"\n", self.offset) + 1
                size = end - self.offset
                if used + size > max_bytes:
                    if not rows and not gaps:
                        raise ValueError("record exceeds fresh page byte budget")
                    # Deliver earlier gap coverage before an oversized-record error.
                    break
                line = self.raw[self.offset:end]
                ref = v1.SourceRef(self.snapshot.source_id, node.generation,
                    node.segment_sha256, node.start + self.offset,
                    node.start + end, v1.sha(line))
                rows.append((ref, line))
                used += size
                self.offset = end
            if self.offset > start:
                coverage.append((node.start + start, node.start + self.offset))
            if self.offset < node.size:
                break
            self.index += 1
            self.offset = 0
            self.raw = None
        return {"records": rows, "gaps": gaps, "covered": coverage,
                "done": self.index == len(nodes), "returned_bytes": used}


def _native_event(line):
    if not line.strip():
        return None
    obj = decode(line)
    if (type(obj) is not dict or type(obj.get("event")) is not str
            or not 1 <= len(obj["event"]) <= 256):
        raise ValueError("unsupported native event")
    workflow = obj.get("workflow_id")
    if workflow is not None and (type(workflow) is not str or len(workflow) > 256):
        raise ValueError("unsupported workflow identity")
    obj["event"].encode("utf-8")
    if workflow is not None:
        workflow.encode("utf-8")
    return obj["event"], workflow


class DerivedIndex:
    """Disposable temporary SQLite hint index, never negative authority."""
    def __init__(self, archive, head, *, max_rows=MAX_INDEX_ROWS):
        if type(max_rows) is not int or not 1 <= max_rows <= MAX_INDEX_ROWS:
            raise ValueError("invalid index budget")
        self.archive = archive
        self.session = ScanSession(archive, head)
        self.head = head
        self.db = sqlite3.connect("")
        self.db.execute("CREATE TABLE hits (start INTEGER PRIMARY KEY, event TEXT, workflow TEXT, ref TEXT)")
        self.db.execute("CREATE INDEX event_lookup ON hits(event, workflow)")
        self.gaps = []
        self.parse_errors = []
        self.count = 0
        self.complete = False
        try:
            while True:
                page = self.session.page(max_records=min(256, max_rows-self.count))
                self.gaps.extend(page["gaps"])
                with self.db:
                    for ref, raw in page["records"]:
                        # Bound total processed records, including blanks/errors.
                        self.count += 1
                        try:
                            fields = _native_event(raw)
                        except (ValueError, UnicodeError, RecursionError):
                            self.parse_errors.append((ref.start, ref.end))
                            continue
                        if fields:
                            self.db.execute("INSERT INTO hits VALUES (?, ?, ?, ?)",
                                (ref.start, *fields, v1.canonical(asdict(ref)).decode("ascii")))
                if page["done"]:
                    self.complete = not self.gaps and not self.parse_errors
                    break
                if self.count >= max_rows:
                    break
        except BaseException:
            self.close()
            raise

    def close(self):
        self.db.close()

    def lookup(self, *, head, event, workflow=None, limit=100, parser=PARSER):
        if head != self.head or parser != PARSER:
            return {"status": "STALE_INDEX", "candidates": []}
        if (type(event) is not str or not 1 <= len(event) <= 256
                or type(limit) is not int or not 1 <= limit <= 100
                or (workflow is not None and
                    (type(workflow) is not str or len(workflow) > 256))):
            raise ValueError("invalid query")
        if workflow is None:
            rows = self.db.execute("SELECT ref FROM hits WHERE event=? ORDER BY start LIMIT ?",
                                   (event, limit+1)).fetchall()
        else:
            rows = self.db.execute("SELECT ref FROM hits WHERE event=? AND workflow=? ORDER BY start LIMIT ?",
                                   (event, workflow, limit+1)).fetchall()
        verified = []
        for (raw,) in rows[:limit]:
            try:
                ref = v1.SourceRef(**decode(raw.encode("ascii")))
                line = self.archive.read_original(self.session.snapshot, ref)
                fields = _native_event(line)
                if fields is None or fields[0] != event or (workflow is not None and fields[1] != workflow):
                    raise ValueError("index candidate mismatch")
                verified.append(ref)
            except (ValueError, OSError, TypeError, UnicodeError, RecursionError):
                return {"status": "INDEX_INVALID", "candidates": []}
        return {"status": "CANDIDATES_ONLY" if verified else "NO_CANDIDATE_IN_INDEX",
                "candidates": verified, "truncated": len(rows) > limit,
                "build_coverage_complete": self.complete, "negative_authoritative": False,
                "gaps": len(self.gaps), "parse_errors": len(self.parse_errors)}


def search_original(archive, head, *, event, workflow=None,
                    max_rows=MAX_INDEX_ROWS, limit=100):
    """Fresh exact native-event search, independent of the disposable index.

    A negative answer is scoped to the pinned LF source, exact predicate,
    parser version, and complete scan with no gaps or unresolved records.
    """
    if (type(event) is not str or not 1 <= len(event) <= 256
            or type(max_rows) is not int or not 1 <= max_rows <= MAX_INDEX_ROWS
            or type(limit) is not int or not 1 <= limit <= 100
            or (workflow is not None and
                (type(workflow) is not str or len(workflow) > 256))):
        raise ValueError("invalid original query")
    session = ScanSession(archive, head)
    count, matches, gaps, errors = 0, 0, 0, 0
    found = []
    complete = False
    while count < max_rows:
        page = session.page(max_records=min(256, max_rows-count))
        gaps += len(page["gaps"])
        for ref, raw in page["records"]:
            count += 1
            try:
                fields = _native_event(raw)
            except (ValueError, UnicodeError, RecursionError):
                errors += 1
                continue
            if fields and fields[0] == event and (workflow is None or fields[1] == workflow):
                matches += 1
                if len(found) < limit:
                    found.append(ref)
        if page["done"]:
            complete = gaps == errors == 0
            break
    return {"head": head, "parser": PARSER, "event": event, "workflow": workflow,
            "status": ("MATCHES_FOUND" if matches else "SEARCHED_NO_MATCH")
                      if complete else "SEARCH_INCOMPLETE",
            "records_checked": count, "match_count_observed": matches,
            "candidates": found, "truncated": matches > limit,
            "coverage_complete": complete, "gap_count": gaps, "parse_errors": errors}
