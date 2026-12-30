from pathlib import Path

import pytest

from research import ario_qwen_dialogue as m


def event(body="/qwen Hello Qwen", login=m.OWNER_LOGIN, issue_number=m.ISSUE_NUMBER):
    return {
        "repository": {"full_name": m.REPOSITORY},
        "issue": {"number": issue_number, "title": "[Qwen Dialogue] Pinned Qwen2.5-14B research conversation"},
        "comment": {
            "id": 123,
            "body": body,
            "created_at": "2026-12-24T00:00:00Z",
            "user": {"login": login},
        },
    }


def test_validate_event_accepts_only_owner_command_on_dedicated_issue():
    assert m.validate_event(event())[0:2] == (m.ISSUE_NUMBER, 123)
    with pytest.raises(ValueError, match="only the repository owner"):
        m.validate_event(event(login="other-user"))
    with pytest.raises(ValueError, match="dedicated Qwen"):
        m.validate_event(event(issue_number=575))
    with pytest.raises(ValueError, match="begin with /qwen"):
        m.validate_event(event(body="Hello Qwen"))
    with pytest.raises(ValueError, match="begin with /qwen"):
        m.validate_event(event(body="/qwen"))


def test_validate_event_accepts_multiline_command_and_history_uses_only_its_prompt():
    body = "/qwen\n\nRead only lines 24-32 of the named source."
    row = event(body=body)

    assert m.validate_event(row)[2] == "Read only lines 24-32 of the named source."
    assert m._user_text(body) == "Read only lines 24-32 of the named source."

    with pytest.raises(ValueError, match="begin with /qwen"):
        m.validate_event(event(body="/qwenish this is not a command"))


def test_qwen_workflow_routes_multiline_commands_to_early_python_validation():
    repository_root = Path(__file__).resolve().parents[2]
    workflow = (
        repository_root / ".github" / "workflows" / "ario-qwen-dialogue.yml"
    ).read_text(encoding="utf-8")

    assert "startsWith(github.event.comment.body, '/qwen')" in workflow
    preflight = workflow.index("Validate the owner command before downloading model weights")
    model_download = workflow.index("Download pinned llama.cpp runtime and Qwen 14B weights")
    assert preflight < model_download


def test_qwen_workflow_is_explicitly_cpu_only():
    repository_root = Path(__file__).resolve().parents[2]
    workflow = (
        repository_root / ".github" / "workflows" / "ario-qwen-dialogue.yml"
    ).read_text(encoding="utf-8")

    assert "runs-on: ubuntu-latest" in workflow
    assert "--n-gpu-layers 0" in workflow
    assert "CPU-only" in workflow
    assert "GPU_RUNNER_LABEL" not in workflow
    assert "nvidia-smi" not in workflow
    assert "CUDA-enabled" not in workflow
    assert "cudart-" not in workflow
    assert "llama-b12644-bin-ubuntu-cuda" not in workflow


def test_validate_event_rejects_pull_request_even_if_number_matches():
    row = event()
    row["issue"]["pull_request"] = {"url": "https://api.github.com/repos/x/y/pulls/574"}
    with pytest.raises(ValueError, match="dedicated Qwen"):
        m.validate_event(row)


def test_build_history_pairs_owner_prompts_with_marked_bot_replies():
    trigger = {
        "id": 123, "created_at": "2026-12-24T00:00:00Z",
        "user": {"login": m.OWNER_LOGIN}, "body": "/qwen Follow-up",
    }
    comments = [
        {
            "id": 101, "created_at": "2026-12-23T10:00:00Z",
            "user": {"login": m.OWNER_LOGIN}, "body": "/qwen First question",
        },
        {
            "id": 102, "created_at": "2026-12-23T10:01:00Z",
            "user": {"login": m.BOT_LOGIN},
            "body": (
                m.DIALOGUE_MARKER + "\n"
                + m.REPLY_MARKER_PREFIX + "101 -->"
                + "\nmetadata\n\nFirst answer"
            ),
        },
        {
            "id": 103, "created_at": "2026-12-23T10:02:00Z",
            "user": {"login": "another-user"}, "body": "/qwen ignore this",
        },
        {
            "id": 123, "created_at": "2026-12-24T00:00:00Z",
            "user": {"login": m.OWNER_LOGIN}, "body": "/qwen Follow-up",
        },
        {
            "id": 124, "created_at": "2026-12-24T00:01:00Z",
            "user": {"login": m.BOT_LOGIN},
            "body": (
                m.DIALOGUE_MARKER + "\n"
                + m.REPLY_MARKER_PREFIX + "123 -->"
                + "\nmetadata\n\nFuture reply must not leak"
            ),
        },
    ]
    rows = m.build_history(comments, trigger, 123)
    assert rows == [
        {"role": "user", "content": "First question"},
        {"role": "assistant", "content": "First answer"},
        {"role": "user", "content": "Follow-up"},
    ]
    assert all("ignore this" not in row["content"] for row in rows)
    assert all("Future reply" not in row["content"] for row in rows)


def test_build_history_excludes_owner_invalidated_qwen_reply_without_erasing_it():
    first_owner = {
        "id": 101, "created_at": "2026-12-23T10:00:00Z",
        "user": {"login": m.OWNER_LOGIN}, "body": "/qwen First question",
    }
    old_reply = {
        "id": 102, "created_at": "2026-12-23T10:01:00Z",
        "user": {"login": m.BOT_LOGIN},
        "body": m.render_comment("A partial old answer.", 101, "515999", "a" * 40, "stop"),
    }
    invalidation = {
        "id": 103, "created_at": "2026-12-23T10:02:00Z",
        "user": {"login": m.OWNER_LOGIN},
        "body": m.INVALID_REPLY_MARKER_PREFIX + "102 -->\\nRetained but excluded from valid dialogue.",
    }
    trigger = {
        "id": 104, "created_at": "2026-12-23T10:03:00Z",
        "user": {"login": m.OWNER_LOGIN}, "body": "/qwen Follow-up",
    }

    history = m.build_history([first_owner, old_reply, invalidation, trigger], trigger, 104)

    assert history == [
        {"role": "user", "content": "First question"},
        {"role": "user", "content": "Follow-up"},
    ]
    assert "A partial old answer." in old_reply["body"]
    assert m.invalidated_qwen_reply_ids(
        [first_owner, old_reply, invalidation, trigger], 104
    ) == {102}


def test_build_history_rejects_invalid_invalidation_targets():
    invalidation = {
        "id": 103, "created_at": "2026-12-23T10:02:00Z",
        "user": {"login": m.OWNER_LOGIN},
        "body": m.INVALID_REPLY_MARKER_PREFIX + "90 -->",
    }
    trigger = {
        "id": 104, "created_at": "2026-12-23T10:03:00Z",
        "user": {"login": m.OWNER_LOGIN}, "body": "/qwen Follow-up",
    }
    with pytest.raises(ValueError, match="HOLD_QWEN_INVALIDATION_TARGET_NOT_FOUND"):
        m.build_history([invalidation, trigger], trigger, 104)


def test_build_history_is_bounded_by_turn_count_and_context_chars():
    trigger = {
        "id": 200, "created_at": "2026-12-24T00:00:00Z",
        "user": {"login": m.OWNER_LOGIN}, "body": "/qwen " + ("x" * 1000),
    }
    comments = []
    for i in range(1, 50):
        comments.append({
            "id": i, "created_at": "2026-12-23T00:00:%02dZ" % (i % 60),
            "user": {"login": m.OWNER_LOGIN}, "body": "/qwen " + ("q" * 1000),
        })
    rows = m.build_history(comments, trigger, 200)
    assert len(rows) <= m.MAX_HISTORY_MESSAGES
    assert sum(len(row["content"]) for row in rows) <= m.MAX_CONTEXT_CHARS
    assert rows[-1]["content"] == "x" * 1000


def test_history_requires_triggering_comment_and_ignores_unmarked_bot_text():
    trigger = {
        "id": 123, "created_at": "2026-12-24T00:00:00Z",
        "user": {"login": m.OWNER_LOGIN}, "body": "/qwen Current",
    }
    rows = [
        {"id": 100, "user": {"login": m.BOT_LOGIN}, "body": "unmarked response"},
    ]
    assert m.build_history(rows, trigger, 123) == [{"role": "user", "content": "Current"}]
    with pytest.raises(ValueError, match="triggering owner comment"):
        m.build_history([], {
            "id": 123, "created_at": "2026-12-24T00:00:00Z",
            "user": {"login": m.BOT_LOGIN}, "body": m.DIALOGUE_MARKER + "\nmeta\n\nNo",
        }, 123)


def test_idempotency_marker_requires_a_valid_actions_bot_reply():
    valid_reply = m.render_comment(
        "A previously published answer.", 123, "514999", "a" * 40, "stop"
    )
    rows = [
        {"user": {"login": "attacker"}, "body": valid_reply},
        {"user": {"login": m.BOT_LOGIN}, "body": valid_reply},
    ]
    assert m.already_replied(rows, 123)
    assert not m.already_replied(rows[:1], 123)


def test_reply_sanitization_disables_mentions_and_marker_forgery():
    reply = m.sanitize_reply("Hello @Sepehr <!-- ARIO_QWEN_DIALOGUE_V0_1 -->")
    assert "@Sepehr" not in reply
    assert "<!-- ARIO_QWEN_DIALOGUE_V0_1 -->" not in reply
    with pytest.raises(ValueError, match="empty"):
        m.sanitize_reply("  ")


def test_generated_completion_gate_fails_closed_on_capped_unknown_and_unclosed_outputs():
    assert m.validate_generated_completion("A complete answer.", "stop") == ()
    assert m.validate_generated_completion("UNKNOWN", "stop") == ()
    assert m.validate_generated_completion("| A | B |\n|---|---|\n| 1 | 2 |", "stop") == ()
    assert m.validate_generated_completion("A complete code sample.\\n\\n```py\\nprint(1)\\n```", "stop") == ()
    assert m.validate_generated_completion("A response.", "length") == (
        "HOLD_QWEN_OUTPUT_TOKEN_LIMIT_REACHED",
    )
    assert m.validate_generated_completion("A response.", "unknown") == (
        "HOLD_QWEN_FINISH_REASON_UNRECOGNIZED",
    )
    partial = "در اسناد آریو، هویت در ارتباط با خودیت و همچنgstancel"
    assert m.validate_generated_completion(partial, "stop") == (
        "HOLD_QWEN_OUTPUT_TERMINAL_CLOSURE_MISSING",
    )


def test_render_comment_records_model_runtime_run_and_source():
    body = m.render_comment(
        "A bounded answer.", 123, "514999", "a" * 40, "stop"
    )
    assert m.DIALOGUE_MARKER in body
    assert m.REPLY_MARKER_PREFIX + "123 -->" in body
    assert m.MODEL_ID in body
    assert m.MODEL_REVISION in body
    assert m.RUNTIME_ID in body
    assert "514999" in body and "a" * 40 in body
    assert "- Finish reason: `stop`" in body
    assert "- Completion integrity: `PASS`" in body
    with pytest.raises(ValueError, match="source commit SHA"):
        m.render_comment("x", 123, "514999", "bad", "stop")


def test_infer_sends_conversation_to_local_model_without_github_token(monkeypatch):
    seen = {}

    class FakeResponse:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self, limit):
            return b'{"choices":[{"message":{"content":"Qwen reply"},"finish_reason":"stop"}]}'

    def fake_open(self, request, timeout=0):
        seen["url"] = request.full_url
        seen["payload"] = __import__("json").loads(request.data.decode("utf-8"))
        seen["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr("urllib.request.OpenerDirector.open", fake_open)
    reply, reason = m.infer([{"role": "user", "content": "Hello"}])
    assert reply == "Qwen reply" and reason == "stop"
    assert seen["url"] == m.DEFAULT_MODEL_URL
    assert seen["payload"]["messages"][0]["role"] == "system"
    assert seen["payload"]["messages"][-1] == {"role": "user", "content": "Hello"}
    assert seen["payload"]["max_tokens"] == m.MAX_OUTPUT_TOKENS
    assert "GITHUB_TOKEN" not in repr(seen["payload"])


def test_infer_preserves_bounded_local_http_error_body(monkeypatch):
    import urllib.error

    def fake_open(self, request, timeout=0):
        raise urllib.error.HTTPError(
            request.full_url,
            400,
            "Bad Request",
            hdrs=None,
            fp=__import__("io").BytesIO(
                b'{"error":{"message":"request exceeds available context size"}}'
            ),
        )

    monkeypatch.setattr("urllib.request.OpenerDirector.open", fake_open)
    with pytest.raises(RuntimeError) as exc:
        m.infer([{"role": "user", "content": "hello"}])
    message = str(exc.value)
    assert '"http_status": 400' in message
    assert "exceeds available context size" in message
    assert '"prompt_chars":' in message
    assert '"max_tokens":' in message


def test_run_posts_only_to_the_dedicated_issue_and_skips_duplicate(monkeypatch):
    row = event()
    calls = []

    def fake_api(path, token, method="GET", payload=None):
        calls.append((path, method, payload))
        if method == "GET":
            return []
        return {"id": 444}

    monkeypatch.setattr(m, "_api_request", fake_api)
    monkeypatch.setattr(m, "infer", lambda messages, model_url: ("A useful answer.", "stop"))
    status = m.run(row, "test-token", "514999", "a" * 40)
    assert status == "COMMENT_PUBLISHED"
    assert calls[-1][0] == "/repos/" + m.REPOSITORY + "/issues/574/comments"
    assert calls[-1][1] == "POST"
    assert m.DIALOGUE_MARKER in calls[-1][2]["body"]

    calls.clear()
    def already(path, token, method="GET", payload=None):
        return [{
            "user": {"login": m.BOT_LOGIN},
            "body": m.render_comment(
                "A previously published answer.",
                123,
                "514999",
                "a" * 40,
                "stop",
            ),
        }]
    monkeypatch.setattr(m, "_api_request", already)
    assert m.run(row, "test-token", "514999", "a" * 40) == "ALREADY_REPLIED"


def test_run_withholds_unclosed_model_output_before_memory_provenance(monkeypatch):
    from types import SimpleNamespace
    from research import ario_qwen_cognitive_memory as cognitive_memory

    row = event()
    posted = []
    state = SimpleNamespace(
        event_count=1, owner_turns=1, qwen_turns=0, semantic_nodes=1,
        source_records=0, active_working_chunks=1, metacognitive_verdict="UNKNOWN",
        snapshot_sha256="b" * 64, checkpoint_sha256="c" * 64,
        legacy_uncheckpointed_replies=0,
    )
    monkeypatch.setattr(
        cognitive_memory,
        "build_cognitive_dialogue_context",
        lambda *args: ("", state),
    )

    def fake_api(path, token, method="GET", payload=None):
        if method == "GET":
            return []
        posted.append(payload["body"])
        return {"id": 446}

    monkeypatch.setattr(m, "_api_request", fake_api)
    monkeypatch.setattr(
        m, "infer",
        lambda messages, model_url: (
            "در اینجا پاسخ تا میانه واژه همچنgstancel",
            "stop",
        ),
    )

    status = m.run(row, "test-token", "515101", "e" * 40)

    assert status == "HOLD_OUTPUT_COMPLETION"
    assert len(posted) == 1
    assert posted[0].startswith(m.HOLD_MARKER)
    assert m.HOLD_REPLY_MARKER_PREFIX + "123 -->" in posted[0]
    assert "- Status: `HOLD`" in posted[0]
    assert "OUTPUT_COMPLETION_INTEGRITY" in posted[0]
    assert "HOLD_QWEN_OUTPUT_TERMINAL_CLOSURE_MISSING" in posted[0]
    assert "همچن" not in posted[0]
    assert m.DIALOGUE_MARKER not in posted[0]


def test_run_publishes_a_non_dialogue_hold_when_memory_provenance_fails(monkeypatch):
    from types import SimpleNamespace
    from research import ario_qwen_cognitive_memory as cognitive_memory

    prompt = (
        "[ARIO_FAST_MEMORY_ABLATION_ON]\n"
        "[QWEN comment_id=8012038533 epistemic_status=RECORDED_NOT_VERIFIED "
        "source=https://example.invalid/8012038533]\n"
        "A historical unverified Qwen record."
    )
    row = event(body="/qwen " + prompt)
    posted = []

    memory_state = SimpleNamespace(
        event_count=1,
        owner_turns=1,
        qwen_turns=0,
        semantic_nodes=1,
        source_records=1,
        active_working_chunks=1,
        metacognitive_verdict="UNKNOWN",
        snapshot_sha256="b" * 64,
        checkpoint_sha256="c" * 64,
        legacy_uncheckpointed_replies=0,
    )
    monkeypatch.setattr(
        cognitive_memory,
        "build_cognitive_dialogue_context",
        lambda *args: ("NOT_INJECTED_IN_ABLATION_ON", memory_state),
    )

    def fake_api(path, token, method="GET", payload=None):
        if method == "GET":
            return []
        posted.append(payload["body"])
        return {"id": 445}

    monkeypatch.setattr(m, "_api_request", fake_api)
    monkeypatch.setattr(m, "infer", lambda messages, model_url: (
        "A prose answer without the required source inventory.", "stop"
    ))

    status = m.run(row, "test-token", "515100", "d" * 40)

    assert status == "HOLD_PROVENANCE_GUARD"
    assert len(posted) == 1
    hold = posted[0]
    assert hold.startswith(m.HOLD_MARKER)
    assert m.HOLD_REPLY_MARKER_PREFIX + "123 -->" in hold
    assert "- Status: `HOLD`" in hold
    assert "HOLD_PROVENANCE_SECTION_MISSING" in hold
    assert m.DIALOGUE_MARKER not in hold
    assert "A prose answer without the required source inventory" not in hold

    hold_row = {"user": {"login": m.BOT_LOGIN}, "body": hold}
    owner_comment = row["comment"]
    assert m.already_replied([hold_row], 123)
    assert m.build_history([owner_comment, hold_row], owner_comment, 123) == [
        {"role": "user", "content": prompt}
    ]


def test_model_system_prompt_limits_tools_and_repository_authority():
    assert "no tools" in m.SYSTEM_PROMPT
    assert "no repository access" in m.SYSTEM_PROMPT
    assert "no authority to change Ario" in m.SYSTEM_PROMPT


def test_fetch_all_dialogue_comments_paginates_to_exact_configured_ceiling(monkeypatch):
    seen = []

    def fake_api(path, token, method="GET", payload=None):
        seen.append(path)
        import urllib.parse
        page = int(urllib.parse.parse_qs(urllib.parse.urlsplit(path).query)["page"][0])
        if page <= 50:
            base = (page - 1) * 100
            return [{"id": base + index + 1, "body": "comment"} for index in range(100)]
        return []

    monkeypatch.setattr(m, "_api_request", fake_api)
    comments = m.fetch_all_dialogue_comments("test-token")

    assert len(comments) == m.MAX_DIALOGUE_COMMENTS == 5_000
    assert len(seen) == 51
    assert "page=1" in seen[0]
    assert "page=51" in seen[-1]


def test_fetch_all_dialogue_comments_fails_closed_above_comment_ceiling(monkeypatch):
    calls = 0

    def fake_api(path, token, method="GET", payload=None):
        nonlocal calls
        calls += 1
        import urllib.parse
        page = int(urllib.parse.parse_qs(urllib.parse.urlsplit(path).query)["page"][0])
        if page <= 50:
            base = (page - 1) * 100
            return [{"id": base + index + 1, "body": "comment"} for index in range(100)]
        return [{"id": 5_001, "body": "over-limit"}]

    monkeypatch.setattr(m, "_api_request", fake_api)
    with pytest.raises(ValueError, match="exceeded its configured limit"):
        m.fetch_all_dialogue_comments("test-token")
    assert calls == 51


def test_infer_uses_per_call_system_prompt_without_mutating_default(monkeypatch):
    seen = {}
    class FakeResponse:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self, limit):
            return b'{"choices":[{"message":{"content":"Planner response"},"finish_reason":"stop"}]}'

    def fake_open(self, request, timeout=0):
        seen["payload"] = __import__("json").loads(request.data.decode("utf-8"))
        return FakeResponse()

    original = m.SYSTEM_PROMPT
    monkeypatch.setattr("urllib.request.OpenerDirector.open", fake_open)

    response_format = {
        "type": "json_schema",
        "json_schema": {"name": "test", "strict": True, "schema": {"type": "object"}},
    }
    reply, reason = m.infer(
        [{"role": "user", "content": "Plan"}],
        system_prompt="PER_CALL_PLANNER_SYSTEM",
        response_format=response_format,
    )

    assert reply == "Planner response"
    assert reason == "stop"
    assert seen["payload"]["messages"][0] == {
        "role": "system",
        "content": "PER_CALL_PLANNER_SYSTEM",
    }
    assert seen["payload"]["response_format"] == response_format
    assert m.SYSTEM_PROMPT == original


def test_build_history_places_delayed_bot_reply_before_next_owner_turn():
    first_owner = {
        "id": 101,
        "created_at": "2026-12-24T10:00:00Z",
        "user": {"login": m.OWNER_LOGIN},
        "body": "/qwen First question",
    }
    second_owner = {
        "id": 102,
        "created_at": "2026-12-24T10:01:00Z",
        "user": {"login": m.OWNER_LOGIN},
        "body": "/qwen Second question",
    }
    delayed_reply = {
        "id": 103,
        "created_at": "2026-12-24T10:02:00Z",
        "user": {"login": m.BOT_LOGIN},
        "body": (
            m.DIALOGUE_MARKER + "\n"
            + m.REPLY_MARKER_PREFIX + "101 -->"
            + "\nmetadata\n\nAnswer to the first question"
        ),
    }
    trigger = second_owner

    history = m.build_history(
        [first_owner, second_owner, delayed_reply],
        trigger,
        second_owner["id"],
    )

    assert history == [
        {"role": "user", "content": "First question"},
        {"role": "assistant", "content": "Answer to the first question"},
        {"role": "user", "content": "Second question"},
    ]


def test_build_history_rejects_marked_reply_without_owner_parent():
    orphan_reply = {
        "id": 103,
        "created_at": "2026-12-24T10:02:00Z",
        "user": {"login": m.BOT_LOGIN},
        "body": (
            m.DIALOGUE_MARKER + "\n"
            + m.REPLY_MARKER_PREFIX + "99 -->"
            + "\nmetadata\n\nOrphan answer"
        ),
    }
    trigger = {
        "id": 102,
        "created_at": "2026-12-24T10:01:00Z",
        "user": {"login": m.OWNER_LOGIN},
        "body": "/qwen Current question",
    }

    with pytest.raises(ValueError, match="HOLD_QWEN_REPLY_TARGET_OWNER_MISSING"):
        m.build_history([trigger, orphan_reply], trigger, trigger["id"])


def test_already_replied_requires_valid_nonempty_reply_body():
    owner_id = 140
    empty_reply = {
        "id": 141,
        "user": {"login": m.BOT_LOGIN},
        "body": (
            m.DIALOGUE_MARKER + "\n"
            + m.REPLY_MARKER_PREFIX + str(owner_id) + " -->"
            + "\n**Qwen metadata only**"
        ),
    }

    with pytest.raises(ValueError, match="HOLD_QWEN_REPLY_CONTENT_MISSING"):
        m.already_replied([empty_reply], owner_id)


def test_build_history_rejects_empty_marked_qwen_reply():
    owner = {
        "id": 150,
        "created_at": "2026-12-24T10:00:00Z",
        "user": {"login": m.OWNER_LOGIN},
        "body": "/qwen Current question",
    }
    empty_reply = {
        "id": 151,
        "created_at": "2026-12-24T10:01:00Z",
        "user": {"login": m.BOT_LOGIN},
        "body": (
            m.DIALOGUE_MARKER + "\n"
            + m.REPLY_MARKER_PREFIX + "150 -->"
            + "\n**Qwen metadata only**"
        ),
    }
    with pytest.raises(ValueError, match="HOLD_QWEN_REPLY_CONTENT_MISSING"):
        m.build_history([owner, empty_reply], owner, owner["id"])
