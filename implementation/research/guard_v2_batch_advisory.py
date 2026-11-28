"""Bounded, read-only inventory and per-PR Guard V2 advisory; never merge authority."""
from __future__ import annotations

import http.client
import json
import os
import time
import urllib.error
import urllib.request
from collections import Counter

from research import guard_v2_auto_advisory as auto

audit, graph, guard, manual = auto.audit, auto.graph, auto.guard, auto.manual
SCHEMA = "ARIO-GUARD-V2-BATCH-0.2"
MAX_PRS = 200
PAGE_SIZE = 100
MAX_PAGES = 3
BUDGET_SECONDS = 480
FLAGS = ("merge_authorized", "check_publish_authorized", "formal_review_approval",
         "trust_activated")
QUERY = """query ArioOpenPRInventory($owner:String!,$repo:String!,$cursor:String) {
  repository(owner:$owner,name:$repo) {
    fullDatabaseId
    ref(qualifiedName:"refs/heads/main") { target { oid } }
    pullRequests(states:[OPEN],first:100,after:$cursor,
                 orderBy:{field:CREATED_AT,direction:ASC}) {
      totalCount pageInfo { hasNextPage endCursor }
      nodes { fullDatabaseId number headRefOid baseRefOid baseRefName isDraft state }
    }
  }
}"""


class InventoryUnknown(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise InventoryUnknown(reason)


class Budget:
    def __init__(self, seconds=BUDGET_SECONDS, clock=time.monotonic):
        self.clock = clock
        self.end = clock() + seconds
        self.exhausted = False

    def check(self):
        if self.clock() >= self.end:
            self.exhausted = True
            raise InventoryUnknown("BATCH_BUDGET_EXHAUSTED")


class InventoryReader:
    """One fixed GraphQL query, no arbitrary URL, mutation or PR text."""
    def __init__(self, token, budget):
        self.transport = graph.ReadOnlyGraphQL(token)
        self.token = token
        self.budget = budget

    def get_page(self, cursor):
        self.budget.check()
        require(cursor is None or (type(cursor) is str and 0 < len(cursor) <= 1024),
                "INVALID_INVENTORY_CURSOR")
        payload = json.dumps({"query": QUERY, "variables": {
            "owner": graph.OWNER, "repo": graph.REPO, "cursor": cursor}}).encode("utf-8")
        req = urllib.request.Request(graph.API, data=payload, method="POST", headers={
            "Authorization": "Bearer " + self.token, "Content-Type": "application/json",
            "Accept": "application/json", "User-Agent": "Ario-Guard-Batch-ReadOnly"})
        with self.transport._opener.open(req, timeout=12) as response:
            require(response.status == 200, "INVENTORY_HTTP_NOT_200")
            raw = response.read(graph.MAX_RESPONSE_BYTES + 1)
        self.budget.check()
        require(len(raw) <= graph.MAX_RESPONSE_BYTES, "INVENTORY_RESPONSE_TOO_LARGE")
        return guard.strict_json(raw)


def inventory(reader, source_sha):
    require(type(source_sha) is str and manual.SHA.fullmatch(source_sha), "INVALID_SOURCE_SHA")
    cursor, total = None, None
    rows, ids, numbers, cursors = [], set(), set(), set()
    for _ in range(MAX_PAGES):
        page = reader.get_page(cursor)
        require(isinstance(page, dict) and not page.get("errors"), "INVENTORY_GRAPHQL_ERROR")
        repo = page["data"]["repository"]
        require(graph._int_id(repo["fullDatabaseId"]) == auto.REPOSITORY_ID,
                "WRONG_REPOSITORY")
        require(repo["ref"]["target"]["oid"] == source_sha, "MAIN_CHANGED")
        conn = repo["pullRequests"]
        count = conn["totalCount"]
        require(type(count) is int and 0 <= count <= MAX_PRS, "INVENTORY_LIMIT_OR_INVALID_COUNT")
        require(total is None or total == count, "INVENTORY_COUNT_CHANGED")
        total = count
        nodes = conn["nodes"]
        require(isinstance(nodes, list) and len(nodes) <= PAGE_SIZE, "INVALID_INVENTORY_PAGE")
        for node in nodes:
            require(isinstance(node, dict), "INVALID_OR_DUPLICATE_PR")
            pr_id, number = graph._int_id(node["fullDatabaseId"]), node["number"]
            head, base = node["headRefOid"], node["baseRefOid"]
            require(type(number) is int and 0 < number <= 2147483647
                    and pr_id not in ids and number not in numbers
                    and type(head) is str and manual.SHA.fullmatch(head)
                    and type(base) is str and manual.SHA.fullmatch(base)
                    and type(node["baseRefName"]) is str
                    and bool(node["baseRefName"])
                    and type(node["isDraft"]) is bool and node["state"] == "OPEN",
                    "INVALID_OR_DUPLICATE_PR")
            ids.add(pr_id)
            numbers.add(number)
            rows.append({"pr_id": pr_id, "pr_number": number, "head_sha": head,
                         "base_sha": base, "base_ref_name": node["baseRefName"],
                         "base_scope": "MAIN" if node["baseRefName"] == "main"
                         else "OTHER_BRANCH", "draft": node["isDraft"]})
        require(len(rows) <= total, "INVENTORY_COUNT_MISMATCH")
        info = conn["pageInfo"]
        require(type(info["hasNextPage"]) is bool, "INVALID_INVENTORY_PAGE_INFO")
        if not info["hasNextPage"]:
            require(len(rows) == total, "INCOMPLETE_INVENTORY")
            return sorted(rows, key=lambda r: r["pr_number"])
        nxt = info["endCursor"]
        require(type(nxt) is str and 0 < len(nxt) <= 1024 and nxt not in cursors
                and bool(nodes) and len(rows) < total, "INVALID_OR_REPEATED_INVENTORY_CURSOR")
        cursors.add(nxt)
        cursor = nxt
    raise InventoryUnknown("INVENTORY_PAGE_LIMIT")


class PinnedRest:
    def __init__(self, source, pin, budget):
        self.source, self.pin, self.budget = source, pin, budget

    def get_json(self, url):
        self.budget.check()
        data = self.source.get_json(url)
        self.budget.check()
        if url == audit.API + "/pulls/" + str(self.pin["pr_number"]):
            require(isinstance(data, dict) and type(data.get("id")) is int
                    and data["id"] == self.pin["pr_id"], "INVENTORY_PR_ID_CHANGED")
        return data


class BudgetGraph:
    def __init__(self, source, budget):
        self.source, self.budget = source, budget

    def get_page(self, kind, number, cursor):
        self.budget.check()
        data = self.source.get_page(kind, number, cursor)
        self.budget.check()
        return data


def hold(row, reason, category, method="INVENTORY_ONLY"):
    return {**row, "disposition": "HOLD", "reason": reason, "category": category,
            "method": method, "status": "UNKNOWN", **dict.fromkeys(FLAGS, False)}


def classify(row, source_sha, rest, graphql, budget):
    if row["draft"]:
        return hold(row, "DRAFT", "DRAFT")
    if row["base_scope"] != "MAIN":
        return hold(row, "NON_MAIN_TARGET", "STACKED_OR_OTHER_BASE")
    if row["base_sha"] != source_sha:
        return hold(row, "BASE_REF_SHA_MISMATCH", "BASE_REF_SHA_MISMATCH")
    try:
        budget.check()
    except InventoryUnknown:
        return hold(row, "BATCH_BUDGET_EXHAUSTED", "EVIDENCE_UNKNOWN", "NOT_ASSESSED")
    event = {"repository": {"id": auto.REPOSITORY_ID, "full_name": audit.REPOSITORY},
             "inputs": {"pr_number": str(row["pr_number"]),
                        "expected_head_sha": row["head_sha"]}}
    result = auto.assess(event, "workflow_dispatch", source_sha,
                         rest=PinnedRest(rest, row, budget),
                         graphql=BudgetGraph(graphql, budget))
    if budget.exhausted:
        return hold(row, "BATCH_BUDGET_EXHAUSTED", "EVIDENCE_UNKNOWN", "NOT_ASSESSED")
    if (result.get("pr_number") != row["pr_number"] or result.get("head_sha") != row["head_sha"]
            or result.get("source_sha") != source_sha or result.get("status") != "UNKNOWN"
            or any(result.get(f) is not False for f in FLAGS)):
        return hold(row, "UNEXPECTED_ENGINE_RESULT", "EVIDENCE_UNKNOWN", "GUARD_ATTEMPTED")
    reason = result.get("reason")
    if (result.get("disposition") == "REVIEWABLE_ONLY"
            and reason == "SAMPLED_PR_EVIDENCE_CONSISTENT"
            and result.get("base_sha") == source_sha):
        return {**row, **result, "category": "REVIEWABLE_ONLY", "method": "GUARD_SAMPLED"}
    if result.get("disposition") != "HOLD":
        return hold(row, "UNEXPECTED_ENGINE_RESULT", "EVIDENCE_UNKNOWN", "GUARD_ATTEMPTED")
    if reason in {"UNRESOLVED_REVIEW_THREAD", "CHANGES_REQUESTED_OBSERVED"}:
        category = "REVIEW_BLOCKER"
    elif reason == "LINKED_PR_CI_NOT_CONFIRMED":
        diagnostic = result.get("ci_observation")
        if diagnostic in ("OBSERVED_CI_FAILURE", "OBSERVED_CI_PENDING", "OBSERVED_CI_NON_SUCCESS"):
            return hold(row, diagnostic, "CI_BLOCKER", "GUARD_ATTEMPTED")
        return hold(row, "CI_EVIDENCE_UNAVAILABLE_OR_UNCONFIRMED",
                    "EVIDENCE_UNKNOWN", "GUARD_ATTEMPTED")
    elif reason in {"PR_NOT_READY_OR_BASE_CHANGED", "GRAPH_PR_NOT_READY"}:
        category = "READINESS_OR_BASE"
    else:
        category = "EVIDENCE_UNKNOWN"
    safe_reason = reason if type(reason) is str and reason in auto.REASONS else "INCOMPLETE_OR_INVALID_OBSERVATION"
    return hold(row, safe_reason, category, "GUARD_ATTEMPTED")


READ_ERRORS = (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError,
               audit.ReadUnknown, graph.ReviewGraphUnknown, http.client.HTTPException,
               OverflowError, RecursionError)


INVENTORY_REASONS = frozenset({
    "INVALID_SOURCE_SHA", "INVALID_INVENTORY_CURSOR", "INVENTORY_HTTP_NOT_200",
    "INVENTORY_RESPONSE_TOO_LARGE", "INVENTORY_GRAPHQL_ERROR",
    "WRONG_REPOSITORY", "MAIN_CHANGED", "INVENTORY_LIMIT_OR_INVALID_COUNT",
    "INVENTORY_COUNT_CHANGED", "INVALID_INVENTORY_PAGE", "INVALID_OR_DUPLICATE_PR",
    "INVENTORY_COUNT_MISMATCH", "INVALID_INVENTORY_PAGE_INFO", "INCOMPLETE_INVENTORY",
    "INVALID_OR_REPEATED_INVENTORY_CURSOR", "INVENTORY_PAGE_LIMIT",
    "BATCH_BUDGET_EXHAUSTED",
})


def inventory_reason(exc):
    if isinstance(exc, InventoryUnknown) and str(exc) in INVENTORY_REASONS:
        return str(exc)
    if isinstance(exc, urllib.error.HTTPError):
        if exc.code == 429:
            return "RATE_LIMITED"
        if exc.code == 403:
            return "ACCESS_DENIED_OR_RATE_LIMITED"
        return "INVENTORY_HTTP_ERROR"
    if isinstance(exc, (http.client.HTTPException, OSError)):
        return "READ_INTERRUPTED"
    return "INVALID_OR_UNAVAILABLE_INVENTORY"


def scan(source_sha, *, reader, rest, graphql, budget):
    report = {"schema": SCHEMA, "source_sha": source_sha,
              "coverage": "UNKNOWN", "coverage_reason": "INITIAL_INVENTORY_UNAVAILABLE",
              "freshness": "POINT_IN_TIME_ONLY", "atomic_attestation": "NOT_ESTABLISHED",
              "head_ancestry": "NOT_ASSESSED",
              "status": "UNKNOWN", **dict.fromkeys(FLAGS, False), "rows": []}
    try:
        initial = inventory(reader, source_sha)
    except READ_ERRORS as exc:
        report["coverage_reason"] = inventory_reason(exc)
        return report
    for row in initial:
        try:
            report["rows"].append(classify(row, source_sha, rest, graphql, budget))
        except READ_ERRORS:
            report["rows"].append(hold(row, "ROW_OBSERVATION_UNAVAILABLE",
                                       "EVIDENCE_UNKNOWN", "GUARD_ATTEMPTED"))
    final_reason = "INVENTORY_CHANGED"
    try:
        final = inventory(reader, source_sha)
        stable = initial == final
        budget.check()
    except READ_ERRORS as exc:
        stable = False
        final_reason = inventory_reason(exc)
    if stable and not budget.exhausted and all(r["method"] != "NOT_ASSESSED" for r in report["rows"]):
        report.update(coverage="ALL_LISTED_CLASSIFIED", coverage_reason="TWO_INVENTORIES_MATCH")
    else:
        report["coverage_reason"] = (
            "BATCH_BUDGET_EXHAUSTED" if budget.exhausted else final_reason
        )
        for r in report["rows"]:
            if r["disposition"] == "REVIEWABLE_ONLY":
                r.update(observed_disposition="REVIEWABLE_ONLY", disposition="HOLD",
                         reason="BATCH_COVERAGE_UNCONFIRMED", category="EVIDENCE_UNKNOWN")
    report["counts"] = dict(sorted(Counter(r["category"] for r in report["rows"]).items()))
    report["listed_count"] = len(initial)
    return report


def render(report):
    lines = ["# Guard V2 open PR inventory (advisory only)",
             "", "Coverage: " + report["coverage"], "Reason: " + report["coverage_reason"],
             "", "Workflow success means the inventory report completed, not approval.",
             "Inventory-only HOLD rows were not deeply assessed. Results are point-in-time.",
             "Base-ref SHA equality does not prove head ancestry. Head ancestry is not assessed.",
             "The eight-minute budget is cooperative, not a hard I/O deadline.",
             "No merge, check publication, formal approval or trust authority.",
             "", "| PR | Disposition | Category | Reason | Method | Exact head |",
             "|---|---|---|---|---|---|"]
    for r in report["rows"]:
        number = r["pr_number"]
        lines.append(f"| [#{number}](https://github.com/SepehrGhanbari/Ario/pull/{number}) | "
                     f"{r['disposition']} | {r['category']} | {r['reason']} | {r['method']} | "
                     f"\x60{r['head_sha']}\x60 |")
    lines.extend(["", "Category totals: " + json.dumps(report.get("counts", {}), sort_keys=True),
                  "", "~~~json", json.dumps(report, sort_keys=True, ensure_ascii=True), "~~~"])
    return "\n".join(lines)


def main():
    token = os.environ["ARIO_TRUSTED_READ_TOKEN"]
    source = os.environ["ARIO_SOURCE_SHA"]
    budget = Budget()
    report = scan(source, reader=InventoryReader(token, budget),
                  rest=audit.GitHubReadOnly(token), graphql=graph.ReadOnlyGraphQL(token),
                  budget=budget)
    print(render(report))
    return 0 if report["coverage"] == "ALL_LISTED_CLASSIFIED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
