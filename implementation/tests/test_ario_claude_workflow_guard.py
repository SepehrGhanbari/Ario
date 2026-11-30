from urllib.parse import parse_qs, urlparse

from research import ario_claude_workflow_guard as guard


def run_comment(comment_id=3, run_id=77, repository="owner/repo"):
    url = f"https://github.com/{repository}/actions/runs/{run_id}"
    return {
        "id": comment_id,
        "user": {"login": "github-actions[bot]"},
        "body": f"Claude output\n\n[View job run]({url})",
    }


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


def test_advisory_prefix_is_fixed_and_idempotent():
    body = "The model's review text."
    labeled = guard.ensure_advisory_prefix(body)
    assert labeled.startswith(guard.ADVISORY_PREFIX + "\n\n")
    assert guard.ensure_advisory_prefix(labeled) == labeled
    assert guard.ensure_advisory_prefix("") == guard.ADVISORY_PREFIX + "\n\n"


def test_select_run_comment_binds_author_repo_and_exact_run_url():
    comments = [
        {
            "id": 1,
            "user": {"login": "human"},
            "body": "[View job run](https://github.com/owner/repo/actions/runs/77)",
        },
        {
            "id": 2,
            "user": {"login": "github-actions[bot]"},
            "body": "[View job run](https://github.com/owner/repo/actions/runs/76)",
        },
        {
            "id": 3,
            "user": {"login": "github-actions[bot]"},
            "body": "[View job run](https://github.com/owner/repo/actions/runs/770)",
        },
        run_comment(comment_id=4),
    ]
    selected = guard.select_run_comment(comments, 77, "owner/repo")
    assert selected["id"] == 4
    assert guard.select_run_comment(comments, 78, "owner/repo") is None


def test_select_run_comment_rejects_multiple_exact_matches():
    comments = [run_comment(comment_id=4), run_comment(comment_id=5)]
    try:
        guard.select_run_comment(comments, 77, "owner/repo")
    except ValueError as exc:
        assert "multiple" in str(exc)
    else:
        raise AssertionError("ambiguous exact run comments must be rejected")


def test_publisher_paginates_since_trigger_and_patches_exact_run_comment():
    calls = []
    first_page = [
        {
            "id": index,
            "user": {"login": "github-actions[bot]"},
            "body": f"[View job run](https://github.com/owner/repo/actions/runs/{1000 + index})",
        }
        for index in range(1, guard.COMMENTS_PER_PAGE + 1)
    ]
    target = run_comment(comment_id=222, run_id=77)

    def fake_request(method, url, token, payload=None):
        calls.append((method, url, token, payload))
        if method == "GET":
            page = int(parse_qs(urlparse(url).query)["page"][0])
            assert parse_qs(urlparse(url).query)["since"] == ["2026-11-30T10:00:00Z"]
            assert "sort" not in parse_qs(urlparse(url).query)
            return first_page if page == 1 else [target] if page == 2 else []
        return {"id": 222}

    result = guard.enforce_run_comment_disclaimer(
        "test-token",
        "https://api.github.com",
        "owner/repo",
        42,
        77,
        "2026-11-30T10:00:00Z",
        request_fn=fake_request,
    )
    assert result == "ADVISORY_PREFIX_ENFORCED"
    assert [call[0] for call in calls] == ["GET", "GET", "PATCH"]
    assert calls[-1][1].endswith("/repos/owner/repo/issues/comments/222")
    assert calls[-1][3]["body"].startswith(guard.ADVISORY_PREFIX + "\n\n")


def test_publisher_is_idempotent_and_never_creates_a_comment():
    already = run_comment(comment_id=15, run_id=15)
    already["body"] = guard.ADVISORY_PREFIX + "\n\n" + already["body"]
    calls = []

    def fake_request(method, url, token, payload=None):
        calls.append((method, url, payload))
        return [already] if method == "GET" else None

    result = guard.enforce_run_comment_disclaimer(
        "token", "https://api.github.com", "owner/repo", 7, 15,
        "2026-11-30T10:00:00Z", request_fn=fake_request,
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
        "2026-11-30T10:00:00Z", request_fn=fake_request,
    )
    assert result == "NO_RUN_COMMENT"
    assert calls == ["GET"]


def test_ambiguous_run_comments_fail_closed_without_patch():
    calls = []

    def fake_request(method, url, token, payload=None):
        calls.append(method)
        return [run_comment(comment_id=10), run_comment(comment_id=11)] if method == "GET" else None

    result = guard.enforce_run_comment_disclaimer(
        "token", "https://api.github.com", "owner/repo", 7, 77,
        "2026-11-30T10:00:00Z", request_fn=fake_request,
    )
    assert result == "AMBIGUOUS_RUN_COMMENT"
    assert calls == ["GET"]


def test_search_limit_fails_closed_without_patch():
    calls = []

    def fake_request(method, url, token, payload=None):
        calls.append(method)
        return [
            {"id": index, "user": {"login": "human"}, "body": "unrelated"}
            for index in range(guard.COMMENTS_PER_PAGE)
        ]

    result = guard.enforce_run_comment_disclaimer(
        "token", "https://api.github.com", "owner/repo", 7, 77,
        "2026-11-30T10:00:00Z", request_fn=fake_request,
    )
    assert result == "SEARCH_LIMIT_REACHED"
    assert calls == ["GET"] * guard.MAX_COMMENT_PAGES


def test_main_fails_workflow_when_disclaimer_cannot_be_applied(monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_TOKEN", "dummy")
    monkeypatch.setenv("GITHUB_API_URL", "https://api.github.com")
    monkeypatch.setenv("GITHUB_REPOSITORY", "owner/repo")
    monkeypatch.setenv("GITHUB_ISSUE_NUMBER", "7")
    monkeypatch.setenv("GITHUB_RUN_ID", "77")
    monkeypatch.setenv("GITHUB_TRIGGER_COMMENT_CREATED_AT", "2026-11-30T10:00:00Z")
    monkeypatch.setattr(
        guard, "enforce_run_comment_disclaimer", lambda **kwargs: "NO_RUN_COMMENT"
    )
    assert guard.main(["enforce-disclaimer"]) == 1
    assert "NO_RUN_COMMENT" in capsys.readouterr().out
