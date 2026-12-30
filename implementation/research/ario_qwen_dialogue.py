"""Bounded, owner-only dialogue with the repository's pinned Qwen 14B model.

No repository-write, PR, secrets, or trust-management capability. It reads one
issue's comments, calls a loopback llama.cpp server, and posts one issue reply.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

REPOSITORY = "SepehrGhanbari/Ario"
ISSUE_NUMBER = 574
OWNER_LOGIN = "SepehrGhanbari"
BOT_LOGIN = "github-actions[bot]"
MODEL_ID = "Qwen/Qwen2.5-14B-Instruct-GGUF"
MODEL_REVISION = "b466e1f8c07172155743e8e1307507d8a4f91fbd"
QUANTIZATION = "Q4_K_M"
RUNTIME_ID = "llama.cpp b12644"
DIALOGUE_MARKER = "<!-- ARIO_QWEN_DIALOGUE_V0_1 -->"
REPLY_MARKER_PREFIX = "<!-- ARIO_QWEN_REPLY_TO:"
HOLD_MARKER = "<!-- ARIO_QWEN_HOLD_V1 -->"
HOLD_REPLY_MARKER_PREFIX = "<!-- ARIO_QWEN_HOLD_TO:"
INVALID_REPLY_MARKER_PREFIX = "<!-- ARIO_QWEN_INVALID_REPLY_V1:"
_INVALID_REPLY_MARKER_RE = re.compile(re.escape(INVALID_REPLY_MARKER_PREFIX) + r"([1-9][0-9]*) -->")
API_ROOT = "https://api.github.com"
DEFAULT_MODEL_URL = "http://127.0.0.1:18080/v1/chat/completions"
# One GitHub Actions process handles one serialized issue turn.
# The memory bridge is populated from the retained issue-comment event ledger.
CURRENT_COGNITIVE_MEMORY_CONTEXT = ""
CURRENT_RETAINED_EXECUTION = None

MAX_API_BYTES = 8_000_000
MAX_DIALOGUE_COMMENT_PAGES = 51
MAX_DIALOGUE_COMMENTS = 5_000
MAX_HISTORY_MESSAGES = 24
MAX_MESSAGE_CHARS = 7_000
MAX_CONTEXT_CHARS = 28_000
MAX_REPLY_CHARS = 14_000
MAX_OUTPUT_TOKENS = 2_800

SYSTEM_PROMPT = """You are Qwen2.5-14B-Instruct, participating in a recorded research dialogue with Sepehr about Ario. The model loaded for this run is the pinned Qwen2.5-14B-Instruct-GGUF Q4_K_M, not a remote chat service or another model.

Ario is a research project concerned with auditable AI memory, identity, self-model revision, epistemic continuity, and possible forms of cooperation. Useful project distinctions include: UNKNOWN is a valid answer; Memory is not Truth; Self-Model is not Self; Revision is not Erasure. Treat these as context, not as conclusions that cannot be questioned.

Respond directly to the latest user message. Use prior messages only as the conversation history they actually contain. Be willing to disagree, identify assumptions, offer counterexamples, and revise your position. Distinguish observations, inferences, hypotheses, and unknowns. Do not flatter the user or merely repeat their framing.

You have no tools, no repository access, no network access, and no authority to change Ario. Do not claim to have inspected files, run tests, opened PRs, changed code, or remembered anything outside the messages supplied here. Do not provide or request credentials. Do not claim that this dialogue establishes consciousness, identity, or any conclusion beyond the evidence discussed.

Write a useful, natural answer in Markdown. If a technical claim needs evidence not present in the conversation, say what is unknown and what evidence would resolve it. You may ask one focused question when genuinely necessary."""

def _api_request(path: str, token: str, method: str = "GET",
                 payload: dict[str, Any] | None = None) -> Any:
    if not token:
        raise ValueError("GITHUB_TOKEN is unavailable")
    data = None if payload is None else json.dumps(
        payload, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + token,
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "Ario-Qwen-Dialogue/0.1",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(API_ROOT + path, data=data, headers=headers, method=method)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=60) as response:
            raw = response.read(MAX_API_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise RuntimeError("GitHub API returned HTTP " + str(exc.code)) from None
    if len(raw) > MAX_API_BYTES:
        raise ValueError("GitHub API response exceeded the configured byte limit")
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        raise ValueError("GitHub API returned invalid JSON") from None


def validate_event(event: dict[str, Any]) -> tuple[int, int, str]:
    """Return the issue number, triggering comment ID, and user prompt."""
    if not isinstance(event, dict):
        raise ValueError("event must be an object")
    repo = event.get("repository") or {}
    issue = event.get("issue") or {}
    comment = event.get("comment") or {}
    if repo.get("full_name") != REPOSITORY:
        raise ValueError("wrong repository")
    if issue.get("number") != ISSUE_NUMBER or issue.get("pull_request"):
        raise ValueError("not the dedicated Qwen dialogue issue")
    if not str(issue.get("title", "")).startswith("[Qwen Dialogue]"):
        raise ValueError("unexpected dialogue issue title")
    if (comment.get("user") or {}).get("login") != OWNER_LOGIN:
        raise ValueError("only the repository owner may invoke Qwen")
    body = comment.get("body")
    if not isinstance(body, str):
        raise ValueError("comment body is missing")
    match = re.match(r"^/qwen\s+([\s\S]+)$", body.strip(), flags=re.IGNORECASE)
    if not match:
        raise ValueError("comment must begin with /qwen followed by a message")
    prompt = match.group(1).strip()
    if not prompt or len(prompt) > MAX_MESSAGE_CHARS:
        raise ValueError("prompt is empty or exceeds the configured message limit")
    comment_id = comment.get("id")
    if type(comment_id) is not int or comment_id <= 0:
        raise ValueError("invalid triggering comment ID")
    return ISSUE_NUMBER, comment_id, prompt


def fetch_all_dialogue_comments(token: str) -> list[dict[str, Any]]:
    """Read every page of the dedicated issue's dialogue ledger under a hard bound."""
    comments: list[dict[str, Any]] = []
    for page in range(1, MAX_DIALOGUE_COMMENT_PAGES + 1):
        params = urllib.parse.urlencode({
            "per_page": 100,
            "page": page,
            "sort": "created",
            "direction": "asc",
        })
        rows = _api_request(
            "/repos/" + REPOSITORY + "/issues/" + str(ISSUE_NUMBER) + "/comments?" + params,
            token,
        )
        if not isinstance(rows, list):
            raise ValueError("GitHub returned an invalid issue-comment page")
        comments.extend(row for row in rows if isinstance(row, dict))
        if len(comments) > MAX_DIALOGUE_COMMENTS:
            raise ValueError("dialogue comment ledger exceeded its configured limit")
        if len(rows) < 100:
            return comments
    raise ValueError("dialogue comment ledger pagination limit reached")


def _assistant_text(body: str) -> str:
    if not body.startswith(DIALOGUE_MARKER):
        return ""
    parts = body.split("\n\n", 1)
    return parts[1].strip() if len(parts) == 2 else ""


def _user_text(body: str) -> str:
    match = re.match(r"^/qwen\s+([\s\S]+)$", body.strip(), flags=re.IGNORECASE)
    return match.group(1).strip() if match else ""


def reply_target_comment_id(body: str) -> int | None:
    """Read the owner-comment ID bound by the bot's reply marker."""
    metadata = (body or "").split("\n\n", 1)[0]
    match = re.search(
        re.escape(REPLY_MARKER_PREFIX) + r"([1-9][0-9]*) -->",
        metadata,
    )
    return int(match.group(1)) if match else None


def ordered_dialogue_rows(
    comments: list[dict[str, Any]],
    triggering_comment: dict[str, Any],
    trigger_id: int,
) -> list[dict[str, Any]]:
    """Order owner prompts with their marked Qwen replies, not API posting time.

    A queued Actions reply may be posted after a later owner prompt already
    exists. Its reply-to marker is the causal ordering key; restricting bot
    comment IDs to <= trigger_id would silently drop that prior answer.
    """
    rows = {
        row.get("id"): row
        for row in comments
        if isinstance(row, dict) and type(row.get("id")) is int
    }
    if type(triggering_comment.get("id")) is int:
        rows[triggering_comment["id"]] = triggering_comment

    invalidated_replies = invalidated_qwen_reply_ids(list(rows.values()), trigger_id)
    owners = {
        row_id: row
        for row_id, row in rows.items()
        if row_id <= trigger_id
        and (row.get("user") or {}).get("login") == OWNER_LOGIN
        and isinstance(row.get("body"), str)
        and _user_text(row["body"])
    }
    replies_by_owner: dict[int, list[dict[str, Any]]] = {}
    for row_id, row in rows.items():
        if row_id in invalidated_replies:
            continue
        if (row.get("user") or {}).get("login") != BOT_LOGIN:
            continue
        body = row.get("body")
        if not isinstance(body, str) or not body.startswith(DIALOGUE_MARKER):
            continue
        if not _assistant_text(body):
            raise ValueError("HOLD_QWEN_REPLY_CONTENT_MISSING")
        target_id = reply_target_comment_id(body)
        if target_id is None:
            raise ValueError("HOLD_QWEN_REPLY_TARGET_MISSING")
        if target_id >= trigger_id:
            continue
        if target_id not in owners:
            raise ValueError("HOLD_QWEN_REPLY_TARGET_OWNER_MISSING")
        if target_id in replies_by_owner:
            raise ValueError("HOLD_DUPLICATE_QWEN_REPLY_FOR_OWNER")
        replies_by_owner.setdefault(target_id, []).append(row)

    ordered: list[dict[str, Any]] = []
    for owner_id in sorted(owners):
        ordered.append(owners[owner_id])
        replies = sorted(
            replies_by_owner.get(owner_id, []),
            key=lambda row: (str(row.get("created_at") or ""), row["id"]),
        )
        ordered.extend(replies)
    return ordered


def hold_reply_target_comment_id(body: str) -> int | None:
    """Read the owner-comment ID bound by a non-dialogue provenance HOLD."""
    metadata = (body or "").split("\n\n", 1)[0]
    match = re.search(
        re.escape(HOLD_REPLY_MARKER_PREFIX) + r"([1-9][0-9]*) -->",
        metadata,
    )
    return int(match.group(1)) if match else None


def invalidated_qwen_reply_ids(comments: list[dict[str, Any]], trigger_id: int) -> set[int]:
    """Return Qwen reply IDs invalidated by earlier owner-authored ledger notes.

    Invalidation is append-only: the original GitHub comment remains intact,
    but is excluded from subsequent dialogue history and cognitive memory.
    """
    rows = {
        row.get("id"): row
        for row in comments
        if isinstance(row, dict) and type(row.get("id")) is int
    }
    qwen_reply_ids = {
        row_id
        for row_id, row in rows.items()
        if (row.get("user") or {}).get("login") == BOT_LOGIN
        and isinstance(row.get("body"), str)
        and row["body"].startswith(DIALOGUE_MARKER)
    }
    invalidated: set[int] = set()
    for row_id, row in rows.items():
        if row_id >= trigger_id or (row.get("user") or {}).get("login") != OWNER_LOGIN:
            continue
        body = row.get("body")
        if not isinstance(body, str):
            continue
        for match in _INVALID_REPLY_MARKER_RE.finditer(body):
            target_id = int(match.group(1))
            if target_id >= row_id:
                raise ValueError("HOLD_QWEN_INVALIDATION_TARGET_NOT_PRIOR")
            if target_id not in qwen_reply_ids:
                raise ValueError("HOLD_QWEN_INVALIDATION_TARGET_NOT_FOUND")
            invalidated.add(target_id)
    return invalidated


def already_replied(comments: list[dict[str, Any]], comment_id: int) -> bool:
    matches = [
        row for row in comments
        if (row.get("user") or {}).get("login") == BOT_LOGIN
        and isinstance(row.get("body"), str)
        and (
            (
                row["body"].startswith(DIALOGUE_MARKER)
                and reply_target_comment_id(row["body"]) == comment_id
            )
            or (
                row["body"].startswith(HOLD_MARKER)
                and hold_reply_target_comment_id(row["body"]) == comment_id
            )
        )
    ]
    if len(matches) > 1:
        raise ValueError("HOLD_DUPLICATE_QWEN_REPLY_FOR_OWNER")
    if not matches:
        return False
    body = matches[0]["body"]
    if body.startswith(HOLD_MARKER):
        return True
    if not _assistant_text(body):
        raise ValueError("HOLD_QWEN_REPLY_CONTENT_MISSING")
    return True


def build_history(comments: list[dict[str, Any]], triggering_comment: dict[str, Any],
                  trigger_id: int) -> list[dict[str, str]]:
    """Reconstruct bounded turns and ignore all unrelated issue comments."""
    if (
        type(triggering_comment.get("id")) is not int
        or triggering_comment["id"] != trigger_id
        or (triggering_comment.get("user") or {}).get("login") != OWNER_LOGIN
        or not isinstance(triggering_comment.get("body"), str)
        or not _user_text(triggering_comment["body"])
    ):
        raise ValueError("triggering owner comment was not found in the bounded history")
    ordered = ordered_dialogue_rows(comments, triggering_comment, trigger_id)
    messages: list[dict[str, str]] = []
    for row in ordered:
        body = row.get("body")
        if not isinstance(body, str):
            continue
        login = (row.get("user") or {}).get("login")
        if login == BOT_LOGIN:
            content = _assistant_text(body)
            if content:
                messages.append({"role": "assistant", "content": content[:MAX_MESSAGE_CHARS]})
        elif login == OWNER_LOGIN:
            content = _user_text(body)
            if content:
                messages.append({"role": "user", "content": content[:MAX_MESSAGE_CHARS]})

    if not any(row.get("id") == trigger_id and
               (row.get("user") or {}).get("login") == OWNER_LOGIN for row in ordered):
        raise ValueError("triggering owner comment was not found in the bounded history")
    if not messages or messages[-1]["role"] != "user":
        raise ValueError("latest dialogue event is not an owner message")
    messages = messages[-MAX_HISTORY_MESSAGES:]
    while messages and sum(len(item["content"]) for item in messages) > MAX_CONTEXT_CHARS:
        if len(messages) > 2:
            messages.pop(0)
        else:
            messages[0]["content"] = messages[0]["content"][-MAX_CONTEXT_CHARS:]
            break
    return messages


def sanitize_reply(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("model returned an empty response")
    value = value.strip().replace("@", "＠")
    value = value.replace("<!--", "&lt;!--").replace("-->", "--&gt;")
    if len(value) > MAX_REPLY_CHARS:
        value = value[:MAX_REPLY_CHARS].rstrip() + "\n\n[Response truncated by the dialogue size limit.]"
    return value


def _has_terminal_closure(reply: str) -> bool:
    """Conservatively reject prose that visibly stops without closing."""
    value = reply.rstrip()
    if not value or value.count("```") % 2:
        return False
    if value.endswith("```"):
        return True
    # A completed Markdown table is a valid structural ending without prose punctuation.
    lines = value.splitlines()
    if (
        len(lines) >= 2
        and lines[-1].lstrip().startswith("|")
        and lines[-1].rstrip().endswith("|")
        and any(re.fullmatch(r"\s*\|?[-:| ]+\|?\s*", line) for line in lines)
    ):
        return True
    # Compact epistemic / workflow outcomes are complete without a trailing period.
    if re.search(r"(?:^|\s)(?:UNKNOWN|NO_GO|HOLD|PASS|FAIL|NONE|NOT STARTED|NOT REQUESTED)$", value, re.IGNORECASE):
        return True
    closers = "\"'”’»)]}"
    while value and value[-1] in closers:
        value = value[:-1].rstrip()
    return bool(value and value[-1] in ".!?؟؛…")


def validate_generated_completion(reply: str, finish_reason: str) -> tuple[str, ...]:
    """Fail closed on capped, unknown, or visibly unclosed model output.

    Terminal punctuation is a lightweight integrity signal, not proof of
    semantic completeness. Structured Markdown endings and compact Ario
    epistemic/workflow labels are accepted explicitly.
    """
    errors: list[str] = []
    if finish_reason == "length":
        errors.append("HOLD_QWEN_OUTPUT_TOKEN_LIMIT_REACHED")
    elif finish_reason != "stop":
        errors.append("HOLD_QWEN_FINISH_REASON_UNRECOGNIZED")
    if not isinstance(reply, str) or not reply.strip():
        errors.append("HOLD_QWEN_OUTPUT_EMPTY")
    else:
        if "[Response truncated by the dialogue size limit.]" in reply:
            errors.append("HOLD_QWEN_OUTPUT_LOCAL_CHAR_LIMIT_REACHED")
        if not _has_terminal_closure(reply):
            errors.append("HOLD_QWEN_OUTPUT_TERMINAL_CLOSURE_MISSING")
    return tuple(errors)


def infer(
    messages: list[dict[str, str]],
    model_url: str = DEFAULT_MODEL_URL,
    *,
    system_prompt: str | None = None,
    response_format: dict[str, Any] | None = None,
) -> tuple[str, str]:
    """Call the pinned local model with an explicit per-call system prompt.

    The default preserves the original dialogue contract. Passing a different
    prompt does not mutate module-global state between normal dialogue and
    Planner routes.
    """
    payload = {
        "model": "ario-qwen-14b",
        "messages": [{"role": "system", "content": SYSTEM_PROMPT if system_prompt is None else system_prompt}] + messages,
        "temperature": 0.55,
        "top_p": 0.9,
        "max_tokens": MAX_OUTPUT_TOKENS,
        "stream": False,
    }
    if response_format is not None:
        payload["response_format"] = response_format
    request = urllib.request.Request(
        model_url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=7_200) as response:
            raw = response.read(1_000_000)
    except urllib.error.HTTPError as exc:
        # Preserve the bounded local-server diagnostic. Silently discarding the
        # response body makes HTTP 400 indistinguishable from context overflow,
        # malformed chat payloads, or other server-side request validation.
        try:
            error_body = exc.read(4_096).decode("utf-8", errors="replace")
        except Exception:
            error_body = "<unavailable>"
        prompt_chars = sum(
            len(str(message.get("content", "")))
            for message in payload["messages"]
            if isinstance(message, dict)
        )
        diagnostic = {
            "http_status": int(exc.code),
            "error_body": error_body[:4_096],
            "prompt_chars": prompt_chars,
            "system_prompt_chars": len(payload["messages"][0]["content"]),
            "message_count": len(payload["messages"]),
            "max_tokens": payload["max_tokens"],
        }
        raise RuntimeError(
            "local Qwen inference failed: "
            + json.dumps(diagnostic, ensure_ascii=False, sort_keys=True)
        ) from None
    try:
        result = json.loads(raw.decode("utf-8"))
        choice = result["choices"][0]
        content = choice["message"]["content"]
        finish_reason = str(choice.get("finish_reason") or "unknown")
        usage = result.get("usage")
        usage = usage if isinstance(usage, dict) else {}
        telemetry = {
            "finish_reason": finish_reason,
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
            "total_tokens": usage.get("total_tokens"),
            "response_chars": len(content) if isinstance(content, str) else None,
        }
        print("Qwen completion telemetry: " + json.dumps(telemetry, sort_keys=True))
    except (UnicodeError, json.JSONDecodeError, KeyError, IndexError, TypeError):
        raise ValueError("local Qwen server returned an invalid completion response") from None
    return sanitize_reply(content), finish_reason


# Stable transport for native Planner callers; the repository dialogue entry
# point replaces infer with its router, which must not recursively intercept it.
PINNED_MODEL_INFER = infer


def render_comment(reply: str, comment_id: int, run_id: str, source_sha: str,
                   finish_reason: str,
                   memory_checkpoint_sha256: str | None = None) -> str:
    if not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        raise ValueError("invalid source commit SHA")
    if not str(run_id).isdigit():
        raise ValueError("invalid workflow run ID")
    status = "output cap reached" if finish_reason == "length" else "normal stop"
    tick = chr(96)
    metadata = (
        DIALOGUE_MARKER + "\n"
        + REPLY_MARKER_PREFIX + str(comment_id) + " -->\n"
        + "**Qwen2.5-14B-Instruct · Q4_K_M**\n"
        + "- Model: " + tick + MODEL_ID + tick + "\n"
        + "- Model revision: " + tick + MODEL_REVISION + tick + "\n"
        + "- Runtime: " + tick + RUNTIME_ID + tick + " (pinned archive SHA-256 checked)\n"
        + "- Workflow run: " + tick + str(run_id) + tick + "\n"
        + "- Source commit: " + tick + source_sha + tick + "\n"
        + "- Completion: " + tick + status + tick + "\n"
        + "- Finish reason: " + tick + finish_reason + tick + "\n"
        + "- Completion integrity: " + tick + "PASS" + tick
    )
    if memory_checkpoint_sha256 is not None:
        from .ario_qwen_cognitive_memory import render_memory_markers
        metadata += "\n" + render_memory_markers(memory_checkpoint_sha256, reply)
    return metadata + "\n\n" + reply


def render_hold_comment(comment_id: int, run_id: str, source_sha: str,
                       reason_codes: tuple[str, ...] | list[str], *,
                       gate_name: str = "MEMORY_PROVENANCE_STRUCTURAL_CHECK") -> str:
    """Render an audit HOLD without adding a model answer to dialogue memory."""
    if not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        raise ValueError("invalid source commit SHA")
    if not str(run_id).isdigit():
        raise ValueError("invalid workflow run ID")
    codes = sorted(set(reason_codes))
    if not codes or any(not re.fullmatch(r"HOLD_[A-Z0-9_]+", code) for code in codes):
        raise ValueError("invalid HOLD reason codes")
    if gate_name not in {"MEMORY_PROVENANCE_STRUCTURAL_CHECK", "OUTPUT_COMPLETION_INTEGRITY"}:
        raise ValueError("invalid HOLD gate name")
    explanation = (
        "The generated answer was withheld because it did not satisfy the required "
        "memory-provenance structure. This HOLD is an audit record, not a Qwen answer."
        if gate_name == "MEMORY_PROVENANCE_STRUCTURAL_CHECK"
        else "The generated answer was withheld because the model completion did not "
        "satisfy the output-integrity checks. This HOLD is an audit record, not a Qwen answer."
    )
    tick = chr(96)
    return (
        HOLD_MARKER + "\n"
        + HOLD_REPLY_MARKER_PREFIX + str(comment_id) + " -->\n"
        + "**Qwen2.5-14B-Instruct · Q4_K_M**\n"
        + "- Model: " + tick + MODEL_ID + tick + "\n"
        + "- Model revision: " + tick + MODEL_REVISION + tick + "\n"
        + "- Runtime: " + tick + RUNTIME_ID + tick + " (pinned archive SHA-256 checked)\n"
        + "- Workflow run: " + tick + str(run_id) + tick + "\n"
        + "- Source commit: " + tick + source_sha + tick + "\n"
        + "- Status: " + tick + "HOLD" + tick + "\n"
        + "- Gate: " + tick + gate_name + tick + "\n"
        + "- Reason codes: " + tick + ", ".join(codes) + tick
        + "\n\n"
        + explanation
    )


def run(event: dict[str, Any], token: str, run_id: str, source_sha: str,
        model_url: str = DEFAULT_MODEL_URL) -> str:
    global CURRENT_COGNITIVE_MEMORY_CONTEXT, CURRENT_RETAINED_EXECUTION
    issue_number, comment_id, _ = validate_event(event)
    comments = fetch_all_dialogue_comments(token)
    if already_replied(comments, comment_id):
        return "ALREADY_REPLIED"
    messages = build_history(comments, event["comment"], comment_id)

    # Use Ario's existing source monitor, bounded working memory, and
    # consolidation engine. Raw GitHub comments are replayable source events;
    # derived semantic memory is rebuilt and lineage-checked on each run.
    from .ario_qwen_cognitive_memory import build_cognitive_dialogue_context
    memory_context, memory_state = build_cognitive_dialogue_context(
        comments, event["comment"], comment_id, messages[-1]["content"]
    )
    print("Qwen Ario cognitive memory: " + json.dumps(
        {
            "events": memory_state.event_count,
            "owner_turns": memory_state.owner_turns,
            "qwen_turns": memory_state.qwen_turns,
            "semantic_nodes": memory_state.semantic_nodes,
            "source_records": memory_state.source_records,
            "active_working_chunks": memory_state.active_working_chunks,
            "metacognitive_verdict": memory_state.metacognitive_verdict,
            "snapshot_sha256": memory_state.snapshot_sha256,
            "ledger_checkpoint_sha256": memory_state.checkpoint_sha256,
            "legacy_uncheckpointed_replies": memory_state.legacy_uncheckpointed_replies,
        },
        ensure_ascii=False,
        sort_keys=True,
    ))
    CURRENT_COGNITIVE_MEMORY_CONTEXT = memory_context
    from .ario_qwen_planner_adapter import parse_planner_command, parse_execution_command
    from .ario_qwen_retained_execution import load_prior
    try:
        try:
            planning = (parse_planner_command(messages[-1]["content"]) is not None
                        or parse_execution_command(messages[-1]["content"]) is not None)
        except ValueError:
            planning = False  # Existing route owns malformed-command handling.
        if planning:
            CURRENT_RETAINED_EXECUTION = load_prior(comments, event["comment"], comment_id, token)
        reply, finish_reason = infer(messages, model_url)
    finally:
        CURRENT_COGNITIVE_MEMORY_CONTEXT = ""
        CURRENT_RETAINED_EXECUTION = None

    completion_errors = validate_generated_completion(reply, finish_reason)
    if completion_errors:
        hold_body = render_hold_comment(
            comment_id,
            run_id,
            source_sha,
            completion_errors,
            gate_name="OUTPUT_COMPLETION_INTEGRITY",
        )
        _api_request(
            "/repos/" + REPOSITORY + "/issues/" + str(issue_number) + "/comments",
            token, method="POST", payload={"body": hold_body},
        )
        print("Qwen output completion gate: HOLD " + ", ".join(completion_errors))
        return "HOLD_OUTPUT_COMPLETION"

    from .ario_qwen_provenance_guard import (
        memory_guard_required,
        validate_memory_response,
    )
    latest_prompt = messages[-1]["content"]
    if memory_guard_required(latest_prompt):
        validation = validate_memory_response(
            reply,
            latest_prompt,
            cognitive_context=memory_context,
        )
        if not validation.valid:
            hold_body = render_hold_comment(
                comment_id,
                run_id,
                source_sha,
                validation.errors,
            )
            _api_request(
                "/repos/" + REPOSITORY + "/issues/" + str(issue_number) + "/comments",
                token, method="POST", payload={"body": hold_body},
            )
            print("Qwen memory provenance gate: HOLD " + ", ".join(validation.errors))
            return "HOLD_PROVENANCE_GUARD"

    body = render_comment(
        reply, comment_id, run_id, source_sha, finish_reason,
        memory_checkpoint_sha256=memory_state.checkpoint_sha256,
    )
    _api_request(
        "/repos/" + REPOSITORY + "/issues/" + str(issue_number) + "/comments",
        token, method="POST", payload={"body": body},
    )
    return "COMMENT_PUBLISHED"


def main() -> int:
    try:
        with open(os.environ["GITHUB_EVENT_PATH"], "r", encoding="utf-8") as stream:
            event = json.load(stream)
        status = run(
            event=event,
            token=os.environ.get("GITHUB_TOKEN", ""),
            run_id=os.environ.get("GITHUB_RUN_ID", ""),
            source_sha=os.environ.get("GITHUB_SHA", ""),
            model_url=os.environ.get("QWEN_API_URL", DEFAULT_MODEL_URL),
        )
        print(json.dumps({"status": status, "model": MODEL_ID, "quantization": QUANTIZATION}))
        return 0
    except (OSError, KeyError, ValueError, RuntimeError, urllib.error.URLError) as exc:
        print("Qwen dialogue failed: " + type(exc).__name__ + ": " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
