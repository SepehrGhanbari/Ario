from copy import deepcopy

import pytest

from research import ario_qwen_cognitive_memory as memory
from research import ario_qwen_dialogue as dialogue


def owner_comment(comment_id, text, timestamp):
    return {
        "id": comment_id,
        "created_at": timestamp,
        "user": {"login": dialogue.OWNER_LOGIN},
        "body": "/qwen\n\n" + text,
        "html_url": (
            f"https://github.com/{dialogue.REPOSITORY}/issues/"
            f"{dialogue.ISSUE_NUMBER}#issuecomment-{comment_id}"
        ),
    }


def qwen_comment(comment_id, reply_to_id, text, timestamp, checkpoint):
    return {
        "id": comment_id,
        "created_at": timestamp,
        "user": {"login": dialogue.BOT_LOGIN},
        "body": dialogue.render_comment(
            text,
            reply_to_id,
            "51599999999",
            "a" * 40,
            "stop",
            memory_checkpoint_sha256=checkpoint,
        ),
    }


def test_invalidated_historical_qwen_reply_is_excluded_from_memory_reconstruction():
    first_owner = owner_comment(
        100, "First question", "2026-12-24T10:00:00Z"
    )
    checkpoint, _ = memory.dialogue_ledger_checkpoint(
        [first_owner], first_owner, first_owner["id"]
    )
    historical_reply = qwen_comment(
        101, 100, "A partial historical answer.", "2026-12-24T10:01:00Z", checkpoint
    )
    invalidation = {
        "id": 102,
        "created_at": "2026-12-24T10:02:00Z",
        "user": {"login": dialogue.OWNER_LOGIN},
        "body": dialogue.INVALID_REPLY_MARKER_PREFIX + "101 -->\nRetained but excluded.",
    }
    trigger = owner_comment(
        103, "Follow-up question", "2026-12-24T10:03:00Z"
    )

    rows = memory._ordered_comments(
        [first_owner, historical_reply, invalidation], trigger, trigger["id"]
    )
    events, _, _ = memory._extract_events(rows, trigger["id"])

    assert [(event.role, event.comment_id) for event in events] == [
        ("owner", 100),
        ("owner", 103),
    ]
    assert all("partial historical answer" not in event.content for event in events)
    assert "partial historical answer" in historical_reply["body"]


def test_dialogue_memory_replays_owner_and_qwen_through_ario_memory():
    first_owner = owner_comment(
        10,
        "خودت با توجه به معماری آریو چه بحثی را اول انتخاب می‌کنی؟",
        "2026-12-24T10:00:00Z",
    )
    checkpoint, legacy = memory.dialogue_ledger_checkpoint(
        [first_owner], first_owner, first_owner["id"]
    )
    assert legacy == 0

    first_qwen = qwen_comment(
        11,
        10,
        "I would choose identity as the first topic because Ario studies continuity, self-model revision, and social identity.",
        "2026-12-24T10:01:00Z",
        checkpoint,
    )
    current_owner = owner_comment(
        12,
        "خوب الان نظرت نسبت به هویت که اول انتخابش کردی چیه؟",
        "2026-12-24T10:02:00Z",
    )

    context, state = memory.build_cognitive_dialogue_context(
        [first_owner, first_qwen],
        current_owner,
        current_owner["id"],
        current_owner["body"],
    )

    assert state.event_count == 3
    assert state.owner_turns == 2
    assert state.qwen_turns == 1
    assert state.semantic_nodes == 3
    assert state.source_records >= 3
    assert state.active_working_chunks <= memory.MEMORY_CAPACITY
    _, guard, _ = memory._build_ario_memory([
        memory.DialogueEvent(10, "owner", "2026-12-24T10:00:00Z", "owner prompt", "https://example.invalid/10"),
        memory.DialogueEvent(11, "qwen", "2026-12-24T10:01:00Z", "Qwen response", "https://example.invalid/11"),
    ])
    qwen_source = guard.attributions["qwen-dialogue-qwen-11"]
    owner_source = guard.attributions["qwen-dialogue-owner-10"]
    assert qwen_source.parent_attribution_ids == ("qwen-dialogue-owner-10",)
    assert owner_source.created_at == "2026-12-24T10:00:00Z"
    assert qwen_source.created_at == "2026-12-24T10:01:00Z"
    assert len(state.snapshot_sha256) == 64
    assert state.checkpoint_sha256 == memory.dialogue_ledger_checkpoint(
        [first_owner, first_qwen], current_owner, current_owner["id"]
    )[0]
    assert "ARIO COGNITIVE DIALOGUE MEMORY" in context
    assert "EXTERNAL_TESTIMONY" in context
    assert "INTERNAL_HYPOTHESIS" in context
    assert "I would choose identity" in context
    assert "issuecomment-11" in context
    assert "LONG_TERM_RECALL" in context


def test_dialogue_memory_checkpoint_detects_changed_historical_owner_event():
    first_owner = owner_comment(
        20, "Choose a topic for our research dialogue.", "2026-12-24T10:00:00Z"
    )
    checkpoint, _ = memory.dialogue_ledger_checkpoint(
        [first_owner], first_owner, first_owner["id"]
    )
    first_qwen = qwen_comment(
        21, 20, "I choose identity.", "2026-12-24T10:01:00Z", checkpoint
    )
    current_owner = owner_comment(
        22, "Why did you choose that?", "2026-12-24T10:02:00Z"
    )

    changed = deepcopy(first_owner)
    changed["body"] = "/qwen\n\nChoose a different topic for our research dialogue."

    with pytest.raises(memory.DialogueMemoryError, match="LEDGER_CHECKPOINT_MISMATCH"):
        memory.dialogue_ledger_checkpoint(
            [changed, first_qwen], current_owner, current_owner["id"]
        )


def test_dialogue_memory_checkpoint_detects_changed_historical_qwen_reply():
    first_owner = owner_comment(
        30, "Choose a topic for our research dialogue.", "2026-12-24T10:00:00Z"
    )
    checkpoint, _ = memory.dialogue_ledger_checkpoint(
        [first_owner], first_owner, first_owner["id"]
    )
    first_qwen = qwen_comment(
        31, 30, "I choose identity.", "2026-12-24T10:01:00Z", checkpoint
    )
    current_owner = owner_comment(
        32, "Why did you choose that?", "2026-12-24T10:02:00Z"
    )

    changed = deepcopy(first_qwen)
    changed["body"] = changed["body"].replace(
        "I choose identity.", "I choose an unrelated topic."
    )

    with pytest.raises(memory.DialogueMemoryError, match="REPLY_CHECKPOINT_MISMATCH"):
        memory.dialogue_ledger_checkpoint(
            [first_owner, changed], current_owner, current_owner["id"]
        )


def test_memory_marker_binds_exact_assistant_reply():
    marker = memory.render_memory_markers("b" * 64, "A reply.")
    body = dialogue.DIALOGUE_MARKER + "\n" + marker + "\n\nA reply."
    event = {
        "id": 40,
        "created_at": "2026-12-24T10:00:00Z",
        "user": {"login": dialogue.BOT_LOGIN},
        "body": body,
    }
    assert memory._reply_digest_from_body(body) == memory._body_digest("A reply.")
    assert memory._checkpoint_from_body(body) == "b" * 64


def test_dialogue_salience_separates_attentional_priority_from_truth():
    low = memory.DialogueEvent(1, "owner", "2026-12-24T10:00:00Z", "hello", "https://example.invalid/1")
    topical = memory.DialogueEvent(2, "owner", "2026-12-24T10:01:00Z", "Let's discuss identity and memory.", "https://example.invalid/2")
    explicit = memory.DialogueEvent(3, "qwen", "2026-12-24T10:02:00Z", "Please remember this decision about identity.", "https://example.invalid/3")

    assert memory._dialogue_salience(low, ()) < memory.WorkingMemoryBuffer.DEFAULT_CONSOLIDATION_THRESHOLD
    assert memory._dialogue_salience(topical, memory._topic_tags(topical.content)) >= memory.WorkingMemoryBuffer.DEFAULT_CONSOLIDATION_THRESHOLD
    assert memory._dialogue_salience(explicit, memory._topic_tags(explicit.content)) > memory._dialogue_salience(topical, memory._topic_tags(topical.content))
    assert memory._concept_for(topical).endswith(":topic:identity:topic:memory")
    assert memory._dialogue_salience(explicit, memory._topic_tags(explicit.content)) <= 1.0


def test_low_salience_dialogue_remains_in_working_memory_without_ltm_promotion():
    events = [
        memory.DialogueEvent(1, "owner", "2026-12-24T10:00:00Z", "hello", "https://example.invalid/1"),
    ]
    engine, _, working = memory._build_ario_memory(events)

    assert len(engine.nodes) == 0
    assert working.active_count == 1
    assert working.active_chunks[0].metadata["salience_policy"] == "DETERMINISTIC_CONTENT_ATTENTION_V1"


def test_low_salience_turn_is_recalled_through_working_memory_access():
    first = owner_comment(90, "hello", "2026-12-24T10:00:00Z")
    trigger = owner_comment(91, "hello", "2026-12-24T10:01:00Z")
    context, state = memory.build_cognitive_dialogue_context(
        [first], trigger, trigger["id"], "hello"
    )

    assert state.semantic_nodes == 0
    assert "WORKING_MEMORY_ACCESS" in context
    assert "comment 90" in context


def test_dialogue_memory_reorders_reply_posted_after_next_owner_comment():
    first_owner = owner_comment(100, "What topic would you choose?", "2026-12-24T10:00:00Z")
    second_owner = owner_comment(101, "Why did you choose it?", "2026-12-24T10:01:00Z")
    first_checkpoint, _ = memory.dialogue_ledger_checkpoint(
        [first_owner], first_owner, first_owner["id"]
    )
    delayed_qwen = qwen_comment(
        102,
        100,
        "I chose identity because it connects to Ario's continuity question.",
        "2026-12-24T10:02:00Z",
        first_checkpoint,
    )

    context, state = memory.build_cognitive_dialogue_context(
        [first_owner, second_owner, delayed_qwen],
        second_owner,
        second_owner["id"],
        "Why did you choose it?",
    )

    assert state.event_count == 3
    assert state.owner_turns == 2
    assert state.qwen_turns == 1
    ordered_rows = memory._ordered_comments(
        [first_owner, second_owner, delayed_qwen],
        second_owner,
        second_owner["id"],
    )
    ordered_events, _, _ = memory._extract_events(ordered_rows, second_owner["id"])
    assert [(event.role, event.comment_id) for event in ordered_events] == [
        ("owner", 100),
        ("qwen", 102),
        ("owner", 101),
    ]


def test_dialogue_memory_fails_closed_on_reply_to_unknown_owner():
    owner = owner_comment(110, "Current prompt", "2026-12-24T10:00:00Z")
    checkpoint, _ = memory.dialogue_ledger_checkpoint([owner], owner, owner["id"])
    orphan = qwen_comment(
        111, 99, "Orphan reply", "2026-12-24T10:01:00Z", checkpoint
    )
    with pytest.raises(memory.DialogueMemoryError):
        memory.dialogue_ledger_checkpoint([owner, orphan], owner, owner["id"])


def test_reply_checkpoints_survive_out_of_order_publication():
    first_owner = owner_comment(200, "First prompt", "2026-12-24T10:00:00Z")
    second_owner = owner_comment(201, "Second prompt", "2026-12-24T10:01:00Z")
    third_owner = owner_comment(202, "Third prompt", "2026-12-24T10:04:00Z")

    first_prefix, _ = memory.dialogue_ledger_checkpoint(
        [first_owner], first_owner, first_owner["id"]
    )
    second_prefix, _ = memory.dialogue_ledger_checkpoint(
        [first_owner, second_owner], second_owner, second_owner["id"]
    )

    # Qwen's response to the second prompt is published first.
    second_reply = qwen_comment(
        203,
        201,
        "Second answer",
        "2026-12-24T10:02:00Z",
        second_prefix,
    )
    # A delayed response to the first prompt is published afterwards.
    delayed_first_reply = qwen_comment(
        204,
        200,
        "Delayed first answer",
        "2026-12-24T10:03:00Z",
        first_prefix,
    )

    context, state = memory.build_cognitive_dialogue_context(
        [first_owner, second_owner, second_reply, delayed_first_reply],
        third_owner,
        third_owner["id"],
        "Third prompt",
    )

    assert state.event_count == 5
    assert state.owner_turns == 3
    assert state.qwen_turns == 2
    ordered_rows = memory._ordered_comments(
        [first_owner, second_owner, second_reply, delayed_first_reply],
        third_owner,
        third_owner["id"],
    )
    ordered_events, _, _ = memory._extract_events(ordered_rows, third_owner["id"])
    assert [(event.role, event.comment_id) for event in ordered_events] == [
        ("owner", 200),
        ("qwen", 204),
        ("owner", 201),
        ("qwen", 203),
        ("owner", 202),
    ]
