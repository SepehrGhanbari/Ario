"""Bounded ordinary-language PR claims; observation, not semantic proof."""
from __future__ import annotations

import re

from research import ario_review_source as source

MAX_LINES = 2000
MAX_CLAIMS = 30
MAX_BODY = 128 * 1024
COUNT = re.compile(r"(?:(current (?:head|pr)(?: regression)?|ci)\s*:\s*)?([0-9][0-9,]{0,11})\s+(?:tests?\s+)?passed(?:\s+tests?)?\.?$", re.I)
FILES = re.compile(r"(?:changed files\s*:\s*([0-9]{1,6})|([0-9]{1,6}) files? changed)\.?$", re.I)
CORE = re.compile(r"no (?:changes? to|modifications? to) (?:the )?core(?: (?:code|implementation))?\.?$", re.I)
DOCS = re.compile(r"(?:documentation[- ]only|docs[- ]only|only documentation (?:changed|was changed))\.?$", re.I)


def changed_inventory(reader, expected):
    """Complete stable REST file list, including old paths for renames."""
    try:
        rows = reader.files()
        if (type(expected) is not int or not 0 <= expected <= source.MAX_FILES
                or not isinstance(rows, list) or len(rows) != expected):
            raise ValueError("file count")
        paths, names = set(), set()
        for row in rows:
            name, status = row["filename"], row["status"]
            if not source.safe_path(name) or name in names or status not in (
                    "added", "removed", "modified", "renamed", "copied", "changed"):
                raise ValueError("file identity")
            names.add(name)
            paths.add(name)
            previous = row.get("previous_filename")
            if status in ("renamed", "copied") and not source.safe_path(previous):
                raise ValueError("missing previous path")
            if previous is not None:
                if not source.safe_path(previous):
                    raise ValueError("previous path")
                paths.add(previous)
        if reader.files() != rows:
            raise ValueError("changed inventory")
        return {"status": "COMPLETE_SAMPLED_FILE_LIST", "count": len(rows), "paths": sorted(paths)}
    except (ValueError, TypeError, KeyError, OSError, AttributeError):
        return {"status": "UNKNOWN", "count": None, "paths": []}


def extract(body):
    """Only standalone assertions; skip quoted, fenced, HTML and indented text."""
    if not isinstance(body, str) or len(body.encode("utf-8")) > MAX_BODY:
        return [], "BODY_LIMIT"
    lines = body.splitlines()
    if len(lines) > MAX_LINES:
        return [], "LINE_LIMIT"
    out = []
    fence = None
    html = False
    for n, raw in enumerate(lines, 1):
        text = raw.strip()
        if fence is not None:
            if text.startswith(fence) and not text[len(fence):].strip(" `~"):
                fence = None
            continue
        if text.startswith(("```", "~~~")):
            fence = text[:3]
            continue
        if html or "<!--" in text:
            html = "-->" not in text
            continue
        if raw.startswith(("    ", "\t")) or text.startswith((">", "<")):
            continue
        text = re.sub(r"^(?:[-*+] |[0-9]+[.)] )", "", text).strip()
        if text.startswith("**") and text.endswith("**"):
            text = text[2:-2].strip()
        m = COUNT.fullmatch(text)
        if m:
            value = m[2]
            if "," in value and not re.fullmatch(r"[0-9]{1,3}(?:,[0-9]{3})+", value):
                continue
            out.append({"line": n, "kind": "PASSED_COUNT", "claimed": int(value.replace(",", "")),
                        "binding": "CURRENT_PR_HEAD_DECLARED" if (m[1] or "").lower().startswith("current ") else "UNSPECIFIED"})
        elif (m := FILES.fullmatch(text)):
            out.append({"line": n, "kind": "CHANGED_FILE_COUNT", "claimed": int(m[1] or m[2])})
        elif CORE.fullmatch(text):
            out.append({"line": n, "kind": "NO_CORE_PATH_CHANGE", "claimed": True})
        elif DOCS.fullmatch(text):
            out.append({"line": n, "kind": "DOCUMENTATION_ONLY", "claimed": True})
        if len(out) == MAX_CLAIMS:
            return out, "CLAIM_LIMIT_REACHED"
    return out, "BOUNDED_PATTERNS_ONLY"


def documentation(path):
    # Conservative explicit definition; not a verdict about runtime semantics.
    return (path.lower().endswith((".md", ".rst", ".txt"))
            and (path.startswith(("docs/", "research/", "papers/", "principles/", "architecture/"))
                 or "/" not in path))


def evaluate(body, head, report, inventory):
    items, extraction = extract(body)
    log = report.get("log_observation") or {}
    ci = (report.get("disposition") == "REVIEWABLE_ONLY"
          and log.get("status") == "SAMPLED_LOG_TEXT_CONSISTENT"
          and type(log.get("reported_passed")) is int
          and type(report.get("ci_run_id")) is int and type(report.get("ci_job_id")) is int)
    complete = inventory.get("status") == "COMPLETE_SAMPLED_FILE_LIST"
    for item in items:
        item.update(status="UNKNOWN", observed=None)
        kind = item["kind"]
        if kind == "PASSED_COUNT":
            if not ci:
                continue
            item["observed"] = log["reported_passed"]
            item["run_id"] = report["ci_run_id"]
            item["job_id"] = report["ci_job_id"]
            # Ordinary counts without an explicit current-head assertion may
            # refer to a subset, a different command, or a historical run.
            if item["binding"] != "CURRENT_PR_HEAD_DECLARED":
                item["status"] = "UNBOUND_CI_SCOPE"
                continue
            item["status"] = ("CONSISTENT_WITH_SAMPLED_CI" if item["claimed"] == item["observed"]
                              else "COUNT_DIFFERS_FROM_SAMPLED_CI")
            # Even a current-head claim may refer to a different test suite.
            # A discrepancy is an advisory question, not a proven false claim.
            continue
        if not complete:
            continue
        if kind == "CHANGED_FILE_COUNT":
            item["observed"] = inventory["count"]
        elif kind == "NO_CORE_PATH_CHANGE":
            item["observed"] = not any(x == "implementation/core" or x.startswith("implementation/core/") for x in inventory["paths"])
        else:
            item["observed"] = bool(inventory["paths"]) and all(documentation(x) for x in inventory["paths"])
        item["status"] = ("CONSISTENT_WITH_SAMPLED_DIFF" if item["claimed"] == item["observed"]
                          else "DIFF_SCOPE_DIFFERS")
    return {"schema": "ARIO-FREE-PR-CLAIMS-0.1", "head": head, "extraction": extraction,
            "claims": items, "file_inventory_status": inventory["status"],
            "definitions": {"core": "implementation/core/ paths only",
                "documentation": "md/rst/txt in named documentation trees or repository root"},
            "other_claims": "NOT_ASSESSED", "independent_evidence": False,
            "merge_authorized": False}
