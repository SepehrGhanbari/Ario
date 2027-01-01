# Adaption Reviewer Offline Boundary — Review Notes and Recovery Limits

**Scope:** PR #638, offline-only research adapter and safeguards.  
**Review candidate:** `8ec66477e9d97d3ae734baa7aabfddfa1d2056c5` (PR #638 head at this document revision).  
**Status:** synthetic CI verified; not production-ready; not approved for live provider use.

## 1. Verified behavior

- Provider transport is disabled unless an explicitly injected transport and `enabled=True` are supplied.
- The adapter validates the exact canonical request body, allowlisted model, packet digest/length and output ceiling immediately before transport.
- A durable exclusive send-intent marker prevents a second local send for the same review ID after restart.
- Ambiguous transport completion is not retried.
- Raw response evidence is committed locally with same-directory atomic no-overwrite semantics.
- Synthetic publication tests verify a readback digest and byte length.
- Budget reconciliation fails closed when provider usage, provider request ID, provider-reported cost, verified pricing or supported billable-unit fields are missing.
- Reconciled reservations count calculated spend; unknown reservations retain the full reserved amount.

## 2. Crash behavior and budget-lock recovery

The budget lock is a directory named `.budget-lock`. It is intentionally fail-closed: a contender waits for up to two seconds, then raises `BudgetHold("budget lock is busy; fail closed")`.

**Important limitation:** if a process terminates while holding this directory lock, the lock directory remains. There is currently no lease, owner PID, heartbeat, or automatic stale-lock reclamation. This avoids unsafe automatic lock stealing, but means a crash can leave budget operations blocked until an operator performs recovery.

SYN-34 deliberately terminates a subprocess immediately after creating the lock directory. The subsequent reservation attempt must fail closed and must not create a reservation. This is a demonstrated safety property and an operational availability limitation, not an automatic recovery feature.

### Manual recovery procedure

1. Stop all processes and scheduled jobs that could access this exact budget root. Do not remove the lock while any writer may still be active.
2. Make a read-only copy of the complete budget directory, including `.budget-lock`, all `*.json` records and any `*.tmp` files.
3. Independently establish that no process capable of using this budget root is still running. The current lock has no owner metadata, so its age alone is not proof that it is stale.
4. Inspect every reservation record. Any malformed or partial JSON record is an unresolved accounting event; preserve it and escalate for manual reconciliation rather than deleting it or treating it as zero.
5. Check provider-side usage/billing out of band if any send may have occurred. If cost cannot be proven, retain the reservation as unknown; do not release it.
6. Only after steps 1–5, rename `.budget-lock` to a timestamped quarantine name. Do not silently delete it. Restart one controlled offline process and verify it can acquire a fresh lock.
7. Record the operator, time, evidence copy, affected review IDs and the reason recovery was safe.

If those conditions cannot be established, leave the lock in place and keep the budget on HOLD.

### Reservation-file crash behavior

A process crash during initial reservation creation can leave a partial `<review_id>.json` file. The next ledger scan fails closed on malformed JSON. A crash during reconciliation may leave a temporary `*.tmp` file while the previous reservation record remains authoritative. Do not infer that a temporary file represents a committed reconciliation.

## 3. Additional hardening in this review

- Cost reconciliation now validates the supplied `PriceSnapshot` before calculating a cost. An invalid or unverified price yields `COST_UNKNOWN` and preserves the reservation.
- SYN-35 covers invalid pricing during reconciliation.
- The current candidate's regression and restore-security workflows are being rerun after these changes; do not treat earlier green runs on prior commits as validation of SYN-34/SYN-35.
- SYN-34 covers a process crash while the budget lock is held and confirms fail-closed behavior.

## 4. Remaining limitations

1. **At-most-once is local, not exactly-once remotely.** The durable marker prevents this adapter from issuing a second local attempt. It cannot prove whether a provider received or charged an ambiguous request.
2. **Live billing semantics are unverified.** Synthetic provider usage and price snapshots do not establish the provider's actual invoice calculation, hidden billable units, discounts, caching, taxes or account-level billing.
3. **Lock recovery is manual.** There is no safe automatic stale-lock recovery or lock-owner metadata yet.
4. **Crash durability is not a full filesystem/power-loss proof.** Tests cover subprocess termination, not sudden host power loss, storage-controller behavior or every filesystem.
5. **Remote evidence immutability depends on the Publisher implementation.** The interface verifies readback bytes but does not itself require conditional-create/object-lock semantics at the remote destination.
6. **No production integration exists.** No Planner, Agent, Workflow, memory, trust, signer or production authority is connected.
7. **No live Adaption/Qwen/DeepSeek calls have been made.** No credentials, account access, credits or paid inference are used by this work.
8. **Independent review is still pending.** Passing CI is not a substitute for an independent reviewer examining the current exact head.

## 5. Acceptance boundary

This work may be presented for independent code review as an offline research implementation. It must remain Draft and must not be merged, enabled against a live provider, or integrated into production until:
- current-head CI is green;
- an independent reviewer has inspected the exact head and the recovery limitations;
- any requested revisions are addressed and re-tested; and
- the repository owner separately authorizes merge and, later, any live-provider experiment.

**No merge or live-provider authorization is implied by this document.**
