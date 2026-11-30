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

ADVISORY_PREFIX = (
    "**ADVISORY — NON-BINDING AI REVIEW. Not an approval, required check, "
    "or merge authorization.**"
)
TRIGGER_PATTERN = re.compile(r"(?m)^[ \t]*@claude[ \t]*$")


def has_standalone_trigger(body: str) -> bool:
    """Accept only a standalone @claude line, not quoted or embedded mentions."""
    normalized = (body or "").replace("\r\n", "\n").replace("\r", "\n")
    return TRIGGER_PATTERN.search(normalized) is not None


def ensure_advisory_prefix(body: str) -> str:
    """Add the fixed disclaimer once, without trusting model-authored wording."""
    content = body or ""
    if content.lstrip().startswith(ADVISORY_PREFIX):
        return content
    return f"{ADVISORY_PREFIX}\n\n{content}"


def select_run_comment(
    comments: list[dict], run_id: str | int, bot_login: str = "github-actions[bot]"
) -> dict | None:
    """Select only the GitHub Actions comment carrying this exact run's link."""
    marker = f"/actions/runs/{run_id}"
    for comment in comments:
        body = comment.get("body")
        author = comment.get("user") or {}
        if (
            author.get("login") == bot_login
            and isinstance(body, str)
            and marker in body
        ):
            return comment
    return None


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
    request_fn=github_request,
) -> str:
    """Patch only the current run's own tracking comment; never create a comment."""
    parts = repository.split("/", 1)
    if len(parts) != 2 or not all(parts):
        raise ValueError("GITHUB_REPOSITORY must be owner/name")
    owner, repo = (quote(part, safe="") for part in parts)
    issue = quote(str(issue_number), safe="")
    run = str(run_id)
    base = api_url.rstrip("/")
    query = urlencode(
        {"sort": "created", "direction": "desc", "per_page": "100"}
    )
    comments_url = (
        f"{base}/repos/{owner}/{repo}/issues/{issue}/comments?{query}"
    )
    comments = request_fn("GET", comments_url, token)
    if not isinstance(comments, list):
        raise RuntimeError("GitHub comments response was not a list")
    target = select_run_comment(comments, run)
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
        allowed = has_standalone_trigger(os.environ.get("COMMENT_BODY", ""))
        write_output("allowed", "true" if allowed else "false")
        print("Standalone owner trigger accepted." if allowed else "Trigger rejected.")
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
        )
        if result == "NO_RUN_COMMENT":
            print("::warning::No tracking comment for this run was found; nothing changed.")
        else:
            print(result)
        return 0
    print("Usage: ario_claude_workflow_guard.py {check-trigger|enforce-disclaimer}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
