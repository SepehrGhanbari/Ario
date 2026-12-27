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


## 8. Review and acceptance record

**Review date:** 2026-12-27  
**Review scope:** report accuracy, implementation-to-claim consistency, test boundaries, and exact-head CI readback.  
**Disposition:** `ACCEPTED_WITH_LIMITATIONS_FOR_RESEARCH_CLOSEOUT`.

This is an assistant-side technical review of the repository artifacts and connector-observed GitHub Actions records. It is not an independent third-party audit, a GitHub maintainer approval, or an owner authorization to merge or expand capability.

### 8.1 Report-to-evidence consistency

The report's core counts and failure attribution were checked against the job logs and changed-file list. The 12 Windows failures match the listed `tests/test_source_review_protocol.py` cases: ten physical-line-limit failures, one allowlist expectation mismatch, and one invalid Ollama recommendation. The relevant Planner/Workflow files and source-review test file are absent from PR #598's changed-file list. The Windows failure remains real and unresolved; the overall Implementation Regression workflow remains failed because the advisory job is visible and is not configured to continue on error.

The repository self-audit log confirms 213 passed. The Restore Security run confirms all 10 matrix jobs passed. The M0 and Python 3.14 logs confirm 3,836 passed, 10 skipped, 2 xfailed, 2 warnings, and 625 subtests passed in each run.

### 8.2 Re-run on the report commit

The documentation-only report commit `2dd0b3a076884cdf8aaff4c15c7c03dc46a47dc5` triggered a fresh CI cycle. The final run records for that head were:

- [Implementation Regression — run 52006950898](https://github.com/SepehrGhanbari/Ario/actions/runs/52006950898): M0 success; Python 3.14 success; Windows differential advisory failure with the same 12 source-review failures. Overall workflow conclusion: `failure`.
- [Published TXT Restore Security — run 52006950908](https://github.com/SepehrGhanbari/Ario/actions/runs/52006950908): all 10 matrix jobs success.
- [Ario Repo Self Audit Research — run 52006950989](https://github.com/SepehrGhanbari/Ario/actions/runs/52006950989): 213 passed; success.

Thus, the substantive experiment evidence remains unchanged after the documentation-only commit, and the report is present at the tested PR head. The overall regression workflow is still not green.

### 8.3 Implementation-to-claim review

The test worker and subprocess suite were inspected against the report's claims:

- Sender and receiver are separate Python processes, with distinct PIDs checked by the harness.
- The sender's stdout is connected directly to the receiver's stdin through one anonymous OS pipe; the parent does not relay the payload.
- The receiver decodes and passes the exact inner envelope and grant bytes to the existing local quarantine adapter.
- Accepted fixtures are confined to the receiver's temporary SQLite quarantine and retain the unauthenticated / not-admitted state boundary.
- The suite exercises both logical directions, wrong-recipient and out-of-grant cases, process-restart duplicate/collision cases, malformed frames, traversal rejection, and timeout cleanup.

One coverage qualification is recorded: the worker implements rejection of symlinked path components, but the subprocess suite has a traversal-negative test and does **not** include a dedicated symlink-component negative test. Therefore symlink rejection is present in the inspected helper code but is not independently test-demonstrated by this subprocess suite. The check is also subject to same-account filesystem race conditions; it is not a security sandbox. No claim of race-free filesystem confinement is accepted.

### 8.4 Acceptance limits

The report is accepted as an accurate research closeout for the **same-host synthetic process experiment only**, subject to the limitations above.

Acceptance does not mean:
- all PR workflows are green;
- the Windows advisory failure has been repaired;
- the self-audit is an external audit;
- peer identity, export grant, or source authenticity has been established;
- the process helper is safe as a production transport or a hardened sandbox;
- two separate Ario installations or physical machines have communicated;
- any real memory has been exchanged or admitted.

The next independent gate remains a separate decision. Node 03/Ping is still excluded from this report and this experiment. No network, peer authentication, trust activation, real-memory exchange, active-memory import, production deployment, PR readiness transition, or merge is authorized by this acceptance.

```text
REPORT_REVIEW = ACCEPTED_WITH_LIMITATIONS_FOR_RESEARCH_CLOSEOUT
REPORT_HEAD = 2dd0b3a076884cdf8aaff4c15c7c03dc46a47dc5
M0_ON_REPORT_HEAD = PASS
PYTHON_314_ON_REPORT_HEAD = PASS
WINDOWS_ADVISORY_ON_REPORT_HEAD = FAIL / SAME_12_SOURCE_REVIEW_FAILURES
SELF_AUDIT_ON_REPORT_HEAD = PASS / 213
RESTORE_SECURITY_ON_REPORT_HEAD = PASS / 10_OF_10
SYMLINK_NEGATIVE_TEST = NOT_PRESENT_IN_SUBPROCESS_SUITE
NODE_03_PING = EXCLUDED
TRUST_ACTIVATION = NOT_AUTHORIZED
MERGE = NOT_AUTHORIZED
```


## 9. Windows CI diagnostic correction — 2026-12-27

A later source-level investigation corrects the initial Windows failure attribution recorded above.

The ten `MAX_READ_BYTES` failures refer to **synthetic pytest temporary files**, whose relative names are `implementation/ario_planner.py` and `implementation/ario_workflow.py`. They do not prove that the checked-in source files contain a physical line longer than 20,000 bytes.

The test helper `_chunk_line()` constructs `MAX_READ_BYTES - 1` ASCII bytes plus LF, intending an exact 20,000-byte record. The helper `_write()` stores that string using `Path.write_text(..., encoding="utf-8")` with no explicit newline policy. Windows text-mode newline translation expands LF to CRLF, producing 20,001 bytes. The production reader's rejection is consistent with its configured 20,000-byte limit.

The resulting empty eligible-pair set explains the separate eligibility assertion failure and is a plausible cause of the later Ollama recommendation validation failure; the latter dependency is not yet empirically confirmed. The correct classification is `WINDOWS_TEST_FIXTURE_PORTABILITY_DEFECT / FIX_NOT_YET_APPLIED`, not a confirmed source-file line-length defect.

The narrowly scoped proposed correction is to write the test fixture bytes directly (e.g. `path.write_bytes(text.encode("utf-8"))`), add an exact byte-length assertion, retain the production limit unchanged, and rerun the targeted source-review tests plus the full Windows advisory.

Tracking issue: [#602 — Preserve byte-exact LF fixtures in source-review boundary tests](https://github.com/SepehrGhanbari/Ario/issues/602).

This addendum is a correction, not an erasure of the earlier observation. Until a post-fix run completes, the Windows workflow remains `FAILURE`; no green status is inferred.
