from pathlib import Path

import pytest

from research.check_workflow_action_pins import (
    find_unpinned_references,
    is_immutable_uses,
)


@pytest.mark.parametrize(
    "reference",
    [
        "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
        "actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0",
        "owner/repo/path/to/action@0123456789abcdef0123456789abcdef01234567",
        "./.github/actions/local-check/action.yml",
        "docker://ghcr.io/example/action@sha256:" + "a" * 64,
    ],
)
def test_accepts_immutable_action_references(reference):
    assert is_immutable_uses(reference)


@pytest.mark.parametrize(
    "reference",
    [
        "actions/checkout@v4",
        "actions/setup-python@v5",
        "owner/repo@main",
        "owner/repo@0123456",
        "owner/repo",
        "${{ vars.ACTION_REFERENCE }}",
        "docker://ghcr.io/example/action:latest",
        "docker://ghcr.io/example/action:1.2.3",
        "",
    ],
)
def test_rejects_mutable_or_unrecognized_action_references(reference):
    assert not is_immutable_uses(reference)


def test_reports_only_mutable_uses_lines(tmp_path: Path):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").write_text(
        "name: CI\n"
        "on: [pull_request]\n"
        "jobs:\n"
        "  test:\n"
        "    steps:\n"
        "      - uses: actions/checkout@v4 # floating\n"
        "      - uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0\n"
        "      - uses: ./.github/actions/local\n"
        "      # - uses: owner/repo@v1 (comment only)\n",
        encoding="utf-8",
    )
    findings = find_unpinned_references(workflows)
    assert len(findings) == 1
    assert findings[0].endswith(":6: actions/checkout@v4")


def test_scans_nested_workflow_files(tmp_path: Path):
    workflows = tmp_path / "workflows"
    nested = workflows / "nested"
    nested.mkdir(parents=True)
    (nested / "reusable.yaml").write_text(
        "jobs:\n  call:\n    steps:\n      - uses: owner/repo@main\n",
        encoding="utf-8",
    )
    assert len(find_unpinned_references(workflows)) == 1


def test_missing_workflow_directory_is_not_reported_as_clean(tmp_path: Path):
    result = find_unpinned_references(tmp_path / "missing")
    assert result and "does not exist" in result[0]
