"""Proactive, bounded audit of the exact main Git tree; advisory issues/comments only."""
from __future__ import annotations

import hashlib
import json
import os
import re
import ssl
import subprocess
import urllib.request
from pathlib import Path

import ario_repo_self_audit as audit
from pr_ci_github_evidence import read_bounded_body
from research import ario_review_source as source
from research import ario_autonomous_review as review
from research import guard_v2_pr_scope as guard

REPO = "SepehrGhanbari/Ario"
BOT_ID = review.BOT_ID
MAX_TREE = 4_000_000
MAX_PYTHON = 2000
MAX_WRITES = 3
MAX_ROUTES = 40
MARKER = re.compile(r"<!-- ARIO-PROACTIVE-AUDIT-0.1 ([a-f0-9]{64}) (FOUND|CLEAR) ([a-f0-9]{64}) -->")
RULES = {
    "PY_MUTABLE_DEFAULT": ("mutable default", "mutable argument default"),
    "PY_DUPLICATE_DICT_KEY": ("duplicate dictionary key", "duplicate dict key"),
    "PY_FINALLY_RETURN": ("return in finally", "return inside finally"),
}


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def key_for(path, code):
    return sha256((path + "\0" + code).encode())


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15).stdout


def publishable(path):
    # Historical snapshots and deliberately adversarial fixtures are scanned
    # and retained in the report, but do not automatically create issues.
    parts = path.split("/")
    return (parts[0] in ("implementation", "scripts")
            and not any(p.lower() in ("test", "tests", "fixtures", "fixture",
                                      "examples", "benchmarks", "__pycache__") for p in parts)
            and not any(p.lower().startswith(("test_", "fixture_", "conftest.")) for p in parts))


def scan(root, head):
    if not audit.SHA.fullmatch(head) or git(root, "rev-parse", "HEAD").strip().decode() != head:
        raise ValueError("checkout identity")
    raw = git(root, "ls-tree", "-r", "-l", "-z", "--full-tree", head)
    if len(raw) > MAX_TREE or (raw and not raw.endswith(b"\0")):
        raise ValueError("tree inventory cap")
    entries = []
    for row in raw.split(b"\0")[:-1]:
        meta, path_bytes = row.split(b"\t", 1)
        if not path_bytes.endswith(b".py"):
            continue
        path = path_bytes.decode("utf-8", errors="surrogateescape")
        mode, kind, blob, size = meta.decode("ascii").split()
        entries.append((path, mode, kind, blob, size))
    if len(entries) > MAX_PYTHON or len({r[0] for r in entries}) != len(entries):
        raise ValueError("python inventory cap/duplicate")
    files = []
    for path, mode, kind, blob, size in entries:
        record = {"path": path, "blob": blob, "status": "UNKNOWN",
                  "publishable": source.safe_path(path) and publishable(path), "findings": []}
        files.append(record)
        if (not source.safe_path(path) or kind != "blob" or mode not in ("100644", "100755")
                or not audit.SHA.fullmatch(blob) or not size.isdecimal()
                or int(size) > source.MAX_SOURCE):
            record["reason"] = "UNSUPPORTED_PATH_TYPE_OR_SIZE"
            continue
        try:
            data = git(root, "cat-file", "blob", blob)
            if (len(data) != int(size)
                    or hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() != blob):
                raise ValueError("blob mismatch")
            # A range is constant-space, unlike a set of every source line.
            lines = data.splitlines()
            groups = {}
            for code, line in source.check_python(data, range(1, len(lines) + 1)):
                groups.setdefault(code, []).append(line)
            for code, positions in sorted(groups.items()):
                if code not in RULES or any(not 1 <= n <= len(lines) for n in positions):
                    raise ValueError("finding outside source")
                # Ignore unrelated edits and line shifts for deduplication.
                # Keep occurrence count; raw source never appears in an issue.
                signatures = sorted(sha256(lines[n-1].strip()) for n in positions)
                record["findings"].append({"code": code, "lines": positions,
                    "evidence": sha256(guard.canonical(signatures))})
            record["status"] = "SCANNED"
        except (ValueError, OSError, SyntaxError, UnicodeError, RecursionError,
                OverflowError, subprocess.SubprocessError, LookupError):
            record["findings"] = []
            record["reason"] = "SOURCE_UNAVAILABLE_OR_UNSUPPORTED"
    report = {"head": head, "python_files": len(files), "files": files,
            "coverage": "COMPLETE_INVENTORY_WITH_EXPLICIT_GAPS",
            "scanned": sum(f["status"] == "SCANNED" for f in files),
            "unknown": sum(f["status"] != "SCANNED" for f in files),
            "merge_authorized": False, "trust_activated": False}
    report["source_coverage"] = source.coverage("MAIN_PYTHON_TREE", head, report,
        main_limits={"tree_bytes": MAX_TREE, "python_files": MAX_PYTHON,
                     "publication_writes": MAX_WRITES, "publication_routes": MAX_ROUTES})
    return report


def bot(row):
    user = row.get("user") or {}
    return user.get("id") == BOT_ID and user.get("login") == "github-actions[bot]"


def marker(row, key):
    body = row.get("body")
    if not bot(row) or not isinstance(body, str):
        return None
    m = MARKER.match(body)
    return (m[2], m[3]) if m and m[1] == key else None


def exact_match(row, path, code):
    # Explicit path + known rule phrase/code only, not fuzzy similarity.
    # A human-authored marker alone is not publication history.
    text = str(row.get("title") or "") + "\n" + str(row.get("body") or "")
    path_pattern = r"(?<![A-Za-z0-9_./-])" + re.escape(path) + r"(?![A-Za-z0-9_./-])"
    return bool(re.search(path_pattern, text)) and any(
        re.search(r"(?<![a-z0-9_])" + re.escape(term.lower()) + r"(?![a-z0-9_])", text.lower())
        for term in (code, *RULES[code]))


def route(rows, path, code):
    key = key_for(path, code)
    canonical = [r for r in rows if marker(r, key)]
    if len(canonical) == 1:
        return canonical[0], "CANONICAL"
    if len(canonical) > 1:
        return None, "AMBIGUOUS"
    matches = [r for r in rows if exact_match(r, path, code)]
    opened = [r for r in matches if r["state"] == "open"]
    candidates = opened or matches
    if len(candidates) == 1:
        return candidates[0], "EXACT_RELATED"
    return (None, "AMBIGUOUS") if candidates else (None, "NEW")


def latest(row, comments, key):
    previous = marker(row, key)
    for comment in comments:  # REST lists issue comments in creation order.
        state = marker(comment, key)
        if state is not None:
            previous = state
    return previous


def message(head, file, code, finding, run_id):
    key = key_for(file["path"], code)
    state = "FOUND" if finding is not None else "CLEAR"
    evidence = finding["evidence"] if finding is not None else sha256(b"CLEAR")
    _, explanation, suggestion = review.MESSAGES[code]
    text = [f"<!-- ARIO-PROACTIVE-AUDIT-0.1 {key} {state} {evidence} -->",
            "### Ario proactive main-source audit (v0.1)",
            "", f"Rule: {code}", f"Source path: `{file['path']}`",
            f"Sampled main: `{head}`", f"Git blob: `{file['blob']}`",
            f"Evidence: https://github.com/{REPO}/actions/runs/{run_id}",
            "", "Automated advisory; not proof of a bug, approval, or merge authority."]
    if finding is not None:
        text += ["", explanation, "Suggested action: " + suggestion,
                 "Observed locations:"]
        for n in finding["lines"][:30]:
            text.append(f"- [{file['path']}:{n}](https://github.com/{REPO}/blob/{head}/{file['path']}#L{n})")
        if len(finding["lines"]) > 30:
            text.append(f"- {len(finding['lines'])-30} additional locations in the run report.")
    else:
        text += ["", "Reassessment: this rule was not observed in the fully scanned current file.",
                 "Earlier observations are retained. This is not a claim that the file has no defects."]
    return "\n".join(text), (state, evidence)


class API:
    """Fixed repository reads and two advisory issue mutation endpoints."""
    def __init__(self, token):
        if not token:
            raise ValueError("missing token")
        self.token = token
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), audit._NoRedirect(),
            urllib.request.HTTPSHandler(context=ssl.create_default_context()))

    def _request(self, suffix, payload=None):
        req = urllib.request.Request(audit.API + suffix,
            method="GET" if payload is None else "POST",
            data=None if payload is None else json.dumps(payload).encode(),
            headers={"Authorization": "Bearer " + self.token,
                     "Accept": "application/vnd.github+json",
                     "User-Agent": "Ario-proactive-main-audit",
                     "Content-Type": "application/json",
                     "X-GitHub-Api-Version": "2022-11-28"})
        with self.opener.open(req, timeout=12) as response:
            if response.status != (200 if payload is None else 201):
                raise ValueError("unexpected API status")
            return guard.strict_json(read_bounded_body(response, guard.MAX_BYTES)), \
                audit._link_has_next(response.headers.get_all("Link", []))

    def head(self):
        row, more = self._request("/git/ref/heads/main")
        if more or row.get("ref") != "refs/heads/main":
            raise ValueError("main ref unavailable")
        sha = row["object"]["sha"]
        if not audit.SHA.fullmatch(sha):
            raise ValueError("invalid main ref")
        return sha

    def _pages(self, prefix, max_pages):
        rows = []
        ids = set()
        for page in range(1, max_pages + 1):
            result, more = self._request(prefix + str(page))
            if not isinstance(result, list):
                raise ValueError("invalid inventory")
            for row in result:
                if not isinstance(row, dict) or type(row.get("id")) is not int or row["id"] in ids:
                    raise ValueError("invalid/duplicate inventory item")
                ids.add(row["id"])
                rows.append(row)
            if not more:
                return rows
        raise ValueError("inventory cap")

    def issues(self):
        rows = self._pages("/issues?state=all&sort=created&direction=asc&per_page=20&page=", 65)
        nums = [r.get("number") for r in rows]
        if (any(type(n) is not int or not 0 < n <= 2147483647 for n in nums)
                or len(set(nums)) != len(nums)
                or any(r.get("state") not in ("open", "closed") for r in rows)):
            raise ValueError("invalid issue inventory")
        return rows

    def comments(self, number):
        if type(number) is not int or not 0 < number <= 2147483647:
            raise ValueError("invalid issue number")
        return self._pages(f"/issues/{number}/comments?per_page=20&page=", 15)

    def create(self, title, body):
        row, _ = self._request("/issues", {"title": title, "body": body})
        if not bot(row) or row.get("body") != body or type(row.get("number")) is not int:
            raise ValueError("creation response unconfirmed")
        return row["number"]

    def comment(self, number, body):
        if type(number) is not int or not 0 < number <= 2147483647:
            raise ValueError("invalid issue number")
        row, _ = self._request(f"/issues/{number}/comments", {"body": body})
        if not bot(row) or row.get("body") != body or type(row.get("id")) is not int:
            raise ValueError("comment response unconfirmed")
        return row["id"]


def publish(report, api, run_id):
    """At most three fresh actions. UNKNOWN and ambiguity never create issues."""
    head = report["head"]
    if api.head() != head:
        return [{"status": "STALE_MAIN"}]
    rows = api.issues()
    actions = []
    writes = routes = 0
    for file in report["files"]:
        if file["status"] != "SCANNED" or not file["publishable"]:
            continue
        current = {x["code"]: x for x in file["findings"]}
        for code in sorted(RULES):
            finding = current.get(code)
            target, reason = route(rows, file["path"], code)
            if reason == "AMBIGUOUS":
                if finding is not None:
                    actions.append({"path": file["path"], "code": code, "status": reason})
                continue
            if finding is None and target is None:
                continue
            if routes >= MAX_ROUTES or writes >= MAX_WRITES:
                actions.append({"status": "PUBLICATION_BUDGET_REACHED"})
                return actions
            routes += 1
            key = key_for(file["path"], code)
            body, state = message(head, file, code, finding, run_id)
            if target is not None:
                previous = latest(target, api.comments(target["number"]), key)
                if previous == state or (finding is None and (previous is None or previous[0] != "FOUND")):
                    actions.append({"number": target["number"], "code": code, "status": "NO_NEW_EVIDENCE"})
                    continue
            if api.head() != head:
                actions.append({"status": "STALE_MAIN"})
                return actions
            if target is None:
                number = api.create(f"Ario audit: {code} in {file['path']}", body)
                actions.append({"status": "ISSUE_CREATED", "number": number, "code": code})
            else:
                ident = api.comment(target["number"], body)
                actions.append({"status": "COMMENT_PUBLISHED", "number": target["number"],
                                "comment_id": ident, "code": code})
            writes += 1
    return actions


def main():
    try:
        root = Path.cwd().parent
        head = os.environ["ARIO_SOURCE_SHA"]
        run_id = int(os.environ["GITHUB_RUN_ID"])
        if run_id <= 0 or os.environ.get("GITHUB_REPOSITORY") != REPO:
            raise ValueError("invalid workflow identity")
        report = scan(root, head)
        # Print full coverage before any write, even if publication fails.
        print(json.dumps(report, ensure_ascii=True, sort_keys=True, indent=2), flush=True)
        api = API(os.environ["ARIO_PROACTIVE_TOKEN"])
        print(json.dumps({"actions": publish(report, api, run_id)}, sort_keys=True), flush=True)
        return 0
    except Exception as exc:
        # No blind retry after a possibly committed mutation. No API/user text.
        print(json.dumps({"status": "UNCONFIRMED", "error_type": type(exc).__name__}), flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
