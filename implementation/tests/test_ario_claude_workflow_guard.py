import json
import pytest
from research import ario_claude_workflow_guard as guard

def event(body="@claude", author="SepehrGhanbari", is_pr=True, repository="SepehrGhanbari/Ario"):
    return {
        "action": "created",
        "repository": {"full_name": repository},
        "comment": {"user": {"login": author}, "body": body},
        "issue": {"pull_request": {"url": "https://api.github.com/repos/owner/repo/pulls/1"}}
        if is_pr else {},
    }


def test_trigger_requires_an_exact_standalone_line():
    assert guard.has_standalone_trigger("@claude")
    assert guard.has_standalone_trigger("Please review this.\n@claude\nThanks.")
    assert guard.has_standalone_trigger("Please review this.\r\n@claude\r\nThanks.")
    assert guard.has_standalone_trigger("Please review this.\r@claude\rThanks.")
    assert not guard.has_standalone_trigger("Please review @claude")
    assert not guard.has_standalone_trigger("> @claude")
    assert not guard.has_standalone_trigger(chr(96) + "@claude" + chr(96))
    assert not guard.has_standalone_trigger("  @claude  ")
    assert not guard.has_standalone_trigger("@claude please review")
    assert not guard.has_standalone_trigger("@claude-bot")
    assert not guard.has_standalone_trigger("@claude\u00a0")
    assert not guard.has_standalone_trigger("@cl\u0430ude")
    assert not guard.has_standalone_trigger(None)


def test_trigger_ignores_fenced_indented_and_html_comment_examples():
    fence = chr(96) * 3
    backtick_example = fence + "text\n@claude\n" + fence
    tilde = "~" * 3
    tilde_example = tilde + "\n@claude\n" + tilde
    html_comment = "<!--\n@claude\n-->"
    mixed_hidden_fence = "<!--\n~~~\n-->\n@claude"
    fence_with_html_comment = fence + "html <!-- example -->\n@claude\n" + fence
    tilde_with_html_comment = tilde + "html <!-- example -->\n@claude\n" + tilde
    assert not guard.has_standalone_trigger(backtick_example)
    assert not guard.has_standalone_trigger(tilde_example)
    assert not guard.has_standalone_trigger("    @claude")
    assert not guard.has_standalone_trigger("\t@claude")
    assert not guard.has_standalone_trigger(html_comment)
    assert guard.has_standalone_trigger(mixed_hidden_fence)
    assert not guard.has_standalone_trigger(fence_with_html_comment)
    assert not guard.has_standalone_trigger(tilde_with_html_comment)
    assert guard.has_standalone_trigger(backtick_example + "\nPlease review.\n@claude")


def test_authorized_trigger_requires_owner_pr_comment_event():
    valid = event()
    assert guard.authorized_trigger(valid, "issue_comment")
    assert not guard.authorized_trigger(event(author="someone-else"), "issue_comment")
    assert not guard.authorized_trigger(event(is_pr=False), "issue_comment")
    assert not guard.authorized_trigger(valid, "pull_request_review_comment")
    assert not guard.authorized_trigger(event(repository="someone/else"), "issue_comment")
    assert not guard.authorized_trigger(event(body="please @claude"), "issue_comment")
    fence = chr(96) * 3
    code_example = fence + "text\n@claude\n" + fence
    assert not guard.authorized_trigger(event(body=code_example), "issue_comment")
    non_created = dict(valid, action="edited")
    assert not guard.authorized_trigger(non_created, "issue_comment")



HEAD, BASE = "a" * 40, "b" * 40


def pr(head=HEAD):
    return {"state": "open",
            "head": {"sha": head, "repo": {"full_name": guard.AUTHORIZED_REPOSITORY}},
            "base": {"sha": BASE, "repo": {"full_name": guard.AUTHORIZED_REPOSITORY}}}


def response(obj):
    return json.dumps(obj).encode(), False


def test_review_is_tool_free_and_never_posts_to_github():
    calls = []
    def transport(method, url, headers, payload=None, limit=guard.RESPONSE_LIMIT):
        calls.append((method, url))
        if "/pulls/" in url:
            return response(pr())
        if "/compare/" in url:
            assert f"{BASE}...{HEAD}" in url
            assert limit == guard.DIFF_LIMIT
            return b"untrusted diff", True
        assert url == guard.ANTHROPIC_API
        assert headers["x-api-key"] == "api-test-key"
        assert "Authorization" not in headers
        assert "tools" not in payload
        assert "github-test-token" not in json.dumps(payload)
        assert "api-test-key" not in json.dumps(payload)
        return response({"stop_reason": "end_turn", "content": [{"type": "text", "text": "critique"}]})
    result = guard.create_review(162, "github-test-token", "api-test-key", transport=transport)
    assert result["diff_truncated"] is True
    assert result["text"] == "critique"
    assert [method for method, _ in calls] == ["GET", "GET", "POST"]
    assert guard.decode_review(guard.encode_review(result)) == result


def test_publish_is_revision_bound_and_model_text_inert():
    calls = []
    def transport(method, url, headers, payload=None):
        calls.append((method, url))
        if method == "GET":
            return response(pr())
        assert url.endswith("/issues/162/comments")
        assert payload["body"].startswith(guard.ADVISORY_PREFIX)
        assert "\n    @otherbot" in payload["body"]
        assert "\n    <img src=x>" in payload["body"]
        return response({"id": 17})
    result = {"number": 162, "head": HEAD, "base": BASE, "text": "@otherbot\n<img src=x>"}
    assert guard.publish_review(162, "token", result, transport) == "ADVISORY_COMMENT_PUBLISHED"
    assert [method for method, _ in calls] == ["GET", "POST"]
    calls.clear()
    result["head"] = "c" * 40
    assert guard.publish_review(162, "token", result, transport) == "STALE_REVIEW_NOT_PUBLISHED"
    assert [method for method, _ in calls] == ["GET"]
    calls.clear()
    with pytest.raises(ValueError, match="destination"):
        guard.publish_review(163, "token", result, transport)
    assert calls == []


def test_fork_rejected_before_model_call():
    item = pr()
    item["head"]["repo"]["full_name"] = "other/fork"
    calls = []
    def transport(method, url, headers):
        calls.append(method)
        return response(item)
    with pytest.raises(ValueError, match="same-repository"):
        guard.create_review(162, "token", "key", transport=transport)
    assert calls == ["GET"]


def test_missing_key_never_calls_model_or_emits_output(monkeypatch, tmp_path):
    payload = event()
    payload["issue"]["number"] = 162
    path = tmp_path / "event.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    output = tmp_path / "output"
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(path))
    monkeypatch.setenv("GITHUB_EVENT_NAME", "issue_comment")
    monkeypatch.setenv("GITHUB_TOKEN", "test-token")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    def forbidden(*args):
        pytest.fail("model must not be called")
    monkeypatch.setattr(guard, "create_review", forbidden)
    assert guard.main(["review"]) == 0
    assert not output.exists()


def test_no_redirect():
    assert guard.NoRedirect().redirect_request(None, None, 302, "", {}, "https://example.com") is None


def test_unicode_review_envelope_fits_environment_limit():
    envelope = {"text": "\U0001f600" * guard.TEXT_LIMIT}
    encoded = guard.encode_review(envelope)
    assert len(encoded) < 100000
    assert guard.decode_review(encoded) == envelope
