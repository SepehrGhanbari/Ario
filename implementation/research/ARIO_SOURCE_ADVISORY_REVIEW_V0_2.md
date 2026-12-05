# Ario source advisory review v0.2

Continuation of merged #461. The same existing main-sourced workflow and COMMENT publisher now sample the GitHub PR changed-file list, fetch exact Git blob IDs for changed Python files, independently verify Git blob hashes, validate unified-diff hunk counts and added/context lines against the blob, and parse Python AST without importing or executing the target code. Re-sample the file list and PR identity before publication. No new permissions, dependencies, keys, paid APIs or workflows.

Rules are intentionally narrow and advisory:
- mutable literal/comprehension defaults (shared state across calls);
- repeated literal dictionary keys (later value overwrites earlier);
- return in finally (possible suppression of pending exceptions or override of prior return).

Only AST finding nodes intersecting added lines are reported; no claim that all pre-existing or newly induced defects are detected. Every finding includes exact sampled head, safe file path, line and blob SHA, no raw source snippet. Corrections append a new review only after complete reassessment of this bounded added-line scope. Prior findings remain visible. UNKNOWN or missing coverage alone does not create or clear a finding.

Limits: at most 100 changed files, 12 changed Python files, 128 KB per source, 30 findings, one bounded API page. Truncated patch, unsupported paths/encoding/syntax, missing blob, oversized response, stale identity or different file-list samples yield UNKNOWN. Existing CI/claim checks continue on source UNKNOWN. No semantic or model-based review, no inline review threads, no independent custody or atomic base/head readback. Fork blob availability may vary. Python AST grammar is runner 3.13; unsupported syntax is UNKNOWN, not a defect. These are specific structural patterns, not proof that code is incorrect. No approval, merge or trust authority. No changes to live memory or Planner.

Validation: focused AST/transport fixture controls and existing CI. Live probe should introduce all three patterns in one disposable Python file, verify the automated linked findings, fix the file and verify append-only reassessment, then close without merging. GENESIS=NO_GO; TRUST_ACTIVATION=NO_GO; PRODUCTION=NO_GO.
