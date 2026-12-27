# Node 03 / Ping — Readiness Assessment Review v0.1

**Review date:** 2026-12-27  
**Reviewed artifact:** `architecture/NODE_03_PING_INDEPENDENT_READINESS_ASSESSMENT_V0.1.md`  
**Parent:** PR #598 — Federated three-node Ario architecture v0.1  
**Review type:** `PAPER_REVIEW / EVIDENCE_AND_SCOPE_CHECK / NO_ONBOARDING`  
**Disposition:** `ACCEPTED_AS_PRELIMINARY_GAP_ANALYSIS_WITH_LIMITATIONS`  
**Gate A:** `PRELIMINARY_ONLY / EXIT_NOT_YET_ASSERTED`  
**Node 03:** `NOT_ASSESSED / NOT_AUTHORIZED`

## 1. Review scope

This review checks whether the Node 03 readiness assessment:

- distinguishes Ping's reported Planner retest from evidence of a functioning federated node;
- preserves Ping's independent control over his host, runtime, local state, and shutdown;
- keeps founder machines out of Node 03's required runtime path;
- separates paper assessment, local synthetic readiness, transport design, and trust/authentication review;
- accurately labels unknowns and partial evidence; and
- avoids implying consent, installation, connection, real-data exchange, or trust activation.

The review is limited to repository documents, the recorded 2026-12-27 Ping email summary, PR #598 metadata/body, and GitHub Actions records available for the current PR update. It is not an independent security audit, an inspection of Ping's environment, or a statement made on Ping's behalf.

## 2. Findings

### 2.1 Scope and consent boundary — consistent

The assessment explicitly states that it does not access Ping's host, install Ario, establish a tunnel or peer connection, exchange data, or activate trust. It leaves operator consent as `UNKNOWN / NOT_REQUESTED` and installation as `NOT_AUTHORIZED`.

No evidence reviewed authorizes remote access, credential collection, installation, connection, or a request for Ping to run a checklist. Those actions remain outside this review.

### 2.2 Independent operation and control — correctly stated as requirements

The assessment correctly requires Node 03 to operate without Node 01 or Node 02 being online and places control of host, OS, local storage, runtime, model selection, updates, backups, and shutdown with Ping.

These are design constraints, not demonstrated runtime properties. The review accepts the wording as requirements and does not upgrade them to implemented or tested behavior.

### 2.3 Ping's Planner retest — narrow, operator-reported evidence

The assessment describes the 2026-12-27 email as an operator-reported Windows retest of one bounded, read-only, two-stage Planner workflow using `qwen2.5-coder:7b-instruct-q4_K_M` and public-main commit `7b490684612b5277e24cd46426e58afab97a4956`.

The email supports only the reported Planner workflow observations: plan-only returned `PLAN_READY`; Stage 1 completed seven `read_text` actions; Stage 2 completed two after Stage 1 was `COMPLETED`; plan-only created no execution ledger; and a separate read-only execution completed. The report also says the earlier extracted source folder was left unchanged.

This does not establish a Node 03 service, independent lifecycle, persistent node state, backup/recovery, transport, peer identity, or federation. The assessment preserves that distinction correctly.

### 2.4 Partial statuses — appropriately bounded

The `PARTIAL` entries for local Qwen compatibility, inbound quarantine, and provenance/epistemic status are appropriately qualified:

- Qwen compatibility is based on the Planner retest only, not a Node 03 service runtime.
- Inbound quarantine refers to the research-branch receiver adapter tested locally, not execution on Ping's host.
- Provenance is a contract/validator design claim, not an authenticated or independently witnessed property.

No `PARTIAL` entry should be interpreted as Node 03 readiness.

### 2.5 Gate structure — separation is sound

The four gates are meaningfully separated:

- Gate A is paper-only and its exit condition is a written gap analysis.
- Gate B would be a Ping-controlled local synthetic readiness exercise and is not authorized here.
- Gate C would be a separately proposed isolated synthetic transport design, only after review of Gate B.
- Gate D covers trust/authentication and remains unauthorized.

The assessment explicitly says it is an initial paper assessment and not proof that Gate A has fully been satisfied. This review retains that limitation: the artifact is accepted as a preliminary gap analysis, not a declaration that all Gate A work is complete.

### 2.6 Unknowns remain real

The readiness assessment correctly leaves host/runtime baseline, independent lifecycle, persistence, replaceability, update/rollback, backup/recovery, export minimization, transport, security/recovery evidence, and operator consent unknown or untested.

No inference is made from the Planner email, existing Node 01/02 fixtures, or same-host process experiment to fill those gaps.

## 3. Current PR and CI readback

At review time, PR #598 was observed as:

- state: `OPEN`;
- draft: `true`;
- merged: `false`;
- branch head: `787162ec50bfa6ad29f47e0f093579f6208dd23e`;
- base: `main`.

For the pull-request workflow cycle associated with that branch head, GitHub Actions checked out the PR merge ref at `1946598ad0b4c3502ad64d75098c597f16b8c6ca`. The observed job results were:

| Workflow/job | Observed result |
|---|---|
| M0 regression | `SUCCESS` — 3,836 passed, 10 skipped, 2 xfailed, 2 warnings, 625 subtests passed |
| Python 3.14 differential advisory | `SUCCESS` — 3,836 passed, 10 skipped, 2 xfailed, 2 warnings, 625 subtests passed |
| Windows differential advisory | `FAILURE` — 3,802 passed, 12 failed, 32 skipped, 2 xfailed, 2 warnings, 625 subtests passed |
| Repository self-audit research | `SUCCESS` — 213 passed |
| Published TXT Restore Security | `SUCCESS` — 10 of 10 matrix jobs passed |

The Windows failures are in `tests/test_source_review_protocol.py`: ten physical-line-limit failures involving `implementation/ario_planner.py` or `implementation/ario_workflow.py`, one eligible-pair/allowlist expectation mismatch, and one invalid Ollama recommendation after one correction attempt. The affected source-review test and Planner/Workflow files are outside the PR's changed-file list. This scope observation does not make the Windows failures disappear; the advisory remains failed and the overall Implementation Regression workflow must not be described as green.

The M0 and Python 3.14 logs also emit research diagnostics whose conclusions remain `UNKNOWN` (including an anonymous job-log endpoint observation with HTTP 403 and a PR-head pin mismatch in a live-read probe). Those diagnostics are not independent source-custody or execution-attestation evidence and are not promoted here.

Run links:
- [Implementation Regression — 52104144760](https://github.com/SepehrGhanbari/Ario/actions/runs/52104144760)
- [Repository Self Audit — 52104144813](https://github.com/SepehrGhanbari/Ario/actions/runs/52104144813)
- [Published TXT Restore Security — 52104144835](https://github.com/SepehrGhanbari/Ario/actions/runs/52104144835)

## 4. Review disposition

The Node 03 assessment is accepted as a careful **preliminary paper gap analysis**. Its treatment of consent, independence, local control, partial evidence, and unknowns is consistent with the evidence reviewed.

This disposition does **not** mean:

- Node 03 is ready, installed, running, connected, or assessed in Ping's environment;
- Ping has consented to onboarding or a local test;
- any independent lifecycle, persistence, backup, recovery, transport, or authentication test has passed;
- the Node 01/02 same-host synthetic experiment proves multi-machine federation;
- real data or memory has been exchanged or admitted;
- trust or production use is authorized;
- all CI is green; or
- PR #598 is ready for merge.

## 5. Explicit next boundary

The next permissible work remains paper-only: maintain the evidence checklist, resolve design ambiguities, and keep each claim linked to the artifact or test that supports it.

Gate B must not begin unless Ping independently gives informed, explicit consent to the specific local synthetic checklist. Consent to a Planner retest, an email exchange, or an earlier experiment is not consent to Node 03 installation or federation.

No message is sent to Ping by this review. No host inspection, installation, network configuration, data transfer, or trust activation is performed.

```text
NODE_03_ASSESSMENT_REVIEW = ACCEPTED_AS_PRELIMINARY_GAP_ANALYSIS_WITH_LIMITATIONS
GATE_A = PRELIMINARY_ONLY / EXIT_NOT_YET_ASSERTED
PING_OPERATOR_CONSENT = UNKNOWN / NOT_REQUESTED
NODE_03_RUNTIME = UNKNOWN
NODE_03_PERSISTENCE = UNKNOWN
NODE_03_BACKUP_RECOVERY = UNKNOWN
TRANSPORT = NOT_SELECTED / NOT_AUTHORIZED
PEER_AUTHENTICATION = NOT_IMPLEMENTED / NOT_AUTHORIZED
REAL_MEMORY_EXCHANGE = NOT_AUTHORIZED
TRUST_ACTIVATION = NOT_AUTHORIZED
PRODUCTION = NOT_AUTHORIZED
PR_598 = OPEN / DRAFT / UNMERGED
WINDOWS_ADVISORY = FAILURE
MERGE = NOT_AUTHORIZED
```


## 6. CI diagnostic correction — 2026-12-27

A follow-up source inspection corrects the initial interpretation of the Windows failures in §3.

The ten `MAX_READ_BYTES=20_000` errors do **not** establish that the checked-in `implementation/ario_planner.py` or `implementation/ario_workflow.py` source contains an oversized physical line. The failing tests create synthetic files under pytest's `tmp_path`, using the same relative paths as the allowlisted source files. The error message reports those synthetic paths.

In `implementation/tests/test_source_review_protocol.py`, the fixture helper builds a line from `MAX_READ_BYTES - 1` ASCII bytes plus LF, intending an exact 20,000-byte physical line. Its `_write()` helper uses `Path.write_text(text, encoding="utf-8")` without an explicit newline policy. On Windows, the default text-mode newline translation expands LF to CRLF, yielding a 20,001-byte line. The production reader correctly rejects that line as over budget.

This means the ten line-limit failures are best classified as a **Windows test-fixture portability defect**, not a demonstrated oversized line in the checked-in Planner/Workflow source. When all synthetic candidate pairs are rejected, `eligible_source_review_pairs()` can be empty. The allowlist assertion failure and invalid model recommendation are plausibly downstream effects of that empty eligible set; that causal chain remains to be confirmed by a post-fix rerun.

The minimal proposed fix is to make the fixture writer byte-exact (for example, `path.write_bytes(text.encode("utf-8"))`) and add an exact 20,000-byte assertion, while retaining the 20,000-byte production limit and explicit rejection of 20,001-byte lines. No code fix has yet been applied or re-tested.

Tracking issue: [#602 — Preserve byte-exact LF fixtures in source-review boundary tests](https://github.com/SepehrGhanbari/Ario/issues/602).

This correction supersedes any earlier implication in this review that the checked-in Planner/Workflow source itself contains the offending long lines. The Windows advisory nevertheless remains a real failed CI job until the fixture is corrected and the full Windows run passes.
