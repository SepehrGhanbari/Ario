"""Fail closed when a GitHub Actions workflow uses a mutable external reference.

This dependency-free policy check inspects uses: declarations in the repository's
GitHub Actions workflow files. It does not audit action implementation, workflow
semantics, or runtime behavior.
"""
from __future__ import annotations

import re
from pathlib import Path

_USES_LINE = re.compile(r"^\\s*(?:-\\s*)?uses:\\s*(?P<reference>\\S+)")
_GITHUB_ACTION = re.compile(
    r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[^@\\s]+)?@(?P<sha>[0-9a-fA-F]{40})$"
)
_DOCKER_DIGEST = re.compile(r"^docker://[^@\\s]+@sha256:[0-9a-fA-F]{64}$")


def is_immutable_uses(reference: str) -> bool:
    """Return whether a workflow uses: value is immutable by reference."""
    if not isinstance(reference, str) or not reference:
        return False
    if reference.startswith("./"):
        return True
    if reference.startswith("docker://"):
        return _DOCKER_DIGEST.fullmatch(reference) is not None
    return _GITHUB_ACTION.fullmatch(reference) is not None


def find_unpinned_references(workflow_dir: Path) -> list[str]:
    """Return stable path:line diagnostics for mutable uses: references."""
    findings: list[str] = []
    if not workflow_dir.is_dir():
        return [f"{workflow_dir}: workflow directory does not exist"]

    workflow_files = sorted(
        path for path in workflow_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in {".yml", ".yaml"}
    )
    for path in workflow_files:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError) as exc:
            findings.append(f"{path}: cannot read workflow ({type(exc).__name__})")
            continue

        for line_number, line in enumerate(lines, start=1):
            match = _USES_LINE.match(line)
            if not match:
                continue
            reference = match.group("reference").strip().strip("\"'")
            if not is_immutable_uses(reference):
                findings.append(f"{path}:{line_number}: {reference}")
    return findings


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    workflow_dir = repo_root / ".github" / "workflows"
    findings = find_unpinned_references(workflow_dir)
    if findings:
        print("Mutable or unrecognized GitHub Actions references found:")
        for finding in findings:
            print(f"- {finding}")
        return 1
    print("All external GitHub Actions references are pinned to full commit SHAs or image digests.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
