"""Compact Qwen Planner request packaging and exact llama.cpp prompt preflight.

This module does not truncate or summarize evidence. It sends each bounded
planning excerpt once, records the omitted inventory out of band, and counts
the exact model chat-template prompt with the pinned llama.cpp server.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

CHAT_COMPLETIONS_SUFFIX = "/v1/chat/completions"
DEFAULT_CONTEXT_WINDOW = 12_288
DEFAULT_CONTEXT_RESERVE = 512
MAX_DIAGNOSTIC_BYTES = 4_096


class PlannerContextPreflightError(RuntimeError):
    """Fail-closed context/preflight error with a stable HOLD code."""

    def __init__(self, code: str, diagnostic: dict[str, Any] | None = None):
        self.code = code
        self.diagnostic = diagnostic or {}
        suffix = (
            " " + json.dumps(self.diagnostic, ensure_ascii=False, sort_keys=True)
            if self.diagnostic else ""
        )
        super().__init__(code + suffix)


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _validated_excerpts(observation: dict[str, Any]) -> list[dict[str, Any]]:
    rows = observation.get("planning_context")
    if not isinstance(rows, list) or not rows:
        raise PlannerContextPreflightError("HOLD_PLANNER_CONTEXT_EMPTY")
    excerpts: list[dict[str, Any]] = []
    seen_paths: set[str] = set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise PlannerContextPreflightError(
                "HOLD_PLANNER_CONTEXT_PROVENANCE_INVALID",
                {"excerpt_index": index, "reason": "not_an_object"},
            )
        path = row.get("path")
        content = row.get("content")
        truncated = row.get("truncated")
        source_sha256 = row.get("source_sha256")
        if (
            not isinstance(path, str) or not path
            or path in seen_paths
            or not isinstance(content, str)
            or type(truncated) is not bool
            or "source_sha256" not in row
            or (source_sha256 is not None and (
                not isinstance(source_sha256, str)
                or len(source_sha256) != 64
                or any(ch not in "0123456789abcdef" for ch in source_sha256.lower())
            ))
        ):
            raise PlannerContextPreflightError(
                "HOLD_PLANNER_CONTEXT_PROVENANCE_INVALID",
                {"excerpt_index": index, "reason": "invalid_or_duplicate_excerpt_metadata"},
            )
        seen_paths.add(path)
        # Keep the exact source row; never replace source_sha256 with a hash of
        # the excerpt. context_sha256 is computed separately in the manifest.
        excerpts.append(dict(row))
    return excerpts


def build_planner_payload(
    goal: str,
    observation: dict[str, Any],
    *,
    basis_examples: list[dict[str, str]],
    cognitive_dialogue_memory: str,
    allowed_pairs: tuple[tuple[str, str], ...] | list[tuple[str, str]],
    maximum_steps: int,
    execute_requested: bool,
    retained_execution: dict | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build the compact model envelope and a separate provenance manifest."""
    if not isinstance(goal, str) or not goal.strip():
        raise PlannerContextPreflightError("HOLD_PLANNER_GOAL_EMPTY")
    excerpts = _validated_excerpts(observation)
    entries = observation.get("entries")
    if not isinstance(entries, list):
        raise PlannerContextPreflightError(
            "HOLD_PLANNER_INVENTORY_OBSERVATION_INVALID"
        )
    if not isinstance(basis_examples, list):
        raise PlannerContextPreflightError("HOLD_PLANNER_BASIS_EXAMPLES_INVALID")
    if not isinstance(cognitive_dialogue_memory, str):
        raise PlannerContextPreflightError("HOLD_PLANNER_MEMORY_CONTEXT_INVALID")

    payload = {
        "goal": goal,
        "planning_context": excerpts,
        "basis_examples": basis_examples,
        "cognitive_dialogue_memory": cognitive_dialogue_memory,
        "limits": {
            "approved_source_review_pairs": [list(pair) for pair in allowed_pairs],
            "maximum_steps": int(maximum_steps),
            "permitted_model_proposal_action": "read_text",
            "owner_execution_request": (
                "EXPLICIT_READ_ONLY_EXECUTION" if execute_requested else "NOT_REQUESTED"
            ),
            "execution_authority": (
                "ONLY_ARIO_VALIDATED_READONLY_WORKFLOW_AND_FIXED_EIGHT_MODULE_REGRESSION_SUITE"
                if execute_requested else "NONE"
            ),
        },
    }
    if retained_execution is not None:
        payload["retained_execution"] = retained_execution
    message_content = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    messages = [{"role": "user", "content": message_content}]
    canonical_messages = json.dumps(
        messages, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")

    manifest = {
        "schema": "ARIO-QWEN-PLANNER-CONTEXT-MANIFEST/0.1",
        "inventory": {
            "status": "RECORDED_NOT_SENT",
            "entry_count": len(entries),
            "entries_truncated": bool(observation.get("entries_truncated", False)),
        },
        "planning_context": [
            {
                "path": row["path"],
                "status": "SENT_ONCE",
                "characters": len(row["content"]),
                "truncated": row["truncated"],
                "source_sha256": row.get("source_sha256"),
                "context_sha256": _sha256(row["content"].encode("utf-8")),
            }
            for row in excerpts
        ],
        "basis_examples": {
            "status": "SENT",
            "count": len(basis_examples),
        },
        "cognitive_dialogue_memory": {
            "status": "SENT_UNCHANGED",
            "characters": len(cognitive_dialogue_memory),
        },
        "request_messages_sha256": _sha256(canonical_messages),
        "prompt_schema_transport": "RESPONSE_FORMAT_JSON_SCHEMA_NOT_MESSAGE_TEXT",
    }
    if retained_execution is not None:
        manifest["retained_execution"] = {
            "status": "INCLUDED_IN_REQUEST_NOT_PROVEN_USED",
            "retrieval_status": retained_execution["status"],
            "sha256": _sha256(json.dumps(retained_execution, sort_keys=True, separators=(",", ":")).encode("utf-8")),
        }
    return payload, manifest


def planner_messages(payload: dict[str, Any]) -> list[dict[str, str]]:
    """Serialize the exact one-message Planner envelope used by preflight/infer."""
    return [{
        "role": "user",
        "content": json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
    }]


def planner_response_format(schema: dict[str, Any]) -> dict[str, Any]:
    """Use the llama.cpp b12644 OpenAI-compatible JSON Schema response format."""
    if not isinstance(schema, dict) or not schema:
        raise PlannerContextPreflightError("HOLD_PLANNER_SCHEMA_MISSING")
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "ario_planner_choice",
            "strict": True,
            "schema": schema,
        },
    }


def write_context_manifest(
    manifest: dict[str, Any],
    *,
    run_id: str,
    runner_temp: str | Path | None = None,
) -> Path:
    """Atomically persist the out-of-band manifest under the runner temp dir."""
    if not isinstance(run_id, str) or not run_id.isdigit():
        raise PlannerContextPreflightError("HOLD_PLANNER_RUN_ID_INVALID")
    root = Path(runner_temp or os.environ.get("RUNNER_TEMP") or tempfile.gettempdir())
    root.mkdir(parents=True, exist_ok=True)
    target = root / f"ario-planner-context-{run_id}.json"
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, target)
    return target


def _endpoint(model_url: str, suffix: str) -> str:
    if not isinstance(model_url, str) or not model_url.endswith(CHAT_COMPLETIONS_SUFFIX):
        raise PlannerContextPreflightError(
            "HOLD_PLANNER_TOKEN_PREFLIGHT_UNAVAILABLE",
            {"reason": "unexpected_chat_completions_url"},
        )
    base = model_url[:-len(CHAT_COMPLETIONS_SUFFIX)]
    return base + suffix


def _post_json(url: str, payload: dict[str, Any]) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=120) as response:
            raw = response.read(8_000_000)
    except urllib.error.HTTPError as exc:
        try:
            detail = exc.read(MAX_DIAGNOSTIC_BYTES).decode("utf-8", errors="replace")
        except Exception:
            detail = "<unavailable>"
        raise PlannerContextPreflightError(
            "HOLD_PLANNER_TOKEN_PREFLIGHT_UNAVAILABLE",
            {
                "http_status": int(exc.code),
                "endpoint": url.rsplit("/", 1)[-1],
                "error_body": detail[:MAX_DIAGNOSTIC_BYTES],
            },
        ) from None
    except Exception as exc:
        raise PlannerContextPreflightError(
            "HOLD_PLANNER_TOKEN_PREFLIGHT_UNAVAILABLE",
            {
                "endpoint": url.rsplit("/", 1)[-1],
                "error_type": type(exc).__name__,
                "error": str(exc)[:500],
            },
        ) from None
    try:
        result = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        raise PlannerContextPreflightError(
            "HOLD_PLANNER_TOKEN_PREFLIGHT_UNAVAILABLE",
            {"endpoint": url.rsplit("/", 1)[-1], "reason": "invalid_json"},
        ) from None
    if not isinstance(result, dict):
        raise PlannerContextPreflightError(
            "HOLD_PLANNER_TOKEN_PREFLIGHT_UNAVAILABLE",
            {"endpoint": url.rsplit("/", 1)[-1], "reason": "response_not_object"},
        )
    return result


def preflight_prompt_tokens(
    messages: list[dict[str, str]],
    model_url: str,
    *,
    context_window: int = DEFAULT_CONTEXT_WINDOW,
    max_output_tokens: int = 2_800,
    reserve_tokens: int = DEFAULT_CONTEXT_RESERVE,
    response_format: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Cross-check exact b12644 chat, template, and tokenizer input counts."""
    if not isinstance(messages, list) or not messages:
        raise PlannerContextPreflightError("HOLD_PLANNER_TOKEN_PREFLIGHT_UNAVAILABLE")
    if min(context_window, max_output_tokens, reserve_tokens) < 0:
        raise PlannerContextPreflightError("HOLD_PLANNER_TOKEN_PREFLIGHT_UNAVAILABLE")

    # Match infer()'s actual Chat Completions request fields. Schema transport
    # is included in server-side parsing, but schema text is not prompt text.
    chat_payload: dict[str, Any] = {
        "model": "ario-qwen-14b",
        "messages": messages,
        "temperature": 0.55,
        "top_p": 0.9,
        "max_tokens": max_output_tokens,
        "stream": False,
    }
    if response_format is not None:
        chat_payload["response_format"] = response_format

    templated = _post_json(
        _endpoint(model_url, "/apply-template"),
        chat_payload,
    )
    prompt = templated.get("prompt")
    if not isinstance(prompt, str) or not prompt:
        raise PlannerContextPreflightError(
            "HOLD_PLANNER_TOKEN_PREFLIGHT_UNAVAILABLE",
            {"endpoint": "apply-template", "reason": "prompt_missing"},
        )

    tokenized = _post_json(
        _endpoint(model_url, "/tokenize"),
        {
            "content": prompt,
            "add_special": True,
            "parse_special": True,
        },
    )
    tokens = tokenized.get("tokens")
    if not isinstance(tokens, list) or not tokens:
        raise PlannerContextPreflightError(
            "HOLD_PLANNER_TOKEN_PREFLIGHT_UNAVAILABLE",
            {"endpoint": "tokenize", "reason": "tokens_missing_or_empty"},
        )

    counted = _post_json(
        _endpoint(model_url, "/v1/chat/completions/input_tokens"),
        chat_payload,
    )
    server_tokens = counted.get("input_tokens")
    if type(server_tokens) is not int or server_tokens < 1:
        raise PlannerContextPreflightError(
            "HOLD_PLANNER_TOKEN_PREFLIGHT_UNAVAILABLE",
            {"endpoint": "chat_completions_input_tokens", "reason": "input_tokens_invalid"},
        )
    tokenizer_tokens = len(tokens)
    if tokenizer_tokens != server_tokens:
        raise PlannerContextPreflightError(
            "HOLD_PLANNER_TOKEN_COUNT_MISMATCH",
            {
                "tokenize_tokens": tokenizer_tokens,
                "chat_completions_input_tokens": server_tokens,
            },
        )

    prompt_tokens = server_tokens
    total_reserved = prompt_tokens + max_output_tokens + reserve_tokens
    result = {
        "status": "WITHIN_BUDGET" if total_reserved <= context_window else "OVER_BUDGET",
        "prompt_tokens": prompt_tokens,
        "max_output_tokens": max_output_tokens,
        "reserve_tokens": reserve_tokens,
        "context_window": context_window,
        "total_reserved_tokens": total_reserved,
        "remaining_tokens": context_window - total_reserved,
        "rendered_prompt_sha256": _sha256(prompt.encode("utf-8")),
        "tokenizer_tokens": tokenizer_tokens,
        "server_input_tokens": server_tokens,
        "tokenizer_endpoint": "/tokenize",
        "template_endpoint": "/apply-template",
        "server_count_endpoint": "/v1/chat/completions/input_tokens",
        "special_token_handling": {"add_special": True, "parse_special": True},
        "response_format_schema_sha256": (
            _sha256(json.dumps(
                response_format, ensure_ascii=False, sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8"))
            if response_format is not None else None
        ),
    }
    if total_reserved > context_window:
        raise PlannerContextPreflightError(
            "HOLD_PLANNER_CONTEXT_BUDGET",
            result,
        )
    return result
