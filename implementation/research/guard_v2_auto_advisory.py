"""Event-driven, read-only Guard V2 advisory: sampled evidence, not approval."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import ario_repo_self_audit as audit
from research import guard_v2_review_graph as graph
from research import guard_v2_trusted_manual as manual
from research import guard_v2_pr_scope as guard
from research import guard_v2_live_log as live_log

REPOSITORY_ID = 1401709791
SCHEMA = "ARIO-GUARD-V2-AUTO-ADVISORY-0.1"
REGRESSION = ".github/workflows/implementation-regression.yml"
SIGNAL = ".github/workflows/ario-guard-v2-review-signal.yml"
REVIEW_STATES = frozenset({"APPROVED", "CHANGES_REQUESTED", "COMMENTED",
                           "DISMISSED", "PENDING"})


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def event_target(event, kind):
    """Only an explicit, unique provider association, never guess by branch/SHA."""
    repository = event["repository"]
    require(repository["id"] == REPOSITORY_ID
            and repository["full_name"] == audit.REPOSITORY, "WRONG_REPOSITORY")
    if kind == "pull_request_target":
        pr = event["pull_request"]
        require(event["action"] in {"opened", "synchronize", "reopened",
                                    "ready_for_review", "converted_to_draft", "edited"}
                and pr["number"] == event["number"], "INVALID_PR_EVENT")
    elif kind == "workflow_run":
        run = event["workflow_run"]
        require(event["action"] == "completed" and run["status"] == "completed",
                "RUN_NOT_COMPLETED")
        require((run["path"] == REGRESSION and run["event"] == "pull_request")
                or (run["path"] == SIGNAL and run["event"] in
                    {"pull_request_review", "pull_request_review_comment"}),
                "UNEXPECTED_SIGNAL_WORKFLOW")
        links = run["pull_requests"]
        require(isinstance(links, list) and len(links) == 1,
                "MISSING_OR_AMBIGUOUS_PR_ASSOCIATION")
        pr = links[0]
    elif kind == "workflow_dispatch":
        # Inputs select a target, not authority. Resolve the numeric PR ID
        # from live REST, and verify the caller's exact expected head.
        inputs = event["inputs"]
        number = inputs["pr_number"]
        head = inputs["expected_head_sha"]
        require(type(number) is str and 1 <= len(number) <= 10
                and number.isascii() and number.isdecimal() and number[0] != "0"
                and 0 < int(number) <= 2147483647
                and type(head) is str and manual.SHA.fullmatch(head) is not None,
                "INVALID_MANUAL_TARGET")
        return int(number), None, head
    else:
        raise ValueError("UNSUPPORTED_EVENT")
    require(type(pr["number"]) is int and pr["number"] > 0
            and type(pr["id"]) is int and pr["id"] > 0
            and pr["base"]["ref"] == "main"
            and pr["base"]["repo"]["id"] == REPOSITORY_ID
            and isinstance(pr["head"]["sha"], str)
            and manual.SHA.fullmatch(pr["head"]["sha"]) is not None,
            "INVALID_PR_TARGET")
    return pr["number"], pr["id"], pr["head"]["sha"]


class CapturedRuns:
    """Read through the existing narrow REST client; retain the run response."""
    def __init__(self, source):
        self.source = source
        self.runs = None

    def get_json(self, url):
        value = self.source.get_json(url)
        if url.startswith(audit.API + "/actions/runs?"):
            self.runs = value
        return value


def exact_ci(observed, captured, pin):
    """Require one observed regression job and its single exact PR/base link."""
    require(observed.get("required_check_observation") ==
            "REPORTED_SUCCESS_BY_LINKED_PR_RUN"
            and observed.get("pr_sample_consistency") == "SAME_AT_TWO_SAMPLED_READS",
            "LINKED_PR_CI_NOT_CONFIRMED")
    linked = {r["id"]: r for r in observed["linked_runs"]}
    matches = []
    for c in observed["checks"]:
        if c["name"] != "m0-regression" or c["app_id"] != 15368:
            continue
        match = audit.CHECK_JOB.fullmatch(c.get("details_url") or "")
        if match and int(match[2]) == c["id"] and int(match[1]) in linked:
            matches.append((int(match[1]), c["id"]))
    require(len(matches) == 1 and isinstance(captured, dict), "AMBIGUOUS_CI_JOB")
    run_id, job_id = matches[0]
    # Conservative ambiguity rule, not a canonical latest-run selector.
    # Do not allow an older successful job to mask another canonical PR run.
    runs = [r for r in captured["workflow_runs"]
            if r["path"] == REGRESSION and r["event"] == "pull_request"]
    require(len(runs) == 1 and runs[0]["id"] == run_id,
            "MISSING_OR_AMBIGUOUS_CANONICAL_CI_RUN")
    run = runs[0]
    require(run["path"] == REGRESSION and run["event"] == "pull_request"
            and run["head_sha"] == pin["head_sha"]
            and run["status"] == "completed" and run["conclusion"] == "success",
            "CI_RUN_IDENTITY_MISMATCH")
    links = run["pull_requests"]
    require(isinstance(links, list) and len(links) == 1,
            "SHARED_OR_AMBIGUOUS_CI_RUN")
    link = links[0]
    require(link["id"] == pin["pr_id"] and link["number"] == pin["pr_number"]
            and link["head"]["sha"] == pin["head_sha"]
            and link["base"]["sha"] == pin["base_sha"]
            and link["base"]["ref"] == "main"
            and link["base"]["repo"]["id"] == REPOSITORY_ID,
            "CI_PR_OR_BASE_MISMATCH")
    require(guard.positive(run["run_attempt"]) and guard.positive(run["run_number"]),
            "INVALID_CI_ATTEMPT")
    return run["id"], run["run_attempt"], run["run_number"], job_id


def ci_nonpositive_observation(observed, captured, pin):
    """Sanitized diagnostic only; never weakens the existing exact-CI gate."""
    if (observed.get("pr_sample_consistency") != "SAME_AT_TWO_SAMPLED_READS"
            or not isinstance(captured, dict)):
        return "CI_EVIDENCE_UNAVAILABLE_OR_UNCONFIRMED"
    try:
        runs = [r for r in captured["workflow_runs"]
                if r["path"] == REGRESSION and r["event"] == "pull_request"]
        if len(runs) != 1:
            return "CI_EVIDENCE_UNAVAILABLE_OR_UNCONFIRMED"
        run = runs[0]
        links = run["pull_requests"]
        if len(links) != 1:
            return "CI_EVIDENCE_UNAVAILABLE_OR_UNCONFIRMED"
        link = links[0]
        if (run["head_sha"] != pin["head_sha"] or link["id"] != pin["pr_id"]
                or link["number"] != pin["pr_number"]
                or link["head"]["sha"] != pin["head_sha"]
                or link["base"]["sha"] != pin["base_sha"]
                or link["base"]["ref"] != "main"
                or link["base"]["repo"]["id"] != REPOSITORY_ID
                or not any(r["id"] == run["id"] for r in observed["linked_runs"])):
            return "CI_EVIDENCE_UNAVAILABLE_OR_UNCONFIRMED"
        checks = []
        for c in observed["checks"]:
            if c["name"] != "m0-regression" or c["app_id"] != 15368:
                continue
            match = audit.CHECK_JOB.fullmatch(c.get("details_url") or "")
            if match and int(match[2]) == c["id"] and int(match[1]) == run["id"]:
                checks.append(c)
        if len(checks) != 1:
            return "CI_EVIDENCE_UNAVAILABLE_OR_UNCONFIRMED"
        pair = (run, checks[0])
        if any(r["status"] == "completed" and r["conclusion"] == "failure" for r in pair):
            return "OBSERVED_CI_FAILURE"
        if any(r["status"] in ("queued", "in_progress") for r in pair):
            return "OBSERVED_CI_PENDING"
        if any(r["status"] == "completed" and r["conclusion"] != "success" for r in pair):
            return "OBSERVED_CI_NON_SUCCESS"
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        pass
    return "CI_EVIDENCE_UNAVAILABLE_OR_UNCONFIRMED"


def assess(event, kind, source_sha, *, rest, graphql, log_reader=None):
    out = {"schema": SCHEMA, "disposition": "HOLD", "reason": "UNASSESSED",
           "status": "UNKNOWN", "merge_authorized": False,
           "check_publish_authorized": False, "trust_activated": False,
           "formal_review_approval": False, "independent_custody": "NOT_ESTABLISHED",
           "atomic_attestation": "NOT_ESTABLISHED",
           "freshness": "POINT_IN_TIME_ONLY"}
    try:
        require(isinstance(source_sha, str) and manual.SHA.fullmatch(source_sha),
                "INVALID_SOURCE_SHA")
        number, pr_id, head = event_target(event, kind)
        out.update(pr_number=number, head_sha=head, source_sha=source_sha)
        repository = rest.get_json(manual.REPO_URL)
        url = audit.API + "/pulls/" + str(number)
        before = manual._pr_identity(repository, rest.get_json(url), number, head)
        require(before["repository_id"] == REPOSITORY_ID
                and (pr_id is None or before["pr_id"] == pr_id)
                and before["base_sha"] == source_sha and not before["draft"],
                "PR_NOT_READY_OR_BASE_CHANGED")
        pin = {k: before[k] for k in ("repository_id", "pr_id", "pr_number",
                                       "head_sha", "base_sha")}
        first = graph.capture(pin, graphql)
        reader = CapturedRuns(rest)
        observed = audit.observe(number, head, reader=reader)
        if (observed.get("required_check_observation") != "REPORTED_SUCCESS_BY_LINKED_PR_RUN"
                or observed.get("pr_sample_consistency") != "SAME_AT_TWO_SAMPLED_READS"):
            out["ci_observation"] = ci_nonpositive_observation(observed, reader.runs, pin)
        first_ci = exact_ci(observed, reader.runs, pin)
        if log_reader is not None:
            out["log_observation"] = live_log.observe(log_reader, first_ci[3], number, head, pin["base_sha"])
        second = graph.capture(pin, graphql)
        second_reader = CapturedRuns(rest)
        second_observed = audit.observe(number, head, reader=second_reader)
        if (second_observed.get("required_check_observation") != "REPORTED_SUCCESS_BY_LINKED_PR_RUN"
                or second_observed.get("pr_sample_consistency") != "SAME_AT_TWO_SAMPLED_READS"):
            out["ci_observation"] = ci_nonpositive_observation(second_observed, second_reader.runs, pin)
        second_ci = exact_ci(second_observed, second_reader.runs, pin)
        require(first_ci == second_ci, "SAMPLED_CI_CHANGED")
        after = manual._pr_identity(repository, rest.get_json(url), number, head)
        require(before == after and guard.canonical(first) == guard.canonical(second),
                "SAMPLED_EVIDENCE_CHANGED")
        require(first["pr"]["state"] == "OPEN" and first["pr"]["draft"] is False,
                "GRAPH_PR_NOT_READY")
        evidence = first["evidence"]
        require(all(type(r["state"]) is str and r["state"] in REVIEW_STATES
                    for r in evidence["reviews"]), "UNKNOWN_REVIEW_STATE")
        require(not any(not t["isResolved"] for t in evidence["threads"]),
                "UNRESOLVED_REVIEW_THREAD")
        # Without actor/commit attribution, do not infer a later review supersedes
        # a CHANGES_REQUESTED. Conservative HOLD; never infer human approval.
        require(not any(r["state"] == "CHANGES_REQUESTED" for r in evidence["reviews"]),
                "CHANGES_REQUESTED_OBSERVED")
        out.update(disposition="REVIEWABLE_ONLY", reason="SAMPLED_PR_EVIDENCE_CONSISTENT",
                   ci_run_id=first_ci[0], ci_run_attempt=first_ci[1],
                   ci_job_id=first_ci[3],
                   review_digest=hashlib.sha256(guard.canonical(first)).hexdigest(),
                   base_sha=pin["base_sha"])
    except (ValueError, KeyError, TypeError, IndexError, OSError,
            audit.ReadUnknown, graph.ReviewGraphUnknown, guard.EvidenceError,
            OverflowError, RecursionError):
        # Only fixed internal reason strings are printed; never API/user text.
        # Detailed reasons are selected below from a closed vocabulary.
        import sys
        exc = sys.exc_info()[1]
        if type(exc) is ValueError and str(exc) in REASONS:
            out["reason"] = str(exc)
        else:
            out["reason"] = "INCOMPLETE_OR_INVALID_OBSERVATION"
    return out


REASONS = frozenset({
    "WRONG_REPOSITORY", "INVALID_PR_EVENT", "RUN_NOT_COMPLETED",
    "UNEXPECTED_SIGNAL_WORKFLOW", "MISSING_OR_AMBIGUOUS_PR_ASSOCIATION",
    "UNSUPPORTED_EVENT", "INVALID_PR_TARGET", "LINKED_PR_CI_NOT_CONFIRMED",
    "AMBIGUOUS_CI_JOB", "MISSING_OR_AMBIGUOUS_CANONICAL_CI_RUN",
    "CI_RUN_IDENTITY_MISMATCH", "INVALID_CI_ATTEMPT", "SAMPLED_CI_CHANGED",
    "SHARED_OR_AMBIGUOUS_CI_RUN", "CI_PR_OR_BASE_MISMATCH",
    "INVALID_SOURCE_SHA", "PR_NOT_READY_OR_BASE_CHANGED",
    "SAMPLED_EVIDENCE_CHANGED", "GRAPH_PR_NOT_READY",
    "UNRESOLVED_REVIEW_THREAD", "CHANGES_REQUESTED_OBSERVED",
    "UNKNOWN_REVIEW_STATE", "INVALID_MANUAL_TARGET",
})


def main():
    try:
        path = Path(os.environ["GITHUB_EVENT_PATH"])
        with path.open("rb") as stream:
            raw = stream.read(2_000_001)
        require(len(raw) <= 2_000_000, "EVENT_TOO_LARGE")
        event = guard.strict_json(raw)
        token = os.environ["ARIO_TRUSTED_READ_TOKEN"]
        result = assess(event, os.environ["GITHUB_EVENT_NAME"],
                        os.environ["ARIO_SOURCE_SHA"],
                        rest=audit.GitHubReadOnly(token),
                        graphql=graph.ReadOnlyGraphQL(token),
                        log_reader=live_log.LogReader(token))
    except (ValueError, KeyError, TypeError, OSError, RecursionError):
        result = {"schema": SCHEMA, "disposition": "HOLD",
                  "reason": "EVENT_OR_READER_UNAVAILABLE", "status": "UNKNOWN",
                  "merge_authorized": False, "check_publish_authorized": False,
                  "trust_activated": False, "formal_review_approval": False}
    print(json.dumps(result, sort_keys=True, ensure_ascii=True))
    return 0 if result["disposition"] == "REVIEWABLE_ONLY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
