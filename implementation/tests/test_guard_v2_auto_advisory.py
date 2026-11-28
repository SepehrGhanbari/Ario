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


def fixture_ci(monkeypatch, *, wrong_base=False, shared=False, success=True,
               multiple=False, changed_attempt=False, changed_job=False):
    l = link()
    if wrong_base:
        l["base"]["sha"] = "f" * 40
    run = {"id": 12, "path": auto.REGRESSION, "event": "pull_request",
           "head_sha": HEAD, "status": "completed", "conclusion": "success",
           "run_attempt": 1, "run_number": 20,
           "pull_requests": [l, link()] if shared else [l]}
    calls = []
    def observe(number, head, *, reader):
        calls.append(1)
        current = deepcopy(run)
        if changed_attempt and len(calls) > 1:
            current["run_attempt"] += 1
        job_id = 14 if changed_job and len(calls) > 1 else 13
        reader.runs = {"workflow_runs": [current]}
        if multiple:
            reader.runs["workflow_runs"].append({**current, "id": 99,
                                                  "status": "in_progress",
                                                  "conclusion": None})
        return {"required_check_observation": "REPORTED_SUCCESS_BY_LINKED_PR_RUN" if success else "NOT_CONFIRMED",
                "pr_sample_consistency": "SAME_AT_TWO_SAMPLED_READS",
                "linked_runs": [{"id": 12}],
                "checks": [{"name": "m0-regression", "app_id": 15368, "id": job_id,
                            "details_url": f"https://github.com/SepehrGhanbari/Ario/actions/runs/12/job/{job_id}"}]}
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
    ({"multiple": True}, "MISSING_OR_AMBIGUOUS_CANONICAL_CI_RUN"),
    ({"changed_attempt": True}, "SAMPLED_CI_CHANGED"),
    ({"changed_job": True}, "SAMPLED_CI_CHANGED"),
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


def test_unknown_review_state_is_hold_not_reviewable(monkeypatch):
    g = original()
    g["reviews"][0]["state"] = "MALFORMED_PROVIDER_STATE"
    assert assess(monkeypatch, graph=ReadyGraph(g, g))["reason"] == "UNKNOWN_REVIEW_STATE"


@pytest.mark.parametrize("state", ["APPROVED", "COMMENTED", "DISMISSED", "PENDING"])
def test_known_nonblocking_states_do_not_grant_approval(monkeypatch, state):
    g = original()
    g["reviews"][0]["state"] = state
    result = assess(monkeypatch, graph=ReadyGraph(g, g))
    assert result["disposition"] == "REVIEWABLE_ONLY"
    assert result["freshness"] == "POINT_IN_TIME_ONLY"


def test_converted_to_draft_routes_and_live_draft_is_hold():
    e = event()
    e["action"] = "converted_to_draft"
    assert auto.event_target(e, "pull_request_target") == (295, PR_ID, HEAD)
    result = auto.assess(e, "pull_request_target", BASE, rest=FakeRest(),
                         graphql=FakeGraphQL())
    assert result["disposition"] == "HOLD"
    assert result["reason"] == "PR_NOT_READY_OR_BASE_CHANGED"


def dispatch(number="295", head=HEAD):
    return {"repository": event()["repository"],
            "inputs": {"pr_number": number, "expected_head_sha": head}}


def test_manual_refresh_reads_exact_head_and_resolves_live_id(monkeypatch):
    fixture_ci(monkeypatch)
    r = FakeRest()
    r.pr["draft"] = False
    assert auto.event_target(dispatch(), "workflow_dispatch") == (295, None, HEAD)
    result = auto.assess(dispatch(), "workflow_dispatch", BASE, rest=r,
                         graphql=ReadyGraph())
    assert result["disposition"] == "REVIEWABLE_ONLY"
    assert result["formal_review_approval"] is False
    assert result["merge_authorized"] is False
    assert result["freshness"] == "POINT_IN_TIME_ONLY"
    stale = auto.assess(dispatch(head="e" * 40), "workflow_dispatch", BASE,
                        rest=r, graphql=ReadyGraph())
    assert stale["disposition"] == "HOLD"


@pytest.mark.parametrize("number,head", [("0295", HEAD), ("2_95", HEAD),
                                          ("0", HEAD), ("295", "main")])
def test_manual_refresh_rejects_noncanonical_inputs(number, head):
    with pytest.raises(ValueError, match="INVALID_MANUAL_TARGET"):
        auto.event_target(dispatch(number, head), "workflow_dispatch")


def test_wrong_base_and_draft_denied_before_graph():
    r = FakeRest()
    out = auto.assess(event(), "pull_request_target", BASE, rest=r, graphql=FakeGraphQL())
    assert out["reason"] == "PR_NOT_READY_OR_BASE_CHANGED"


def test_workflow_boundaries():
    root = Path(__file__).resolve().parents[2] / ".github" / "workflows"
    w = (root / "ario-guard-v2-auto-advisory.yml").read_text()
    s = (root / "ario-guard-v2-review-signal.yml").read_text()
    assert "pull_request_target:" in w and "workflow_run:" in w
    assert "converted_to_draft" in w and "workflow_dispatch:" in w
    assert "expected_head_sha:" in w and "point-in-time only" in w
    assert "ref: ${{ github.sha }}" in w and "persist-credentials: false" in w
    assert "github.ref == 'refs/heads/main'" in w
    assert ": write" not in w and "pull_request.head" not in w
    assert "download-artifact" not in w and "pip install" not in w
    assert "permissions: {}" in s and "uses:" not in s and "github.token" not in s
    assert "pull_request_review:" in s and "pull_request_review_comment:" in s


def test_projected_real_provider_metadata_distinguishes_push_and_pr():
    """Replay projected real API data from #454 at 60ef2c4; no live calls."""
    import json
    data = json.loads("{\"checks\":{\"total_count\":2,\"check_runs\":[{\"id\":141080633910,\"name\":\"m0-regression\",\"head_sha\":\"60ef2c44c3d9c01545cb40dd8fb47cbd6905089a\",\"status\":\"completed\",\"conclusion\":\"success\",\"app\":{\"id\":15368},\"details_url\":\"https://github.com/SepehrGhanbari/Ario/actions/runs/46177891872/job/141080633910\"},{\"id\":141080596716,\"name\":\"m0-regression\",\"head_sha\":\"60ef2c44c3d9c01545cb40dd8fb47cbd6905089a\",\"status\":\"completed\",\"conclusion\":\"success\",\"app\":{\"id\":15368},\"details_url\":\"https://github.com/SepehrGhanbari/Ario/actions/runs/46177879421/job/141080596716\"}]},\"runs\":{\"total_count\":3,\"workflow_runs\":[{\"id\":46177891786,\"run_attempt\":1,\"run_number\":317,\"path\":\".github/workflows/ario-self-audit-lab.yml\",\"event\":\"pull_request\",\"head_sha\":\"60ef2c44c3d9c01545cb40dd8fb47cbd6905089a\",\"status\":\"completed\",\"conclusion\":\"success\",\"pull_requests\":[{\"id\":5543481604,\"number\":454,\"head\":{\"sha\":\"60ef2c44c3d9c01545cb40dd8fb47cbd6905089a\"},\"base\":{\"sha\":\"9df9841cce17e5fc6ac477cee40b494ed0d08320\",\"ref\":\"main\",\"repo\":{\"id\":1401709791}}}]},{\"id\":46177891823,\"run_attempt\":1,\"run_number\":769,\"path\":\".github/workflows/restore-txt-security.yml\",\"event\":\"pull_request\",\"head_sha\":\"60ef2c44c3d9c01545cb40dd8fb47cbd6905089a\",\"status\":\"completed\",\"conclusion\":\"success\",\"pull_requests\":[{\"id\":5543481604,\"number\":454,\"head\":{\"sha\":\"60ef2c44c3d9c01545cb40dd8fb47cbd6905089a\"},\"base\":{\"sha\":\"9df9841cce17e5fc6ac477cee40b494ed0d08320\",\"ref\":\"main\",\"repo\":{\"id\":1401709791}}}]},{\"id\":46177891872,\"run_attempt\":1,\"run_number\":5229,\"path\":\".github/workflows/implementation-regression.yml\",\"event\":\"pull_request\",\"head_sha\":\"60ef2c44c3d9c01545cb40dd8fb47cbd6905089a\",\"status\":\"completed\",\"conclusion\":\"success\",\"pull_requests\":[{\"id\":5543481604,\"number\":454,\"head\":{\"sha\":\"60ef2c44c3d9c01545cb40dd8fb47cbd6905089a\"},\"base\":{\"sha\":\"9df9841cce17e5fc6ac477cee40b494ed0d08320\",\"ref\":\"main\",\"repo\":{\"id\":1401709791}}}]}]},\"pr\":{\"id\":5543481604,\"number\":454,\"head\":{\"sha\":\"60ef2c44c3d9c01545cb40dd8fb47cbd6905089a\"},\"base\":{\"sha\":\"9df9841cce17e5fc6ac477cee40b494ed0d08320\",\"ref\":\"main\",\"repo\":{\"id\":1401709791}},\"state\":\"open\",\"draft\":true,\"body\":\"Synthetic body; provider metadata only\"}}")
    # Extend the historical projection with workflow IDs and attempt-job
    # metadata read back from GitHub on 2026-11-29. Retain the original
    # sampled PR links; current historical API links may be empty.
    workflow_ids = {46177891786: 424328659, 46177891823: 420393663,
                    46177891872: 379498305}
    for run in data["runs"]["workflow_runs"]:
        run["workflow_id"] = workflow_ids[run["id"]]
    pr = data["pr"]
    head = pr["head"]["sha"]
    class Replay:
        def get_json(self, url):
            if url == auto.audit.API + "/pulls/454":
                return deepcopy(pr)
            if url == auto.audit.API + "/commits/" + head + "/check-runs?per_page=100":
                return deepcopy(data["checks"])
            if url == auto.audit.API + "/actions/runs?head_sha=" + head + "&event=pull_request&per_page=100":
                return deepcopy(data["runs"])
            if url == auto.audit.API + "/actions/runs/46177891872/attempts/1/jobs?per_page=100":
                return {"total_count": 1, "jobs": [{"id": 141080633910,
                        "name": "m0-regression", "run_id": 46177891872,
                        "run_attempt": 1, "head_sha": head,
                        "status": "completed", "conclusion": "success"}]}
            raise AssertionError("unexpected route")
    reader = auto.CapturedRuns(Replay())
    observed = auto.audit.observe(454, head, reader=reader)
    pin = {"pr_number": 454, "pr_id": pr["id"], "head_sha": head,
           "base_sha": pr["base"]["sha"]}
    assert auto.exact_ci(observed, reader.runs, pin) == (
        46177891872, 1, 5229, 141080633910)
    # Removing the PR job cannot make the successful push job sufficient.
    data["checks"]["check_runs"] = [c for c in data["checks"]["check_runs"]
                                     if c["id"] != 141080633910]
    data["checks"]["total_count"] = len(data["checks"]["check_runs"])
    observed = auto.audit.observe(454, head, reader=reader)
    with pytest.raises(ValueError, match="LINKED_PR_CI_NOT_CONFIRMED"):
        auto.exact_ci(observed, reader.runs, pin)
