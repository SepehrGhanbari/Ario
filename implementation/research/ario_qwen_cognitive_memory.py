"""Qwen dialogue memory bridge over Ario's existing cognitive-memory modules.

The GitHub issue's owner commands and marked Qwen replies are the raw dialogue
event stream. Each run rebuilds derived Ario memory from that stream, verifies
any previously published chain checkpoints, then recalls relevant LTM items
through WorkingMemoryBuffer. GitHub comments remain the source records; the
derived semantic graph is never treated as independent truth.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any

from core.memory_consolidation import ConsolidationEngine, NodeEpistemicStatus
from core.memory_snapshot import encode_cognitive_memory_snapshot
from core.source_monitoring import SourceMonitoringGuard
from core.working_memory import MetacognitiveAssessment, WorkingMemoryBuffer

from . import ario_github_reader as reader
from . import ario_qwen_dialogue as dialogue

CHECKPOINT_MARKER = "ARIO_QWEN_MEMORY_CHECKPOINT_V1:"
REPLY_SHA_MARKER = "ARIO_QWEN_REPLY_SHA256:"
MEMORY_CONCEPT_PREFIX = "dialogue_turn"
MEMORY_CAPACITY = 4
MAX_MEMORY_ITEMS = 6
MAX_MEMORY_CONTEXT_CHARS = 5_500
MAX_MEMORY_ITEM_CHARS = 1_500
MAX_DIALOGUE_COMMENTS = 5_000
_CHAIN_SEED = hashlib.sha256(b"ario-qwen-dialogue-ledger-v1").hexdigest()
_CHECKPOINT_RE = re.compile(r"<!-- " + re.escape(CHECKPOINT_MARKER) + r"([0-9a-f]{64}) -->")
_REPLY_SHA_RE = re.compile(r"<!-- " + re.escape(REPLY_SHA_MARKER) + r"([0-9a-f]{64}) -->")


class DialogueMemoryError(ValueError):
    """Fail-closed dialogue ledger, source attribution, or memory reconstruction error."""


@dataclass(frozen=True)
class DialogueEvent:
    comment_id: int
    role: str
    created_at: str
    content: str
    source_url: str


@dataclass(frozen=True)
class DialogueMemoryState:
    event_count: int
    owner_turns: int
    qwen_turns: int
    semantic_nodes: int
    source_records: int
    active_working_chunks: int
    metacognitive_verdict: str
    snapshot_sha256: str
    checkpoint_sha256: str
    legacy_uncheckpointed_replies: int


def _canonical(value: dict[str, Any]) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def _body_digest(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _checkpoint_from_body(body: str) -> str | None:
    match = _CHECKPOINT_RE.search(body or "")
    return match.group(1) if match else None


def _reply_digest_from_body(body: str) -> str | None:
    match = _REPLY_SHA_RE.search(body or "")
    return match.group(1) if match else None


def _ordered_comments(
    comments: list[dict[str, Any]],
    triggering_comment: dict[str, Any],
    trigger_id: int,
) -> list[dict[str, Any]]:
    rows = {
        row.get("id"): row
        for row in comments
        if isinstance(row, dict) and type(row.get("id")) is int
    }
    if type(triggering_comment.get("id")) is int:
        rows[triggering_comment["id"]] = triggering_comment
    if len(rows) > MAX_DIALOGUE_COMMENTS:
        raise DialogueMemoryError("HOLD_DIALOGUE_LEDGER_COMMENT_LIMIT")
    try:
        return dialogue.ordered_dialogue_rows(
            list(rows.values()), triggering_comment, trigger_id
        )
    except ValueError as exc:
        raise DialogueMemoryError(str(exc)) from exc


def _event_chain_digest(events: list[DialogueEvent]) -> str:
    chain = _CHAIN_SEED
    for sequence, event in enumerate(events, start=1):
        chain = hashlib.sha256(_canonical({
            "previous": chain,
            "sequence": sequence,
            "comment_id": event.comment_id,
            "role": event.role,
            "created_at": event.created_at,
            "content_sha256": _body_digest(event.content),
        })).hexdigest()
    return chain


def _extract_events(
    rows: list[dict[str, Any]],
    trigger_id: int,
) -> tuple[list[DialogueEvent], str, int]:
    events: list[DialogueEvent] = []
    legacy_replies = 0
    last_owner_comment_id: int | None = None
    reply_targets: dict[int, int] = {}
    reply_checkpoints: dict[int, tuple[int, str]] = {}

    for row in rows:
        body = row.get("body")
        if not isinstance(body, str):
            continue
        login = (row.get("user") or {}).get("login")
        comment_id = row.get("id")
        if type(comment_id) is not int:
            continue

        if login == dialogue.OWNER_LOGIN:
            content = dialogue._user_text(body)
            role = "owner"
            if content:
                last_owner_comment_id = comment_id
        elif login == dialogue.BOT_LOGIN:
            if not body.startswith(dialogue.DIALOGUE_MARKER):
                continue
            content = dialogue._assistant_text(body)
            role = "qwen"
            if not content:
                raise DialogueMemoryError(
                    f"HOLD_QWEN_REPLY_CONTENT_MISSING:{comment_id}"
                )
            reply_target = dialogue.reply_target_comment_id(body)
            if reply_target is None or reply_target != last_owner_comment_id:
                raise DialogueMemoryError(
                    f"HOLD_QWEN_REPLY_TARGET_MISMATCH:{comment_id}"
                )
            reply_targets[comment_id] = reply_target

            # Exact answer bytes remain bound independently of the event prefix.
            reply_sha = _reply_digest_from_body(body)
            if reply_sha is not None and reply_sha != _body_digest(content):
                raise DialogueMemoryError(
                    f"HOLD_DIALOGUE_REPLY_CHECKPOINT_MISMATCH:{comment_id}"
                )
            checkpoint = _checkpoint_from_body(body)
            if checkpoint is None:
                legacy_replies += 1
            else:
                reply_checkpoints[comment_id] = (reply_target, checkpoint)
        else:
            continue

        if not content:
            continue
        created_at = str(row.get("created_at") or "")
        event = DialogueEvent(
            comment_id=comment_id,
            role=role,
            created_at=created_at,
            content=content,
            source_url=(
                f"https://github.com/{dialogue.REPOSITORY}/issues/"
                f"{dialogue.ISSUE_NUMBER}#issuecomment-{comment_id}"
            ),
        )
        events.append(event)

    if not events or events[-1].comment_id != trigger_id or events[-1].role != "owner":
        raise DialogueMemoryError("HOLD_TRIGGERING_OWNER_EVENT_NOT_LAST")

    # Each stored Qwen checkpoint is verified against the event prefix visible
    # when that reply was created. Late replies to earlier owner prompts may be
    # inserted before later turns for semantic recall, but cannot rewrite the
    # historical prefix of a response that predates them.
    for reply_event in (event for event in events if event.role == "qwen"):
        checkpoint_record = reply_checkpoints.get(reply_event.comment_id)
        if checkpoint_record is None:
            continue
        target_id, checkpoint = checkpoint_record
        reply_time = (reply_event.created_at, reply_event.comment_id)
        prefix = [
            event for event in events
            if (
                event.role == "owner"
                and event.comment_id <= target_id
            ) or (
                event.role == "qwen"
                and reply_targets.get(event.comment_id, target_id) < target_id
                and (event.created_at, event.comment_id) < reply_time
            )
        ]
        if not prefix or prefix[-1].comment_id != target_id or prefix[-1].role != "owner":
            raise DialogueMemoryError(
                f"HOLD_DIALOGUE_CHECKPOINT_PREFIX_UNRESOLVED:{reply_event.comment_id}"
            )
        if _event_chain_digest(prefix) != checkpoint:
            raise DialogueMemoryError(
                f"HOLD_DIALOGUE_LEDGER_CHECKPOINT_MISMATCH:{reply_event.comment_id}"
            )

    return events, _event_chain_digest(events), legacy_replies


_TOPIC_TERMS = {
    "identity": ("identity", "identities", "هویت", "ایدنتیتی"),
    "selfhood": ("selfhood", "self-model", "منیت", "خودشناسی"),
    "relationship": ("relationship", "relationships", "relation", "رابطه"),
    "society": ("society", "social", "community", "جامعه", "اجتماع", "اجتماعی"),
    "memory": ("memory", "memories", "حافظه", "یادآوری"),
    "planner": ("planner", "planning", "پلنر", "برنامه‌ریزی"),
    "source_monitoring": ("source monitoring", "source_monitoring", "منشأ", "منبع"),
    "epistemic": ("epistemic", "epistemology", "معرفت", "معرفت‌شناسی"),
    "agency": ("agency", "agent", "عاملیت", "اراده"),
    "emotion": ("emotion", "affect", "feeling", "احساس", "عاطفه"),
    "cognition": ("cognition", "cognitive", "شناخت", "شناختی"),
    "topic_selection": ("choose", "chosen", "choosing", "topic", "موضوع", "انتخاب"),
}
_IMPORTANCE_TERMS = (
    "remember", "important", "decision", "decided", "choose", "chosen",
    "اصل", "تصمیم", "انتخاب", "یادت", "ثبت", "حفظ",
)


def _topic_tags(content: str) -> tuple[str, ...]:
    normalized = reader.normalize_text(content)
    return tuple(
        tag for tag, aliases in _TOPIC_TERMS.items()
        if any(reader.normalize_text(alias) in normalized for alias in aliases)
    )


def _dialogue_salience(event: DialogueEvent, tags: tuple[str, ...]) -> float:
    """Deterministic attentional policy; not a truth score or model confidence."""
    normalized = reader.normalize_text(event.content)
    explicit_importance = any(
        reader.normalize_text(term) in normalized for term in _IMPORTANCE_TERMS
    )
    if explicit_importance:
        return 0.92
    if tags:
        return 0.82 if event.role == "owner" else 0.78
    if len(event.content) >= 600:
        return 0.70
    if len(event.content) >= 180:
        return 0.66
    return 0.42


def _concept_for(event: DialogueEvent) -> str:
    tags = _topic_tags(event.content)
    suffix = "".join(f":topic:{tag}" for tag in tags)
    return f"{MEMORY_CONCEPT_PREFIX}:{event.role}:{event.comment_id}{suffix}"


def _event_identity_from_concept(concept: str) -> tuple[str, int] | None:
    parts = concept.split(":")
    if len(parts) < 3 or parts[0] != MEMORY_CONCEPT_PREFIX:
        return None
    if parts[1] not in {"owner", "qwen"}:
        return None
    try:
        return parts[1], int(parts[2])
    except ValueError:
        return None


def _build_ario_memory(events: list[DialogueEvent]):
    engine = ConsolidationEngine(
        node_id_version="v2",
        default_status=NodeEpistemicStatus.RECORDED,
    )
    guard = SourceMonitoringGuard()
    working = WorkingMemoryBuffer(
        capacity=MEMORY_CAPACITY,
        consolidation_engine=engine,
        source_guard=guard,
    )

    last_owner_attribution_id: str | None = None
    for step, event in enumerate(events, start=1):
        attribution_id = f"qwen-dialogue-{event.role}-{event.comment_id}"
        if event.role == "owner":
            attribution = guard.create_external_testimony(
                event.content,
                attribution_id=attribution_id,
                created_at=event.created_at or None,
            )
            last_owner_attribution_id = attribution_id
        else:
            if last_owner_attribution_id is None:
                raise DialogueMemoryError("HOLD_QWEN_REPLY_WITHOUT_OWNER_PARENT")
            attribution = guard.create_hypothesis(
                event.content,
                attribution_id=attribution_id,
                parent_attribution_ids=(last_owner_attribution_id,),
                created_at=event.created_at or None,
            )
        tags = _topic_tags(event.content)
        working.ingest(
            concept=_concept_for(event),
            assertion=event.content,
            source_attribution=attribution,
            salience=_dialogue_salience(event, tags),
            step=step,
            metadata={
                "comment_id": event.comment_id,
                "dialogue_role": event.role,
                "created_at": event.created_at,
                "source_url": event.source_url,
                "topic_tags": tags,
                "salience_policy": "DETERMINISTIC_CONTENT_ATTENTION_V1",
            },
        )

    # The existing K=4 eviction and threshold remain authoritative. Only chunks
    # that meet Ario's normal consolidation threshold are explicitly flushed;
    # low-salience turns remain in the raw GitHub transcript and may decay out.
    working.flush_to_long_term(min_salience=working.consolidation_threshold)
    engine.validate_lineage_integrity()
    return engine, guard, working


def dialogue_ledger_checkpoint(
    comments: list[dict[str, Any]],
    triggering_comment: dict[str, Any],
    trigger_id: int,
) -> tuple[str, int]:
    """Validate prior checkpoints and return the current append-only event-prefix digest."""
    rows = _ordered_comments(comments, triggering_comment, trigger_id)
    _, checkpoint, legacy_replies = _extract_events(rows, trigger_id)
    return checkpoint, legacy_replies


def build_cognitive_dialogue_context(
    comments: list[dict[str, Any]],
    triggering_comment: dict[str, Any],
    trigger_id: int,
    prompt: str,
) -> tuple[str, DialogueMemoryState]:
    """Rebuild Ario memory from the full comment ledger and recall relevant turns."""
    rows = _ordered_comments(comments, triggering_comment, trigger_id)
    events, checkpoint, legacy_replies = _extract_events(rows, trigger_id)
    engine, guard, working = _build_ario_memory(events)

    terms = reader.expanded_terms(prompt, limit=28)
    query_tags = set(_topic_tags(prompt))
    by_id = {event.comment_id: event for event in events}
    event_position = {event.comment_id: index for index, event in enumerate(events)}
    ranked_by_comment: dict[int, dict[str, Any]] = {}

    def candidate_score(event: DialogueEvent, concept: str) -> int:
        score = reader._score(event.content + "\n" + concept, terms)
        score += 6 * len(set(_topic_tags(event.content)).intersection(query_tags))
        return score

    # Recall from consolidated semantic LTM first.
    for node in engine.retrieve_active_context():
        identity = _event_identity_from_concept(node.concept)
        if identity is None:
            continue
        role, comment_id = identity
        event = by_id.get(comment_id)
        if event is None or comment_id == trigger_id or event.role != role:
            continue
        score = candidate_score(event, node.concept)
        if score:
            ranked_by_comment[comment_id] = {
                "score": score,
                "position": event_position[comment_id],
                "node": node,
                "chunk": None,
                "event": event,
                "source": "LONG_TERM_MEMORY",
            }

    # Also consider the currently active K=4 buffer, including recent events
    # whose salience is deliberately below the LTM consolidation threshold.
    for chunk in working.active_chunks:
        comment_id = chunk.metadata.get("comment_id")
        if type(comment_id) is not int or comment_id == trigger_id:
            continue
        event = by_id.get(comment_id)
        if event is None or event.role != chunk.metadata.get("dialogue_role"):
            continue
        score = candidate_score(event, chunk.concept)
        if score and comment_id not in ranked_by_comment:
            ranked_by_comment[comment_id] = {
                "score": score,
                "position": event_position[comment_id],
                "node": None,
                "chunk": chunk,
                "event": event,
                "source": "WORKING_MEMORY",
            }

    ranked = sorted(
        ranked_by_comment.values(),
        key=lambda item: (-item["score"], -item["position"]),
    )
    selected: list[dict[str, Any]] = []
    selected_ids: set[int] = set()

    # Pair a recalled Qwen reply with the owner prompt it answered, but only
    # when that prompt is itself present in Ario's working/semantic memory.
    for item in ranked:
        event = item["event"]
        if event.comment_id not in selected_ids:
            selected.append(item)
            selected_ids.add(event.comment_id)
        if event.role == "qwen" and item["position"] > 0:
            prior = events[item["position"] - 1]
            prior_item = ranked_by_comment.get(prior.comment_id)
            if (
                prior.role == "owner"
                and prior.comment_id != trigger_id
                and prior_item is not None
                and prior.comment_id not in selected_ids
            ):
                selected.append(prior_item)
                selected_ids.add(prior.comment_id)
        if len(selected) >= MAX_MEMORY_ITEMS:
            break

    # Use Ario's real LTM->WM recall for semantic nodes and the standard access
    # path for chunks that are still in WM. Neither path creates new evidence.
    recall_rows = []
    for item in selected[:MEMORY_CAPACITY]:
        node = item["node"]
        event = item["event"]
        if node is not None:
            recalled = working.recall_from_long_term(node.concept)
            if recalled:
                recall_rows.append((node, recalled[0], event, "LONG_TERM_RECALL"))
        else:
            recalled = working.access(item["chunk"].chunk_id)
            if recalled is not None:
                recall_rows.append((None, recalled, event, "WORKING_MEMORY_ACCESS"))

    assessment = working.metacognitive_assessment()
    snapshot = encode_cognitive_memory_snapshot(engine, guard)
    snapshot_sha = hashlib.sha256(snapshot).hexdigest()

    sections = [
        "## ARIO COGNITIVE DIALOGUE MEMORY",
        (
            f"Reconstructed {len(events)} dialogue events from the complete paginated "
            f"Issue #{dialogue.ISSUE_NUMBER} comment ledger: "
            f"{sum(e.role == 'owner' for e in events)} owner turns and "
            f"{sum(e.role == 'qwen' for e in events)} Qwen replies."
        ),
        (
            f"Ario memory state: {len(engine.nodes)} semantic nodes; "
            f"{len(guard.attributions)} source attributions; "
            f"{working.active_count} active working-memory chunks; "
            f"metacognitive assessment={assessment.verdict.value}."
        ),
        (
            f"Validated source lineage: {engine.validate_lineage_integrity()}. "
            f"Derived cognitive snapshot SHA-256: {snapshot_sha}. "
            "The snapshot is reconstructed and validated in this run; raw GitHub comments "
            "remain the replay source, not this derived snapshot."
        ),
        (
            "Epistemic classification: owner messages are EXTERNAL_TESTIMONY; Qwen outputs "
            "are INTERNAL_HYPOTHESIS. They remain recorded assertions, not empirical proof. "
            "Memory retrieval is not independent corroboration."
        ),
        f"Conversation ledger prefix checkpoint: {checkpoint}.",
    ]

    used = sum(len(part) for part in sections)
    for node, recalled, event, recall_path in recall_rows:
        role_label = "OWNER / EXTERNAL_TESTIMONY" if event.role == "owner" else "QWEN / INTERNAL_HYPOTHESIS"
        if node is not None:
            node_identity = (
                f"{node.node_id} · state: {node.status.value} · "
                f"source event hashes: {', '.join(node.source_event_hashes)}"
            )
        else:
            node_identity = (
                f"WORKING-{recalled.chunk_id} · state: ACTIVE · "
                f"raw comment SHA-256: {_body_digest(event.content)}"
            )
        section = (
            f"\n### Recalled dialogue event · comment {event.comment_id} · {role_label}\n"
            f"Source: {event.source_url}\n"
            f"Memory path: {recall_path} · {node_identity}\n"
            f"Recall/source attribution: {recalled.source_attribution.attribution_id} · "
            f"parent: {', '.join(recalled.source_attribution.parent_attribution_ids)}\n"
            f"{event.content}"
        )
        if len(section) > MAX_MEMORY_ITEM_CHARS:
            section = section[:MAX_MEMORY_ITEM_CHARS].rstrip() + (
                "\n[Display excerpt clipped for model context; full original comment remains in the ledger.]"
            )
        if used + len(section) > MAX_MEMORY_CONTEXT_CHARS:
            break
        sections.append(section)
        used += len(section)

    if legacy_replies:
        sections.append(
            f"Legacy prefix note: {legacy_replies} pre-integration Qwen replies had no "
            "memory checkpoint. They were ingested as historical dialogue records, but "
            "their pre-integration bytes were not previously anchored by this protocol."
        )

    return "\n".join(sections), DialogueMemoryState(
        event_count=len(events),
        owner_turns=sum(event.role == "owner" for event in events),
        qwen_turns=sum(event.role == "qwen" for event in events),
        semantic_nodes=len(engine.nodes),
        source_records=len(guard.attributions),
        active_working_chunks=working.active_count,
        metacognitive_verdict=assessment.verdict.value,
        snapshot_sha256=snapshot_sha,
        checkpoint_sha256=checkpoint,
        legacy_uncheckpointed_replies=legacy_replies,
    )


def render_memory_markers(checkpoint_sha256: str, reply: str) -> str:
    """Return hidden comment metadata that binds the next replay to this reply."""
    if not re.fullmatch(r"[0-9a-f]{64}", checkpoint_sha256):
        raise DialogueMemoryError("HOLD_INVALID_DIALOGUE_CHECKPOINT")
    return (
        f"<!-- {CHECKPOINT_MARKER}{checkpoint_sha256} -->\n"
        f"<!-- {REPLY_SHA_MARKER}{_body_digest(reply)} -->"
    )
