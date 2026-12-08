"""Bounded source review: parse pinned Python blobs, never import/execute PR code."""
from __future__ import annotations

import ast
import base64
import hashlib
import io
import re
import ssl
import tokenize
import urllib.request
from collections import Counter

import ario_repo_self_audit as audit
from pr_ci_github_evidence import read_bounded_body
from research import guard_v2_pr_scope as guard

MAX_FILES = 100
MAX_PYTHON_FILES = 12
MAX_SOURCE = 128_000
PATH = re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\Z")
HUNK = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@.*\Z")
CODES = frozenset({"PY_MUTABLE_DEFAULT", "PY_DUPLICATE_DICT_KEY", "PY_FINALLY_RETURN"})


def safe_path(path):
    return (isinstance(path, str) and len(path) <= 240
            and PATH.fullmatch(path) is not None
            and all(p not in (".", "..") for p in path.split("/")))


class SourceReader:
    def __init__(self, token, number):
        if not token or type(number) is not int or not 0 < number <= 2147483647:
            raise ValueError("invalid source target")
        self.token = token
        self.number = number
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), audit._NoRedirect(),
            urllib.request.HTTPSHandler(context=ssl.create_default_context()))

    def _get(self, suffix):
        request = urllib.request.Request(audit.API + suffix, method="GET", headers={
            "Authorization": "Bearer " + self.token,
            "User-Agent": "Ario-source-review", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"})
        with self.opener.open(request, timeout=10) as response:
            if response.status != 200 or audit._link_has_next(response.headers.get_all("Link", [])):
                raise ValueError("incomplete source response")
            return guard.strict_json(read_bounded_body(response, guard.MAX_BYTES))

    def files(self):
        return self._get(f"/pulls/{self.number}/files?per_page=100")

    def blob(self, sha):
        if not isinstance(sha, str) or not audit.SHA.fullmatch(sha):
            raise ValueError("invalid blob ID")
        return self._get("/git/blobs/" + sha)


def source_bytes(value, sha):
    if (not isinstance(value, dict) or value.get("sha") != sha
            or value.get("encoding") != "base64"
            or type(value.get("size")) is not int
            or not 0 <= value["size"] <= MAX_SOURCE
            or not isinstance(value.get("content"), str)
            or len(value["content"]) > 2 * MAX_SOURCE):
        raise ValueError("invalid source blob")
    raw = base64.b64decode("".join(value["content"].splitlines()), validate=True)
    git_sha = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
    if len(raw) != value["size"] or git_sha != sha:
        raise ValueError("blob content mismatch")
    return raw


def added_lines(patch, count, text):
    """Check complete hunk arithmetic and match added/context text to the pinned blob."""
    if not isinstance(patch, str) or type(count) is not int or count < 0:
        raise ValueError("missing patch")
    lines = text.split("\n")
    added = set()
    old_left = new_left = new_line = None
    for line in patch.split("\n"):
        if line.startswith("@@ "):
            if old_left not in (None, 0) or new_left not in (None, 0):
                raise ValueError("truncated hunk")
            m = HUNK.fullmatch(line)
            if not m:
                raise ValueError("invalid hunk")
            old_left, new_left = int(m[2] or 1), int(m[4] or 1)
            new_line = int(m[3])
            continue
        if line == r"\ No newline at end of file":
            continue
        if old_left is None or not line:
            raise ValueError("invalid patch row")
        mark, content = line[0], line[1:]
        if mark in ("+", " "):
            if not 1 <= new_line <= len(lines) or new_left <= 0 or lines[new_line-1] != content:
                raise ValueError("patch/blob mismatch")
            if mark == "+":
                if new_line in added:
                    raise ValueError("duplicate added line")
                added.add(new_line)
            new_line += 1
            new_left -= 1
        if mark in ("-", " "):
            old_left -= 1
            if old_left < 0:
                raise ValueError("invalid old count")
        if mark not in ("+", "-", " "):
            raise ValueError("invalid patch marker")
    if old_left != 0 or new_left != 0 or len(added) != count:
        raise ValueError("incomplete patch")
    return added


def check_python(raw, added):
    tree = ast.parse(raw)
    hits = set()
    def record(code, node):
        if any(n in added for n in range(node.lineno, getattr(node, "end_lineno", node.lineno) + 1)):
            hits.add((code, node.lineno))
    def finally_returns(nodes):
        stack = list(nodes)
        while stack:
            node = stack.pop()
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                continue
            if isinstance(node, ast.Return):
                record("PY_FINALLY_RETURN", node)
            stack.extend(ast.iter_child_nodes(node))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            for default in (*node.args.defaults, *node.args.kw_defaults):
                if isinstance(default, (ast.List, ast.Dict, ast.Set,
                                        ast.ListComp, ast.DictComp, ast.SetComp)):
                    record("PY_MUTABLE_DEFAULT", default)
        if isinstance(node, ast.Dict):
            seen = set()
            for key in node.keys:
                if isinstance(key, ast.Constant) and type(key.value) in (str, int, float, bool, bytes, type(None)):
                    if key.value in seen:
                        record("PY_DUPLICATE_DICT_KEY", key)
                    seen.add(key.value)
        if isinstance(node, (ast.Try, ast.TryStar)):
            finally_returns(node.finalbody)
    return sorted(hits)


def scan(reader, expected_files):
    """All-or-unknown for reassessment; no source snippets or arbitrary paths emitted."""
    try:
        rows = reader.files()
        if (type(expected_files) is not int or not 0 <= expected_files <= MAX_FILES
                or not isinstance(rows, list) or len(rows) != expected_files
                or any(not isinstance(row, dict) for row in rows)):
            raise ValueError("file coverage")
        names = [row.get("filename") for row in rows]
        if any(not isinstance(name, str) for name in names) or len(set(names)) != len(names):
            raise ValueError("file identity")
        candidates = [row for row in rows if row["filename"].endswith(".py") and row.get("status") != "removed"]
        if len(candidates) > MAX_PYTHON_FILES:
            raise ValueError("python file budget")
        hits = []
        parsed = 0
        for row in candidates:
            path, sha = row["filename"], row.get("sha")
            if not safe_path(path) or not isinstance(sha, str) or not audit.SHA.fullmatch(sha):
                raise ValueError("unsafe path or blob")
            if row.get("status") not in ("added", "modified", "renamed", "copied", "changed"):
                raise ValueError("unknown file status")
            count = row.get("additions")
            if type(count) is not int or count < 0:
                raise ValueError("invalid additions")
            if count == 0:
                continue
            raw = source_bytes(reader.blob(sha), sha)
            encoding, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
            text = raw.decode(encoding)
            added = added_lines(row.get("patch"), count, text)
            parsed += 1
            for code, line in check_python(raw, added):
                hits.append({"code": code, "path": path, "line": line, "blob": sha})
                if len(hits) > 30:
                    raise ValueError("finding budget")
        if reader.files() != rows:
            raise ValueError("file sample changed")
        return {"status": "COMPLETE_SAMPLED_SCOPE", "findings": hits,
                "python_files": len(candidates), "parsed_files": parsed,
                "no_added_lines": len(candidates) - parsed}
    except (ValueError, TypeError, KeyError, OSError, SyntaxError, UnicodeError,
            RecursionError, OverflowError, LookupError):
        return {"status": "UNKNOWN", "findings": []}


def coverage(scope, revision, report, *, base=None, expected_files=None, main_limits=None):
    """Shared descriptive report, never a verdict or merge authorization."""
    if scope not in ("PR_ADDED_LINES", "MAIN_PYTHON_TREE"):
        raise ValueError("unknown source scope")
    pr = scope == "PR_ADDED_LINES"
    return {
        "schema": "ARIO-SOURCE-COVERAGE-0.1", "scope": scope,
        "revision": revision, "base": base,
        "rules": sorted(CODES), "file_byte_limit": MAX_SOURCE,
        "budgets": ({"changed_files": MAX_FILES, "python_files": MAX_PYTHON_FILES,
                     "findings": 30} if pr else dict(main_limits or {})),
        "expected_changed_files": expected_files if pr else None,
        "python_inventory": report.get("python_files"),
        "parsed_files": report.get("parsed_files") if pr else report.get("scanned"),
        "unknown_files": None if pr else report.get("unknown"),
        "no_added_lines": report.get("no_added_lines") if pr else None,
        "status": report.get("status") if pr else report.get("coverage"),
        "omitted_scope": (["non-Python files", "removed files", "unchanged lines",
                           "deletion-only changes", "unavailable or incomplete patches",
                           "all other defect classes", "model opinions"]
                          if pr else ["non-Python files", "unavailable or unsupported blobs",
                                       "all other defect classes", "model opinions"]),
        "merge_authorized": False, "trust_activated": False,
    }
