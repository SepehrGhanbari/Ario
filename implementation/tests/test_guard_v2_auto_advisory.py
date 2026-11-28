"""Focused synthetic tests for automatic Guard routing and scoped result."""
from copy import deepcopy
from pathlib import Path

import pytest

from research import guard_v2_auto_advisory as auto
from test_guard_v2_trusted_manual import FakeRest, FakeGraphQL, original, HEAD, BASE, REPO_ID, PR_ID


class ReadyGraph(FakeGraphQL):
    def get_page(self, kind, number, cursor):
        page = super().get_page(kind, number, cursor)
        page["data"]["repository"]["pullRequest"]["isDraft"] = False
        return page


def link():
    return {"id": PR_ID, "number": 295, "head": {"sha": HEAD},
            "base": {"ref": "main", "sha": BASE, "repo": {"id": REPO_ID}}}


def event():
    return {"repository": {"id": REPO_ID, "full_name": "SepehrGhanbari/Ario"},
            "action": "synchronize", "number": 295, "pull_request": link()}


def run_event(path=auto.REGRESSION, kind="pull_request"):
    e = event()
    e["action"] = "completed"
    e["workflow_run"] = {"path": path, "event": kind, "status": "completed",
                         "pull_requests": [link()]}
    return e


def test_route_pr_and_completed_run_and_review_signal():
    assert auto.event_target(event(), "pull_request_target") == (295, PR_ID, HEAD)
    assert auto.event_target(run_event(), "workflow_run") == (295, PR_ID, HEAD)
    assert auto.event_target(run_event(auto.SIGNAL, "pull_request_review"),
                             "workflow_run") == (295, PR_ID, HEAD)


@pytest.mark.parametrize("links", [[], [link(), link()]])
def test_missing_or_ambiguous_run_association(links):
    e = run_event()
    e["workflow_run"]["pull_requests"] = links
    with pytest.raises(ValueError, match="MISSING_OR_AMBIGUOUS"):
        auto.event_target(e, "workflow_run")


def test_wrong_signal_path_denied():
    with pytest.raises(ValueError, match="UNEXPECTED_SIGNAL"):
        auto.event_target(run_event("other.yml"), "workflow_run")


def fixture_ci(monkeypatch, *, wrong_base=False, shared=False, success=True):
    l = link()
    if wrong_base:
        l["base"]["sha"] = "f" * 40
    run = {"id": 12, "path": auto.REGRESSION, "event": "pull_request",
           "head_sha": HEAD, "status": "completed", "conclusion": "success",
           "pull_requests": [l, link()] if shared else [l]}
    def observe(number, head, *, reader):
        reader.runs = {"workflow_runs": [run]}
        return {"required_check_observation": "REPORTED_SUCCESS_BY_LINKED_PR_RUN" if success else "NOT_CONFIRMED",
                "pr_sample_consistency": "SAME_AT_TWO_SAMPLED_READS",
                "linked_runs": [{"id": 12}],
                "checks": [{"name": "m0-regression", "app_id": 15368, "id": 13,
                            "details_url": "https://github.com/SepehrGhanbari/Ario/actions/runs/12/job/13"}]}
    monkeypatch.setattr(auto.audit, "observe", observe)


def assess(monkeypatch, *, graph=None, **ci):
    fixture_ci(monkeypatch, **ci)
    r = FakeRest()
    r.pr["draft"] = False
    if graph is None:
        g = original()
        g["threads"] = []
        g["reviews"] = []
        graph = ReadyGraph(g, g)
    result = auto.assess(event(), "pull_request_target", BASE, rest=r, graphql=graph)
    assert result["status"] == "UNKNOWN"
    assert result["merge_authorized"] is False
    assert result["check_publish_authorized"] is False
    assert result["formal_review_approval"] is False
    assert result["trust_activated"] is False
    return result


def test_positive_is_only_sampled_reviewable(monkeypatch):
    assert assess(monkeypatch)["disposition"] == "REVIEWABLE_ONLY"


@pytest.mark.parametrize("ci,reason", [
    ({"wrong_base": True}, "CI_PR_OR_BASE_MISMATCH"),
    ({"shared": True}, "SHARED_OR_AMBIGUOUS_CI_RUN"),
    ({"success": False}, "LINKED_PR_CI_NOT_CONFIRMED"),
])
def test_ci_fail_closed(monkeypatch, ci, reason):
    result = assess(monkeypatch, **ci)
    assert (result["disposition"], result["reason"]) == ("HOLD", reason)


def test_graph_change_or_open_thread_is_not_positive(monkeypatch):
    g = original()
    g["threads"][0]["isResolved"] = False
    assert assess(monkeypatch, graph=ReadyGraph(g, g))["reason"] == "UNRESOLVED_REVIEW_THREAD"
    b = deepcopy(g)
    b["comments"].clear()
    assert assess(monkeypatch, graph=ReadyGraph(g, b))["reason"] == "SAMPLED_EVIDENCE_CHANGED"


def test_changes_requested_is_not_approval(monkeypatch):
    g = original()
    g["reviews"][0]["state"] = "CHANGES_REQUESTED"
    assert assess(monkeypatch, graph=ReadyGraph(g, g))["reason"] == "CHANGES_REQUESTED_OBSERVED"


def test_wrong_base_and_draft_denied_before_graph():
    r = FakeRest()
    out = auto.assess(event(), "pull_request_target", BASE, rest=r, graphql=FakeGraphQL())
    assert out["reason"] == "PR_NOT_READY_OR_BASE_CHANGED"


def test_workflow_boundaries():
    root = Path(__file__).resolve().parents[2] / ".github" / "workflows"
    w = (root / "ario-guard-v2-auto-advisory.yml").read_text()
    s = (root / "ario-guard-v2-review-signal.yml").read_text()
    assert "pull_request_target:" in w and "workflow_run:" in w
    assert "ref: ${{ github.sha }}" in w and "persist-credentials: false" in w
    assert "github.ref == 'refs/heads/main'" in w
    assert ": write" not in w and "pull_request.head" not in w
    assert "download-artifact" not in w and "pip install" not in w
    assert "permissions: {}" in s and "uses:" not in s and "github.token" not in s
    assert "pull_request_review:" in s and "pull_request_review_comment:" in s
