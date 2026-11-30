"""Narrow trigger and deterministic disclaimer guard for the Claude advisory workflow.

The model can update only the tracking comment created for its current run.
This module's publisher adds a fixed advisory label after the model finishes.
"""
from __future__ import annotations

import json
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

AUTHORIZED_REPOSITORY = "SepehrGhanbari/Ario"
AUTHORIZED_ACTOR = "SepehrGhanbari"
ADVISORY_PREFIX = (
    "**ADVISORY — NON-BINDING AI REVIEW. Not an approval, required check, "
    "or merge authorization.**"
)
FENCE_PATTERN = re.compile(r"^[ \t]{0,3}(" + chr(96) + r"{3,}|~{3,})")
MAX_COMMENT_PAGES = 20
COMMENTS_PER_PAGE = 100


def has_standalone_trigger(body: str | None) -> bool:
    """Accept an exact @claude line only outside code blocks and HTML comments."""
    normalized = (body or "").replace("\r\n", "\n").replace("\r", "\n")
    fence_char = None
    fence_length = 0
    in_html_comment = False
    for line in normalized.split("\n"):
        if in_html_comment:
            if "-->" in line:
                in_html_comment = False
            continue

        if fence_char is not None:
            match = FENCE_PATTERN.match(line)
            if (
                match is not None
                and match.group(1)[0] == fence_char
                and len(match.group(1)) >= fence_length
                and line[match.end():].strip() == ""
            ):
                fence_char = None
                fence_length = 0
            continue

        match = FENCE_PATTERN.match(line)
        if match is not None:
            fence_char = match.group(1)[0]
            fence_length = len(match.group(1))
            continue

        if "<!--" in line:
            if "-->" not in line.split("<!--", 1)[1]:
                in_html_comment = True
            continue

        if line.startswith(("    ", "\t")):
            continue
        if line == "@claude":
            return True
    return False


def authorized_trigger(event: dict, event_name: str) -> bool:
    """Validate trusted GitHub event metadata as well as the visible trigger line."""
    if not isinstance(event, dict) or event_name != "issue_comment":
        return False
    repository = event.get("repository") or {}
    comment = event.get("comment") or {}
    author = comment.get("user") or {}
    issue = event.get("issue") or {}
    pull_request = issue.get("pull_request")
    return (
        event.get("action") == "created"
        and repository.get("full_name") == AUTHORIZED_REPOSITORY
        and author.get("login") == AUTHORIZED_ACTOR
        and isinstance(pull_request, dict)
        and has_standalone_trigger(comment.get("body"))
    )


def ensure_advisory_prefix(body: str) -> str:
    """Add the fixed disclaimer once, without trusting model-authored wording."""
    content = body or ""
    if content.lstrip().startswith(ADVISORY_PREFIX):
        return content
    return f"{ADVISORY_PREFIX}\n\n{content}"


def select_run_comment(
    comments: list[dict],
    run_id: str | int,
    repository: str,
    server_url: str = "https://github.com",
    bot_login: str = "github-actions[bot]",
) -> dict | None:
    """Select exactly one bot comment with the action's exact run-link label and URL."""
    expected_url = (
        f"{server_url.rstrip('/')}/{repository.strip('/')}/actions/runs/{run_id}"
    )
    expected_link = f"[View job run]({expected_url})"
    matches = []
    for comment in comments:
        body = comment.get("body")
        author = comment.get("user") or {}
        if (
            author.get("login") == bot_login
            and isinstance(body, str)
            and expected_link in body
        ):
            matches.append(comment)
    if len(matches) > 1:
        raise ValueError("multiple bot comments match this exact workflow run")
    return matches[0] if matches else None


def github_request(
    method: str, url: str, token: str, payload: dict | None = None
):
    """Small GitHub API client; never prints tokens or response bodies."""
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    request = Request(url, data=data, headers=headers, method=method)
    try:
        with urlopen(request, timeout=20) as response:
            raw = response.read()
            return json.loads(raw.decode("utf-8")) if raw else None
    except HTTPError as exc:
        raise RuntimeError(f"GitHub API {method} failed with HTTP {exc.code}") from None
    except URLError:
        raise RuntimeError(f"GitHub API {method} failed: network error") from None


def enforce_run_comment_disclaimer(
    token: str,
    api_url: str,
    repository: str,
    issue_number: str | int,
    run_id: str | int,
    trigger_comment_created_at: str,
    server_url: str = "https://github.com",
    request_fn=github_request,
) -> str:
    """Paginate comments since the trigger; patch only one exact matching run comment."""
    if not trigger_comment_created_at:
        raise ValueError("trigger comment timestamp is required")
    parts = repository.split("/", 1)
    if len(parts) != 2 or not all(parts):
        raise ValueError("GITHUB_REPOSITORY must be owner/name")
    owner, repo = (quote(part, safe="") for part in parts)
    issue = quote(str(issue_number), safe="")
    run = str(run_id)
    base = api_url.rstrip("/")
    all_comments: list[dict] = []
    exhausted = False

    for page in range(1, MAX_COMMENT_PAGES + 1):
        query = urlencode(
            {
                "since": trigger_comment_created_at,
                "per_page": str(COMMENTS_PER_PAGE),
                "page": str(page),
            }
        )
        comments_url = (
            f"{base}/repos/{owner}/{repo}/issues/{issue}/comments?{query}"
        )
        comments = request_fn("GET", comments_url, token)
        if not isinstance(comments, list):
            raise RuntimeError("GitHub comments response was not a list")
        all_comments.extend(comments)
        if len(comments) < COMMENTS_PER_PAGE:
            exhausted = True
            break

    if not exhausted:
        return "SEARCH_LIMIT_REACHED"
    try:
        target = select_run_comment(
            all_comments, run, repository=repository, server_url=server_url
        )
    except ValueError:
        return "AMBIGUOUS_RUN_COMMENT"
    if target is None:
        return "NO_RUN_COMMENT"

    old_body = target["body"]
    new_body = ensure_advisory_prefix(old_body)
    if new_body == old_body:
        return "ALREADY_ENFORCED"
    comment_id = quote(str(target["id"]), safe="")
    update_url = f"{base}/repos/{owner}/{repo}/issues/comments/{comment_id}"
    request_fn("PATCH", update_url, token, {"body": new_body})
    return "ADVISORY_PREFIX_ENFORCED"


def write_output(name: str, value: str) -> None:
    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with open(output_path, "a", encoding="utf-8") as output:
            output.write(f"{name}={value}\n")


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args == ["check-trigger"]:
        event_path = os.environ.get("GITHUB_EVENT_PATH", "")
        event_name = os.environ.get("GITHUB_EVENT_NAME", "")
        if not event_path:
            raise RuntimeError("GITHUB_EVENT_PATH is required")
        try:
            with open(event_path, "r", encoding="utf-8") as event_file:
                event = json.load(event_file)
        except (OSError, json.JSONDecodeError):
            raise RuntimeError("GitHub event payload could not be read") from None
        allowed = authorized_trigger(event, event_name)
        write_output("allowed", "true" if allowed else "false")
        print("Authorized owner PR trigger accepted." if allowed else "Trigger rejected.")
        return 0
    if args == ["enforce-disclaimer"]:
        token = os.environ.get("GITHUB_TOKEN", "")
        if not token:
            raise RuntimeError("GITHUB_TOKEN is required for disclaimer enforcement")
        result = enforce_run_comment_disclaimer(
            token=token,
            api_url=os.environ.get("GITHUB_API_URL", "https://api.github.com"),
            repository=os.environ.get("GITHUB_REPOSITORY", ""),
            issue_number=os.environ.get("GITHUB_ISSUE_NUMBER", ""),
            run_id=os.environ.get("GITHUB_RUN_ID", ""),
            trigger_comment_created_at=os.environ.get(
                "GITHUB_TRIGGER_COMMENT_CREATED_AT", ""
            ),
            server_url=os.environ.get("GITHUB_SERVER_URL", "https://github.com"),
        )
        if result in {
            "NO_RUN_COMMENT",
            "AMBIGUOUS_RUN_COMMENT",
            "SEARCH_LIMIT_REACHED",
        }:
            print(f"::error::{result}; no comment was modified.")
            return 1
        print(result)
        return 0
    print("Usage: ario_claude_workflow_guard.py {check-trigger|enforce-disclaimer}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
