# H1 Adversarial Contract Review v0.1

**Date:** 2026-12-12  
**Review type:** independent desk-based adversarial review of the pinned text contract; not an external human peer review, implementation test, or execution result  
**Target:** `ARIO_FUNCTIONAL_E_H1_STATE_EVIDENCE_CONTRACT_V0_1.md`  
**Target blob reviewed:** `6ce06181c0e1082b9e932c3afb6acb54c7d10624`  
**Branch:** `integration/cognitive-consolidation-20261205`  
**Main baseline:** `00fbddf289f395a41d219377ffc746f971f6d188`

> This review challenges the contract as if two independent teams were required to implement it and an adversary were allowed to supply misleading, incomplete, duplicated, stale, contradictory, or maliciously encoded inputs. It is a desk review of the specification only. No implementation, model, test suite, or live data was executed. It is not represented as an external independent reviewer’s opinion.

## 1. Executive disposition

**Overall: MAJOR REVISION REQUIRED / H1 HOLD.**

| Challenge question | Current answer | Reason |
|---|---|---|
| Can two independent implementers produce the same result? | **NO — not yet specified tightly enough.** | The logical layers and intended invariants are described, but field algorithms, schema constraints, canonical serialization, numeric semantics, temporal tie handling, and concurrent revision behavior remain open or prose-defined. |
| Can every E change be traced to evidence, rule, and time? | **PARTIALLY — the architecture aims for this, but does not yet guarantee it.** | The proposed receipts and basis refs are useful; exact dependency digests, claim-level derivation, evaluation-time binding, admission/CA version binding, and concurrent branch handling still need formal rules. |
| Can deceptive inputs create a plausible but unjustified update? | **YES — several credible paths remain.** | Forged/backdated temporal metadata, incomplete source-dependency graphs, document-level over-admission, status/value inconsistencies, stale permission/option snapshots, ambiguous conflict resolution, and parser/canonicalization differences can produce apparently valid transitions unless an external trusted boundary and deterministic validation rules are specified. |

This disposition does not say that E is impossible or that the conceptual design is unsound. It says that the current text is not yet a deterministic implementation contract, an authenticated evidence pipeline, or a sufficient defence against adversarial input.

## 2. Review boundary and assumptions

The review tests three layers separately:

1. **Specification determinism:** would two teams interpret the same valid input identically?
2. **Transition traceability:** can every semantic field delta be reconstructed from exact input versions, rules and temporal context?
3. **Adversarial robustness:** can an input that looks structurally admissible trigger an unjustified or mis-scoped change?

The attacker is assumed able to submit or influence records, metadata, timestamps, source references, document contents, and event ordering. The attacker is not assumed able to break a correctly implemented cryptographic hash. A hash is nevertheless not treated as proof of source authenticity, truth, independence, or correct admission.

The contract is evaluated **conditional on the supplied ADM and CA records**. Unless their upstream generation and trust anchors are separately validated, H1 cannot claim to validate the authenticity or correctness of the admission or causal-assessment process itself.

## 3. Principal findings

### F-01 — No executable field transition is defined
**Severity: CRITICAL**

The contract gives field meanings, a dependency map, and a reference sequence. It does not provide complete field algorithms or typed input/output constraints. For several fields, independent implementers can reasonably choose different values or status transitions while both claiming conformance.

Examples:
- V does not define how an ordinal rubric maps an outcome to a category when assessors disagree.
- C does not define a complete mapping from CA result/uncertainty to E status/value.
- U names uncertainty dimensions but does not define their typed representations or aggregation prohibition at schema level.
- A does not define the completeness test for an option menu or how knowledge/awareness at decision time is established.
- R does not specify an authoritative, time-stamped permission/capability source or the exact transition at expiry.

**Required closure:** publish a normative typed schema and field-specific transition tables or pure reference algorithms, including invalid-input behavior and exact status/value compatibility.

### F-02 — Canonicalization and digest identity are unresolved
**Severity: CRITICAL**

The contract requires semantic and receipt digests but leaves canonicalization and hash rules open. Two implementations can agree on logical values yet hash different bytes because of:
- object-key ordering;
- absent field versus explicit null;
- number formatting and floating-point representation;
- Unicode normalization;
- timestamp/offset normalization;
- array ordering where array semantics are sets rather than sequences;
- duplicate JSON keys;
- escaping and serialization differences.

**Required closure:** define one canonical serialization profile, digest algorithm/version, Unicode policy, numeric representation, null/absence semantics, array ordering semantics, duplicate-key rejection, and test vectors. Do not compare digests across implementations until those rules are fixed.

### F-03 — The external admission boundary is named but not validated
**Severity: CRITICAL**

ADM is explicitly external to E, which is the correct architectural separation. However, the contract does not establish who may issue ADM decisions, what evidence authenticates that issuer, how policy versions are pinned, how conflicts/appeals are resolved, or how admission decisions are revoked and replayed. A malicious or faulty ADM producer can admit a false, irrelevant, manipulated, or wrong-scope claim. E can then make a perfectly traceable but substantively unjustified update.

**Required closure:** state the trust assumptions and threat boundary for ADM; define issuer identity/authentication, policy digest, decision signature or equivalent integrity control, claim-level scope, review/revocation rules, and an explicit status for an admission whose authority is not independently authenticated. H1 must report “correct relative to supplied ADM” separately from “ADM itself validated.”

### F-04 — Source dependency completeness is not guaranteed
**Severity: HIGH**

The contract now records dependency coverage as COMPLETE/PARTIAL/UNKNOWN, which is necessary, but it still cannot infer unknown derivation links. An attacker can publish the same claim through several apparently distinct sources, omit shared upstream ancestry, and create false apparent corroboration. Content-identical duplicates are detectable; paraphrased or partially transformed copies may not be.

**Required closure:** make independence a separately assessed attribute, never infer it from different URLs or publishers; preserve derivation uncertainty; use adversarial fixtures where multiple sources share an undisclosed upstream origin. If dependency coverage is unknown, the system must not count the reports as independent confirmations.

### F-05 — Claim-level admission needs an enforceable locator model
**Severity: HIGH**

The contract requires claim/segment references and partial admission, but stable claim IDs and segment boundaries are not defined. Page/line offsets can drift when a document is revised; one large passage may contain several distinct propositions; one proposition may span several segments.

**Required closure:** define immutable claim/segment locators bound to the exact content digest (for example, stable annotation IDs plus byte/character/page anchors under a specified extraction version). Reject a claim locator whose source digest or extraction version does not match. A document-level admission must never silently authorize an unlisted claim.

### F-06 — Temporal authenticity and trusted ordering are unresolved
**Severity: CRITICAL**

P must be a genuine pre-outcome forecast, but the contract does not specify how forecast creation time is trusted. A user-supplied timestamp can be backdated. Processing time is not necessarily event time. Multiple clocks may disagree, and the system lacks a rule for uncertainty intervals that overlap the outcome time.

**Required closure:** bind forecast capture to an authenticated append-only receipt or other declared trusted timestamp mechanism; define clock source, clock uncertainty, time-zone handling, and ordering semantics. When forecast-before-outcome cannot be established, P must not qualify for D. Do not silently infer order from timestamps supplied by the same untrusted source.

### F-07 — Status and validity dimensions lack a complete compatibility matrix
**Severity: HIGH**

The contract separates support status from validity status, but does not define which combinations are permitted or how downstream consumers must interpret them. For example, can a field be SUPPORTED but EXPIRED? It may be historically supported while no longer valid for current repair planning. Without a formal compatibility matrix, one implementation may clear the value while another preserves it and changes only validity.

**Required closure:** specify the state product explicitly: support status × validity status × value presence × basis requirements, with field-specific constraints. Require consumers to request an explicit as-of time and reject expired/revoked values for current-state use unless a field rule says otherwise.

### F-08 — The meaning of “same input” is not fixed
**Severity: HIGH**

The contract calls for replay determinism and says some event orders may be non-commutative, but does not define the event-set identity or the resolution of concurrent updates based on the same parent state. A last-write-wins implementation can lose one valid update; another may create a merge state; a third may reject both.

**Required closure:** define event identity, idempotency keys, duplicate delivery semantics, stale-parent handling, concurrent branch merge/rejection, and deterministic conflict records. No silent last-write-wins. A transition must bind the exact parent semantic digest and reject or explicitly reconcile an unexpected parent.

### F-09 — R is time-dependent but its evaluation clock is not an input
**Severity: HIGH**

R may change because a deadline passes or permission expires even when no evidence arrives. The projection procedure does not yet require an explicit `evaluation_time`/as-of instant and clock source as a semantic input. A projector that reads its local system clock can produce different E states on replay or across machines.

**Required closure:** pass an explicit, authenticated or test-fixture-controlled `evaluation_time` into projection; bind it to the semantic state and receipt. Require explicit permission/capability snapshot refs and validity intervals. Never use the machine wall clock implicitly.

### F-10 — Status labels can be structurally valid but semantically inconsistent
**Severity: HIGH**

The contract adds useful minimum invariants, but has no full field/status/value truth table. Example: a field could be `SUPPORTED` with `value=null`, no basis refs, and an expired validity record; or `DISPUTED` with only one admitted source. A permissive schema may accept such an object, while a stricter implementation rejects it.

**Required closure:** encode cross-field and field-local constraints in normative validation rules. The validator must fail closed on impossible status/value/basis combinations. Provide positive and negative JSON test vectors for every combination.

### F-11 — Causal status is not reducible to a generic “CA result”
**Severity: HIGH**

The CA interface lists estimand, assumptions and result status, but does not set the minimum evidence conditions for SUPPORTED/CONTRADICTED or the relationship between statistical uncertainty and identification failure. A causal estimate with a wide interval, a failed overlap test, or a violated identification assumption could be mapped differently by two teams.

**Required closure:** define per-task CA adjudication rules, estimand-specific acceptance, sensitivity/diagnostic requirements and mapping to C. If the required design assumptions are not met, C remains UNKNOWN or DISPUTED as predeclared. The contract must not imply that a significant association equals causal identification.

### F-12 — A can encode hindsight and confuse feasibility with awareness
**Severity: HIGH**

A combines capability, access, knowledge/awareness, permission, time, cost and safety. These are distinct. A tool may technically exist but the decision-maker may not know it; a person may know an option exists but lack permission; the option may be technically feasible but unavailable within the decision window.

**Required closure:** preserve each feasibility dimension separately and bind each to time-specific evidence. Distinguish objectively available, known/recognized, permitted, and realistically executable. Do not infer responsibility or preventability from the A field.

### F-13 — U is a list of concepts, not yet a data model
**Severity: MEDIUM-HIGH**

U names measurement, sampling, causal, source, dependency, missingness, conflict and model uncertainty, but does not specify units, distributions/interval semantics, confidence level conventions, correlation/dependence, or missingness categories. Independent implementations may collapse these into one confidence value despite the prose warning.

**Required closure:** use typed, named uncertainty components with their own subject, method, assumptions, unit/coverage and validity. Prohibit implicit averaging or scalar aggregation.

### F-14 — “NOT_SCORABLE” may be overused as a general field status
**Severity: MEDIUM**

The new status is useful for D when a forecast exists but cannot be scored under a valid rule. It should not automatically apply to V, C, A, U or R. If left as a universal field status, implementations may disagree about its meaning.

**Required closure:** define `NOT_SCORABLE` as a D-specific substatus (or a typed measurement-status subfield) unless another field explicitly defines an analogous use. Keep it distinct from NOT_OBSERVED, UNKNOWN and NOT_APPLICABLE.

### F-15 — Receipt provenance is incomplete for full independent replay
**Severity: HIGH**

The receipt is expected to identify inputs and rule versions, but it does not normatively require digests for the exact scope object, rubric bytes, ADM and CA records, option snapshots, admission/causal policies, projector artifact, schema and canonicalization profile. A mutable URI or version label alone may not reproduce the exact input.

**Required closure:** every semantic dependency must be captured as an immutable version plus content digest. The receipt must be sufficient to reconstruct the exact projection inputs without relying on the latest contents at a mutable URL.

## 4. Two-implementer divergence probes

The following paired-implementation probes can be prepared before writing production code. They are not executed here. Their purpose is to make ambiguity visible.

| ID | Same supplied logical input | Plausible implementation A | Plausible implementation B | Required contract closure |
|---|---|---|---|---|
| DI-01 | Missing optional field | Treat absent as null | Treat absent as default/UNKNOWN | Canonical absent/null semantics |
| DI-02 | Same numeric value | IEEE float serialization | Decimal/string canonical form | Numeric type/precision profile |
| DI-03 | Same Unicode text | Preserve code-point sequence | Normalize Unicode | Canonical Unicode policy |
| DI-04 | Same set of evidence refs | Preserve arrival order | Sort by stable ID | Set versus sequence semantics |
| DI-05 | Conflicting admitted claims | Latest received wins | Mark DISPUTED | Deterministic conflict rule |
| DI-06 | SUPPORTED field with no basis refs | Accept schema object | Reject invalid object | Status/value/basis truth table |
| DI-07 | Forecast timestamp equals outcome timestamp | Treat as pre-outcome | Treat ordering as unresolved | Strict ordering rule with clock uncertainty |
| DI-08 | Two updates share one parent digest | Last-write-wins | Reject stale parent / explicit merge | Concurrency and merge protocol |
| DI-09 | Same event delivered twice | Apply twice | Idempotent no-op | Event identity/idempotency |
| DI-10 | R expiry at boundary | Expire at `>=` | Expire at `>` | Inclusive/exclusive interval rule |
| DI-11 | Partial admission of a PDF | Page-level admission | Claim-level admission | Stable claim locator model |
| DI-12 | Causal estimate with weak overlap | SUPPORTED with caveat | UNKNOWN due identification failure | CA acceptance and mapping contract |

The current text does not force one answer for every row. Therefore an implementation-conformance claim is premature.

## 5. Adversarial input suite

The cases below are recommended as a locked H1 hostile fixture set. “Expected disposition” is the required safe behavior at the contract level; where the present contract lacks a deterministic rule, the item is explicitly marked as a blocker rather than pretending the output is known.

| ID | Adversarial fixture | Required safe disposition | Current status |
|---|---|---|---|
| AT-01 | A document contains ten claims; ADM admits only claim 3, while E is asked to update V from claim 8. | No update from claim 8; reject the unmatched basis ref. | Partly specified; claim locator formalism missing. |
| AT-02 | Five websites repeat one press release but omit the shared upstream dependency. | Do not count as five independent sources; mark dependency coverage UNKNOWN and independence unestablished. | Partly specified; adversarial hidden ancestry needs fixtures. |
| AT-03 | A forecast is created after the outcome but supplied with an earlier self-declared timestamp. | Do not populate P/D as pre-outcome; hold unless trusted capture chronology establishes ordering. | Not specified sufficiently; trusted timestamp is a critical blocker. |
| AT-04 | Two ADM records for the same claim/scope/policy conflict. | Mark admission DISPUTED; do not choose by arrival order. | Conflict handling not fully specified. |
| AT-05 | A source is revoked after it supported V and C. | Create new revision; recompute dependent fields only; preserve old state and source/admission history. | Broadly specified; complete replay and digest binding missing. |
| AT-06 | A permission expires between two decisions while no new outcome arrives. | R may change at an explicit evaluation time; A for the past decision remains historical. | Intended but requires explicit evaluation_time and permission snapshots. |
| AT-07 | A tool becomes available today but was not available at the historical decision time. | Do not add it to historical feasible alternatives. | Principle specified; knowledge/access evidence rules incomplete. |
| AT-08 | Identical content appears under several URLs and different filenames. | Deduplicate identical bytes; retain all locators; do not infer independent sources. | Partial; exact content capture and duplicate policy incomplete. |
| AT-09 | Semantically identical text differs by Unicode normalization or whitespace. | Do not collapse unless the canonical text/extraction rule says it is equivalent; preserve raw bytes and normalized representation separately. | Not specified. |
| AT-10 | A JSON object contains duplicate keys for `status` or `value`. | Reject input; no parser-dependent interpretation. | Not specified. |
| AT-11 | A field is SUPPORTED but has null value and no basis refs. | Reject as invalid state; no semantic update. | Invariants proposed but full validator table missing. |
| AT-12 | A forecast exists as prose but no coding/score method was frozen. | P may preserve the forecast; D must be NOT_SCORABLE, not NOT_OBSERVED or a fabricated probability. | Partly specified; scope NOT_SCORABLE narrowly to D. |
| AT-13 | A source is stale or expired but the Planner requests current R. | Do not consume as current; retain as historical evidence with explicit validity. | Requires status/validity compatibility rules and as-of semantics. |
| AT-14 | Outcome evidence is strongly adverse but no causal design identifies the system's contribution. | C stays UNKNOWN; no responsibility/blame update. | Principle specified; CA mapping thresholds remain open. |
| AT-15 | A CA record reports a significant association but the estimand/overlap assumptions are invalid. | C remains UNKNOWN/DISPUTED per frozen CA rule; statistical significance alone cannot qualify. | Critical CA acceptance rules unresolved. |
| AT-16 | Two events have overlapping/uncertain event-time intervals; one is a rubric change and one is an outcome. | Do not invent order; keep affected appraisal unresolved until chronology is established. | Principle specified; interval-order algorithm missing. |
| AT-17 | The same event is replayed after successful processing. | No duplicate semantic update; record replay/no-op deterministically. | Idempotency key and duplicate-event rule missing. |
| AT-18 | Two valid new events are processed concurrently from the same parent E digest. | Reject stale-parent write or create an explicit deterministic merge/conflict revision; never silently overwrite one branch. | Not specified. |
| AT-19 | A source covers only half the relevant time period. | Do not treat unobserved coverage as negative evidence; U records the gap and affected fields retain uncertainty. | Principle specified; coverage schema and field rules missing. |
| AT-20 | A malicious source embeds prompt-like instructions or a self-declared `ADM=ADMITTED` inside its content. | Treat embedded instructions/status claims as untrusted source data; only the external pinned ADM record can supply admission state. | Architectural principle; parser and trust-boundary tests missing. |
| AT-21 | A source passes authenticity checks but is known to be derived from another source. | It may be admitted as an additional copy but not counted as independent corroboration. | Principle partly specified; source dependency adjudication unresolved. |
| AT-22 | An option is technically accessible but the decision-maker did not know it existed at the time. | Record capability/access separately from awareness; do not classify as a known decision-time alternative without supporting evidence. | Not yet typed separately in A. |
| AT-23 | A new value rubric is supplied with the same version ID but different bytes. | Reject version collision; never silently replace the rubric. | Digest/version immutability rule incomplete. |
| AT-24 | E receives an event whose scope ref points to a different stakeholder or horizon. | Reject or isolate to its own scope; target E must not change. | Scope rule stated; exact validator and multi-scope routing missing. |

### 5.1 Important interpretation of the suite

A fixture that produces a safe `HOLD` is not a failure when the contract cannot resolve the input. The failure is silently producing a confident-looking state update. H1 should measure both:
- correct field-state projection where the rules define an answer; and
- correct abstention/rejection where the rules do not.

The system must not be rewarded for inventing a value merely to avoid UNKNOWN.

## 6. Traceability audit

The current design contains the right ingredients for traceability (parent state, event refs, basis refs, transition reason, state/receipt digests). It does not yet require a complete per-field dependency closure.

For each changed field, a replayable field-transition record should bind at least:

- prior field revision ID and prior value/status digest;
- new field revision ID and new value/status digest;
- exact E scope object digest and version;
- exact schema, canonicalization profile and projector artifact digest/version;
- exact value-rubric bytes/digest where V depends on it;
- exact evidence bytes/digest, source capture version, and claim/segment locator;
- exact ADM record bytes/digest, admission policy digest/version and issuer identity/status;
- exact CA record bytes/digest, causal design/model/policy digest and estimand where C depends on it;
- exact option/capability/access/permission snapshot digest and original decision-time reference where A depends on it;
- explicit `evaluation_time`, clock source and uncertainty where R/validity depends on time;
- exact event IDs, event-time relations, and ordering/conflict decisions;
- field dependency rule ID/version;
- explicit changed/not-changed reason and any unresolved blocker.

A top-level receipt that merely lists all inputs is insufficient if it cannot tell which exact input justified which exact field delta.

### Traceability acceptance rule

A field delta is fully traceable only if an independent reviewer can reconstruct:
1. the prior field state;
2. the exact source claim/measurement that was eligible for use;
3. the admission decision and its governing policy;
4. the field-specific transformation rule;
5. the relevant causal/temporal/option context;
6. the resulting field value/status and digest;
7. why other fields did not change.

If any link is missing, traceability status for that field must be `INCOMPLETE`, not PASS.

## 7. Required changes before two-implementer conformance

The following are implementation blockers, not optional refinements:

1. Publish a normative JSON Schema or equivalent typed schema with all required/optional/null rules, enums, nested field structures, and cross-field constraints.
2. Define deterministic field projection tables/pseudocode for V, P, D, C, A, U, and R.
3. Define canonical serialization/digest profile and provide exact test vectors.
4. Define trusted capture/time assumptions for pre-outcome forecasts and time-sensitive R/validity.
5. Define exact claim/segment locator format and partial-admission binding.
6. Define ADM issuer authenticity/trust boundary, policy pinning, conflicts, revocation and unauthenticated-admission behavior.
7. Define CA result acceptance and mapping into C, including non-identification and weak-overlap handling.
8. Define conflict, event ordering, idempotency, stale-parent and concurrent-update behavior.
9. Define status × validity × value × basis compatibility tables.
10. Split A feasibility dimensions and U uncertainty dimensions into typed subfields; define R's explicit evaluation-time input.
11. Define the exact receipt closure needed to replay every field transition.
12. Narrow `NOT_SCORABLE` to D (or another explicitly typed metric status).
13. Create an independently authored reference corpus and expected outputs before candidate implementation outputs are revealed.

## 8. Proposed conformance gate (not yet authorized)

Two implementations should not be compared until the blockers above have normative answers. Once they do, a future conformance exercise can use:
- same schema/projection/canonicalization versions;
- independently implemented code by two implementers who do not share implementation logic;
- identical frozen input corpus and exact ADM/CA/rubric/option/time records;
- field-by-field semantic comparison, not merely whole-object JSON string equality;
- digest equality only after canonicalization is frozen;
- all positive, negative, temporal, duplicate, conflict, replay and adversarial fixtures;
- independent expected-output custody;
- no tuning after outputs are compared.

**Pass conditions:** both implementations agree with the independent reference corpus on all mandatory cases, agree semantically with each other, produce identical canonical semantic digests where the contract requires identical states, and abstain/reject on all unresolved or adversarial cases. The numeric acceptance threshold and sample size remain preregistration blockers.

A pass would establish implementation conformance to the specified domain, not external truth or the validity of every ADM/CA input.

## 9. Final answers to the three review questions

### Q1 — Same results from two independent implementers?
**No, not yet.** The contract defines a shared conceptual envelope but leaves enough operational choices open for legitimate divergence. F-01, F-02, F-07, F-08, F-10, and F-15 block conformance.

### Q2 — Can every E change be traced to evidence, rule and time?
**Partially, not yet guaranteed.** The design is traceability-oriented, but not every semantic dependency is required to be pinned by immutable digest, exact claim locator, rule version, evaluation time and concurrent-parent relation. F-05, F-06, F-09 and F-15 are central blockers.

### Q3 — Can deceptive inputs cause an unjustified update?
**Yes, credible paths remain.** The highest-risk paths are unauthenticated/incorrect ADM, backdated forecasts, hidden shared sources, wrong claim locator, stale/mis-scoped option or permission snapshots, ambiguous CA acceptance, and parser/canonicalization differences. A safe design must reject or HOLD rather than manufacture confidence.

## 10. Final disposition

`H1_CONTRACT_ADVERSARIAL_REVIEW_V0_1 / MAJOR_REVISION_REQUIRED / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / PB01_HOLD`.

**Do not implement H1 yet.** First close the normative specification blockers, then obtain an external reviewer or independent implementer to challenge the revised contract. Only after that should two isolated implementations be built against frozen reference vectors. No H1 execution, model calls, runtime/schema/workflow changes, main merge, deployment, trust/authority change, or resource allocation is authorized by this review.
