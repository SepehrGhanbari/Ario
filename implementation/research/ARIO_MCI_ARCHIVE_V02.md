# ARIO-MCI archive v0.2 — offline compatibility, adoption, and original retrieval

**RESEARCH_ONLY / NOT_RUNTIME_INTEGRATED.** Extends v0.1 on the isolated PR #466 branch. Implements a bounded portion of Greptile's Apex proposal (review #7261966614). #451 and #460 remain independent and untouched. No access to personal archives or live Ario. No authority, real migration, or power-loss claim.

## Interfaces implemented

| Interface | Contract |
|---|---|
| FilePin / ImportPlan | Explicit absolute offline file paths, byte lengths, full SHA-256, ordered file selection and LF split policy. Caller retains the plan. |
| Repository.import_legacy(plan) | Deterministic bootstrap from empty pin; verifies full input length/hash; immutable original byte segments, opaque retained files and tail. Returns content-addressed receipt, not CURRENT. |
| verify_receipt(receipt_id) | Rechecks original segment order, full byte identity including unfinished suffix, opaque file identity and bounded sizes. |
| iter_legacy_pairs(receipt_id) | Reads retained envelopes without rewriting them; keeps old scope and record key, checks old prefix lengths/digests and matching final WORKFLOW_FINISHED. Unresolved and invalid rows are visible; no authenticity promotion. |
| initialize_current() | Explicit empty CURRENT creation; refuses reinitialization if adoption history exists. |
| prepare_adoption(expected_id, receipt_id) | Verify nominated complete import and extension of previous segment chain and retained file membership; publish immutable intent. |
| commit_adoption(expected_id, intent_id) | Cooperative lock; recheck expected CURRENT and exact intent, publish immutable adoption record, replace small pointer. |
| recover_adoption(expected_id, intent_id) | Read-only inspection of nominated intent and CURRENT; no automatic election, pointer change, execution, or lock removal. |
| ScanSession / page | Verify metadata once per session; retain at most one verified segment image; exact physical LF records, byte/record/segment budgets and explicit gap ranges. |
| DerivedIndex / lookup | Disposable temporary SQLite index over exact native event and workflow ID. Snapshot and parser version pinned; positive candidates rechecked against original bytes. Negative hints never authoritative. |
| search_original | Independent exact-event search over pinned originals, no derived summaries/index; SEARCHED_NO_MATCH only when declared scan completes without gaps, parse errors or exhausted record budget. |

## Publication and recovery

Artifacts: immutable, content-addressed, no-replace publication from synced temporary files using the existing v0.1 routine. Only CURRENT can be replaced, after the immutable adoption record is published. Adoption IDs (not merely head hashes) are compared. A candidate cannot omit or change a previously adopted retained original file. An incomplete native tail cannot become CURRENT through this prototype.

| Observed state | Recovery result | Mutation |
|---|---|---|
| CURRENT still equals expected old ID | PREPARED_NOT_ADOPTED | None |
| CURRENT equals the exact intended new ID and record verifies | ADOPTED | None |
| Missing, corrupt or different CURRENT / inconsistent candidate | RECOVERY_REQUIRED | None |

An explicit retry is possible with the same import plan or same prepared intent when CURRENT is still the expected old ID. A repeated committed intent is read via recover_adoption, not re-executed. A crash before publication can leave orphan blobs; they are not automatically adopted or removed. Stale expected IDs and forks are rejected.

## Deliberate finite limits

- Offline copy and explicit file pins only. No hostile concurrent writer guarantee. Hash/length validate the bytes read; metadata checks are not an independent authority.
- Import uses bounded buffers and literal LF only, no normalization; one oversized record or tail causes an explicit refusal with original input untouched. Malformed bytes and non-LF-terminated experience files within bounds are retained exactly. Experience files <=256 KiB, <=1000 files, <=16 MiB aggregate. Native segment <=16 MiB; catalog <=10,000 generations. No destructive repartition.
- Import receipt records plan hash and exact file identities; the caller retains the actual plan. Legacy prefix facts are checked in one additional ordered streaming pass, not via a serialized SHA-256 internal state. Full pair checking is the existing narrow prefix/finish binding semantics, not independent proof of execution. Legacy source scope is read unchanged, not recomputed from a moved path. No real legacy Experience consumer has been switched over.
- Bootstrap import restarts from the explicit empty pin on retry. A subsequent import can extend an adopted chain only if it preserves the exact segment prefix (e.g. aligned prior batches) and original file membership. General incremental/resumable import, split-tail extension and explicit fork-selection workflow remain future stages.
- Single cooperative publisher; local regular files, hard-link support and replace support required. Process-exception recovery tests only. Directory-entry durability under power loss and Windows native barriers, multi-writer exclusion across separate stores, independent rollback detection and partial native-ledger writes remain unproven. A crash may leave an adoption lock requiring explicit inspection.
- ScanSession retains a verified byte image; it represents that read, not continuous monitoring of the physical file. It does not prove every segment is still present after the session. Coverage is per scan. Index is disposable and derived; no cache is authority. A stale or corrupt positive candidate is rejected; an incomplete or tampered index cannot establish absence. Parser v1 accepts JSON native event objects, ignores physical blank lines, rejects unsupported or malformed records explicitly; no semantic full-text or causal inference claim.
- Index and original search default to <=100,000 processed records; lookup returns <=100 references. Budget exhaustion yields incomplete coverage. Query is exact event name and optional workflow ID. A result concerns only the nominated native source and declared parser/predicate, not the entire chat archive or truth of a report.
- Repeated manifest traversal during bootstrap is O(N^2) metadata work; v0.2 ScanSession avoids repeated catalog/segment reads for page traversal, but index candidate verification still rechecks pinned originals. Production-size performance, persistent indexes and catalog checkpoints are not yet benchmarked.

## New synthetic checks

Tests in tests/test_ario_mci_archive_v02.py: byte-preserving import including CRLF, opaque and incomplete tail, unchanged historical scopes and digest bindings, moved source, bad pin and oversized refusal, unresolved records, deterministic retry, partition policy, stale/fork/omitted-file rejection, adoption pointer fault before and after replacement, missing CURRENT, corrupt source before commit, four actual segment/manifest link-boundary faults, cached segment page traversal, record/byte limits and gap receipt, index rebuild/stale/partial/tampered candidate behavior, and direct search negative scope. No live model or private archive used.

Run from implementation:
    python -m pytest -q tests/test_ario_mci_archive_v01.py tests/test_ario_mci_archive_v02.py

Next: review exact-head test evidence; then bind imported retained decisions into an isolated Planner adapter with old scope and original source references, test missing report/finish and P0 report-to-decision binding. Leave the causal lab independent. Do not mistake this for a live migration or automatic activation.
