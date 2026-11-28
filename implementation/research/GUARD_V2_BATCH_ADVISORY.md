# Guard V2 batch advisory (research only)

Run **Ario Guard V2 Open PR Batch Advisory (research)** from main using Actions > Run workflow. No input or PR edits are required. The existing single-PR workflow remains unchanged.

The batch inventories open PRs (including drafts and stacked branches) using a fixed read-only GraphQL query, up to 200 PRs. It classifies drafts, non-main targets and observed stale bases without running the deeper engine. For eligible PRs it invokes the existing single-PR Guard on the exact sampled head with native PR ID binding. The summary has one linked row per inventoried PR and category counts, plus machine-readable JSON. It does not write comments or labels to individual PRs. This avoids new PR events, notification spam and granting write privileges.

Categories: REVIEWABLE_ONLY, DRAFT, STACKED_OR_OTHER_BASE, STALE_BASE, READINESS_OR_BASE, CI_BLOCKER, REVIEW_BLOCKER, EVIDENCE_UNKNOWN. All nonpositive dispositions are HOLD. Even positive rows remain status UNKNOWN and advisory only. Inventory-only rows are not deep reviews. A changed/incomplete inventory, main movement, or exhausted batch budget leaves coverage UNKNOWN and downgrades positive rows; no claim of a complete scan. The fixed 200-PR cap and eight-minute observation budget prevent an unbounded scan. Successful workflow completion means a classification report was produced, not that the PRs passed or can merge.

Two inventory samples and per-PR evidence samples are non-atomic and point-in-time. No independent attestation, custody, formal GitHub approval, check publication, automatic merge, ruleset, memory, signer, Genesis, trust or production activation. The workflow never executes PR source or installs PR dependencies. A live default-branch batch run is still required after review and installation; offline tests do not establish provider delivery or actual coverage.

GENESIS=NO_GO; TRUST_ACTIVATION=NO_GO; PRODUCTION=NO_GO.
