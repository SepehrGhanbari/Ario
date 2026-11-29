# Ario autonomous advisory review v0.1

Extends #454 and #456 without changing either engine, any existing workflow or
merge gate. The main-sourced automatic observer reuses Guard V2 and its live
repository self-audit/log observations; the claim-audit branch uses the existing
structured PR claim parser. It posts only actionable findings as GitHub COMMENT
reviews, bound to exact sampled PR/head/base/body. Unstructured prose and code
semantics are not reviewed by this version.

Triggers: PR opened/edited/reopened/synchronized/ready, completed Implementation
Regression, and manual dispatch with exact PR number/head. Review events are
intentionally excluded to avoid a feedback loop. Draft/non-main/stale targets
are skipped. Per-PR workflow concurrency serializes publication; GitHub may
replace a pending run, so manual dispatch is the recovery path.

Findings: observed linked CI failure (not missing evidence), changing bound log,
malformed explicit structured claim, wrong-head claim, and mismatch between a
claim's passed count and a sampled log with exact run/attempt/job binding.
Absence or UNKNOWN alone is silent. Same-head/body repeated finding state is
deduplicated against bot-authored COMMENT reviews. A correction is a new
review, only on explicit reassessment; prior reviews are never modified/deleted.
Unreassessed prior findings stay unresolved, not asserted as new observations.
The bot marker and GitHub review history are public advisory records, not
independent custody or a tamper-proof ledger. GitHub can mutate/delete records;
POST response loss is not retried blindly. A race after the final read remains
possible; commit_id binds the comment to the observed head, not atomic base/body.

The only added write capability is pull-requests:write in this new workflow
(the GitHub token's native scope is broader than the fixed COMMENT endpoint).
Only pinned main code executes, no PR code, artifact, dependencies or raw
PR content in generated comment. No API key, new paid service, signer,
required check, merge approval, memory mutation or governance authority.
Publication provenance is github-actions[bot], not an independent reviewer.
GENESIS=NO_GO; TRUST_ACTIVATION=NO_GO; PRODUCTION=NO_GO.

Validation: run pytest on implementation/tests/test_ario_autonomous_review.py
and the existing regression workflow. After normal integration, dispatch on
an eligible disposable PR with a deliberately malformed structured claim,
observe a real COMMENT review, rerun for dedup, fix the block and observe
an append-only correction. Record run/review IDs; no live publication is
claimed before that test. Full diff/semantic reasoning, mutual engine critique,
inline line-level suggestions, verified feedback outcomes and Planner/live
memory ingestion remain follow-up scope. Do not train on a comment as truth.
