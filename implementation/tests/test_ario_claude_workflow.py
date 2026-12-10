from pathlib import Path
import re

WORKFLOW = Path(__file__).resolve().parents[2] / ".github/workflows/claude.yml"


def test_separate_review_and_publication_permissions():
    source = WORKFLOW.read_text(encoding="utf-8")
    review, publish = source.split("\n  publish:\n")
    assert "issues: write" not in review
    assert "ANTHROPIC_API_KEY:" in review
    assert "ANTHROPIC_API_KEY:" not in publish
    assert "issues: write" in publish
    assert "needs: review" in publish
    assert "needs.review.outputs.review != ''" in publish
    assert "contents: write" not in source
    assert "pull-requests: write" not in source
    assert "pull_request_target:" not in source
    assert "anthropics/claude-code-action" not in source


def test_trusted_checkout_and_no_escaped_expressions():
    source = WORKFLOW.read_text(encoding="utf-8")
    marker = "$" + "{{"
    assert source.count("ref: " + marker + " github.sha " + "}}") == 2
    assert source.count("persist-credentials: false") == 2
    assert "\\" + marker not in source
    assert re.findall(r"uses: ([^\s]+)", source) == [
        "actions/checkout@11d5960a326750d5838078e36cf38b85af677262"
    ] * 2
    assert "github.event.comment.user.login == 'SepehrGhanbari'" in source



def test_publisher_is_bound_to_current_workflow_run():
    source = WORKFLOW.read_text(encoding="utf-8")
    publish = source.split("\n  publish:\n", 1)[1]
    assert "GITHUB_RUN_ID: ${{ github.run_id }}" in publish
    assert "GITHUB_TRIGGER_COMMENT_CREATED_AT: ${{ github.event.comment.created_at }}" in publish
    assert "GITHUB_SERVER_URL: ${{ github.server_url }}" in publish
    assert "REVIEW_ENVELOPE: ${{ needs.review.outputs.review }}" in publish
