# Node 01 / Node 02 Two-Process Experiment — Results & Closeout v0.1

**Report date:** 2026-12-27  
**Evidence-pinned implementation head:** `e9873abf97e7a087d807266c1647a8cafb79dfc9`  
**PR:** [#598](https://github.com/SepehrGhanbari/Ario/pull/598)  
**Branch:** `research/federated-node-architecture-v0.1`  
**Result:** `CORE_TESTS_PASS / WINDOWS_ADVISORY_FAILURE_REVIEWED / SELF_AUDIT_PASS / NODE_03_EXCLUDED`

## 1. Purpose and decision

This report closes the review of the same-host, synthetic-only Node 01 / Node 02 two-process experiment. It records the GitHub Actions outcomes at the exact implementation head above and distinguishes the core test results from the Windows advisory result.

**Decision:** the two-process test implementation passes the Linux M0 regression and Python 3.14 differential suites. The Windows full-suite advisory has a visible failure in existing source-review tests outside this PR's changed paths. The separate repository self-audit research job passes. This is **not** an all-workflows-green result and does not establish a secure or authenticated federation channel.

The Windows advisory failure is retained as a real failure, not reclassified as success. No unrelated planner/workflow code has been changed as part of this closeout.

## 2. Exact-head CI evidence

All observations below are associated with implementation head `e9873abf97e7a087d807266c1647a8cafb79dfc9`.

| Workflow / job | Result | Observed summary |
|---|---|---|
| Implementation Regression — `m0-regression` | `success` | 3,836 passed; 10 skipped; 2 xfailed; 2 warnings; 625 subtests passed (50.65 s) |
| Implementation Regression — `python-314-differential-advisory` | `success` | 3,836 passed; 10 skipped; 2 xfailed; 2 warnings; 625 subtests passed (69.90 s) |
| Implementation Regression — `windows-differential-advisory` | `failure` | 3,802 passed; 12 failed; 32 skipped; 2 xfailed; 2 warnings; 625 subtests passed (151.02 s) |
| Published TXT Restore Security | `success` | All 10 matrix jobs completed successfully |
| Ario Repo Self Audit Research (advisory) | `success` | 213 passed (1.58 s) |

Run references:
- [Implementation Regression — run 52006313129](https://github.com/SepehrGhanbari/Ario/actions/runs/52006313129)
- [Published TXT Restore Security — run 52006313119](https://github.com/SepehrGhanbari/Ario/actions/runs/52006313119)
- [Ario Repo Self Audit Research — run 52006313173](https://github.com/SepehrGhanbari/Ario/actions/runs/52006313173)

The M0 and Python 3.14 commands each ran the full `implementation/tests` suite. The new `tests/test_node_exchange_two_process.py` module is included in that discovery. The Windows run's reported failure list contains no failure from the Node Exchange subprocess module; its 12 failures are listed and attributed below. The platform totals are not directly comparable because the Windows runner reports a different skipped-test count.

## 3. Windows advisory: failure analysis

The workflow source `.github/workflows/implementation-regression.yml` explicitly describes `windows-differential-advisory` as an informational pilot and says it must not be configured as a required status check. It intentionally has no `continue-on-error`, so its failure remains visible.

The current Windows job completed setup, checkout, Python setup, and dependency installation. Its full Windows pytest command then returned:

```text
12 failed, 3802 passed, 32 skipped, 2 xfailed,
2 warnings, 625 subtests passed
```

The 12 failures are in `tests/test_source_review_protocol.py`:

- 10 failures encounter the existing source-review reader's 20,000-byte physical-line limit while reading `implementation/ario_planner.py` or `implementation/ario_workflow.py`.
- 1 failure is an expected-pair/allowlist assertion mismatch (`test_other_eligible_pair_remains_selectable`).
- 1 failure reports that the Ollama recommendation remained invalid after one correction attempt (`test_plan_only_creates_no_ledger_and_no_executor`).

The complete PR changed-file listing contains neither `implementation/ario_planner.py`, `implementation/ario_workflow.py`, nor `tests/test_source_review_protocol.py`. Therefore these failures are **outside the changed-file scope of PR #598**. That scope fact does not make the failures disappear: they remain an unresolved Windows full-suite compatibility issue for the repository.

No source-review, planner, workflow, allowlist, or model-recommendation code was modified to mask or bypass these failures.

## 4. Self-audit review

The `self-audit-readback-research` job ran these repository audit suites:

- `tests/test_ario_repo_self_audit.py`
- `tests/test_guard_v2_pr_scope.py`
- `tests/test_guard_v2_live_link.py`
- `tests/test_guard_v2_review_graph.py`
- `tests/test_guard_v2_workflow_token_boundary.py`
- `tests/test_guard_v2_manual_workflow_report.py`

Observed result: **213 passed**.

This is a successful result for the repository's own audit/readback test set. It is not an independent third-party audit, signed witness, proof of source authenticity, proof of runner independence, or proof that the implementation is free of defects.

The M0 logs also contain two research diagnostics whose own payloads preserve uncertainty:
- an anonymous job-log endpoint observation returned HTTP 403; the job log was not downloaded and source custody was not verified;
- an opt-in live-read probe recorded `PR_HEAD_PIN_MISMATCH`, with authenticated GitHub origin and pytest execution attestation both `NOT_ESTABLISHED`.

Those diagnostics are not counted as external verification. Their outcome remains `UNKNOWN`; they do not invalidate the M0 pytest result, but they must not be upgraded into independent provenance claims.

## 5. Two-process experiment boundary

The implemented test harness launches two distinct Python child processes on the same host and connects sender stdout directly to receiver stdin through one parent-created anonymous operating-system pipe. The parent does not relay or rewrite the package bytes.

The test-only receiver passes the exact decoded synthetic envelope and grant bytes to the existing local quarantine adapter. The test state is held under pytest temporary directories and receiver-local SQLite databases.

The experiment covers the two logical directions, wrong-recipient and out-of-grant rejection, exact-byte preservation, duplicate and message-ID collision after receiver restart, malformed/truncated/oversized frames, database-path traversal rejection, and timeout cleanup.

This is local IPC only. It does not test two separate Ario installations, two physical machines, TCP/UDP/HTTP, VPN, SSH, relay, peer discovery, remote authentication, or a persistent node service. A passing test does not establish a security sandbox against other processes running under the same host account.

## 6. Epistemic and governance boundary

The test does not promote a sender's declaration into receiver authority. A stored fixture remains:

- `storage_status = QUARANTINED_UNTRUSTED`
- `admission_status = NOT_ADMITTED`
- `retrieval_status = NOT_RETRIEVED`
- `causal_use_status = NOT_USED`
- `source_authentication = UNKNOWN`
- `grant_authentication = UNKNOWN`
- `truth_authority = NONE`

The local receipt chain and SQLite append-only triggers are audit controls, not cryptographic authentication or tamper-proof storage. There is no real key, signature, certificate, authenticated peer identity, trusted clock, external witness, or active-memory integration.

No real memory, personal data, production record, or live Ario runtime is part of this experiment. No network service, production API, trust activation, active-memory import, event-graph/ledger/AEC write, or deployment is authorized.

## 7. Closeout and next gate

```text
IMPLEMENTATION_HEAD = e9873abf97e7a087d807266c1647a8cafb79dfc9
M0_REGRESSION = PASS
PYTHON_314_DIFFERENTIAL = PASS
WINDOWS_DIFFERENTIAL_ADVISORY = FAIL / OUTSIDE_PR_CHANGED_PATHS
REPOSITORY_SELF_AUDIT_RESEARCH = PASS
PUBLISHED_TXT_RESTORE_SECURITY = PASS
OVERALL_IMPLEMENTATION_REGRESSION_WORKFLOW = FAILURE (advisory job remains visible)
TWO_PROCESS_EXPERIMENT = PASS_WITH_PLATFORM_LIMITATION
NODE_03_PING = EXCLUDED
NETWORK = NOT_TESTED / NOT_AUTHORIZED
PEER_AUTHENTICATION = UNKNOWN / NOT_IMPLEMENTED
TRUST_ACTIVATION = NOT_AUTHORIZED
REAL_MEMORY = OUT_OF_SCOPE
ACTIVE_MEMORY_IMPORT = NOT_AUTHORIZED
PRODUCTION = NOT_AUTHORIZED
```

**Closeout conclusion:** the bounded synthetic process handoff has current-head Linux regression evidence on Python 3.13 and Python 3.14, and the Windows job reports no failures from this subprocess test module. The repository-wide Windows advisory still fails on 12 tests outside this PR's changed paths. The repository self-audit suite passes 213 tests, with the evidence limitations stated above.

This report does not authorize Node 03/Ping onboarding. Any assessment of Node 03 is a separate future decision and may be considered only after this report is reviewed. PR #598 remains Draft and unmerged.
