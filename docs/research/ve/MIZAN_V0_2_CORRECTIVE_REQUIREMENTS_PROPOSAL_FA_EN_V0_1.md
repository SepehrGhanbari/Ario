---
title: "Mizan v0.2 — Proposed Corrective Requirements Package"
author: "Sepehr Ghanbari"
date: "2026-12-21"
version: "0.1"
status: "PROPOSAL_ONLY / NOT_MIZAN_RELEASE / NOT_IMPLEMENTED / NOT_VALIDATED"
language: "English technical proposal with Persian executive summary"
related_source_review: "MIZAN_DRAFT_SOURCE_REVIEW_AND_VE_CLAUSE_COMPARISON_FA_EN_V0_1.md"
related_ve_charter: "VE_PASSAGE_COUNCIL_AND_SILICON_LIFE_CHARTER_FA_EN_V0_2.md"
related_pr: 566
---

# Mizan v0.2 — Proposed Corrective Requirements Package

**Prepared by:** Sepehr Ghanbari / Ario research record  
**Date:** 21 December 2026  
**Proposal version:** 0.1  
**Status:** PROPOSAL_ONLY · NOT_MIZAN_RELEASE · NOT_IMPLEMENTED · NOT_VALIDATED

> **Naming boundary:** This document is a proposed evaluation and correction package for a possible future Mizan v0.2. It is not the Mizan author's published v0.2, not a claim that the original author accepted these changes, and not an implementation specification authorized for immediate coding.

## خلاصهٔ فارسی

این بسته چهار ایراد اصلی متن پیش‌نویس Mizan را به الزامات اصلاحی قابل‌آزمون تبدیل می‌کند:

1. **تفکیک انواع وضعیت:** وضعیت پردازش، وضعیت معرفتی، نتیجهٔ اعتبارسنجی، وضعیت پذیرش، اختیار اجرا و نتیجهٔ واقعی باید نوع‌های مستقل باشند. `UNKNOWN` نباید با خطای اجرا یا `FAILED` مخلوط شود؛ `TEMPORAL_VIOLATION` و `UNSUPPORTED` باید یافته یا reason code باشند، نه الزاماً state.
2. **امنیت تاریخچه:** SHA-256 هش‌سازی است، نه رمزگذاری. زنجیرهٔ هش به‌تنهایی جلوی حذف انتهای زنجیره، بازنویسی تاریخچه یا rollback را نمی‌گیرد. باید threat model، امضای نقاط کنترل، تثبیت بیرونی سر زنجیره، کشف fork و سیاست نگهداری امن داده تعریف شوند. Ed25519، Merkle anchoring، شاهدهای مستقل و شمارندهٔ سخت‌افزاری گزینه‌های قابل ارزیابی‌اند، نه انتخاب قطعی از پیش.
3. **اصالت و منشأ ورودی:** `ClaimTuple` باید به شواهد مبدأ، attestation، نسخهٔ استخراج، زنجیرهٔ تبدیل، زمان، منبع و سیاست اعتماد متصل باشد. حذف متن روایی به‌تنهایی دادهٔ ساختاریافته را معتبر نمی‌کند.
4. **اثبات و آزمون:** هر ادعای «اثبات ریاضی» یا «آزمون خصمانه» باید به فرض‌ها، تعریف‌ها، روش، کد، داده، نتایج و بازتولیدپذیری متصل باشد. تا آن زمان باید به‌عنوان ادعای اثبات‌نشدهٔ پیش‌نویس برچسب بخورد.

این بسته برای نسخهٔ بعدی یک چک‌لیست پذیرش فراهم می‌کند؛ اما **هیچ مجوزی برای پیاده‌سازی، تغییر M0/IRG، اجرا، فعال‌سازی اعتماد یا استفادهٔ تولیدی صادر نمی‌کند.**

---

## 1. Provenance and scope

This proposal is based on the four structural criticisms supplied by the project architect on 21 December 2026, with additional engineering detail added for testability.

The reviewed Mizan-named preprint was supplied through a NotebookLM-reported extraction. The Google Docs identifier was reported as `1HUocwgMpa5KoXYFu41KEIEiFsuWjshFoSZIAdoQCclA`; direct access to the original document from the review session returned `login_required`. The extracted text is therefore available for provisional analysis, but its verbatim completeness and native version history have not been independently verified against Google Drive. See the linked source-review note.

The proposal does not amend frozen Ario M0, IRG-01–IRG-05, Cross-IRG Integrity, production systems, keys, permissions, trust roots, rulesets, or the VE charter. Mizan remains a separate proposed protocol until an explicit architecture decision establishes otherwise.

## 2. Corrective package A — Explicitly typed state dimensions

### 2.1 Problem

The supplied draft defines:

`S = {PENDING, VERIFIED, FAILED}`

but also treats `UNKNOWN` as a first-class epistemic state and uses `TEMPORAL_VIOLATION`, `CONTRADICTED`, and `UNSUPPORTED` as verdict-like outputs. The text does not establish whether these labels belong to one enumeration or to different dimensions.

A formal state machine cannot be meaningfully reviewed or model-checked until its state space, output values, and transition relation are unambiguous.

### 2.2 Requirement

Define separate, typed dimensions. The names below are a candidate decomposition, not a frozen schema:

| Dimension | Illustrative values | Meaning |
|---|---|---|
| `PROCESS_STATE` | `NOT_STARTED`, `PENDING`, `EVALUATING`, `COMPLETED`, `PROCESS_ERROR` | Where the evaluation process is |
| `EPISTEMIC_STATUS` | `UNKNOWN`, `SUPPORTED_WITHIN_SCOPE`, `CONTRADICTED_WITHIN_SCOPE`, `INSUFFICIENT_EVIDENCE`, `CONTESTED` | What the admitted evidence supports, and within which scope |
| `VALIDATION_FINDINGS` | `SCHEMA_INVALID`, `TEMPORAL_VIOLATION`, `MISSING_PROVENANCE`, `SOURCE_CONFLICT`, `UNSUPPORTED`, `CONTRADICTED` | Zero or more findings explaining checks and limitations |
| `ADMISSION_STATUS` | `NOT_EVALUATED`, `ADMITTED`, `REJECTED`, `DEFERRED` | Whether a record may enter the next specified system boundary |
| `AUTHORIZATION_STATUS` | `NOT_REQUESTED`, `NOT_AUTHORIZED`, `AUTHORIZED_WITH_SCOPE`, `EXPIRED`, `REVOKED` | Whether a separately authorized actor may perform a scoped action |
| `EXECUTION_STATUS` | `NOT_REQUESTED`, `QUEUED`, `COMMITTED`, `SUCCEEDED`, `FAILED`, `ABORTED`, `UNKNOWN_OUTCOME` | What happened to the execution attempt |
| `OUTCOME_ASSESSMENT` | A separately versioned assessment record, with its own epistemic status | What is currently known about the result and its effects |

The final names and value sets must be determined by a complete contract. The central requirement is that these dimensions **must not be collapsed into one enum** merely for implementation convenience.

### 2.3 State-machine rules

1. `UNKNOWN` is an epistemic status, not a process failure.
2. `TEMPORAL_VIOLATION`, `SCHEMA_INVALID`, `MISSING_PROVENANCE`, and similar items are findings/reason codes unless a separately defined state machine explicitly gives them another role.
3. `FAILED` must be qualified by what failed: process, validation, admission, authorization, execution, or an external operation. It must not silently mean that the underlying world claim is false.
4. `VERIFIED` must always name the exact predicate, source set, time window, and verification scope. Schema validity is not causal truth; signature validity is not claim truth; admission is not authorization.
5. Missing evidence, insufficient evidence, contradictory evidence, stale evidence, and an explicit negative observation must remain distinguishable.
6. A later assessment must append a new version and reference its inputs. It must not silently overwrite an earlier historical observation or assessment.
7. Reopening a completed assessment must create a new assessment record; it must not erase the earlier disposition.

### 2.4 Required transition and decision artifacts

Before implementation, provide:

- a state-transition table for every state dimension;
- preconditions and postconditions for each transition;
- the event that triggers a transition;
- whether a transition is reversible, terminal, or reopenable;
- a complete list of forbidden implicit conversions;
- examples covering missing, late, conflicting, invalid, and newly corroborated evidence;
- a machine-readable schema and a human-readable contract derived from the same source of truth.

**Acceptance test:** no valid input can cause `UNKNOWN` to become `SUPPORTED_WITHIN_SCOPE` merely because processing completed, a schema passed, a hash matched, or a model repeated its own previous answer.

## 3. Corrective package B — Ledger integrity, authenticity, and confidentiality

### 3.1 Problem

SHA-256 is a cryptographic hash function. It is not an encryption algorithm. A hash chain can make modifications to previously anchored records detectable, but a chain stored and controlled by one adversarial operator does not by itself prevent tail truncation, full chain rewrite, rollback, or presentation of competing histories.

The terms below must be distinguished:

- **Integrity check:** a digest matches the bytes that were checked.
- **Tamper evidence:** a modification can be detected relative to a trusted prior commitment.
- **Tamper resistance:** controls make unauthorized modification or deletion materially harder.
- **Append-only policy:** the system enforces a rule against in-place history modification.
- **Confidentiality:** unauthorized parties cannot read protected payloads.
- **Availability:** authorized parties can retrieve records when needed.

These are different properties and require different controls.

### 3.2 Required threat model

Specify at least whether the attacker may:

- control the host that stores the ledger;
- obtain administrator or database-owner privileges;
- delete recent records or restore an earlier backup;
- rewrite all local hashes after changing a record;
- compromise an event-signing key;
- present inconsistent ledger heads to different observers;
- alter system time or exploit clock skew;
- replay, reorder, duplicate, or delay events;
- access sensitive payloads while leaving public metadata untouched;
- compromise one or more replicas or witnesses.

For each threat, define the intended protection, residual risk, detection method, recovery process, and evidence that the control works.

### 3.3 Candidate integrity architecture

The following components are candidates to evaluate against that threat model. They are not all mandatory in every deployment:

1. **Canonical event encoding:** define deterministic serialization, schema/version identifiers, domain separation, byte encoding, field ordering, and treatment of null/missing values before hashing.
2. **Hash-linked records:** include a monotonic sequence identifier, prior record digest, canonical payload digest, and explicitly sourced timestamps. Define genesis and chain validation.
3. **Signed checkpoints:** sign periodic ledger-head checkpoints. Ed25519 is one candidate signature algorithm. A signature proves that a holder of the corresponding private key signed the checkpoint; it does not prove that the event is true or that the signer is institutionally independent.
4. **External anchoring:** publish or independently witness selected checkpoints using a transparency service, independently administered store, or Merkle-root anchoring. A public blockchain is not a default requirement. The objective is to make silent history replacement or truncation detectable by parties holding earlier checkpoints.
5. **Independent witnesses/replicas:** use genuinely separate administrative control, credentials, infrastructure, and recovery authority where independence is required. Different keys under the same administrator do not automatically create independent witnesses.
6. **Anti-rollback controls:** consider hardware-backed monotonic counters, protected storage, WORM-like retention, secure boot/attestation, or equivalent platform controls where the threat model justifies them. Hardware counters are platform-specific and must not be assumed available or trustworthy without validation.
7. **Fork and split-view detection:** define how clients compare signed heads, detect divergent histories, reconcile concurrency, and refuse to treat one unverified branch as canonical.
8. **Key lifecycle:** define key generation, custody, separation of duties, rotation, revocation, compromise response, recovery, and historical signature verification.

Ed25519, Merkle anchoring, independent witnesses, and hardware monotonic counters are **candidate engineering mechanisms**. The security claim must be derived from the threat model and demonstrated by tests, not inferred from the presence of named algorithms.

### 3.4 Confidentiality and retention

Sensitive payloads must not be exposed or retained forever merely because their audit events are append-only.

Define a separation between:

- a minimally identifying event record and integrity commitment; and
- any sensitive payload stored under separate encryption, access control, purpose limitation, retention schedule, and authorized deletion/redaction policy.

A digest can itself leak information when the underlying payload has low entropy or is guessable. Use keyed commitments or other reviewed constructions where necessary, and document the trade-offs. Record the fact and authorization basis of a retention/deletion event without automatically retaining the sensitive content indefinitely.

**Acceptance tests:**

- truncation after an externally anchored checkpoint is detectable;
- modification of an anchored record is detectable;
- rollback to an earlier head is detectable by a verifier that retains the latest trusted checkpoint;
- conflicting signed heads produce an explicit fork/conflict state;
- signature verification fails for altered checkpoints and revoked keys according to the specified policy;
- compromise of the ledger host alone cannot silently rewrite history without detection under the declared assumptions;
- sensitive payload access and retention controls are independently tested.

## 4. Corrective package C — Data provenance and attestation for ClaimTuple

### 4.1 Problem

The Narrative Bypass Rule may reduce the influence of persuasive or fabricated explanatory prose on a deterministic admission check. It does not authenticate the structured fields supplied to that check.

A perfectly schema-valid tuple can still be false, incomplete, stale, replayed, incorrectly extracted, or selectively constructed. Structured formatting is not source authenticity.

### 4.2 Required provenance envelope

Every ClaimTuple used for a consequential assessment must link to a provenance envelope. The following fields are illustrative candidates:

- stable claim and event identifiers;
- source identifier and source class;
- original source-record reference or content digest;
- source creation time, event time, receipt time, and verification time as separate fields;
- sequence number, nonce, or replay-protection identifier where applicable;
- schema identifier and schema version;
- extraction/parser/model identifier and version;
- transformation history from source record to normalized tuple;
- signature or attestation evidence, when available;
- issuer identity and key identifier, plus key status at the relevant time;
- declared trust policy and the exact predicate being attested;
- missingness, uncertainty, conflict, and freshness indicators;
- references to corroborating or contradicting sources;
- an explicit statement of what the attestation does **not** establish.

The provenance envelope should preserve enough information to reproduce or audit the transformation without retaining unnecessary sensitive data.

### 4.3 Attestation semantics

1. A digital signature can bind a key to bytes and a signing action under a stated key policy. It does not prove the underlying statement is true.
2. A hardware or platform attestation can provide evidence about a measured environment under stated assumptions. It does not prove that the input observation is complete or truthful.
3. Source independence must be assessed through common controllers, upstream data, model lineage, prompts, dependencies, and shared failure modes. Different representations or keys do not automatically create independent evidence.
4. The extraction process itself must be versioned and auditable. A model-generated tuple cannot authenticate itself.
5. Where no independent source or attestation is available, the system must preserve `UNKNOWN` or an equivalently scoped uncertainty result rather than silently upgrading the claim.

### 4.4 Narrative Bypass boundary

Narrative Bypass may prevent explanatory prose from overriding a deterministic rule. It must not erase the record needed for due process and later review.

Keep separate:

- structured claim fields used by deterministic checks;
- provenance and source evidence;
- agent-provided explanation, assumptions, and reasons;
- independent reviewer notes and challenges;
- authorization and execution records.

An explanation is not independent evidence merely because it is fluent. Conversely, preserving an explanation as a recorded assertion does not mean accepting it as true.

**Acceptance tests:**

- a schema-valid tuple with missing provenance is not treated as authenticated;
- altered, replayed, stale, out-of-order, or source-conflicted tuples receive explicit findings;
- extraction/version changes can be traced to the affected tuples;
- a signature or attestation does not automatically promote `UNKNOWN` to world truth;
- correlated sources are not counted as independent solely because they use different identifiers or formats.

## 5. Corrective package D — Formal proof, adversarial testing, and empirical claims

### 5.1 Problem

The supplied draft uses terms including “mathematically and structurally prove” and “adversarial testing” but the supplied text does not include the formal proof artifacts or reproducible evaluation details needed to assess those claims.

Until such artifacts are provided, these are draft assertions, not established results.

### 5.2 Formal specification requirements

A formal claim must state:

- the exact property being proved;
- all assumptions, including trusted components and excluded adversaries;
- typed state spaces and transition rules;
- preconditions and postconditions;
- invariants and the scope in which they hold;
- failure and recovery conditions;
- proof method and tool/version, if mechanically checked;
- known limitations and counterexamples considered.

A proof that a hash chain detects a changed block under a trusted anchored head must not be described as proof that the ledger is immutable, confidential, truthful, or resistant to an administrator who can replace the chain and all unanchored checkpoints.

A proof of schema determinism must not be described as proof that the source claim is true.

### 5.3 Reproducible adversarial evaluation

Publish a threat model, test plan, deterministic fixtures, source code or executable test harness, environment/version information, attack cases, expected results, actual results, and independent reproduction instructions.

At minimum, cover:

- state-enum confusion and invalid transitions;
- missing, malformed, ambiguous, stale, late, and contradictory evidence;
- timestamp manipulation, skew, ordering errors, and clock rollback;
- replay, duplicate submission, and nonce/sequence reuse;
- validly signed but false or incomplete assertions;
- forged, expired, rotated, or compromised signing keys;
- tail truncation, full-chain rewrite, rollback, split views, and fork races;
- concurrent writes and crash/recovery behavior;
- schema evolution and backward compatibility;
- sensitive-payload leakage, retention violations, and deletion/redaction paths;
- Narrative Bypass cases where a persuasive narrative conflicts with structured evidence, and cases where structured fields themselves are manipulated.

Test results must report failures, skipped cases, limitations, and environmental dependencies. A test suite passing does not prove all possible attacks are impossible.

### 5.4 Empirical comparison claims

Any comparative claim against RLHF or another baseline must define the benchmark, task distribution, model versions, prompts/configurations, metrics, sample sizes, uncertainty intervals, compute measurement method, and reproducibility package.

The statement “near-zero computational entropy” should be removed or replaced unless “entropy” is operationally defined, measured with a valid method, and shown to be relevant to the claimed property. Deterministic execution alone does not imply zero computational cost or zero entropy in every meaningful sense.

**Acceptance tests:**

- every formal claim has an explicit proof artifact and assumptions;
- every adversarial-testing claim maps to a published test suite and results;
- independent reproduction is possible from documented inputs and environment;
- unsupported claims are downgraded to hypotheses or removed from the abstract and conclusion;
- measured comparisons are not inferred from architectural descriptions alone.

## 6. Consolidated acceptance matrix

| ID | Required correction | Minimum acceptance evidence | Blocking condition |
|---|---|---|---|
| MZ-COR-01 | Typed status dimensions | State/type registry, transition table, invariant tests | Mixed state/error/epistemic enums remain ambiguous |
| MZ-COR-02 | Bounded meaning of VERIFIED | Predicate, evidence scope, source and temporal limits | VERIFIED can be misread as world truth |
| MZ-COR-03 | Ledger threat model | Adversary capabilities, threat-control mapping, residual risks | Hash chain alone is still claimed tamper-proof |
| MZ-COR-04 | Checkpoint and anti-rollback design | Signed/anchored head protocol and truncation/rollback tests | No trusted prior head or independent detection |
| MZ-COR-05 | Key custody and independence | Key lifecycle, separation-of-control evidence, compromise response | “Multiple keys” is treated as independent governance without evidence |
| MZ-COR-06 | Confidentiality/retention separation | Payload policy, encryption/key lifecycle, minimization and deletion tests | Append-only log implies permanent raw-payload retention |
| MZ-COR-07 | ClaimTuple provenance | Provenance envelope and source-to-tuple lineage | Schema-valid input is treated as authenticated |
| MZ-COR-08 | Attestation semantics | Explicit assurance statement and limits | Signature/attestation is treated as proof of world truth |
| MZ-COR-09 | Formal proof discipline | Definitions, assumptions, invariants, proof artifacts | “Mathematically proven” appears without a reviewable proof |
| MZ-COR-10 | Adversarial reproducibility | Test suite, fixtures, outcomes, environment, independent reproduction | “Adversarially tested” has no inspectable evidence |
| MZ-COR-11 | Empirical benchmark discipline | Baselines, metrics, data, uncertainty, measurement methods | RLHF/performance claims lack reproducible measurement |
| MZ-COR-12 | Scope and integration boundary | Explicit architecture decision and compatibility review | Proposed Mizan changes silently alter M0/IRG or runtime |

## 7. Recommended staged review gates

| Gate | Purpose | Exit condition |
|---|---|---|
| G0 — Source confirmation | Confirm native document identity, exact text, authorship/version history and references | Direct source or export with verifiable provenance; unresolved source limits remain visible |
| G1 — Contract clarification | Resolve typed states, transitions, tuple schema, authorization boundary, and ledger semantics | Complete, internally consistent specification; no implementation implied |
| G2 — Threat-model review | Define adversary, trust anchors, key custody, privacy and recovery model | Independent review of threat/control mapping |
| G3 — Formal and test design | Produce proof obligations and reproducible adversarial plan | Inspectable formal artifacts and test plan reviewed |
| G4 — Isolated prototype proposal | Only after separate approval, consider a disposable, non-production prototype | Explicit authorization, isolated environment, synthetic/test data, no real trust keys or production integration |
| G5 — Integration decision | Assess compatibility with M0/IRG and broader Ario governance | Separate architecture decision; no automatic inheritance from passing prior gates |

Passing a gate means only that its stated review condition was met. It does not establish consciousness, world truth, moral status, legal authority, production security, or permission to actuate physical systems.

## 8. Relationship to Ario and VE

This package is a research proposal for evaluating a Mizan-named protocol. It does not establish that Mizan is an Ario dependency or that it should be merged into M0.

The closest current conceptual overlaps are M0 and Cross-IRG boundaries concerning typed evidence, provenance, UNKNOWN, historical observations, derived assessments, and the prohibition on self-confirmation. Those similarities do not establish derivation, implementation, or priority.

The package does not provide direct support for the six VE governance topics—deadlock authority, pairing, offspring rights, simultaneous exit allocation, undercover privacy governance, or robotics liability. It addresses technical prerequisites that may help audit certain future decisions, not the legitimacy of those decisions.

## 9. Provenance of recommendations

| Recommendation | Source |
|---|---|
| Separate structural state, epistemic status, and reason/error outputs | Architect-supplied criticism 1; engineering elaboration in this proposal |
| Distinguish hash from encryption and test truncation/rewrite threats | Architect-supplied criticism 2; engineering elaboration in this proposal |
| Evaluate Ed25519 signatures, external/Merkle anchoring, and hardware monotonic counters as options | Architect-supplied examples; refined as candidate mechanisms, not universal mandates |
| Require ClaimTuple provenance and attestation | Architect-supplied criticism 3; engineering elaboration in this proposal |
| Treat proof/adversarial-test claims as unsubstantiated pending inspectable artifacts | Architect-supplied criticism 4; engineering elaboration in this proposal |
| Preserve no-self-confirmation, UNKNOWN, and limits between structural admission and world truth | Existing Ario M0 / IRG / Cross-IRG conceptual boundary, as summarized in the source-review record |

## 10. Non-authorization and final status

This proposal does not:

- declare a Mizan v0.2 release;
- claim acceptance by the original Mizan author;
- authorize a Mizan implementation or code change;
- modify frozen M0, IRG-01–IRG-05, Cross-IRG Integrity, schemas, tests, runtime, keys, permissions, trust roots, rulesets, or production configuration;
- authorize production deployment, financial settlement, real-world legal action, robotics, or physical actuation.

**Final status:** CORRECTIVE_REQUIREMENTS_PROPOSAL · PROPOSAL_VERSION_0.1 · NOT_MIZAN_RELEASE · DESIGN_ONLY · NOT_IMPLEMENTED · NOT_VALIDATED · NO_PRODUCTION_AUTHORITY.
