"""Offline controls for complete inventory, scope and conservative batch reporting."""
from copy import deepcopy

import pytest
from research import guard_v2_batch_advisory as batch

BASE = "a" * 40
HEAD = "b" * 40


def node(number=1, *, draft=False, branch="main", base=BASE):
    return {"fullDatabaseId": str(1000 + number), "number": number,
            "headRefOid": HEAD, "baseRefOid": base, "baseRefName": branch,
            "isDraft": draft, "state": "OPEN"}


def page(nodes, total=None, more=False, cursor=None, main=BASE):
    return {"data": {"repository": {"fullDatabaseId": str(batch.auto.REPOSITORY_ID),
            "ref": {"target": {"oid": main}},
            "pullRequests": {"totalCount": len(nodes) if total is None else total,
            "nodes": nodes, "pageInfo": {"hasNextPage": more, "endCursor": cursor}}}}}


class Reader:
    def __init__(self, *pages):
        self.pages = iter(pages)

    def get_page(self, cursor):
        return next(self.pages)


def run(reader, budget=None):
    return batch.scan(BASE, reader=reader, rest=None, graphql=None,
                      budget=budget or batch.Budget())


def positive(monkeypatch):
    def assess(event, kind, source, **kwargs):
        assert kind == "workflow_dispatch"
        return {"pr_number": int(event["inputs"]["pr_number"]),
                "head_sha": event["inputs"]["expected_head_sha"], "source_sha": source,
                "base_sha": source, "disposition": "REVIEWABLE_ONLY",
                "reason": "SAMPLED_PR_EVIDENCE_CONSISTENT", "status": "UNKNOWN",
                **dict.fromkeys(batch.FLAGS, False)}
    monkeypatch.setattr(batch.auto, "assess", assess)


def test_inventory_pagination_and_order():
    r = Reader(page([node(2)], 2, True, "next"), page([node(1)], 2))
    assert [x["pr_number"] for x in batch.inventory(r, BASE)] == [1, 2]


@pytest.mark.parametrize("pages", [
    [page([node()], 2)],
    [page([node(), node()], 2)],
    [page([node()], 2, True, "x"), page([node(2)], 3)],
    [page([node()], 3, True, "x"), page([node(2)], 3, True, "x")],
    [page([node()], main="c" * 40)],
    [page([], 201)],
    [{"errors": [{"message": "not accessible"}]}],
])
def test_incomplete_or_changed_inventory_never_claims_coverage(pages):
    report = run(Reader(*pages))
    assert report["coverage"] == "UNKNOWN"
    assert report["rows"] == []


def test_mixed_batch_uses_existing_engine_only_for_eligible(monkeypatch):
    positive(monkeypatch)
    p = page([node(1), node(2, draft=True), node(3, branch="feature"),
              node(4, base="c" * 40)])
    report = run(Reader(p, deepcopy(p)))
    assert report["coverage"] == "ALL_LISTED_CLASSIFIED"
    assert [r["category"] for r in report["rows"]] == [
        "REVIEWABLE_ONLY", "DRAFT", "STACKED_OR_OTHER_BASE", "STALE_BASE"]
    assert all(r["status"] == "UNKNOWN" and all(r[f] is False for f in batch.FLAGS)
               for r in report["rows"])
    assert report["listed_count"] == 4


def test_changed_inventory_downgrades_positive(monkeypatch):
    positive(monkeypatch)
    report = run(Reader(page([node()]), page([node(), node(2)])))
    assert report["coverage"] == "UNKNOWN"
    assert report["rows"][0]["disposition"] == "HOLD"
    assert report["rows"][0]["observed_disposition"] == "REVIEWABLE_ONLY"


def test_expired_budget_marks_eligible_unassessed(monkeypatch):
    positive(monkeypatch)
    p = page([node()])
    report = run(Reader(p, p), batch.Budget(seconds=0))
    assert report["coverage"] == "UNKNOWN"
    assert report["rows"][0]["method"] == "NOT_ASSESSED"


def test_empty_inventory_is_not_a_positive_review():
    p = page([])
    report = run(Reader(p, p))
    assert report["coverage"] == "ALL_LISTED_CLASSIFIED"
    assert report["listed_count"] == 0
    assert report["merge_authorized"] is False


def test_pinned_rest_rejects_different_native_id():
    class Rest:
        def get_json(self, url):
            return {"id": 999}
    row = batch.inventory(Reader(page([node()])), BASE)[0]
    with pytest.raises(batch.InventoryUnknown, match="INVENTORY_PR_ID_CHANGED"):
        batch.PinnedRest(Rest(), row, batch.Budget()).get_json(batch.audit.API + "/pulls/1")


def test_batch_workflow_is_main_only_read_only():
    from pathlib import Path
    path = Path(__file__).resolve().parents[2] / ".github/workflows/ario-guard-v2-batch-advisory.yml"
    w = path.read_text()
    assert "workflow_dispatch:" in w and "github.ref == 'refs/heads/main'" in w
    assert "ref: \u0024{{ github.sha }}" in w and "persist-credentials: false" in w
    assert ": write" not in w and "pull_request_target:" not in w
    assert "pull_request.head" not in w and "pip install" not in w
    assert "download-artifact" not in w

def test_budget_exhausted_inside_engine_cannot_be_masked(monkeypatch):
    now = [0]
    budget = batch.Budget(seconds=1, clock=lambda: now[0])

    def expired_engine(event, kind, source, **kwargs):
        now[0] = 2
        try:
            kwargs["graphql"].get_page("reviews", 1, None)
        except batch.InventoryUnknown:
            pass
        return {"pr_number": 1, "head_sha": HEAD, "source_sha": source,
                "status": "UNKNOWN", "disposition": "HOLD",
                "reason": "INCOMPLETE_OR_INVALID_OBSERVATION",
                **dict.fromkeys(batch.FLAGS, False)}

    monkeypatch.setattr(batch.auto, "assess", expired_engine)
    p = page([node()])
    report = run(Reader(p, p), budget)
    assert report["coverage"] == "UNKNOWN"
    assert report["rows"][0]["method"] == "NOT_ASSESSED"
    assert report["rows"][0]["reason"] == "BATCH_BUDGET_EXHAUSTED"


def test_http_protocol_error_is_unknown_not_unhandled():
    import http.client

    class Broken:
        def get_page(self, cursor):
            raise http.client.IncompleteRead(b"partial")

    report = run(Broken())
    assert report["coverage"] == "UNKNOWN"
    assert report["rows"] == []
