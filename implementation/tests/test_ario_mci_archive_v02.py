"""Synthetic offline migration/adoption; never touches a live archive."""
from dataclasses import replace
import json
from pathlib import Path
import os
import pytest

from research import ario_mci_archive_v01 as v1
from research import ario_mci_archive_v02 as m


@pytest.fixture
def repo(tmp_path):
    path = tmp_path / "archive"
    path.mkdir()
    return m.Repository(path.resolve(), "synthetic")


def pin(path, raw):
    path.write_bytes(raw)
    return m.FilePin(str(path.resolve()), len(raw), v1.sha(raw))


def record(path, p, newline=True):
    p = {"schema": "ARIO-LOCAL-PLANNER-EXPERIENCE-1", "scope": "a"*64, **p}
    key = v1.sha(v1.canonical(p))
    raw = v1.canonical({"payload": p, "sha256": key}) + (b"\n" if newline else b"")
    return key, pin(path / (key + ".experience.json"), raw)


def import_bytes(repo, tmp_path, raw, *, split=256, files=(), filename="old.jsonl"):
    p = pin(tmp_path / filename, raw)
    return repo.import_legacy(m.ImportPlan(p, tuple(files), split))


def test_import_exact_old_pairs_tail_and_scope(repo, tmp_path):
    first = b'{"event":"WORKFLOW_STARTED","workflow_id":"old"}\r\n'
    finish = b'{"event":"WORKFLOW_FINISHED","workflow_id":"old","status":"COMPLETED"}\n'
    raw = first + b"\n" + finish
    decision, d = record(tmp_path, {"kind": "DECISION", "workflow_id": "old",
        "ledger_before_bytes": 0, "ledger_before_sha256": v1.sha(b"")}, newline=False)
    outcome, o = record(tmp_path, {"kind": "OUTCOME", "decision": decision,
        "workflow_id": "old", "status": "COMPLETED", "ledger_bytes": len(raw),
        "ledger_sha256": v1.sha(raw)})
    receipt_id = import_bytes(repo, tmp_path, raw, split=80, files=(o, d))
    receipt, snapshot = repo.verify_receipt(receipt_id)
    assert receipt["status"] == "COMPLETE" and receipt["sha256"] == v1.sha(raw)
    assert len(snapshot.segments) >= 2
    assert repo.verify_legacy_prefix(snapshot, len(raw), v1.sha(raw))
    assert list(repo.iter_legacy_pairs(receipt_id)) == [{"kind":"OUTCOME",
        "record_sha256":outcome, "decision_sha256":decision, "scope":"a"*64,
        "status":"MATCHED_RETAINED_PREFIX_AND_FINISH", "claim_truth":"UNKNOWN"}]
    for item in receipt["files"]:
        assert repo._read("opaque", item["blob"], m.MAX_RECORD) == (tmp_path / item["name"]).read_bytes()
    assert (tmp_path / "old.jsonl").read_bytes() == raw
    # Same bytes at a different path keep old stored scopes, not a recomputed scope.
    moved = import_bytes(repo, tmp_path, raw, split=80, files=(d, o), filename="moved.jsonl")
    assert list(repo.iter_legacy_pairs(moved)) == list(repo.iter_legacy_pairs(receipt_id))
    assert repo.verify_receipt(moved)[1] == snapshot
    tail = b"\xffunfinished"
    incomplete = import_bytes(repo, tmp_path, raw + tail, split=80, files=(d,o))
    info, same = repo.verify_receipt(incomplete)
    assert same == snapshot and info["status"] == "INCOMPLETE_TAIL"
    assert info["tail"]["offset"] == len(raw)
    assert repo._read("opaque", info["tail"]["blob"], v1.MAX_SEGMENT) == tail
    assert info["sha256"] == v1.sha(raw+tail)
    repo.initialize_current()
    with pytest.raises(ValueError, match="incomplete"):
        repo.prepare_adoption(None, incomplete)
    assert repo.current() is None


def test_import_bad_pin_no_receipt_and_original_unchanged(repo, tmp_path):
    p = pin(tmp_path / "source", b"a\nb\n")
    with pytest.raises(ValueError, match="pin mismatch"):
        repo.import_legacy(m.ImportPlan(replace(p, sha256="0"*64), (), 2))
    assert not list(repo.root.glob("receipt-*"))
    assert Path(p.path).read_bytes() == b"a\nb\n"
    with pytest.raises(ValueError, match="oversized"):
        repo.import_legacy(m.ImportPlan(p, (), 1))
    assert not list(repo.root.glob("receipt-*"))


def test_import_unresolved_old_records_remain_visible(repo, tmp_path):
    raw = b'{"event":"WORKFLOW_STARTED","workflow_id":"x"}\n'
    dkey, d = record(tmp_path, {"kind":"DECISION","workflow_id":"x",
        "ledger_before_bytes":0,"ledger_before_sha256":v1.sha(b"")})
    okey, o = record(tmp_path, {"kind":"OUTCOME","workflow_id":"x","decision":dkey,
        "ledger_bytes":len(raw),"ledger_sha256":v1.sha(raw),"status":"COMPLETED"})
    ckey, c = record(tmp_path, {"kind":"CHOICE"})
    bad = pin(tmp_path / "bad.experience.json", b"\xffnot-json")
    r = import_bytes(repo, tmp_path, raw, files=(d,o,c,bad))
    rows = list(repo.iter_legacy_pairs(r))
    assert {row["status"] for row in rows} == {
        "INVALID_ENVELOPE","UNRESOLVED","NO_MATCHED_OUTCOME","NO_EXECUTION_CLAIM"}
    assert {row.get("record_sha256") for row in rows} == {None,dkey,okey,ckey}


def test_import_retry_and_partition_policy(repo, tmp_path):
    raw = b"\r\nfirst\n\n\xff\nlast\n"
    p = pin(tmp_path / "source", raw)
    plan = m.ImportPlan(p, (), 8)
    r = repo.import_legacy(plan)
    assert repo.import_legacy(plan) == r
    receipt, s = repo.verify_receipt(r)
    session = m.ScanSession(repo, s.head)
    out = b""
    while True:
        page = session.page(max_records=1)
        out += b"".join(raw for _,raw in page["records"])
        if page["done"]:
            break
    assert out == raw
    r2 = repo.import_legacy(replace(plan, split_bytes=16))
    assert repo.verify_receipt(r2)[0]["sha256"] == receipt["sha256"]
    assert repo.verify_receipt(r2)[1].head != s.head


def test_adoption_extension_stale_id_fork_and_omitted_file(repo, tmp_path):
    _, f = record(tmp_path, {"kind":"CHOICE"})
    old = import_bytes(repo,tmp_path,b"a\n",split=2,files=(f,))
    new = import_bytes(repo,tmp_path,b"a\nb\n",split=2,files=(f,))
    fork = import_bytes(repo,tmp_path,b"x\nb\n",split=2,files=(f,))
    omitted = import_bytes(repo,tmp_path,b"a\nb\n",split=2)
    repo.initialize_current()
    intent = repo.prepare_adoption(None,old)
    assert repo.current() is None
    first = repo.commit_adoption(None,intent)
    assert repo.recover_adoption(None,intent) == {"status":"ADOPTED","adoption":first}
    assert repo.current() == first
    with pytest.raises(ValueError,match="stale"):
        repo.prepare_adoption(None,new)
    with pytest.raises(ValueError,match="does not extend"):
        repo.prepare_adoption(first,fork)
    with pytest.raises(ValueError,match="omits"):
        repo.prepare_adoption(first,omitted)
    nxt = repo.prepare_adoption(first,new)
    second = repo.commit_adoption(first,nxt)
    assert repo.current() == second and first != second
    assert repo.recover_adoption(first,nxt)["status"] == "ADOPTED"
    assert repo.recover_adoption(None,intent)["status"] == "RECOVERY_REQUIRED"
    assert repo.verify_receipt(old)[0]["size"] == 2


@pytest.mark.parametrize("after", [False,True])
def test_adoption_pointer_fault_recovery_is_read_only(repo,tmp_path,monkeypatch,after):
    r = import_bytes(repo,tmp_path,b"one\n")
    repo.initialize_current()
    intent = repo.prepare_adoption(None,r)
    original = os.replace
    def fault(src,dst):
        if after:
            original(src,dst)
        raise OSError("synthetic pointer interruption")
    with monkeypatch.context() as ctx:
        ctx.setattr(m.os,"replace",fault)
        with pytest.raises(OSError,match="pointer"):
            repo.commit_adoption(None,intent)
    snapshot = {p.name:p.read_bytes() for p in repo.root.iterdir() if p.is_file()}
    report = repo.recover_adoption(None,intent)
    assert report["status"] == ("ADOPTED" if after else "PREPARED_NOT_ADOPTED")
    assert snapshot == {p.name:p.read_bytes() for p in repo.root.iterdir() if p.is_file()}
    if not after:
        assert repo.commit_adoption(None,intent) == report["adoption"]
    assert repo.current() == report["adoption"]


def test_missing_current_never_elects_latest(repo,tmp_path):
    r = import_bytes(repo,tmp_path,b"x\n")
    repo.initialize_current()
    i = repo.prepare_adoption(None,r)
    repo.commit_adoption(None,i)
    (repo.root / "CURRENT").unlink()
    assert repo.recover_adoption(None,i)["status"] == "RECOVERY_REQUIRED"
    with pytest.raises(ValueError,match="existing adoption"):
        repo.initialize_current()
    assert not (repo.root / "CURRENT").exists()


def test_corrupt_original_prevents_adoption(repo,tmp_path):
    r = import_bytes(repo,tmp_path,b"x\n")
    _, s = repo.verify_receipt(r)
    repo.initialize_current()
    i = repo.prepare_adoption(None,r)
    repo._path("segment",s.segments[0].segment_sha256).write_bytes(b"z\n")
    with pytest.raises(ValueError,match="digest"):
        repo.commit_adoption(None,i)
    assert repo.current() is None


@pytest.mark.parametrize("target,after", [("segment",False),("segment",True),
                                             ("manifest",False),("manifest",True)])
def test_actual_publication_link_faults(repo,monkeypatch,target,after):
    old = repo.append_batch(repo.open_snapshot(None),b"old\n")
    previous = {p.name:p.read_bytes() for p in repo.root.iterdir() if p.is_file()}
    link = os.link
    def fault(src,dst):
        if Path(dst).name.startswith(target+"-"):
            if after:
                link(src,dst)
            raise OSError("synthetic link interruption")
        return link(src,dst)
    with monkeypatch.context() as ctx:
        ctx.setattr(v1.os,"link",fault)
        with pytest.raises(OSError,match="link interruption"):
            repo.append_batch(old,b"new\n")
    assert all((repo.root / name).read_bytes() == raw for name,raw in previous.items())
    assert repo.scan_original(old)["records"][0][1] == b"old\n"
    retry = repo.append_batch(old,b"new\n")
    assert repo.append_batch(old,b"new\n") == retry
    assert repo.verify_legacy_prefix(retry,8,v1.sha(b"old\nnew\n"))


def test_scan_session_caches_verified_segment(repo,monkeypatch):
    s = repo.append_batch(repo.open_snapshot(None),b"a\nbb\nccc\n")
    original = repo._segment
    calls = []
    def observed(node):
        calls.append(node.generation)
        return original(node)
    monkeypatch.setattr(repo,"_segment",observed)
    session = m.ScanSession(repo,s.head)
    assert session.page(max_records=1)["records"][0][1] == b"a\n"
    with pytest.raises(ValueError,match="fresh page"):
        session.page(max_bytes=2)
    assert session.page(max_records=1)["records"][0][1] == b"bb\n"
    assert session.page(max_records=1)["done"]
    assert len(calls) == 1


def test_index_is_rebuildable_and_original_search_is_scoped(repo):
    a = b'{"event":"START","workflow_id":"a"}\n'
    b = b'{"event":"FINISH","workflow_id":"a"}\n'
    s = repo.append_batch(repo.open_snapshot(None),a+b)
    idx = m.DerivedIndex(repo,s.head)
    try:
        result = idx.lookup(head=s.head,event="FINISH",workflow="a")
        direct = m.search_original(repo,s.head,event="FINISH",workflow="a")
        assert result["candidates"] == direct["candidates"]
        assert direct["status"] == "MATCHES_FOUND"
        assert idx.lookup(head=s.head,event="ABSENT")["negative_authoritative"] is False
        assert m.search_original(repo,s.head,event="ABSENT")["status"] == "SEARCHED_NO_MATCH"
        newer = repo.append_batch(s,a)
        assert idx.lookup(head=newer.head,event="START")["status"] == "STALE_INDEX"
        assert idx.lookup(head=s.head,event="START",parser="wrong")["status"] == "STALE_INDEX"
        idx.db.execute("DELETE FROM hits")
        assert idx.lookup(head=s.head,event="START")["negative_authoritative"] is False
    finally:
        idx.close()
    rebuilt = m.DerivedIndex(repo,s.head)
    try:
        assert len(rebuilt.lookup(head=s.head,event="START")["candidates"]) == 1
    finally:
        rebuilt.close()


def test_index_gaps_parse_errors_and_budget_never_negative(repo):
    s = repo.append_batch(repo.open_snapshot(None),b'{"event":"OK"}\n')
    s = repo.append_batch(s,b"\xff\n")
    s = repo.append_batch(s,b'{"event":"OK"}\n')
    partial = m.DerivedIndex(repo,s.head,max_rows=1)
    try:
        assert partial.lookup(head=s.head,event="MISSING")["build_coverage_complete"] is False
    finally:
        partial.close()
    assert m.search_original(repo,s.head,event="MISSING",max_rows=1)["status"] == "SEARCH_INCOMPLETE"
    assert m.search_original(repo,s.head,event="MISSING")["parse_errors"] == 1
    repo._path("segment",s.segments[0].segment_sha256).unlink()
    result = m.search_original(repo,s.head,event="MISSING")
    assert result["status"] == "SEARCH_INCOMPLETE" and result["gap_count"] == 2
    idx = m.DerivedIndex(repo,s.head)
    try:
        r = idx.lookup(head=s.head,event="MISSING")
        assert not r["build_coverage_complete"] and r["gaps"] == 2
    finally:
        idx.close()


def test_gap_coverage_is_returned_before_large_record_refusal(repo):
    s = repo.append_batch(repo.open_snapshot(None),b"a\n")
    s = repo.append_batch(s,b"long\n")
    repo._path("segment",s.segments[0].segment_sha256).unlink()
    scan = m.ScanSession(repo,s.head)
    first = scan.page(max_bytes=2)
    assert first["gaps"] == [(0,2)] and not first["done"]
    with pytest.raises(ValueError,match="fresh page"):
        scan.page(max_bytes=2)
    assert scan.page(max_bytes=5)["records"][0][1] == b"long\n"
