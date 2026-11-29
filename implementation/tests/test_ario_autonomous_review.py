import json
from pathlib import Path

import pr_claim_audit as claims
from research import ario_autonomous_review as review

HEAD = "a" * 40
IDENTITY = {"head_sha": HEAD, "base_sha": "b" * 40, "body_hash": "c" * 64}
REPORT = {"publisher_run_id": 123}
CLAIM = {"schema": claims.SCHEMA, "head_sha": HEAD, "run_id": 1,
         "run_attempt": 2, "job_id": 3, "python_version": "3.13.1",
         "pytest_command": claims.RUN_COMMAND, "passed": 12, "failed": 0,
         "skipped": 0, "subtests_passed": 0, "job_conclusion": "success"}

def body(**kwargs):
    return claims.OPEN + "\n" + json.dumps(dict(CLAIM, **kwargs)) + "\n" + claims.CLOSE

def evidence(passed=12):
    return {"disposition": "REVIEWABLE_ONLY", "ci_run_id": 1, "ci_run_attempt": 2,
            "ci_job_id": 3, "log_observation": {"status": "SAMPLED_LOG_TEXT_CONSISTENT",
                                                "reported_passed": passed}}

def test_unknown_and_absent_claim_are_silent():
    found, clear = review.findings("ordinary body", HEAD, {})
    assert not found and not clear
    assert review.compose(IDENTITY, REPORT, None, found, clear) is None

def test_real_failure_not_unknown():
    assert review.findings("", HEAD, {"ci_observation": "OBSERVED_CI_FAILURE"})[0] == {"CI_FAILURE"}
    assert not review.findings("", HEAD, {"ci_observation": "CI_EVIDENCE_UNAVAILABLE_OR_UNCONFIRMED"})[0]

def test_claim_schema_and_head():
    assert review.findings(claims.OPEN, HEAD, {})[0] == {"CLAIM_INVALID"}
    assert review.findings(body(head_sha="d"*40), HEAD, {})[0] == {"CLAIM_WRONG_HEAD"}

def test_exact_count_binding():
    assert review.findings(body(), HEAD, evidence(11))[0] == {"CLAIM_COUNT_MISMATCH"}
    assert "CLAIM_COUNT_MISMATCH" in review.findings(body(), HEAD, evidence())[1]
    assert not review.findings(body(run_attempt=9), HEAD, evidence(11))[0]
    assert not review.findings(body(), HEAD, dict(evidence(11), disposition="HOLD"))[0]

def test_log_change_is_distinct():
    assert review.findings("", HEAD, {"log_observation": {"status":"SAMPLED_LOG_BYTES_DIFFER"}})[0] == {"LOG_CHANGED"}

def test_duplicate_and_append_correction():
    text = review.compose(IDENTITY, REPORT, None, {"CI_FAILURE"}, set())
    item = {"id": 10, "user": {"id": review.BOT_ID, "login":"github-actions[bot]"},
            "body": text, "commit_id": HEAD, "state":"COMMENTED"}
    prev = review.review_state([item])
    assert prev[3] == {"CI_FAILURE"}
    assert review.compose(IDENTITY, REPORT, prev, {"CI_FAILURE"}, set()) is None
    assert review.compose(IDENTITY, REPORT, prev, set(), set()) is None
    correction = review.compose(IDENTITY, REPORT, prev, set(), {"CI_FAILURE"})
    assert "Reassessment: CI_FAILURE" in correction and " NONE -->" in correction
    assert review.review_state([dict(item, user={"id": 42,"login":"human"})]) is None
    assert review.review_state([dict(item, commit_id="d"*40)]) is None

def test_publication_is_comment_only():
    api = object.__new__(review.ReviewAPI)
    calls = []
    def request(method, suffix="", payload=None):
        calls.append((method, payload))
        return {"state":"COMMENTED","commit_id": HEAD,"id": 4}, False
    api.request = request
    msg = review.compose(IDENTITY, REPORT, None, {"CI_FAILURE"}, set())
    assert api.publish(HEAD, msg) == 4
    assert calls == [("POST", {"event":"COMMENT","commit_id":HEAD,"body":msg})]

def test_workflow_boundaries():
    source = (Path(__file__).resolve().parents[2] / ".github/workflows/ario-autonomous-review.yml").read_text()
    assert "pull-requests: write" in source and "contents: read" in source
    assert "ref: " + "$" + "{{ github.sha }}" in source
    assert "persist-credentials: false" in source
    assert "Ario Guard V2 Review Event Signal" not in source
    assert "download-artifact" not in source and "pip install" not in source


def test_claim_card_records_supported_contradicted_unknown_and_absent():
    for claim_body, report, status in (
        (body(), evidence(), "SUPPORTED_BY_SAMPLED_CI"),
        (body(), evidence(11), "CONTRADICTED_BY_SAMPLED_CI"),
        (body(run_attempt=9), evidence(11), "UNKNOWN"),
        (body(head_sha="d"*40), evidence(), "WRONG_HEAD"),
        ("ordinary body", evidence(), "NOT_DECLARED"),
        (claims.OPEN, evidence(), "INVALID_STRUCTURED_CLAIM")):
        card=review.claim_card(claim_body,HEAD,report)
        assert card["status"]==status
        assert card["other_claims"]=="NOT_ASSESSED"
        assert not card["independent_evidence"] and not card["merge_authorized"]
        if status=="UNKNOWN":
            assert card["observed_passed"] is None


def test_run_retains_claim_cards_on_both_publication_paths(monkeypatch):
    source = "b"*40
    identity = dict(IDENTITY, repository_id=review.auto.REPOSITORY_ID,
                    pr_id=42, draft=False)
    class Rest:
        def get_json(self, url):
            return {"body": body(), "changed_files": 0}
    class Writer:
        calls = []
        def list(self):
            return []
        def publish(self, head, message):
            self.calls.append((head, message))
            return 99
    monkeypatch.setattr(review.auto, "event_target", lambda *args: (7,42,HEAD))
    monkeypatch.setattr(review.manual, "_pr_identity", lambda *args: identity)
    for count, status, card_status in (
        (12, "NO_NEW_ACTIONABLE_REVIEW", "SUPPORTED_BY_SAMPLED_CI"),
        (11, "COMMENT_PUBLISHED", "CONTRADICTED_BY_SAMPLED_CI")):
        monkeypatch.setattr(review.auto, "assess", lambda *a, **kw:
                            dict(evidence(count), reason="fixture"))
        writer = Writer()
        writer.calls = []
        result = review.run({}, "fixture", source, 123, Rest(), None, None,
                            lambda n: writer)
        assert result["status"] == status
        assert result["claim_card"]["status"] == card_status
        assert result["free_claim_card"]["other_claims"] == "NOT_ASSESSED"
        assert len(writer.calls) == int(count == 11)
        if count == 11:
            assert result["review_id"] == 99
            assert "CLAIM_COUNT_MISMATCH" in result["findings"]
