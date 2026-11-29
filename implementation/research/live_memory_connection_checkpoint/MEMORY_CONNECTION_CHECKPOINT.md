# Ario memory / Planner integration checkpoint — 2026-11-29

**Classification:** DRAFT / RESEARCH_ONLY / NOT MERGED / NOT A RELEASE.

This checkpoint records the work recovered from the “اتصال حافظه آریو” continuation and the adjacent P0 integration work. It is deliberately not a production activation or a claim that every local package has already been integrated into the repository runtime.

## 1. GitHub consolidation

- PR #450, “Integrate locally exercised Ario Live Memory v0.7 runtime adapter”, had six changed files.
- All six files were copied into the branch of PR #451, including the v0.7/v0.9 launchers, README, and runtime/planner-report tests.
- PR #451 remains the single primary integration PR and is kept in Draft while the rest of the local work is reconciled.
- Existing merged Planner groundwork #447–#449 is reused; it is not duplicated.
- No change was merged into main.

## 2. Local runtime progression recovered

The local source packages cover the progression below. Their original source files, tests, and per-version README/test logs are preserved in the checksum-pinned source bundle.

| Version | Work recorded | Local package evidence |
|---|---|---|
| v0.10 | Planner Thought Lineage bridge using the original v0.1.4 engine | 104 adapter tests; five original engine test scripts |
| v0.11 | Predecision lineage context bound to exact native recalled outcomes | 8 focused tests |
| v0.12–v0.12.2 | Self-assessment flow and generation corrections | Per-version regression logs |
| v0.13 | Assessment memory and retained assessment reports | Per-version test log |
| v0.14 | Retrospective critique of scope-matched prior assessments | 10 tests |
| v0.15 / v0.15.1 | Grounded initiative, exact source binding, and STOP handling | 10 tests; then 22 tests including prior coverage |
| v0.16 | Active validator fixes and copied-template rejection | 10 new tests; 22 prior tests |
| v0.17 / v0.17.1 | Bounded independent discovery and boundary/STOP corrections | 15 tests; then 7 focused tests |
| v0.18 | Unified chat route for Planner, critique, initiative, and discovery | 13 focused tests |
| v0.18.1 | Explicit active/shadow argument forwarding fix | 18/18 tests |
| v0.18.2 | Historical projection/quote compatibility and native request enrichment | 22/22 tests |

These are separate package/build-environment results, not one cumulative full-stack run. Mocked transports and fixtures are used in several suites. They do not establish semantic learning, independent truth, verified benefit, or complete Windows/Ollama acceptance.

## 3. Thought Lineage and memory transport

The original ThoughtLineageEngine v0.1.4 source, pipeline, adapters, validators, and available tests were collected read-only. The source manifest explicitly excluded private thought JSONL data, conversation archives, working-memory data, identity files, credentials, signing keys, and TPM material.

The v0.18.2 compatibility adapter reconstructs complete, hash-checked historical projections from bounded fragments and preserves the distinction between historical reports and current instructions. The separate wire-audit script can inspect the actual loopback request and report what was transported; it does not prove that the model attended to the context or changed its decision.

## 4. P0 Live Intake and Decision Feedback

### Live Intake
The local bridge wraps the existing V3/V18.2 chat hook and mirrors up to two validated native records from ChatMemory and PlannerMemory into the P0 observation worker. The packaging record reports five bridge tests plus one real-class fixture test passing. The latest capture reports two turns and two Planner reports, with authority=NONE. This is observation only; no action or authority is created.

### Decision Feedback
The bridge is limited to an explicit /planner-run GOAL. It matches exact native outcome IDs, scope, decision, paths, condition digest, ledger prefix, and status; records a separate local decision_review; and enriches the existing native request. The packaging record reports 13/13 tests passing (eight focused additions plus five original intake tests).

P0_FINAL_DECISION_TRANSPORT_OPENED proves only that the enriched request reached the local HTTP transport. It does not prove that the model attended to the field or changed its final choice. The bridge does not mint evidence receipts or consent, claim causality, execute actions, or override native choice/validation rules.

### Latest unresolved live result
The latest /planner-run diagnostic matched two historical workflows, classified the observed conditions as changed, and matched the retained ledger prefix/finish. However, the final report was not bound, no bounded lineage match was produced, and Ollama timed out. No decision-reviews directory was created. The full live feedback loop therefore remains UNVERIFIED / UNRESOLVED.

## 5. P0 integrated research checkpoint

A local commit exists:

- Commit: 08761f9b25014a077e1e50624b6ccf6cef60e76a
- Branch: research/p0-four-track-integration-20261129
- Parent: caf4756522a07e704cf022f88295c13a06177d9f

The local commit log reports 79 files and 17,779 insertions. The cumulative patch from its parent contains 88 paths because it includes earlier local changes as well. It preserves the four-track P0 pilot and independent-memory-recovery v0.1–v0.3 research.

The local package reports 103 selected regression tests plus five new integration tests passing. It is not a full repository test run and had no hosted CI. The work remains RESEARCH_ONLY: no production authority, no independently administered custodian, no external floor, no trust activation, and no proven independent custody.

The parent is older than current main; the cumulative patch must be reconciled against current repository state before applying. Do not apply it blindly.

## 6. F6 independent-verifier lab

The corrected F6 v0.1 lab remains RESEARCH_ONLY / F6_HOLD. Its recorded run reports 12 cases: eight rejected, one independence-not-established, and three protocol accepts. The same-administrator snapshot-restore falsifier remains. independenceCustody=NOT_ESTABLISHED; no independent operator or production trust is established.

## 7. Full-archive design requirement

The Planner must be able to inspect the **complete original archive** as an explicit source, not only a narrow retrieved summary or preselected memory subset. It must be able to choose a fresh, independent re-derivation from original records, bypassing previously derived summaries while preserving append-only history. Coverage gaps, unreadable/unindexed files, provenance, and “not searched” must remain visible.

This is a design requirement carried forward, not an implemented feature in this checkpoint.

## 8. Privacy and scope

No conversation archives, CONVERSATION_FULL.txt, ARIO_ARCHIVE_V15_3.jsonl, private journals, local P0 observation captures, credentials, live signing keys, or TPM material are part of this PR. The separately packaged signing-authority artifacts are excluded. Do not upload live local captures.

## 9. Remaining work before review

1. Import the checksum-pinned local source patches into the PR branch as normal source files, preserving the versioned sidecar structure.
2. Reconcile the P0 cumulative patch against the current main tree and inspect all path overlaps.
3. Run the relevant version-local suites and exact-head CI on the resulting branch.
4. Resolve the live P0 report-binding / timeout gap without repeating already successful cross-process Planner acceptance trials.
5. Complete the archive-access and independent re-derivation design.
6. Only after the above, move the PR out of Draft and request review.
