# Ario Proactive Main Audit v0.1

The proactive counterpart to PR #461 / #463. It runs every day at 03:17 UTC, on installation or change of its own module/workflow, and by workflow_dispatch. It reads the exact main Git tree, not only PR diffs, and invokes the existing v0.2 AST rules. No candidate code is executed. It scans its own implementation as well.

## Evidence and routing

- Every tracked .py path is inventoried; source blobs up to 128 KB are independently checked against their Git object IDs. Missing, oversized or unsupported sources are explicitly UNKNOWN in the JSON coverage log. Maximum 2,000 Python files and 4 MB tree inventory.
- The rules cover mutable defaults, repeated literal dict keys and return in finally. Findings are structural advisories, not proof of defects. Exact main commit, Git blob and line links accompany each finding.
- Code under implementation/ and scripts/ is eligible for publication, excluding recognizable test/fixture/example/benchmark paths. Other historical and research snapshot paths are scanned and reported but do not automatically generate issues. Deliberate test faults are not operational bugs.
- Inventory of existing issues and PRs includes open and closed records. One stable key per exact case-sensitive path and rule. A canonical bot issue wins; otherwise a unique exact path + rule phrase/code match in title/body is used, preferring open items. Ambiguous matches are reported without publication. No fuzzy/semantic routing or search of arbitrary historical discussion. A related item with no explicit path/rule may not be recognized.
- A new finding with no matching item creates an issue, not a PR. These rules require contextual judgment; automatic code changes would be unjustified. Existing related records receive a comment. Bot-authored evidence markers deduplicate unchanged relevant source lines and occurrence count, including line shifts. Reassessment adds a comment only when a fully scanned current file no longer exhibits the rule; UNKNOWN or missing path never clears it.
- At most three writes per run and 40 candidate routes, with bounded pagination. Deferred findings remain in the report and can be reconsidered on the next run. Concurrent workflow runs serialize; the main ref is checked before every write. External concurrent edits, deletion and network ambiguity are not atomic. A possible successful but unconfirmed mutation is not blindly retried.

## Boundaries

The publisher has issues:write, contents:read and pull-requests:read; it does not modify source, merge, approve or change governance. No API key or external model. Logs contain path/blob/rule metadata, hashes and locations, not source snippets or credentials. No production, signer, trust, live-memory or Planner changes. Broader semantic analysis, automatic patch PRs, project architecture/documentation audit and verified learning from review outcomes are outside this version.

Acceptance: deterministic fixture tests for full-tree scan, exact routing, ambiguity, deduplication, correction, budget and stale main. The first main run must disclose actual coverage and write receipts; do not manufacture an issue solely to demonstrate publication.
