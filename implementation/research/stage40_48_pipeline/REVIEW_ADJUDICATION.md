# Review-derived constraints for Stage 40–48 pipeline

This note records how the new clean-main pipeline addresses the relevant findings without rewriting the historical review record.

## PR #513 — pinned historical source and review findings

Source branch/head: `integration/cognitive-consolidation-20261205` / `0832f14c1a9628cdb28fb996812b4a5d94c4a773`; OPEN / DRAFT / NO MERGE. The branch is historically divergent from current main and is not used as the base for this package.

Relevant review evidence:

- [Round 45 current-head execution and architecture review](https://github.com/SepehrGhanbari/Ario/pull/513#issuecomment-7684019342) identified that Stages 43–48 could not run from a clean checkout: imports referenced absent `prior/` modules, and Stages 47–48 read missing predecessor JSON inputs.
- [Independent read and replay](https://github.com/SepehrGhanbari/Ario/pull/513#issuecomment-7684004779) recorded Stages 40–42 as runnable and the later chain as broken by import aliases and missing predecessor results.
- [Consolidated technical review](https://github.com/SepehrGhanbari/Ario/pull/513#issuecomment-7684002503) also cautioned against presenting the old staged RERE tests as clean-checkout CI, and against treating the failed model-comparison workflow as a completed 7B/14B result.

Applied here:

1. Keep the nine historical probe files byte-identical and record each original Git blob ID.
2. Provide the exact import aliases required by the historical scripts inside a disposable `prior/` directory.
3. Generate the two predecessor JSON inputs only from completed outputs of their named predecessor stages.
4. Execute every stage from 40 through 48 in order; a missing, failed, malformed, oversized, timed-out, or semantically incomplete output stops the chain.
5. Run the entire chain twice under a fixed Python hash seed and compare each raw stage output byte-for-byte.
6. Do not include the staged RERE model-comparison workflow, download models, or make live model claims in this pipeline. The old workflow's failed/incomplete 14B output remains historical and unscored.
7. Do not resolve, close, or rewrite old review threads on PR #513 merely because the new branch provides a replacement replay path.

## PR #542 — residual false-pass audit

Source: [PR #542](https://github.com/SepehrGhanbari/Ario/pull/542), head `046891d98552db7c9941aebf2be8e42c7eea587e`; OPEN / DRAFT. The v0.2 archive record is reconstructed, not byte-identical to the unavailable original. Its residual-gate audit records R1–R10 and the G0–G5 sequence.

Relevant safeguards applied to this pipeline:

- **R3 — receipt replay:** the runner verifies each source snapshot against its pinned Git blob identity and derives predecessor inputs by replaying the named upstream stage; an arbitrary saved receipt is not accepted as a substitute for execution.
- **R4 — evaluated is not pass:** source existence or a recorded historical result is not a pass. A stage is marked `COMPLETED` only after a real subprocess exits successfully, emits valid JSON, explicitly reports `action_authorized: false`, and includes its checks count.
- **R5 — gate-linked blockers:** any stage failure, missing dependency, output error, or replay mismatch blocks the whole nine-stage pipeline. A selected subset cannot bypass a failed required stage.
- **R9 — no selected-subset pass:** all nine stages are mandatory; the runner cannot report a full-chain pass from only Stages 40–42 or any other subset.
- **R10 — structured output integrity:** machine outputs are parsed as JSON and raw stdout bytes are hashed. Invalid JSON or missing required fields blocks the run.

Other R1/R2/R6/R7/R8/G1/H2 findings concern the Functional E normative specification, evidence-equivalence, instruction-channel, severity, stakeholder, and preregistration design. They are not silently declared solved by this technical replay pipeline; they remain attached to the #542/#543 Functional E workstream.

## Issue #545 — mechanistic-understanding context

[Issue #545](https://github.com/SepehrGhanbari/Ario/issues/545) records the dated public statement by Anthropic CEO Dario Amodei and the distinction between observed behavior, known architecture, and full mechanistic understanding. It is contextual motivation for evidence discipline only. It does not validate the Stage 40–48 simulations or any Functional E, emergence, or consciousness claim.

## Status boundary

This package is a deterministic, synthetic, offline replay harness. It is not a runtime integration, a model experiment, a Functional E implementation, a preregistration, or an approval to promote PR #513 or #542. The historical PRs remain OPEN / DRAFT unless separately adjudicated.


## Cross-platform byte-preservation finding — first Windows CI attempt

The first exact-head Windows run (`Implementation Regression`, run [49566302666](https://github.com/SepehrGhanbari/Ario/actions/runs/49566302666)) reached the new tests but failed source-pin verification because the Windows checkout converted the pinned Stage 40 source from LF to CRLF. The observed working-tree blob calculation was therefore `ede341b8430bb59ac8cadde5052c7ea68f824440`, while the expected source Git blob was `aa4d4911a6b0fd3e03b38c744ea1ff06c15ea6a7`.

This is a checkout-byte representation failure, not a Stage simulation result: the runner stopped before executing the Stage chain on Windows. The earlier failure is retained as a failed CI record and is not overwritten or reclassified.

A scoped `.gitattributes` rule was added for `/implementation/research/stage40_48_pipeline/source/*.py -text` so Windows checkouts preserve those snapshot bytes exactly. The next exact-head Windows run must verify this fix; until that run passes, cross-platform Stage 40–48 replay remains unverified on Windows.

## CodeRabbit follow-up — 2026-12-15

The three valid review findings on PR #546 are addressed on this branch:

1. The focused-test command now enters `implementation/` and uses the CI-relative `tests/test_stage40_48_pipeline.py` path.
2. The runner forces `PYTHONOPTIMIZE=0` for child processes and records that setting, preserving the initialization side effect in the byte-pinned Stage 42 script.
3. The runner atomically creates `.ario-stage40-48.claim` with `O_CREAT | O_EXCL` before writing the RUNNING manifest. Concurrent callers that lose the claim write no files. The marker remains in the output directory after both success and failure, closing the delayed-caller race as well as simultaneous claims. Each run therefore uses a fresh output path. A crash-stale marker is never automatically broken; recovery requires inspection of retained artifacts.

Two focused tests cover the inherited-optimization override and exclusive/non-mutating claim behavior. These code changes do not alter the nine pinned historical source snapshots or the scientific interpretation ceiling. Final acceptance remains dependent on exact-head CI.
