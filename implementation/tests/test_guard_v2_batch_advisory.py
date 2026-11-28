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
        "REVIEWABLE_ONLY", "DRAFT", "STACKED_OR_OTHER_BASE", "BASE_REF_SHA_MISMATCH"]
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
    assert "shell: bash" in w and "set -o pipefail" in w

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


def test_same_sha_retarget_downgrades_other_positive(monkeypatch):
    positive(monkeypatch)
    report = run(Reader(page([node(), node(2, branch="research/alpha")]),
                        page([node(), node(2, branch="research/beta")])))
    assert report["coverage"] == "UNKNOWN"
    assert report["coverage_reason"] == "INVENTORY_CHANGED"
    assert report["rows"][0]["disposition"] == "HOLD"
    assert report["rows"][1]["base_ref_name"] == "research/alpha"


def test_base_ref_equality_is_not_ancestry(monkeypatch):
    positive(monkeypatch)
    p = page([node(1), node(2, base="c" * 40)])
    report = run(Reader(p, p))
    assert report["head_ancestry"] == "NOT_ASSESSED"
    assert report["rows"][0]["category"] == "REVIEWABLE_ONLY"
    assert report["rows"][1]["category"] == "BASE_REF_SHA_MISMATCH"
    assert "does not prove head ancestry" in batch.render(report)


@pytest.mark.parametrize("p,reason", [
    (page([node()], main="c" * 40), "MAIN_CHANGED"),
    (page([], 201), "INVENTORY_LIMIT_OR_INVALID_COUNT"),
    (page([node(), node()]), "INVALID_OR_DUPLICATE_PR"),
    (page([None]), "INVALID_OR_DUPLICATE_PR"),
])
def test_specific_inventory_failure_reason(p, reason):
    report = run(Reader(p))
    assert (report["coverage"], report["coverage_reason"], report["rows"]) == ("UNKNOWN", reason, [])


@pytest.mark.parametrize("code,reason", [(403, "ACCESS_DENIED_OR_RATE_LIMITED"), (429, "RATE_LIMITED"), (500, "INVENTORY_HTTP_ERROR")])
def test_sanitized_http_reason(code, reason):
    from urllib.error import HTTPError

    class Broken:
        def get_page(self, cursor):
            raise HTTPError("https://example.invalid", code, "SECRET_PROVIDER_TEXT", {}, None)

    report = run(Broken())
    assert report["coverage_reason"] == reason
    assert report["coverage"] == "UNKNOWN"
    assert "SECRET_PROVIDER_TEXT" not in batch.render(report)


def test_cooperative_deadline_crossed_during_final_read(monkeypatch):
    positive(monkeypatch)
    now = [0]
    p = page([node()])
    budget = batch.Budget(seconds=1, clock=lambda: now[0])

    class SlowFinal:
        calls = 0

        def get_page(self, cursor):
            self.calls += 1
            if self.calls == 2:
                now[0] = 2
            return p

    report = run(SlowFinal(), budget)
    assert report["coverage"] == "UNKNOWN"
    assert report["coverage_reason"] == "BATCH_BUDGET_EXHAUSTED"
    assert report["rows"][0]["disposition"] == "HOLD"
    assert "UNKNOWN" in batch.render(report)


@pytest.mark.parametrize("mode,category,reason", [
    ("denied", "EVIDENCE_UNKNOWN", "CI_EVIDENCE_UNAVAILABLE_OR_UNCONFIRMED"),
    ("failed", "CI_BLOCKER", "OBSERVED_CI_FAILURE"),
    ("pending", "CI_BLOCKER", "OBSERVED_CI_PENDING"),
    ("absent", "EVIDENCE_UNKNOWN", "CI_EVIDENCE_UNAVAILABLE_OR_UNCONFIRMED"),
    ("wrong_base", "EVIDENCE_UNKNOWN", "CI_EVIDENCE_UNAVAILABLE_OR_UNCONFIRMED"),
])
def test_real_engine_ci_distinction(mode, category, reason):
    from test_guard_v2_auto_advisory import ReadyGraph, link
    from test_guard_v2_trusted_manual import FakeRest, original, HEAD as REAL_HEAD, BASE as REAL_BASE, PR_ID

    class Rest(FakeRest):
        def get_json(self, url):
            if "/check-runs?" in url:
                if mode == "denied":
                    raise batch.audit.ReadUnknown("GITHUB_HTTP_403")
                if mode == "absent":
                    return {"total_count": 0, "check_runs": []}
                pending = mode == "pending"
                check = {"id": 13, "name": "m0-regression", "head_sha": REAL_HEAD,
                         "app": {"id": 15368}, "status": "in_progress" if pending else "completed",
                         "conclusion": None if pending else "failure",
                         "details_url": "https://github.com/SepehrGhanbari/Ario/actions/runs/12/job/13"}
                return {"total_count": 1, "check_runs": [check]}
            if "/actions/runs?" in url:
                if mode == "absent":
                    return {"total_count": 0, "workflow_runs": []}
                target = link()
                if mode == "wrong_base":
                    target["base"]["sha"] = "f" * 40
                pending = mode == "pending"
                return {"total_count": 1, "workflow_runs": [{
                    "id": 12, "workflow_id": 379498305,
                    "path": batch.auto.REGRESSION, "event": "pull_request",
                    "head_sha": REAL_HEAD, "status": "in_progress" if pending else "completed",
                    "conclusion": None if pending else "failure", "run_attempt": 1, "run_number": 20,
                    "pull_requests": [target]}]}
            if "/actions/runs/12/attempts/1/jobs?" in url:
                pending = mode == "pending"
                return {"total_count": 1, "jobs": [{"id": 13,
                        "name": "m0-regression", "run_id": 12,
                        "run_attempt": 1, "head_sha": REAL_HEAD,
                        "status": "in_progress" if pending else "completed",
                        "conclusion": None if pending else "failure"}]}
            return super().get_json(url)

    rest = Rest()
    rest.pr["draft"] = False
    g = original()
    g["threads"] = []
    g["reviews"] = []
    row = {"pr_id": PR_ID, "pr_number": 295, "head_sha": REAL_HEAD,
           "base_sha": REAL_BASE, "base_ref_name": "main", "base_scope": "MAIN", "draft": False}
    result = batch.classify(row, REAL_BASE, rest, ReadyGraph(g, g), batch.Budget())
    assert (result["disposition"], result["category"], result["reason"]) == ("HOLD", category, reason)
    assert all(result[f] is False for f in batch.FLAGS)
