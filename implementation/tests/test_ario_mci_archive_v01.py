"""Finite synthetic archive acceptance; never uses personal or live data."""
from dataclasses import replace
import os
import pytest

from research import ario_mci_archive_v01 as m


@pytest.fixture
def archive(tmp_path):
    return m.Archive(tmp_path.resolve(), "synthetic")


def build(a, *batches):
    s = a.open_snapshot(None)
    for batch in batches:
        s = a.append_batch(s, batch)
    return s


def test_original_bytes_stable_refs_and_legacy_prefix(archive):
    first = b'{"event":"failure"}\r\n'
    second = b'\n{"event":"success","text":"\xe2\x80\xa8"}\n'
    old = build(archive, first)
    ref = archive.scan_original(old)["records"][0][0]
    new = archive.append_batch(old, second)
    assert archive.read_original(new, ref) == first
    assert archive.verify_legacy_prefix(new, len(first), m.sha(first))
    assert archive.verify_legacy_prefix(new, len(first + second), m.sha(first + second))
    assert archive.verify_legacy_prefix(new, len(first) + 2, m.sha((first + second)[:len(first)+2]))
    assert not archive.verify_legacy_prefix(new, len(first), m.sha(second))
    page = archive.scan_original(new, max_segments=2)
    assert b"".join(line for _, line in page["records"]) == first + second
    assert archive.open_snapshot(old.head) == old


def test_pagination_is_pinned_and_gaps_are_explicit(archive):
    s = build(archive, b'a\n', b'b\n', b'c\n')
    p = archive.scan_original(s)
    assert p["page_complete"] and p["unsearched_segments_after"] == 2
    assert p["continuation"].head == s.head
    newer = archive.append_batch(s, b'd\n')
    with pytest.raises(ValueError, match="cursor/snapshot"):
        archive.scan_original(newer, p["continuation"])
    archive._path("segment", s.segments[1].segment_sha256).unlink()
    gap = archive.scan_original(s, p["continuation"])
    assert gap["records"] == [] and not gap["page_complete"]
    assert gap["coverage"][0]["status"] == "UNREADABLE_OR_INVALID"
    last = archive.scan_original(s, gap["continuation"])
    assert last["records"][0][1] == b'c\n' and last["continuation"] is None
    assert last["unsearched_segments_before"] == 2
    with pytest.raises((ValueError, OSError)):
        archive.verify_legacy_prefix(s, 6, m.sha(b'a\nb\nc\n'))


def test_repeated_identical_bytes_have_distinct_logical_locations(archive):
    s = build(archive, b'one\n', b'one\n')
    first, second = [ref for ref, _ in archive.scan_original(s, max_segments=2)["records"]]
    assert first.segment_sha256 == second.segment_sha256
    assert first.generation != second.generation
    assert first.start == 0 and second.start == 4
    assert archive.read_original(s, second) == b'one\n'


def test_tampered_refs_and_catalog_are_rejected(archive):
    s = build(archive, b'ab\ncd\n')
    ref = archive.scan_original(s)["records"][0][0]
    for fake in (replace(ref, start=1, record_sha256=m.sha(b'b\n')),
                 replace(ref, end=6, record_sha256=m.sha(b'ab\ncd\n')),
                 replace(ref, record_sha256="0"*64),
                 replace(ref, source_id="other")):
        with pytest.raises(ValueError):
            archive.read_original(s, fake)
    with pytest.raises(ValueError, match="catalog mismatch"):
        archive.scan_original(replace(s, segments=()))
    archive._path("segment", s.segments[0].segment_sha256).write_bytes(b'zz\ncd\n')
    assert not archive.scan_original(s)["page_complete"]
    with pytest.raises(ValueError, match="digest"):
        archive.read_original(s, ref)


def test_manifest_failure_leaves_prior_snapshot_and_retry_idempotent(archive, monkeypatch):
    old = build(archive, b'prior\n')
    original = archive._publish
    def fault(kind, raw, limit):
        if kind == "manifest":
            raise OSError("synthetic interrupted manifest")
        return original(kind, raw, limit)
    with monkeypatch.context() as ctx:
        ctx.setattr(archive, "_publish", fault)
        with pytest.raises(OSError):
            archive.append_batch(old, b'new\n')
    assert archive.scan_original(old)["records"][0][1] == b'prior\n'
    assert archive._path("segment", m.sha(b'new\n')).is_file()
    (archive.root / ".pending-interrupted").write_bytes(b"partial")
    retry = archive.append_batch(old, b'new\n')
    assert archive.append_batch(old, b'new\n') == retry
    assert archive.open_snapshot(old.head) == old
    assert len(retry.segments) == 2


def test_publication_fsync_failure_does_not_publish_partial(archive, monkeypatch):
    old = build(archive, b'old\n')
    with monkeypatch.context() as ctx:
        def fail(*args):
            raise OSError("synthetic fsync error")
        ctx.setattr(m.os, "fsync", fail)
        with pytest.raises(OSError, match="synthetic fsync"):
            archive.append_batch(old, b'new\n')
    assert not archive._path("segment", m.sha(b'new\n')).exists()
    assert archive.open_snapshot(old.head) == old
    assert not list(archive.root.glob(".pending-*"))


def test_no_implicit_head_discovery_or_partial_batch(archive):
    a = archive.open_snapshot(None)
    b = archive.append_batch(a, b'first\n')
    c = archive.append_batch(a, b'fork\n')
    assert b.head != c.head and archive.open_snapshot(None) == a
    with pytest.raises(ValueError, match="incomplete batch"):
        archive.append_batch(b, b'unfinished')
    assert archive.open_snapshot(b.head) == b
    with pytest.raises(ValueError):
        archive.scan_original(b, max_segments=5)
    with pytest.raises(ValueError):
        archive.scan_original(b, m.Cursor("synthetic", b.head, -1))


def test_manifest_chain_missing_or_noncontiguous_never_looks_empty(archive):
    s = build(archive, b'one\n', b'two\n')
    body = {"schema":m.SCHEMA,"source_id":"synthetic","parent":s.head,
            "sequence":9,"start":8,"size":4,"events":1,"segment_sha256":m.sha(b'bad\n')}
    forged = archive._publish("manifest", m.canonical(body), m.MAX_MANIFEST)
    with pytest.raises(ValueError, match="noncontiguous"):
        archive.open_snapshot(forged)
    archive._path("manifest", s.segments[0].generation).unlink()
    with pytest.raises((ValueError, OSError)):
        archive.open_snapshot(s.head)


def test_total_history_can_exceed_per_segment_cap(archive, monkeypatch):
    monkeypatch.setattr(m, "MAX_SEGMENT", 64)
    batch = b'x'*63+b'\n'
    s = build(archive, batch, batch, batch)
    assert sum(n.size for n in s.segments) == 192
    assert archive.verify_legacy_prefix(s, 192, m.sha(batch*3))
    page = archive.scan_original(s)
    assert len(page["records"]) == 1 and page["continuation"] is not None
    with pytest.raises(ValueError, match="invalid segment bytes"):
        archive.append_batch(s, batch*2)


def test_intra_segment_record_budget_and_cursor_boundary(archive):
    raw = b"first\nsecond\nthird\n"
    snapshot = build(archive, raw)
    one = archive.scan_original(snapshot, max_records=1)
    assert one["records"][0][1] == b"first\n"
    assert one["coverage"][0]["end"] == 6
    assert one["unsearched_bytes_after"] == len(raw) - 6
    assert one["continuation"].segment_offset == 6
    two = archive.scan_original(snapshot, one["continuation"], max_records=1)
    three = archive.scan_original(snapshot, two["continuation"], max_records=1)
    assert b"".join(p["records"][0][1] for p in (one, two, three)) == raw
    assert three["continuation"] is None and three["unsearched_bytes_after"] == 0
    assert two["unsearched_bytes_before"] == 6
    with pytest.raises(ValueError, match="record boundary"):
        archive.scan_original(snapshot, replace(one["continuation"], segment_offset=2))


def test_byte_budget_can_stop_between_segments(archive, monkeypatch):
    monkeypatch.setattr(m, "MAX_SEGMENT", 8)
    monkeypatch.setattr(m, "MAX_PAGE_BYTES", 8)
    snapshot = build(archive, b"1234567\n", b"abcdefg\n")
    first = archive.scan_original(snapshot, max_segments=2)
    assert first["returned_bytes"] == 8
    assert first["continuation"].next_segment == 1
    second = archive.scan_original(snapshot, first["continuation"], max_segments=2)
    assert second["records"][0][1] == b"abcdefg\n"
    assert second["continuation"] is None
