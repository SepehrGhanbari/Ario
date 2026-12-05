# TB-003 snapshot custody — historical research integration, 2026-12-04

**RESEARCH_ONLY / HISTORICAL_RECORD.** Preserve all seven files byte-for-byte from [PR #199](https://github.com/SepehrGhanbari/Ario/pull/199), original head `4633e857d0192c7efb28e2f4169251db5b91295c`. Historical DRAFT/HOLD/NO_MERGE text describes the original proposed protocol and its limitations; this integration archives that material, not authorizes the historical harness for operational use or adopts the proposed confirmatory protocol.

The separate synthetic implementation in [#481](https://github.com/SepehrGhanbari/Ario/pull/481) is now merged; see [snapshot-final custody v0.2](../../implementation/research/TB003_SNAPSHOT_FINAL_CUSTODY_V0_2.md). It generalizes both histories under explicit exclusive-token and snapshot assumptions while preserving H_E. The separate [#480 source-version profile](https://github.com/SepehrGhanbari/Ario/pull/480) addresses immutable-version ancestry. Neither replaces the original protocol, reference oracle, or methodological discussion.

## Preserved evidence and limits

- [Review amendment](REVIEW_AMENDMENT_2026-11-13.md) records typed input rejection, baseline input-parity and reference-oracle limitations, the fixed-B restriction and negative F1 result.
- [2026-11-22 scoped controls](https://github.com/SepehrGhanbari/Ario/pull/199#issuecomment-7082266619) records seven selected open synthetic mutations and the omitted-event limitation.
- [2026-11-22 public-control rerun](https://github.com/SepehrGhanbari/Ario/pull/199#issuecomment-7082324064) reports 18/18 public reference outcomes against exact oracle source and reconstructed fixtures, not a byte-identical full runner execution.
- [CodeRabbit positive-control finding](https://github.com/SepehrGhanbari/Ario/pull/199#discussion_r4566632564) remains visible: the historical runner tests do not establish a successful positive end-to-end runner case with explicit expected outputs. No claim of remediation in this archival change.
- [Prospective three-axis and comparison-lane discussion](https://github.com/SepehrGhanbari/Ario/pull/199#issuecomment-6863554841) remains proposal evidence, not adopted semantics. No independent 240-case holdout, external labeler independence, authenticated transfer completeness, real-world custody, production authority or trust activation established.

The standard implementation CI does not itself execute these historical Resources tests. No new local execution or network/API run claimed in this archival integration. The archived scripts are not wired into an operational workflow. Any later experimental reuse should explicitly reconcile the fixed-B protocol, positive runner control, comparison parity, independent stewardship and source pins before execution.

## Original blob inventory

- `PREREGISTRATION.md`: `f87adae392e413b4712c6902d82b57c0aeaf4499`
- `README.md`: `c4acdeabc20a84923e055ae6d154854972778cd8`
- `REVIEW_AMENDMENT_2026-11-13.md`: `993f7022271c450e8cf541e074601e7d3c024ff8`
- `blind_runner.py`: `e9aae819b00bfff764f01d286b208a01e8cdfaae`
- `public_controls.json`: `68c9bfdf90d23e728cd066dbaa3357f674743b8f`
- `reference_oracle.py`: `bbec640c1749bdfe844e9be0a222bda1d0a1a0f9`
- `test_reference_oracle.py`: `30effe23b4a3d581715b5bc68e87aff63538a54d`
