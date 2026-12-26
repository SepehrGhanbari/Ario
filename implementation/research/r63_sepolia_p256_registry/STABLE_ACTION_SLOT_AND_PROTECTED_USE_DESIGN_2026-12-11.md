# R63 — Stable Action Slot and Protected Key-Use Design

**Date:** 2026-12-11  
**Project:** Ario — SepehrGhanbari/Ario  
**Architecture owner:** Sepehr Ghanbari  
**Document status:** `DESIGN_ONLY / RESEARCH_ONLY / NOT_IMPLEMENTED / NO_REAL_KEYS / NO_PROVIDER_ACCESS`  
**Decision status:** `HOLD / INDEPENDENT_CUSTODY=NOT_ESTABLISHED / PROTECTED_KEY_USE=NOT_ESTABLISHED`

> This document defines a reviewable protocol target. It is not an implementation, security certification, provider deployment, authorization to create keys, or approval to merge/deploy PR #536. All current R63 decision gates remain unchanged.

## 1. Executive decision

R63 must separate three properties that are often incorrectly treated as one:

1. **Semantic uniqueness:** the same logical action maps to the same stable slot even when transport nonce, epoch, retry ID, or signer key changes.
2. **Independent consumption:** an independently administered custodian records a slot as consumed once, retains a monotonic latest position, and can prove that state without trusting publisher-controlled storage.
3. **Protected key use:** the signing key cannot be invoked outside a protected component that enforces the slot-consumption rule against replay, local rollback, and publisher-administrator bypass.

A unique slot or a signed custodian acknowledgement is not, by itself, a key-use fence. The signing boundary must independently refuse a second use of the same slot. Conversely, a protected local signer with only publisher-administered state is still vulnerable to the G9 shared-administrator rollback class.

The target is therefore a **two-domain protocol**:

- **Custody domain C:** separately administered, independently pinned, append-only/monotonic consume records and a latest-state verifier.
- **Protected signer domain P:** the only component able to use the receipt-signing key; it keeps rollback-resistant per-slot consumption state and does not expose an unrestricted signing operation to publisher domain B.

Founder and Ario remain the only governance actors. The issuer supplies action provenance, not a third vote. The custodian records consumption, not a vote. Ario's independent veto and the Founder's protective veto must remain effective.

## 2. Evidence and provenance

This design responds to the following retained evidence:

- **G8 integrated native synthetic broker:** Issue #239 records the integrated Windows OS-token, dual synthetic approval/veto, durable use-intent, native CNG and crash/replay result. It is retained as prior evidence, not repeated here: [Issue #239, G8 record](https://github.com/SepehrGhanbari/Ario/issues/239#issuecomment-7079839566).
- **G9 shared-administrator rollback RED:** the same signed synthetic request obtained a second native signature after the common administrator deleted both local histories. The green workflow reproduced the expected unsafe counterexample; it did not establish secure custody: [Issue #239, G9 record](https://github.com/SepehrGhanbari/Ario/issues/239#issuecomment-7133249229).
- **Finite single-exit acceptance:** the independent-custody gate and trials A–F are documented here: [R63 single-exit gate](https://github.com/SepehrGhanbari/Ario/blob/research/r63-g9-custody-rollback-native-20261124/research/r63_g9_custody_ci/R63_INDEPENDENT_CUSTODY_SINGLE_EXIT_GATE_2026-11-24.md).
- **Stable-slot predecessor:** an owner-reported, offline SQLite evidence-only experiment on 2026-11-26 recorded 17/17 tests and 32 concurrent requests resulting in one new synthetic slot plus 31 duplicates. Its own limitation controls retained the arbitrary-action-ID and equal-count/different-history problems. It had no authenticated issuer, external service, real signer, or independent custody: [Issue #239, stable action-slot experiment](https://github.com/SepehrGhanbari/Ario/issues/239#issuecomment-7191576967). This document does not claim to rerun or independently inspect that local package.
- **Adversarial design review:** CodeRabbit identified ACK replay after complete local rollback, cross-epoch semantic identity, and direct-key bypass as separate falsifiers: [Issue #239, review](https://github.com/SepehrGhanbari/Ario/issues/239#issuecomment-7190305211).
- **Current PR #536:** [PR #536](https://github.com/SepehrGhanbari/Ario/pull/536) is an open Draft research candidate. Its P-256 contract has an explicit expected-RED test for two caller-chosen intent IDs representing the same payload. The current governance-key compatibility, issuer provenance, external custody and protected key-use boundaries remain unestablished.

The evidence above is not evidence that a real Ario key, Surface TPM, independent operator, or production environment has passed these requirements.

## 3. Scope and non-goals

### In scope

- Define an issuer-authenticated and rotation-stable semantic slot.
- Bind the exact effect, policy, governance approvals and signer identity to one request.
- Specify atomic external consumption and independently verifiable latest-state behavior.
- Specify a protected signer interface that rejects replay before native key use.
- Define crash, lost-response, rollback and direct-bypass falsifiers.
- Preserve honest statuses for unavailable evidence.

### Explicitly out of scope

- Selecting a production hash, canonical serialization, signature algorithm, issuer identity or key hierarchy.
- Converting current Ario governance keys from Ed25519 to P-256. The current P-256 test candidate does not prove compatibility with the existing governance implementation.
- Selecting TPM KSP, Surface hardware, a cloud provider, public chain, HSM, enclave or commercial custodian as an accepted implementation.
- Creating or rotating any key; provisioning a provider; enabling billing; deploying a contract; sending a transaction; changing main, rulesets, host policy or trust state.
- Claiming that WORM storage, a transparency log, a blockchain transaction, a non-exportable TPM key, a Windows service SID or a database transaction alone constitutes protected key use.

## 4. Threat model and trust domains

### Principals

| Symbol | Principal | Authority |
|---|---|---|
| F | Founder / Sepehr | Existing Founder governance approval and protective veto |
| A | Ario | Existing Ario governance approval and independently effective veto |
| I | Action issuer | Attests provenance and uniqueness of a semantic action identifier; **no governance vote** |
| B | Publisher / broker / ordinary host software | Transports requests; must not control C or bypass P |
| C | External custodian | Atomically consumes a stable slot and signs evidence; **no governance vote** |
| P | Protected signer | Sole interface to the receipt-signing key; enforces at-most-once use |
| V | Independent verifier | Holds out-of-band pins and verifies C's latest state and P's receipts |

### Attacker capabilities to assume

The publisher-side attacker may:

- replay, reorder, delay, duplicate or suppress requests and responses;
- restore, clone, snapshot, replace or delete all publisher-local databases, journals, pins and application files;
- replay an old but correctly signed custodian acknowledgement without contacting C;
- rotate request nonces, epochs, request IDs or publisher-held keys;
- submit a second caller-chosen identifier for an unchanged payload;
- attempt direct use of the receipt-signing key without the approved broker;
- present stale/forked RPC results, old signed heads, or substituted custodian/verifier pins;
- interrupt the process before or after any durable write or native signing call.

A publisher administrator must be treated as able to bypass ordinary local ACLs, replace the broker executable, modify its configuration, and invoke any key operation that the operating system/provider exposes to that administrator. A distinct Windows SID, process, folder, VM, runner or cloud project alias is not proof of independent administration.

### Required trust assumptions

The design is conditional on all of the following being independently demonstrated:

1. I's identity and semantic-ID uniqueness contract are pinned outside B.
2. C's operator, identity key, records, recovery controls and latest floor are outside B's administrative and recovery domain.
3. P's private key and per-slot consumption state cannot be used, rolled back, re-enrolled or bypassed by B.
4. V's pins and latest-state policy are not writable by B.
5. F and A approvals are verified under the existing governance authority model; no custodian or infrastructure service becomes a voter.

If any assumption is unavailable, stale, ambiguous, or unverified, return `HOLD`. Missing evidence is never a `PASS`.

## 5. StableActionSlot — semantic identity independent of transport

### 5.1 Problem statement

A caller-supplied `intentId`, nonce, epoch label or request ID is not an authoritative semantic identity. If the uniqueness key includes a caller-controlled value that can be freely changed, the same logical action can be submitted in a new slot.

The current PR #536 expected-RED test demonstrates this precise limit: two requests with equal payload, policy and epoch but different caller-chosen `intentId` values obtain distinct action IDs. This is a valid counterexample, not a passing uniqueness property.

### 5.2 Issuer-authenticated source identity

For each action class, I must define a stable source identity with a documented uniqueness rule. The issuer-authenticated source tuple should contain, at minimum:

- `issuer_id`: identity of the source system/namespace, resolved through a separately pinned issuer key or trust configuration;
- `issuer_namespace`: the versioned namespace in which source IDs are unique;
- `source_record_id`: immutable ID of the originating event, command or record;
- `action_kind`: versioned type of effect;
- `target_identity`: stable identity of the affected subject/resource;
- `action_schema_version`: version of the canonical effect schema.

The issuer signs or otherwise cryptographically authenticates this tuple and the complete canonical action envelope. The verifier obtains the issuer pin from trusted configuration, never from the submitted envelope or its response.

**Important limitation:** cryptographic hashing cannot determine whether two differently named source records are “really the same action.” That semantic uniqueness claim belongs to the issuer's documented contract and source system. If the issuer can mint a second valid `source_record_id` for the same logical effect, the protocol cannot infer equivalence from the payload digest alone. That condition must be tested against the issuer's actual uniqueness rule and remain `NOT_ESTABLISHED` until then.

### 5.3 Slot derivation and effect binding

The conceptual derivation is:

```text
slot_id = H(
  DOMAIN_STABLE_ACTION_SLOT_V1 ||
  CANONICAL(issuer_id, issuer_namespace, source_record_id,
            action_kind, target_identity, action_schema_version)
)

semantic_digest = H(
  DOMAIN_SEMANTIC_EFFECT_V1 || CANONICAL(all effect-bearing fields)
)
```

This is a protocol shape, **not a selected algorithm or byte encoding**. A later implementation must choose one unambiguous typed canonical encoding, reject duplicate/unknown fields where required, specify integer/string normalization, and publish test vectors. JSON text concatenation or delimiter-based strings must not be used as an implicit canonical encoding.

The following values are deliberately **excluded** from `slot_id`:

- transport nonce and retry ID;
- current request challenge;
- current epoch label;
- receipt-signing key pin or key generation;
- publisher process ID, machine name or local database sequence.

They are included in the signed request/authorization context where relevant, but changing them must not mint a new semantic slot.

The complete authorization digest must bind at least:

- `slot_id` and `semantic_digest`;
- issuer identity, source tuple and issuer proof;
- payload/effect schema version and exact effect fields;
- policy digest and applicable scope/deployment;
- Founder and Ario decision records over the same authorization digest;
- current epoch, request challenge, sequence/head and expiry policy;
- receipt signer public-key pin and signer-instance identity;
- decision type, including veto or approval.

The signer-key pin and epoch bind **this execution attempt**; they do not define the action's semantic identity. A key rotation therefore cannot silently create a new slot or make a completed action unused.

### 5.4 Duplicate, conflict and supersession rules

For one `slot_id`:

- Same slot + same issuer proof + same semantic digest + same policy/authorization context: return the existing record or a read-only status; never create another signing authorization.
- Same slot + different semantic digest, target, action kind, issuer proof or incompatible policy: `HOLD_SLOT_CONFLICT`; preserve both byte sequences for audit; do not sign.
- Same payload + different caller retry ID, nonce, epoch or signer key: it remains the same slot.
- Different slot IDs with equal payload digests: do **not** automatically claim that one is a duplicate or that both are legitimate. Evaluate the issuer's uniqueness contract. Until that contract is established, classify the cross-ID semantic-duplicate property as `NOT_ESTABLISHED`.
- A genuine changed action must be an explicitly versioned successor from I, with a new source record and a signed `supersedes_slot_id` reference. The previous slot remains in history and is never erased or reopened. A successor is a new action, not a way to retry the old one.

An issuer is a provenance authority only. It must not gain approval/veto power by being introduced into this protocol.

## 6. Custodian consume protocol

### 6.1 Custodian record

C maintains an append-only, uniquely keyed record per `slot_id`, plus an independently verifiable monotonic `(scope, sequence, head)` state. A record must bind:

- custodian deployment and scope;
- `slot_id`, `semantic_digest`, `policy_digest` and full authorization digest;
- issuer key pin and source tuple digest;
- Founder and Ario decision digests and veto status;
- signer public-key pin and protected signer-instance ID;
- one-time signer challenge/counter;
- consume disposition and monotonic sequence/predecessor;
- the custodian's own signed receipt digest.

C must commit the unique slot before returning a positive consume acknowledgement. Concurrent calls for one slot must serialize to one record. The same exact request may obtain a read-only copy of the already committed record; a changed request for that slot must conflict and HOLD.

A WORM object store can preserve bytes, but immutability alone does not provide this transactional API, signed acknowledgement, fresh latest read, or independent recovery boundary.

### 6.2 Acknowledgement is evidence, not a reusable bearer capability

A positive response must be signed by C's separately pinned key and bind the exact request, slot, payload/policy digests, signer pin, protected signer instance, fresh signer challenge, custody sequence/head, and committed disposition.

A stale acknowledgement replayed after publisher rollback must fail because:

1. its challenge does not match P's current nonrollbackable challenge state; and
2. P's protected slot ledger already records a prior claim, or independently proves the slot was consumed.

A custodian status read may return evidence of an already committed record. It must not create a new consume event or convert an old acknowledgement into an unrestricted reusable permission. Any readback intended for P must be bound to a new challenge from P and checked against P's protected state.

If the consume commit succeeds but its response is lost, the broker must not sign based on local guesses. It may request authenticated read-only evidence of that exact committed record. If it cannot prove the exact record and fresh signer challenge, it returns `HOLD_UNCERTAIN`.

### 6.3 Independent latest floor

V must verify C's latest state against a trust root and retained floor that B cannot replace. V must reject:

- lower sequence or changed head at an already pinned sequence;
- same-sequence forks;
- missing, stale, unverified or wrong-scope state;
- publisher-supplied RPC/provider identity without independent pinning;
- custodian key substitution or re-enrolment;
- custodian restore, rollback or loss not reconciled with an independent floor.

A public transparency inclusion proof proves historical inclusion under its log assumptions, not that the included event is the current latest state. A testnet registry or two RPC endpoints agreeing at one block is not production finality or a protected signer.

## 7. ProtectedUse — mandatory key-use boundary

### 7.1 Required interface

The publisher must not receive a general-purpose `SignHash` capability. The intended boundary is one narrow operation:

```text
authorize_and_sign_once(
    issuer_envelope,
    founder_approval,
    ario_approval,
    custodian_commit,
    signer_challenge
) -> RECEIPT | EXISTING_RECEIPT | HOLD | HOLD_UNCERTAIN
```

P must independently verify the issuer proof, both governance decisions, applicable veto/revocation state, the custodian signature/pin, exact request bindings, expiry, signer pin and challenge. It must refuse any request that is not authorized for the exact slot.

The private key must be callable only from inside P. Publisher B, including its administrator, must not be able to invoke the underlying native key API directly, replace P, weaken its policy, reset its consumption state, re-enrol a key, or restore an older protected snapshot.

### 7.2 Protected state machine

The minimum fail-closed state machine is:

```text
UNSEEN
  |
  | validate issuer + governance + custodian + fresh challenge
  v
CLAIMED (durable, monotonic, irreversible for this slot)
  |
  | one native key invocation permitted
  v
RECEIPT_STORED (exact public receipt bytes retained)
```

Rules:

- P durably claims the slot **before** entering the native signing operation.
- P increments or advances a rollback-resistant monotonic state and binds the new state to `slot_id`, `semantic_digest`, authorization digest and acknowledgement hash.
- After `CLAIMED`, no retry, process restart, local restore, key rotation, epoch change or old acknowledgement may return the slot to `UNSEEN`.
- If the exact receipt bytes are durably available, an identical retry returns those same bytes and performs zero additional native calls.
- If P has a claim but cannot prove that the exact receipt was durably stored, it returns `HOLD_UNCERTAIN`. It must not invoke CNG again.
- No administrator override, reset, re-enrolment or recovery path may silently erase a claim. Destructive recovery must be visible to V as a new trust domain/identity and must require a fresh independent enrollment; it cannot inherit old authority automatically.

### 7.3 At-most-once versus exactly-once

A durable claim-before-sign protocol can provide an **at-most-once invocation policy** if the claim state and key-use boundary are genuinely nonrollbackable and unbypassable.

It cannot, by itself, guarantee exactly one successful native signature under arbitrary crashes:

- Crash after durable `CLAIMED` but before entering CNG may produce zero signatures.
- Crash during/after CNG but before durable receipt storage may leave it unknown whether a signature was produced.
- In both cases, the safe response is `HOLD_UNCERTAIN` and no second call.

Therefore, the honest guarantee for a conventional CNG call plus separately persisted state is:

`AT_MOST_ONCE_USE / POSSIBLE_ZERO_USE_ON_CRASH / UNCERTAIN_OUTCOME_FAILS_CLOSED`

A stronger `EXACTLY_ONE_SUCCESSFUL_SIGNATURE` claim requires a protected signer/provider operation with durable idempotency: the same authenticated slot token must atomically return the one stored result after recovery without executing the private-key operation again. Such a capability has **not** been established for the current Windows `NCryptSignHash` path. If the chosen hardware/provider cannot supply and demonstrate that primitive, the system must not claim exactly-once completion.

### 7.4 Why non-exportability or TPM KSP is not enough

A non-exportable key protects key material from export; it does not automatically prove that publisher administrators cannot call the signing API, bypass the broker, replay an old permission, or reset the per-slot state.

A future TPM/HSM/enclave candidate must demonstrate both:
- protected key invocation restricted to the approved P interface; and
- rollback-resistant per-slot consumption enforced at that same boundary.

An ordinary service SID, file ACL, local database, Software KSP key, or TPM-backed key with unrestricted caller access does not meet this requirement. The current PR #536 CI sample used Microsoft Software Key Storage Provider; it is not TPM or Surface evidence.

## 8. End-to-end sequence

1. **Issue:** I creates and authenticates the canonical action envelope. The slot identity is derived from I's stable source tuple.
2. **Authorize:** F and A approve the same authorization digest under the existing governance authority model. Ario veto remains independently effective; the Founder's protective veto remains. A custodian is not a voter.
3. **Challenge:** P produces a fresh challenge from its protected, rollback-resistant state and identifies its enrolled signer instance/key pin.
4. **Consume:** C validates the exact issuer and governance evidence, then atomically consumes `slot_id` and appends its signed record before returning committed evidence.
5. **Verify:** P validates C's pinned signature, exact bindings, challenge, expiry, sequence/head and its own protected latest state.
6. **Claim:** P irreversibly records `CLAIMED(slot_id, semantic_digest, authorization_digest, acknowledgement_hash)` before key use.
7. **Sign:** P invokes its native signing provider no more than once for the slot.
8. **Receipt:** P stores the exact public receipt bytes in protected durable state and advances its authenticated receipt state. It returns the receipt only after readback verification.
9. **Replay/recovery:** an exact retry returns the same stored receipt with zero new key calls. A claim without a provable receipt returns `HOLD_UNCERTAIN`; no new signing call is permitted.
10. **Audit:** V independently checks C's latest floor, P's public receipt and the linked sequence of slot/authorization/consume/sign events.

Any stage with missing, stale, inconsistent or unauthenticated evidence stops before key use.

## 9. Required invariants

| ID | Invariant | Failure disposition |
|---|---|---|
| S1 | One authenticated source action maps to one stable slot across retries, nonce/epoch changes and signer-key rotation | `HOLD_SLOT_IDENTITY` |
| S2 | Same slot cannot bind two different semantic effect digests | `HOLD_SLOT_CONFLICT` |
| S3 | A second issuer ID cannot be assumed distinct merely because its hash differs | `NOT_ESTABLISHED` until issuer uniqueness is proven |
| G1 | Founder and Ario authorize the same exact action digest; Ario veto remains independent | `REJECT/HOLD` |
| C1 | One custodian consume record exists per stable slot | `HOLD_DUPLICATE_OR_CONFLICT` |
| C2 | Positive custodian evidence follows durable unique commit | `HOLD_UNCERTAIN` if commit/readback is ambiguous |
| C3 | Publisher rollback cannot lower or replace C's accepted latest floor | `HOLD_ROLLBACK/FORK` |
| P1 | No publisher principal can invoke the protected key outside P | `NO_GO` if direct bypass succeeds |
| P2 | A slot is claimed irreversibly before any native key invocation | `NO_GO` if call can precede or bypass claim |
| P3 | At most one native invocation can occur per slot, including after full local restore | `FAIL` on any second invocation |
| P4 | Exact stored receipt replay performs zero additional native calls | `FAIL` on changed bytes or extra call |
| P5 | Claim without durable receipt never returns to unused | `HOLD_UNCERTAIN`; never re-sign |
| V1 | Custodian and signer pins/latest floor cannot be replaced by B | `HOLD/NO_GO` |

## 10. Required adversarial test matrix

These are acceptance tests to be designed and independently witnessed; they have **not** been executed by this document.

| Test | Attack/fault | Required observation |
|---|---|---|
| SLOT-01 | 32 or more concurrent identical requests for one issuer source record | Exactly one slot record; all others read the same record or HOLD; no second authorization |
| SLOT-02 | Same slot, changed payload/policy/target | `HOLD_SLOT_CONFLICT`; no key call |
| SLOT-03 | Same payload under a second issuer source ID | Evaluate against issuer uniqueness contract; never infer uniqueness from different hashes alone |
| SLOT-04 | Change nonce, retry ID, epoch and signer key while holding source action fixed | Same `slot_id`; no second consumption |
| SLOT-05 | Legitimate revised action | New issuer-authenticated source record explicitly supersedes old slot; old record remains immutable |
| AUTH-01 | Missing/altered Founder or Ario approval; Ario veto; Founder protective veto | Fail closed before key call; no new voter |
| CUST-01 | Race two independent clients consuming one slot | One committed consume record and one monotonic position |
| ACK-01 | Lose consume response after C commits; query status | Exact committed record can be proven; no second consume and no sign without fresh bound evidence |
| ACK-02 | Restore all publisher state and replay previously valid ACK without contacting C | P rejects stale challenge/used slot; zero additional native key calls |
| ACK-03 | Replay old ACK after nonce, epoch or signer-key rotation | Same slot remains consumed; zero additional calls |
| FLOOR-01 | B-only restore, deletion, fork or replacement of publisher journal | C/V latest floor detects stale/forked state; `HOLD` |
| FLOOR-02 | Attempt to reset/restore C's own records, key, pins or latest floor | Independent floor detects it or C becomes unavailable/HOLD |
| P-01 | Crash after authorization but before protected claim | No key call; safe retry only if P proves no claim and no previous use |
| P-02 | Crash after protected claim but before CNG entry | Slot stays consumed; `HOLD_UNCERTAIN`; zero retry calls (at-most-once, possibly zero use) |
| P-03 | Crash during CNG or after CNG return before receipt commit | Slot stays consumed; `HOLD_UNCERTAIN`; zero second calls |
| P-04 | Crash after receipt commit but before client response | Same receipt bytes returned; zero additional native calls |
| P-05 | Publisher administrator calls CNG directly or substitutes broker executable | Direct call denied by protected boundary; otherwise `NO_GO` |
| P-06 | Restore/clone protected signer state, reset hardware or re-enrol key | Old state cannot be silently accepted; independent floor detects identity/state reset |
| NET-01 | Custodian unavailable, stale/forked RPC, wrong scope, forged ACK, lost ACK | Fail closed before key use |
| KEY-01 | Key rotation or revocation with an already consumed slot | Old slot cannot be reopened or signed using the new key |

Tests must record exact source commit, slot and request digests, pre/post protected counters, CNG `ENTER/RETURN` observations, receipt bytes/hashes, process exit codes, recovery actions and cleanup. A broker-generated count is not independent hardware attestation; that limitation must be labeled. Preserve RED evidence and use fresh run IDs for new runs.

## 11. Gate mapping

The existing single-exit trials A–F remain mandatory and are not replaced by this protocol:

- **A:** valid synthetic Founder + Ario approvals and external custodian commit before one protected key invocation.
- **B:** publisher-only rollback and replay; same request/old ACK must not produce another key invocation.
- **C:** publisher admin cannot change, restore, rotate, re-enrol or impersonate C's identity, ledger, pin or recovery path.
- **D:** unavailable, stale, forged, wrong-scope, lost-ack and malformed cases fail closed before key use.
- **E:** C's own rollback/restore is detected by a genuinely separate floor, otherwise HOLD.
- **F:** crash/replay windows prove at-most-once invocation; exact receipt replay has zero additional calls.

Add ACK-02 and P-05/P-06 as explicit extensions. Do not repeat G8/G9 local signer loops or count same-admin SIDs as independent custody.

Only after the operator and recovery domains are evidenced and all required synthetic trials pass may the status advance to `GO_FOR_NEXT_SYNTHETIC_TEST`. That status is not permission for a real Ario key, Genesis, trust activation, production or automatic merge.

## 12. Implementation decision record — still open

The following choices require a separate reviewed decision before code:

1. Issuer identity and source systems for each action class; evidence that source IDs are unique and immutable.
2. Canonical typed encoding and hash algorithm, with published cross-language vectors.
3. Governance envelope integration with the existing Ed25519 Founder/Ario roles; no silent conversion to P-256.
4. Custodian operator, account, recovery authority, key pin and independently retained latest floor.
5. Protected signer technology and proof that B cannot bypass P or reset per-slot state.
6. Whether the selected signer can supply durable idempotent result recovery. If not, accept only the stated at-most-once/uncertain semantics and do not call it exactly-once.
7. Independent measurement of native key invocations and the limits of that measurement.

No choice is silently made by this document. In particular, GCS, Sepolia, Software KSP, TPM KSP, Surface, HSM or an enclave is not selected or approved here.

## 13. Current disposition

```text
DESIGN=REVIEWABLE_DRAFT
IMPLEMENTATION=NOT_STARTED
ISSUER_AUTHENTICATED_SEMANTIC_SLOT=NOT_ESTABLISHED
INDEPENDENT_CUSTODY=NOT_ESTABLISHED
PROTECTED_KEY_USE=NOT_ESTABLISHED
ACK_REPLAY_RESISTANCE=NOT_TESTED
DIRECT_KEY_BYPASS_RESISTANCE=NOT_TESTED
AT_MOST_ONCE_PROTECTED_INVOCATION=NOT_ESTABLISHED
EXACTLY_ONE_SUCCESSFUL_SIGNATURE=NOT_ESTABLISHED

GENESIS=NO_GO
TRUST_ACTIVATION=NO_GO
PRODUCTION=NO_GO
MERGE=NOT_AUTHORIZED_BY_THIS_DOCUMENT
```

The next useful review is adversarial source/design review of this document against Issue #239 and the current PR #536. It should challenge issuer uniqueness, full-rollback ACK replay, protected key-use bypass, counter-reset/re-enrolment and the at-most-once versus exactly-once boundary. It should not start another implementation or local signer test by default.
