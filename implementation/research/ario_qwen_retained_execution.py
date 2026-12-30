"""Read-only adapter from a prior run's existing ledger/snapshot to Qwen context.

No new memory store, execution authority, or evidence promotion.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

from core.ledger_memory_bridge import EpistemicLedgerBridge, MAX_LEDGER_BYTES
from core.memory_consolidation import ConsolidationEngine
from core.memory_snapshot import decode_cognitive_memory_snapshot, MAX_SNAPSHOT_BYTES
from . import ario_qwen_dialogue as dialogue

MAX_ARCHIVE = 8 * 1024 * 1024
MAX_REPORTS = 10


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _one(pattern, text):
    matches = re.findall(pattern, text, re.MULTILINE)
    if len(matches) != 1:
        raise ValueError("RETAINED_RECEIPT_UNBOUND")
    return matches[0]


def nominate(comments, trigger, trigger_id):
    """Only a checkpointed bot response to a preceding explicit owner /execute."""
    from . import ario_qwen_cognitive_memory as memory
    from .ario_qwen_planner_adapter import parse_execution_command
    rows = memory._ordered_comments(comments, trigger, trigger_id)
    events, _, _ = memory._extract_events(rows, trigger_id)
    accepted = {e.comment_id: e for e in events}
    for row in reversed(rows):
        event = accepted.get(row.get("id"))
        if event is None or event.role != "qwen":
            continue
        body = row["body"]
        target = accepted.get(dialogue.reply_target_comment_id(body))
        if target is None or target.role != "owner" or parse_execution_command(target.content) is None:
            continue
        # Fail closed on a malformed nominated record. Do not substitute older data.
        if "## Ario Agent / Workflow execution receipt\n" not in event.content:
            continue
        if not memory._checkpoint_from_body(body) or not memory._reply_digest_from_body(body):
            raise ValueError("RETAINED_RECEIPT_UNCHECKPOINTED")
        header = body.split("\n\n", 1)[0]
        receipt = event.content.split("## Ario Agent / Workflow execution receipt\n", 1)[1]
        receipt = receipt.split("\n## Qwen post-execution review", 1)[0]
        if _one(r"^- Runtime status: ([A-Z_]+)$", receipt) != "COMPLETED":
            raise ValueError("RETAINED_EXECUTION_NOT_COMPLETED")
        return {
            "run_id": _one(r"^- Workflow run: `([1-9][0-9]*)`$", header),
            "source_commit": _one(r"^- Source commit: `([0-9a-f]{40})`$", header),
            "reply_comment_id": event.comment_id,
            "owner_comment_id": target.comment_id,
            "ledger_sha256": _one(r"^- Ledger SHA-256: ([0-9a-f]{64})$", receipt),
            "snapshot_sha256": _one(r"^- Cognitive snapshot SHA-256: ([0-9a-f]{64})$", receipt),
        }
    return None


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _download(artifact_id, token):
    # Never forward GitHub authorization to the temporary storage URL.
    url = dialogue.API_ROOT + f"/repos/{dialogue.REPOSITORY}/actions/artifacts/{artifact_id}/zip"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    request = urllib.request.Request(url, headers={"Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    try:
        with opener.open(request, timeout=30) as response:
            return response.read(MAX_ARCHIVE + 1)
    except urllib.error.HTTPError as exc:
        if exc.code != 302:
            raise ValueError("RETAINED_ARTIFACT_DOWNLOAD_FAILED") from None
        location = exc.headers.get("Location", "")
    parts = urllib.parse.urlsplit(location)
    host = parts.hostname or ""
    if (parts.scheme != "https" or parts.username or parts.password or parts.port not in (None, 443)
            or not (host.endswith(".blob.core.windows.net") or host.endswith(".actions.githubusercontent.com")
                    or host.endswith(".githubusercontent.com"))):
        raise ValueError("RETAINED_ARTIFACT_REDIRECT_REJECTED")
    with opener.open(urllib.request.Request(location), timeout=30) as response:
        return response.read(MAX_ARCHIVE + 1)


def fetch_archive(ref, token):
    run = dialogue._api_request(f"/repos/{dialogue.REPOSITORY}/actions/runs/{ref['run_id']}", token)
    if (str(run.get("id")) != ref["run_id"] or run.get("head_sha") != ref["source_commit"]
            or run.get("event") != "issue_comment" or run.get("conclusion") != "success"
            or run.get("path", "").split("@")[0] != ".github/workflows/ario-qwen-dialogue.yml"
            or (run.get("actor") or {}).get("login") != dialogue.OWNER_LOGIN):
        raise ValueError("RETAINED_RUN_SCOPE_MISMATCH")
    listing = dialogue._api_request(
        f"/repos/{dialogue.REPOSITORY}/actions/runs/{ref['run_id']}/artifacts?per_page=100", token)
    if not isinstance(listing.get("artifacts"), list) or listing.get("total_count") != len(listing["artifacts"]):
        raise ValueError("RETAINED_ARTIFACT_COVERAGE_UNKNOWN")
    candidates = [a for a in listing["artifacts"]
                  if a.get("name") == f"ario-qwen-execution-diagnostics-{ref['run_id']}"]
    if len(candidates) != 1:
        raise ValueError("RETAINED_ARTIFACT_MISSING_OR_AMBIGUOUS")
    a = candidates[0]
    if (a.get("expired") is not False or type(a.get("id")) is not int
            or type(a.get("size_in_bytes")) is not int or not 0 < a["size_in_bytes"] <= MAX_ARCHIVE
            or not re.fullmatch(r"sha256:[0-9a-f]{64}", a.get("digest") or "")):
        raise ValueError("RETAINED_ARTIFACT_METADATA_INVALID")
    raw = _download(a["id"], token)
    if len(raw) > MAX_ARCHIVE or "sha256:" + digest(raw) != a["digest"]:
        raise ValueError("RETAINED_ARCHIVE_DIGEST_MISMATCH")
    return raw


def restore_projection(ref, archive):
    """Validate exact members, replay raw ledger and compare native restored nodes."""
    if len(archive) > MAX_ARCHIVE:
        raise ValueError("RETAINED_ARCHIVE_TOO_LARGE")
    stem = "ario-agent-execution-" + ref["run_id"]
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        def member(name, limit):
            found = [i for i in z.infolist() if i.filename == name]
            if len(found) != 1 or found[0].file_size > limit or found[0].is_dir():
                raise ValueError("RETAINED_MEMBER_INVALID")
            return z.read(found[0])
        ledger = member(stem + ".jsonl", MAX_LEDGER_BYTES)
        snapshot = member(stem + ".cognitive-memory.json", MAX_SNAPSHOT_BYTES)
    if digest(ledger) != ref["ledger_sha256"] or digest(snapshot) != ref["snapshot_sha256"]:
        raise ValueError("RETAINED_MEMBER_DIGEST_MISMATCH")
    bridge = EpistemicLedgerBridge()
    with tempfile.TemporaryDirectory(prefix="ario-retained-") as directory:
        path = Path(directory) / "ledger.jsonl"
        path.write_bytes(ledger)
        bridge.ingest_agent_ledger(path, expected_sha256=ref["ledger_sha256"])
    engine, guard = decode_cognitive_memory_snapshot(
        ConsolidationEngine, snapshot, expected_sha256=ref["snapshot_sha256"],
        allowlisted_tools=set(bridge.guard._allowlisted_tools))
    def nodes(e):
        return sorted((n.concept, n.assertion, n.status.value, n.source_event_hashes) for n in e.nodes.values())
    def sources(g):
        return sorted((a.source_type.value, a.assertion, a.veracity_state.value) for a in g.attributions.values())
    if nodes(engine) != nodes(bridge.engine) or sources(guard) != sources(bridge.guard):
        raise ValueError("RETAINED_SNAPSHOT_REPLAY_MISMATCH")
    engine.validate_lineage_integrity()
    reports = []
    for node in engine.retrieve_active_context():
        if not node.concept.startswith("agent_tool:"):
            continue
        try:
            assertion = json.loads(node.assertion)
        except ValueError:
            continue
        report = {"concept": node.concept, "status": node.status.value,
                  "event_sha256": list(node.source_event_hashes)}
        if node.concept.startswith("agent_tool:read_text:"):
            report["path"] = assertion.get("path")
            report["content_sha256"] = digest(assertion.get("content", "").encode("utf-8"))
            report["source_text"] = "RECORDED_NOT_SENT"
        elif node.concept.startswith("agent_tool:run_tests:"):
            report["exit_code"] = assertion.get("exit_code")
            report["stdout_sha256"] = digest(assertion.get("stdout", "").encode("utf-8"))
        else:
            continue
        reports.append(report)
    return {"status": "RESTORED_LEDGER_BOUND_REPORTS", **ref,
            "source_type": "LEDGER_REPORT", "veracity": "REPORTED_UNVERIFIED",
            "action_authorization": "NONE", "model_use": "UNKNOWN",
            "report_count": len(reports), "reports": reports[:MAX_REPORTS],
            "coverage": "BOUNDED_REPORT_PROJECTION_NOT_FULL_EVIDENCE"}


def load_prior(comments, trigger, trigger_id, token):
    try:
        ref = nominate(comments, trigger, trigger_id)
        if ref is None:
            return {"status": "NO_PRIOR_EXECUTION_NOMINATED"}
        return restore_projection(ref, fetch_archive(ref, token))
    except (ValueError, RuntimeError, OSError, KeyError, TypeError, AttributeError, zipfile.BadZipFile):
        # Explicit coverage gap; never manufacture a memory or turn retrieval into authority.
        return {"status": "PRIOR_EXECUTION_UNAVAILABLE_OR_INVALID", "action_authorization": "NONE"}
