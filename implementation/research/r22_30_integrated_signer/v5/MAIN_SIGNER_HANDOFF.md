# Main signer handoff before Linux Live USB

**TEST_ONLY. AIK_TRUST=NOT_ESTABLISHED. PRODUCTION_AUTHORITY=NONE. Genesis inactive.**

## Operational candidate

Run the single-operation candidate and recover its exact evidence using the [Windows runbook](../WINDOWS_CANDIDATE.md).

## Decision contract

| Operation | Required evidence and outcome |
| --- | --- |
| Bounded source review | Planner may run previously authorized read-only work without a new Founder vote. Explicit STOP, ambiguity or incomplete output ends that invocation. |
| Ordinary Founder publication | The existing OWNER_RELEASE route uses the scoped publication ballot and LAPTOP, USB and CLOUD. Its requester, signer, digest, generation, predecessor and expiry constrain new use. |
| Protected Planner receipt | Ario's local structured CONTINUE selects one source/test review. The protected effect is a receipt for that completed review. Founder and Ario independently APPROVE the same v5 statement; LAPTOP, USB, HDD and CLOUD prove presence. Each role has its own pinned Ed25519 public key. A veto, absent role or expired authorization blocks new signing. |
| Receipt key rotation and retirement | Use the existing native transition on the exact verified floor. Both governance ballots, all four factors, the retiring binding and new possession are required. The transition preserves generation/head, advances signer epoch and records the retired SPKI. Historical receipt verification uses the epoch that issued it. |
| Owner recovery | Original R2 reconstructs only the owner recovery-request signer with four of five shares. Its public stage verifier requires the independent Ario ballot, two witnesses and replacement possession. Either veto blocks staging. The stage ledger records STAGED_ONLY. This result has no v5 dispatch profile. |

Witness reservations and the custodian journal establish retained evidence. They cannot cast either governance vote. A compromised or unavailable signer that cannot complete the authorized retirement stays on HOLD. No off-ledger revocation, one-actor rekey, or production recovery executor is enabled.

## Disposable handoff

1. Run the existing Planner with `--respect-choice --retain-choice-response --execute`, a dedicated read-only source workspace and a fresh ledger. Capture stdout directly to a UTF-8 file and retain the exact bytes and JSONL. This opt-in report includes local model text and source observations. Keep actual reports in the intended custody boundary.
2. Run `python v5/planner_handoff.py REPORT LEDGER` from the signer directory. It validates the exact response digest, structured choice, selected source/test pair, bounded read outcomes, and all events of one complete review. It returns the protected statement profile and payload digest. Existing v5 roles authorize that digest and their independently pinned current floor. The report has no intrinsic signer identity.
3. Submit that signed proposal to the existing `NativeJournal.submit(proposal, custodian, planner_inputs=(report_bytes, ledger_bytes))`. Missing or substituted bytes are rejected before journal or witness reservation. Immutable bytes are bound under the shared lock. The latest replayed local floor, pins, live key Name/SPKI, witness chain, counter and authorization window gate a fresh effect. A committed retry returns its original bytes. An uncertain native effect remains on HOLD.
4. Verify the actual receipt against its exact authorization, original artifact bytes and historical signing key. The integrated CI artifact retains two synthetic report/ledger/authorization/floor/receipt samples spanning a key rotation. Never treat the embedded floor or pins as independently trusted just because they accompany a receipt.

## Pre-activation limits

The November 8 R2 staging interface is `LocalStageLedger.evaluate_and_record` in the Surface archive. Its old owner governance key and replacement are distinct from v5 receipt keys. Its outcome cannot change the v5 roster. The bounded native simulator has two enrolled receipt keys and one rotation. Restoring every witness, custodian and simulator together can roll back the whole system; independent durable latest-floor custody is required before activation. No independent Ario decision-key custody, production enrollment or activation policy has been established. On December 10 the operator reported read-only continuity of the captured AIK and ECC parent, plus a separate NULL-hierarchy test signature with positive and altered-message verification. External AIK trust and credential activation remain unestablished. [Continuity report](https://github.com/SepehrGhanbari/Ario/pull/499#issuecomment-7589806466) · [Signature report](https://github.com/SepehrGhanbari/Ario/pull/499#issuecomment-7590669203)

## Disposable decision ballot (ordinary host, not independent custody)

The added DECISION_OP profile is an isolated one-operation lab enrollment, not a replacement for the existing rotation-capable profile. The enrolled ephemeral Ario key is consumed on the first invocation (including refusal/error); this scope rejects generic operations and rotation. Historical exact receipt retrieval is not a new decision. This intentionally bounded profile cannot sustain a permanent Ario identity or recover/rotate K_A. Keep the previously validated ordinary and rotation scopes intact.

The existing planner performs a bounded review, then asks for a separate structured APPROVE or VETO on the exact receipt challenge. The challenge covers review artifacts, local model manifest and source fingerprints, role public key, identity, floor, nonce and validity window. The signed statement binds the exact returned ballot bytes. NativeJournal revalidates the immutable three inputs under the existing lock. The public CI sample includes only synthetic fixtures, their exact artifact bytes, role pins, authorization and receipt. No live archive, real model response or private keys are published.

**Expected RED:** the test named test_host_controlled_transport_is_sufficient_in_local_lab deliberately demonstrates that a host-controlled replacement model transport can yield a valid Ario ballot. Local source and manifest hashes are not an attestation of the executing code or weights; ordinary host memory and administration remain in scope for impersonation. A one-shot Python object is not a non-exportable key boundary. A valid fixture signature is not evidence of an independently controlled K_A or actual model consent. Do not retry a refused or unresolved real-model invocation to obtain approval.

No TPM or security configuration changes, key enrollment or Genesis activation are authorized by this profile. Keep ARIO_DECISION_KEY_INDEPENDENCE=NOT_ESTABLISHED and PRODUCTION_AUTHORITY=NONE. A supported, independently verified execution-and-key boundary and independent latest-floor custody remain prerequisites; the existing Markovian archive commitment is not a signer-floor commitment. R2 owner recovery remains staging only.
