from research import ario_claude_workflow_guard as guard


def test_trigger_requires_a_standalone_line():
    assert guard.has_standalone_trigger("@claude")
    assert guard.has_standalone_trigger("Please review this.\n@claude\nThanks.")
    assert guard.has_standalone_trigger("  @claude  \r\n")
    assert not guard.has_standalone_trigger("Please review @claude")
    assert not guard.has_standalone_trigger("> @claude")
    assert not guard.has_standalone_trigger(chr(96) + "@claude" + chr(96))
    assert not guard.has_standalone_trigger("@claude please review")
    assert not guard.has_standalone_trigger("@claude-bot")


def test_advisory_prefix_is_fixed_and_idempotent():
    body = "The model's review text."
    labeled = guard.ensure_advisory_prefix(body)
    assert labeled.startswith(guard.ADVISORY_PREFIX + "\n\n")
    assert guard.ensure_advisory_prefix(labeled) == labeled
    assert guard.ensure_advisory_prefix("") == guard.ADVISORY_PREFIX + "\n\n"


def test_select_run_comment_binds_author_and_exact_run():
    comments = [
        {"id": 1, "user": {"login": "human"}, "body": "[View job](.../actions/runs/77)"},
        {"id": 2, "user": {"login": "github-actions[bot]"}, "body": "[View job](.../actions/runs/76)"},
        {"id": 3, "user": {"login": "github-actions[bot]"}, "body": "[View job](.../actions/runs/77)"},
    ]
    assert guard.select_run_comment(comments, 77)["id"] == 3
    assert guard.select_run_comment(comments, 78) is None


def test_publisher_patches_only_the_current_run_comment():
    calls = []
    comments = [
        {"id": 10, "user": {"login": "github-actions[bot]"}, "body": "[View job](.../actions/runs/9)"},
        {"id": 11, "user": {"login": "github-actions[bot]"}, "body": "Claude output\n\n[View job](.../actions/runs/10)"},
        {"id": 12, "user": {"login": "human"}, "body": "[View job](.../actions/runs/10)"},
    ]

    def fake_request(method, url, token, payload=None):
        calls.append((method, url, token, payload))
        if method == "GET":
            return comments
        return {"id": 11}

    result = guard.enforce_run_comment_disclaimer(
        "test-token", "https://api.github.com", "owner/repo", 42, 10,
        request_fn=fake_request,
    )
    assert result == "ADVISORY_PREFIX_ENFORCED"
    assert calls[0][0] == "GET"
    assert "/repos/owner/repo/issues/42/comments?" in calls[0][1]
    assert calls[1][0] == "PATCH"
    assert calls[1][1].endswith("/repos/owner/repo/issues/comments/11")
    assert calls[1][2] == "test-token"
    assert calls[1][3]["body"].startswith(guard.ADVISORY_PREFIX + "\n\n")
    assert len(calls) == 2


def test_publisher_is_idempotent_and_never_creates_a_comment():
    already = {
        "id": 15,
        "user": {"login": "github-actions[bot]"},
        "body": guard.ADVISORY_PREFIX + "\n\nreview\n[View job](.../actions/runs/15)",
    }
    calls = []

    def fake_request(method, url, token, payload=None):
        calls.append((method, url, payload))
        return [already] if method == "GET" else None

    result = guard.enforce_run_comment_disclaimer(
        "token", "https://api.github.com", "owner/repo", 7, 15,
        request_fn=fake_request,
    )
    assert result == "ALREADY_ENFORCED"
    assert [call[0] for call in calls] == ["GET"]


def test_missing_current_run_comment_is_a_noop():
    calls = []

    def fake_request(method, url, token, payload=None):
        calls.append(method)
        return [] if method == "GET" else None

    result = guard.enforce_run_comment_disclaimer(
        "token", "https://api.github.com", "owner/repo", 7, 20,
        request_fn=fake_request,
    )
    assert result == "NO_RUN_COMMENT"
    assert calls == ["GET"]
