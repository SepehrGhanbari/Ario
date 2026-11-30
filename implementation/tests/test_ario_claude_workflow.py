from pathlib import Path
import os
import re
import shutil
import subprocess
import textwrap

import pytest


ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "claude.yml"


def source():
    return WORKFLOW.read_text(encoding="utf-8")


def credential_script(text):
    marker = "      - name: Check Anthropic API key availability without exposing it\n"
    section = text.split(marker, 1)[1]
    run = section.split("        run: |\n", 1)[1]
    script = run.split("\n      - name:", 1)[0]
    return textwrap.dedent(script)


def test_only_owner_pr_conversation_comments_can_trigger():
    text = source()
    assert re.search(r"(?m)^  issue_comment:\s*$", text)
    assert "pull_request_review_comment:" not in text
    assert "pull_request_target:" not in text
    assert re.search(r"(?m)^      github\.event\.comment\.user\.login == 'SepehrGhanbari' &&$", text)
    assert "github.event.issue.pull_request != null" in text
    assert "contains(github.event.comment.body, '@claude')" in text
    assert "ario_claude_workflow_guard.py check-trigger" in text
    assert "if: steps.trigger.outputs.allowed == 'true'" in text


def test_github_expressions_are_not_backslash_escaped():
    text = source()
    marker = "$" + "{{"
    assert f"ref: {marker} github.event.repository.default_branch }}" in text
    assert f"ANTHROPIC_API_KEY: {marker} secrets.ANTHROPIC_API_KEY }}" in text
    assert f"github_token: {marker} github.token }}" in text
    assert f"GITHUB_TOKEN: {marker} github.token }}" in text
    assert "\\" + marker not in text


def test_permissions_are_limited_to_reading_pr_and_commenting():
    text = source()
    assert re.search(
        r"(?ms)^    permissions:\n      contents: read\n      issues: write\n      pull-requests: read\n",
        text,
    )
    for forbidden in (
        "contents: write",
        "pull-requests: write",
        "actions: read",
        "checks: read",
        "checks: write",
        "statuses: write",
        "workflows: write",
        "deployments: write",
        "discussions: write",
        "additional_permissions:",
    ):
        assert forbidden not in text


def test_actions_are_pinned_to_reviewed_full_commit_shas():
    uses = re.findall(r"(?m)^        uses: ([^\s#]+)", source())
    assert uses == [
        "actions/checkout@11d5960a326750d5838078e36cf38b85af677262",
        "anthropics/claude-code-action@4411a9e9b0283becf4b924f7bce360fd7756c78c",
    ]
    for action in uses:
        assert re.fullmatch(r"[^@]+@[0-9a-f]{40}", action)


def test_model_has_only_the_tracking_comment_write_tool():
    text = source()
    assert '--permission-mode plan' in text
    assert '--allowedTools "Read,Glob,Grep,mcp__github_comment__update_claude_comment"' in text
    assert "--disallowedTools" in text
    for denied in (
        "Bash",
        "Edit",
        "MultiEdit",
        "Write",
        "NotebookEdit",
        "Task",
        "mcp__github_inline_comment__create_inline_comment",
        "mcp__github_file_ops__commit_files",
        "mcp__github_file_ops__delete_files",
    ):
        assert denied in text
    assert "mcp__github__" not in text
    assert "mcp__github_ci__" not in text
    assert re.search(r"(?m)^\s+prompt:", text) is None


def test_checkout_uses_trusted_default_branch_without_persisted_credentials():
    text = source()
    assert "github.event.repository.default_branch" in text
    assert "persist-credentials: false" in text
    assert "fetch-depth: 1" in text
    assert "github.event.pull_request.head" not in text
    assert "pull_request_target" not in text


def test_advisory_disclaimer_is_enforced_after_model_execution():
    text = source()
    assert "Enforce a fixed advisory disclaimer on this run's comment" in text
    assert "GITHUB_TRIGGER_COMMENT_CREATED_AT" in text
    assert "if: always() && steps.trigger.outputs.allowed == 'true' && steps.credential.outputs.available == 'true'" in text
    assert "ario_claude_workflow_guard.py enforce-disclaimer" in text
    assert "GITHUB_TOKEN: " in text and "github.token" in text


def test_missing_anthropic_secret_fails_closed_without_exposing_it(tmp_path):
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("bash is unavailable on this runner")
    script = credential_script(source())

    def run(key):
        output = tmp_path / ("output-with-key" if key else "output-without-key")
        summary = tmp_path / ("summary-with-key" if key else "summary-without-key")
        env = os.environ.copy()
        env.pop("ANTHROPIC_API_KEY", None)
        env.pop("GITHUB_TOKEN", None)
        env["GITHUB_OUTPUT"] = str(output)
        env["GITHUB_STEP_SUMMARY"] = str(summary)
        if key is not None:
            env["ANTHROPIC_API_KEY"] = key
        result = subprocess.run(
            [bash, "-c", script],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        return output.read_text(), summary.read_text() if summary.exists() else "", result.stdout + result.stderr

    secret = "test-secret-must-not-appear"
    present_output, present_summary, present_log = run(secret)
    assert "available=true" in present_output
    assert present_summary == ""
    assert secret not in present_output + present_summary + present_log

    absent_output, absent_summary, absent_log = run(None)
    assert "available=false" in absent_output
    assert "Claude review skipped" in absent_summary
    assert secret not in absent_output + absent_summary + absent_log
