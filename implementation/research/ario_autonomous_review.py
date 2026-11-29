"""Bounded automatic advisory reviews. Never execute PR source or grant authority."""
from __future__ import annotations

import hashlib
import json
import os
import re
import ssl
import urllib.request
from pathlib import Path

import ario_repo_self_audit as audit
import pr_claim_audit as claims
from research import guard_v2_auto_advisory as auto
from research import guard_v2_pr_scope as guard
from research import guard_v2_review_graph as graph
from research import guard_v2_trusted_manual as manual
from research import guard_v2_live_log as live_log
from research import ario_review_source as source_review
from research import ario_free_claims as free_claims

MARKER = re.compile(r"<!-- ARIO-AUTONOMOUS-REVIEW-0.1 ([0-9a-f]{40}) ([0-9a-f]{64}) ([A-Z_,]+) -->")
BOT_ID = 41898282
MESSAGES = {
    "CI_FAILURE": ("Guard V2", "Linked regression metadata reports failure.", "Inspect the exact PR regression run and correct the failing tests."),
    "LOG_CHANGED": ("Guard V2", "Two samples of the bound CI log differ.", "Re-read the job log and resolve the discrepancy before relying on it."),
    "CLAIM_INVALID": ("Ario claim audit", "The explicit structured CI claim is malformed.", "Correct the ARIO-CI-CLAIM-V0.1 block using the existing claim schema."),
    "CLAIM_WRONG_HEAD": ("Ario claim audit", "The structured CI claim names a different head commit.", "Label the claim historical or update it to the current head with fresh evidence."),
    "CLAIM_COUNT_MISMATCH": ("Ario claim audit", "The structured passed-count claim differs from the sampled bound log.", "Reconcile the claimed passed count with the linked job log."),
}
MESSAGES.update({
    "FREE_CI_COUNT_DIFFERENCE": ("Ario ordinary claim audit", "A current-head text claim differs from the sampled regression count; the claimed suite may differ.", "Identify the suite and run or reconcile the count."),
    "FREE_DIFF_SCOPE_DIFFERENCE": ("Ario ordinary claim audit", "A standalone change-scope claim differs from the sampled file inventory under the reported path definitions.", "Clarify the claim scope or reconcile it with the actual changed paths."),
    "PY_MUTABLE_DEFAULT": ("Ario source audit", "A mutable default object may be shared between calls.", "Use None and allocate inside the function, unless sharing is explicitly intended."),
    "PY_DUPLICATE_DICT_KEY": ("Ario source audit", "A repeated literal dictionary key overwrites the preceding value.", "Remove the duplicate or make the intended overwrite explicit."),
    "PY_FINALLY_RETURN": ("Ario source audit", "A return in finally can suppress a pending exception or override a prior return.", "Move the return outside finally unless this behavior is intentionally required."),
})
ALL = frozenset(MESSAGES)


def findings(body, head, result):
    """Return evidence-backed findings and explicitly reassessed clear codes."""
    found, clear = set(), set()
    if result.get("ci_observation") == "OBSERVED_CI_FAILURE":
        found.add("CI_FAILURE")
    if result.get("disposition") == "REVIEWABLE_ONLY":
        clear.add("CI_FAILURE")
    log = result.get("log_observation") or {}
    if log.get("status") == "SAMPLED_LOG_BYTES_DIFFER":
        found.add("LOG_CHANGED")
    if log.get("status") == "SAMPLED_LOG_TEXT_CONSISTENT":
        clear.add("LOG_CHANGED")
    if claims.OPEN not in body and claims.CLOSE not in body:
        return found, clear  # absence is not correction
    try:
        claim = claims.read_claim(body)
    except claims.Invalid:
        found.add("CLAIM_INVALID")
        return found, clear
    clear.add("CLAIM_INVALID")
    if claim["head_sha"] != head:
        found.add("CLAIM_WRONG_HEAD")
        return found, clear
    clear.add("CLAIM_WRONG_HEAD")
    if (result.get("disposition") == "REVIEWABLE_ONLY"
            and log.get("status") == "SAMPLED_LOG_TEXT_CONSISTENT"
            and all(claim[k] == result.get(v) for k, v in (
                ("run_id", "ci_run_id"), ("run_attempt", "ci_run_attempt"),
                ("job_id", "ci_job_id")))
            and type(log.get("reported_passed")) is int):
        if claim["passed"] != log["reported_passed"]:
            found.add("CLAIM_COUNT_MISMATCH")
        else:
            clear.add("CLAIM_COUNT_MISMATCH")
    return found, clear


def claim_card(body, head, report):
    """Expose the existing structured count comparison, including unknowns."""
    card = {"schema": "ARIO-PR-CLAIM-CARD-0.1", "head": head,
            "scope": "STRUCTURED_PASSED_COUNT_ONLY",
            "status": "UNKNOWN", "claimed_passed": None, "observed_passed": None,
            "run_id": report.get("ci_run_id"), "job_id": report.get("ci_job_id"),
            "independent_evidence": False, "merge_authorized": False,
            "other_claims": "NOT_ASSESSED"}
    if claims.OPEN not in body and claims.CLOSE not in body:
        card["status"] = "NOT_DECLARED"
        return card
    try:
        claim = claims.read_claim(body)
    except claims.Invalid:
        card["status"] = "INVALID_STRUCTURED_CLAIM"
        return card
    card["claimed_passed"] = claim["passed"]
    if claim["head_sha"] != head:
        card["status"] = "WRONG_HEAD"
        return card
    found, clear = findings(body, head, report)
    if "CLAIM_COUNT_MISMATCH" in found or "CLAIM_COUNT_MISMATCH" in clear:
        card["observed_passed"] = report["log_observation"]["reported_passed"]
        card["status"] = ("CONTRADICTED_BY_SAMPLED_CI" if "CLAIM_COUNT_MISMATCH" in found
                          else "SUPPORTED_BY_SAMPLED_CI")
    return card


def review_state(reviews):
    """Only this bot's marked, submitted COMMENT reviews count; never user text."""
    latest = None
    for item in reviews:
        user = item.get("user") or {}
        body = item.get("body") or ""
        if (user.get("id") != BOT_ID or user.get("login") != "github-actions[bot]"
                or item.get("state") != "COMMENTED" or type(item.get("id")) is not int):
            continue
        match = MARKER.match(body)
        if not match or item.get("commit_id") != match[1]:
            continue
        codes = set(match[3].split(",")) if match[3] != "NONE" else set()
        if not codes <= ALL:
            continue
        record = (item["id"], match[1], match[2], codes)
        if latest is None or record[0] > latest[0]:
            latest = record
    return latest


def compose(identity, result, previous, found, clear):
    """Append corrections only on explicit reassessment; no comment for UNKNOWN alone."""
    head, digest = identity["head_sha"], identity["body_hash"]
    old = previous[3] if previous else set()
    corrected = (old & clear) - found
    pending = old - corrected - found
    # A changed head does not make a prior finding false. Re-report only newly
    # observed issues; preserve prior unresolved codes in the marker.
    active = found | pending
    repeated = previous and previous[1:3] == (head, digest) and active == old
    if repeated or not (found or corrected):
        return None
    codes = ",".join(sorted(active)) or "NONE"
    lines = [f"<!-- ARIO-AUTONOMOUS-REVIEW-0.1 {head} {digest} {codes} -->",
             "### Ario automated advisory review (v0.2)",
             "", f"Sampled head: `{head}`",
             f"Sampled base: `{identity['base_sha']}`",
             f"PR body SHA-256: `{digest}`",
             "Evidence: [workflow run](https://github.com/SepehrGhanbari/Ario/actions/runs/"
             + str(result["publisher_run_id"]) + ").",
             "", "This is a COMMENT, not approval, merge authority or proof."]
    if type(result.get("ci_job_id")) is int and type(result.get("ci_run_id")) is int:
        lines.append(f"Bound regression job: https://github.com/SepehrGhanbari/Ario/actions/runs/{result['ci_run_id']}/job/{result['ci_job_id']}.")
    if "CLAIM_COUNT_MISMATCH" in found:
        lines.append(f"Claimed passed: {result['claim_passed']}; sampled passed: {result['log_observation']['reported_passed']}.")
    for code in sorted(found):
        engine, reason, action = MESSAGES[code]
        lines.extend(["", f"**{engine} / {code}** — {reason}", f"Suggested action: {action}"])
    for item in result.get("free_claim_card", {}).get("claims", []):
        code = {"COUNT_DIFFERS_FROM_SAMPLED_CI": "FREE_CI_COUNT_DIFFERENCE",
                "DIFF_SCOPE_DIFFERS": "FREE_DIFF_SCOPE_DIFFERENCE"}.get(item["status"])
        if code in found:
            lines.append(f"PR body line {item[\"line\"]}: {item[\"kind\"]}; claimed={item[\"claimed\"]}; observed={item[\"observed\"]}.")
    for item in result.get("source_findings", []):
        if item["code"] in found:
            path, line = item["path"], item["line"]
            lines.append(f"Source {item['code']}: [{path}:{line}](https://github.com/SepehrGhanbari/Ario/blob/{head}/{path}#L{line}) (blob `{item['blob']}`).")
    for code in sorted(corrected):
        lines.extend(["", f"**Reassessment: {code}** — current sampled evidence no longer supports this finding. Prior review retained."])
    for code in sorted(pending):
        lines.extend(["", f"Prior {code}: not reassessed conclusively; not a new finding."])
    return "\n".join(lines)


class ReviewAPI:
    """Only GET reviews and POST a COMMENT review for one pinned PR."""
    def __init__(self, token, number):
        if not token or type(number) is not int or not 0 < number <= 2147483647:
            raise ValueError("invalid publisher target")
        self.token = token
        self.url = audit.API + "/pulls/" + str(number) + "/reviews"
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), audit._NoRedirect(),
            urllib.request.HTTPSHandler(context=ssl.create_default_context()))

    def request(self, method, suffix="", payload=None):
        req = urllib.request.Request(
            self.url + suffix, method=method,
            data=None if payload is None else json.dumps(payload).encode(),
            headers={"Authorization": "Bearer " + self.token,
                     "User-Agent": "Ario-autonomous-advisory",
                     "Accept": "application/vnd.github+json",
                     "Content-Type": "application/json",
                     "X-GitHub-Api-Version": "2022-11-28"})
        with self.opener.open(req, timeout=15) as response:
            raw = response.read(guard.MAX_BYTES + 1)
            if len(raw) > guard.MAX_BYTES:
                raise ValueError("response cap")
            return guard.strict_json(raw), audit._link_has_next(response.headers.get_all("Link", []))

    def list(self):
        rows = []
        for page in range(1, 11):
            result, more = self.request("GET", f"?per_page=100&page={page}")
            if not isinstance(result, list) or any(not isinstance(x, dict) for x in result):
                raise ValueError("invalid reviews")
            rows.extend(result)
            if not more:
                return rows
        raise ValueError("review coverage incomplete")

    def publish(self, head, body):
        if not manual.SHA.fullmatch(head) or not body.startswith("<!-- ARIO-AUTONOMOUS-REVIEW-0.1 "):
            raise ValueError("invalid review")
        result, _ = self.request("POST", payload={"event": "COMMENT", "commit_id": head, "body": body})
        if (not isinstance(result, dict) or result.get("state") != "COMMENTED"
                or result.get("commit_id") != head or type(result.get("id")) is not int):
            raise ValueError("publication not confirmed")
        return result["id"]


def run(event, kind, source, run_id, rest, graphql, logs, writer_factory, source_factory=None):
    number, pr_id, head = auto.event_target(event, kind)
    repository = rest.get_json(manual.REPO_URL)
    url = audit.API + "/pulls/" + str(number)
    pr = rest.get_json(url)
    before = manual._pr_identity(repository, pr, number, head)
    if (before["repository_id"] != auto.REPOSITORY_ID
            or (pr_id is not None and before["pr_id"] != pr_id)
            or before["base_sha"] != source or before["draft"]):
        return {"status": "SKIPPED_TARGET_NOT_READY"}
    if type(run_id) is not int or run_id <= 0:
        raise ValueError("invalid run ID")
    report = auto.assess(event, kind, source, rest=rest, graphql=graphql, log_reader=logs)
    report["publisher_run_id"] = run_id
    found, clear = findings(pr.get("body") or "", head, report)
    card = claim_card(pr.get("body") or "", head, report)
    if "CLAIM_COUNT_MISMATCH" in found:
        report["claim_passed"] = claims.read_claim(pr.get("body") or "")["passed"]
    inventory = {"status": "UNKNOWN", "count": None, "paths": []}
    if source_factory is not None:
        reader = source_factory(number)
        inventory = free_claims.changed_inventory(reader, pr.get("changed_files"))
        scanned = source_review.scan(reader, pr.get("changed_files"))
        report["source_status"] = scanned["status"]
        report["source_coverage"] = source_review.coverage("PR_ADDED_LINES", head, scanned,
            base=before["base_sha"], expected_files=pr.get("changed_files"))
        if scanned["status"] == "COMPLETE_SAMPLED_SCOPE":
            report["source_findings"] = scanned["findings"]
            source_codes = {item["code"] for item in scanned["findings"]}
            found |= source_codes
            clear |= source_review.CODES - source_codes
    ordinary = free_claims.evaluate(pr.get("body") or "", head, report, inventory)
    report["free_claim_card"] = ordinary
    for code, bad, good, kinds in (
        ("FREE_CI_COUNT_DIFFERENCE", "COUNT_DIFFERS_FROM_SAMPLED_CI", "CONSISTENT_WITH_SAMPLED_CI", {"PASSED_COUNT"}),
        ("FREE_DIFF_SCOPE_DIFFERENCE", "DIFF_SCOPE_DIFFERS", "CONSISTENT_WITH_SAMPLED_DIFF", {"CHANGED_FILE_COUNT", "NO_CORE_PATH_CHANGE", "DOCUMENTATION_ONLY"})):
        states = [x["status"] for x in ordinary["claims"] if x["kind"] in kinds]
        if bad in states:
            found.add(code)
        elif states and all(x == good for x in states) and ordinary["extraction"] == "BOUNDED_PATTERNS_ONLY":
            clear.add(code)
    writer = writer_factory(number)
    previous = review_state(writer.list())
    message = compose(before, report, previous, found, clear)
    final_pr = rest.get_json(url)
    if (manual._pr_identity(repository, final_pr, number, head) != before
            or final_pr.get("changed_files") != pr.get("changed_files")):
        return {"status": "STALE_SAMPLE_NOT_PUBLISHED"}
    if message is None:
        return {"status": "NO_NEW_ACTIONABLE_REVIEW", "guard_reason": report["reason"], "source_status": report.get("source_status", "NOT_RUN"),
                "source_coverage": report.get("source_coverage"), "claim_card": card, "free_claim_card": ordinary}
    # The API binds the review to the reviewed commit; no atomic base/body CAS.
    review_id = writer.publish(head, message)
    return {"status": "COMMENT_PUBLISHED", "review_id": review_id,
            "head": head, "findings": sorted(found), "guard_reason": report["reason"],
            "source_coverage": report.get("source_coverage"), "claim_card": card, "free_claim_card": ordinary}


def main():
    try:
        with Path(os.environ["GITHUB_EVENT_PATH"]).open("rb") as f:
            raw = f.read(guard.MAX_BYTES + 1)
        if len(raw) > guard.MAX_BYTES:
            raise ValueError("event cap")
        token = os.environ["ARIO_REVIEW_TOKEN"]
        outcome = run(guard.strict_json(raw), os.environ["GITHUB_EVENT_NAME"],
                      os.environ["ARIO_SOURCE_SHA"], int(os.environ["GITHUB_RUN_ID"]),
                      audit.GitHubReadOnly(token), graph.ReadOnlyGraphQL(token),
                      live_log.LogReader(token), lambda number: ReviewAPI(token, number),
                      lambda number: source_review.SourceReader(token, number))
        print(json.dumps(outcome, sort_keys=True))
        return 0
    except Exception as exc:
        # Never print provider/user text or credentials; no blind POST retry.
        print(json.dumps({"status": "UNCONFIRMED", "error_type": type(exc).__name__}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
