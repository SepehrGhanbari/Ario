# Ava cloud relay consolidated candidate — 2026-12-04

**RESEARCH_ONLY / OFFLINE TEST CANDIDATE / LIVE_API_NOT_EXECUTED / HOLD until exact-head CI and review.** Historical #134/#144/#154 retained; no authenticated provider messages, provider-side v0.5 continuity, subjective identity or production authority established. Original #134's 50 mock messages and #154's local Windows results are historical, not new execution.

## Source lineage
- #134 `d166284b8344e9b8fbacfc1c735808eb80d74e98`: original letter, protocol, launchers and historical run status.
- #144 `6687e2a6cd5d5ca00323fc7624bd2ff07a5add43`: original corrective documentation, Windows native probes, Python-only network guard, offline CI bridge and six distinct regression methods restored here.
- #154 `f2da641c4b4d25a8215088adca2914a02d24228b`: later ledger replay validation, attempt pairing, same-instance concurrency and uncertain-write protections. Used as runner/test baseline. Historical #154's four crypto/storage modules and tests are **not** included in this candidate; remain preserved at the exact original commit for separate review. No existing main file overwritten.

Two source-level regressions were identified during direct comparison: response acceptance without a nonempty string provider ID, and an EXTEND append before checking a prior stop or unresolved dispatch. Restored #144's response-ID gate and factored #154's stronger existing resume checks into a shared preflight before extension as well as dispatch. All original #154 runner tests remain; six named #144 tests restored, adapting only the two exact diagnostic strings to #154's LEDGER_CONTENT_MUTATED. #144's native Windows scratch suite and existing no-provider-secret workflow restored unchanged. Python-only transport denial is not an OS firewall. Actual test execution on this exact candidate is pending, not asserted.

The original letter and Windows launcher files are preserved, not executed. Standard CI bridge exercises fake transport; no paid or live provider action requested. No change to signer, memory, Planner, governance or production state. The original source and log entries remain at the pinned historical heads; no historical ENGINEERING_LOG.md overwrite. Close predecessor PRs only after review/validation and retained-evidence verification.

## Separate pending material
- [Historical crypto source](https://github.com/SepehrGhanbari/Ario/blob/f2da641c4b4d25a8215088adca2914a02d24228b/implementation/crypto/ario_file_aead_v1.py) and [tests](https://github.com/SepehrGhanbari/Ario/blob/f2da641c4b4d25a8215088adca2914a02d24228b/implementation/tests/test_ario_file_aead_v1.py).
- [Historical storage decision lab](https://github.com/SepehrGhanbari/Ario/blob/f2da641c4b4d25a8215088adca2914a02d24228b/implementation/tb003_storage_decision_lab.py) and [tests](https://github.com/SepehrGhanbari/Ario/blob/f2da641c4b4d25a8215088adca2914a02d24228b/implementation/tests/test_tb003_storage_decision_lab.py).
- Actual v0.5 transcript, privacy/provenance review, independently authorized real provider run: NOT_EXECUTED/NOT_ESTABLISHED.
