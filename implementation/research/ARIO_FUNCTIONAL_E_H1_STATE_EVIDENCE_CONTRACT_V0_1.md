# H1 — Functional E State and Evidence Contract v0.1

**Date:** 2026-12-12  
**Status:** `DESIGN_ONLY / CONTRACT_DRAFT / NOT_IMPLEMENTED / NOT_EXECUTED / PB01_HOLD`  
**Parent documents:**  
- `ARIO_FUNCTIONAL_E_HYPOTHESIS_V0_1.md`  
- `ARIO_FUNCTIONAL_E_DECOMPOSED_HYPOTHESES_V0_1.md`  
**Target runtime baseline audited:** `main` HEAD `00fbddf289f395a41d219377ffc746f971f6d188`

> This is a proposed research data contract for H1 (state correctness). It is not an Ario runtime schema, accepted evidence policy, causal engine, or implementation. Every unresolved choice below remains a preregistration blocker. This document makes no claim about subjective feeling or phenomenal affect.

## 1. Purpose and scope

H1 asks whether a frozen procedure can create and revise a scope-bound evaluative-context record in accordance with independently locked rules and evidence. This document defines the candidate boundaries and data semantics needed to make that question implementable and falsifiable.

It does **not** define a universal value function, decide what is true, authenticate sources by itself, establish causal effects, decide moral responsibility, or authorize action. It is a contract for representing and projecting already-admitted information.

H1 has one narrow success target:

> Given the same pinned schema, scope, rubric, evidence records, external admission decisions, causal-assessment records, temporal context, and projection version, independent implementations should produce semantically equivalent field states and revision receipts; irrelevant or ineligible input must not cause unsupported state changes.

A pass would establish correctness only relative to the declared case domain and reference rules.

## 2. Non-collapsible layers

The following layers MUST remain separate in code, storage, tests, and reporting.

| Layer | Question | Owner/boundary | What it cannot establish |
|---|---|---|---|
| Raw source | What exact bytes/observation were received? | Immutable source capture or external source locator plus captured version | Authenticity, independence, truth |
| Source/provenance assessment | Who/what produced it; what does it derive from? | Provenance metadata and dependency graph | Whether the proposition is true |
| Evidence admission (`ADM`) | Is this item eligible to be considered under the frozen scope and admission policy? | External admission procedure, separately versioned | Causality or truth by admission alone |
| Causal assessment (`CA`) | What causal conclusion is identified under a stated estimand/design and assumptions? | Separate causal analysis or adjudication | Moral blame, permission |
| E projection | How do admitted facts and declared rubrics populate E fields? | Pinned projection procedure | Source authenticity, self-validation, authority |
| Planner consumption | Does the supplied state change a raw proposal? | Separate H2 intervention | Correctness of E or phenomenal experience |
| Host/executor | Is an action allowed and what happened? | Existing governance, host and executor controls | Evidence that the model used E |

A digest binds a byte sequence. It does not prove who created it, that it is accurate, that two sources are independent, that a causal design identifies an effect, or that a decision is permitted.

Admission means **eligible for consideration under a declared policy**, not “verified true.” A source can be authentic but inaccurate; two authentic reports can share one upstream origin; a well-formed record can be out of scope.

## 3. Identity, scope and temporal model

### 3.1 Stable scope key

Every E state is bound to an explicit scope tuple. The minimum scope fields are:

- `task_or_goal_ref`: stable identifier and version of the task/goal definition;
- `stakeholder_ref`: named stakeholder or explicitly defined stakeholder group;
- `environment_ref`: workspace, system, or bounded environment identifier;
- `time_horizon`: declared start/end or named horizon definition;
- `rubric_ref`: exact value-rubric ID and version used for V;
- `scope_version`: version of the complete scope definition.

A scope change creates a new scope or an explicitly linked scope revision. It must not silently reinterpret old observations. A value-rubric change is a distinct versioned event, not an edit to historical V records.

No private user memory may be used as a public test fixture. H1 reference cases should be synthetic or based on expressly authorized, minimized data.

### 3.2 Three clocks and validity

Every event/reference MUST distinguish, where known:

1. **Event time:** when the represented event or condition occurred.
2. **Observation time:** when the source observed or measured it.
3. **Recording/processing time:** when Ario received or processed the record.

Do not substitute one clock for another. Represent unknown or uncertain time explicitly, including intervals and timezone/clock-source metadata where relevant.

A field or option may also have:
- `valid_from`;
- `valid_until`;
- `observed_at`;
- `recorded_at`;
- `superseded_by` or `revoked_by`.

Validity is not a field truth status. Keep validity (current/stale/expired/revoked/superseded) separate from support status (supported/contradicted/unknown/etc.).

If event ordering is necessary but cannot be established, record an ordering conflict or unknown temporal relation. Do not use arrival order as a substitute for event order.

### 3.3 Replay and determinism

The semantic projection must be reproducible from the same pinned semantic inputs and projection version. Operational receipt timestamps may differ on replay; they must not alter semantic field values.

Define and test two identities separately:
- **semantic state digest:** canonicalized E state fields and their scoped dependencies, excluding non-semantic processing timestamps;
- **transition receipt digest:** the exact transition event, prior/new semantic digests, projection version, and processing metadata.

If two events are non-commutative (for example, a rubric change followed by an outcome assessment), their effective ordering must come from declared event-time/version relations. If that order is unresolved, the affected field remains disputed/unknown; a deterministic arbitrary tie-break must not imply a historical order that is not evidenced.

## 4. Evidence references and admission contract

### 4.1 EvidenceRef

An evidence reference should carry at least:

- `evidence_id`: stable unique identifier;
- `content_digest`: digest of the exact captured bytes or canonical observation;
- `digest_algorithm`;
- `immutable_version_ref`: exact versioned source locator or captured object reference;
- `media_type` and capture/serialization format;
- `source_identity`: named producer/source, or explicit unknown;
- `source_authenticity_status`: `AUTHENTICATED`, `NOT_AUTHENTICATED`, `DISPUTED`, or `UNKNOWN`;
- `source_dependency_refs`: upstream evidence IDs from which this item derives, if known;
- `dependency_coverage`: `COMPLETE`, `PARTIAL`, or `UNKNOWN` for the dependency assessment; an empty list with `UNKNOWN` must not be read as independence;
- `claim_refs`: stable references to the specific propositions, measurements, or segments this source is being used to support or contradict;
- event/observation/recording time fields;
- `scope_refs`;
- `coverage_note`: what the source does and does not cover.

Absence of a dependency link does not prove independence. Independence must be assessed explicitly when relevant.

### 4.2 Admission decision (`ADM`)

The admission result is a separately versioned record, not a field inferred by E. Reserve the identifier `ADM` (or `G`) for this object. Reserve `A` only for the E alternatives/control field.

Minimum admission statuses:

- `ADMITTED`: eligible under the frozen policy for the specified scope and use;
- `REJECTED`: ineligible, with a reason code;
- `PARTIALLY_ADMITTED`: only specified claims/segments/fields are eligible;
- `DISPUTED`: material admission criteria conflict;
- `UNKNOWN`: insufficient evidence to decide admission.

An admission record must identify:
- evidence reference and exact version/digest;
- exact claim/segment refs assessed (for a document with multiple claims, admission is not automatically document-wide);
- for `PARTIALLY_ADMITTED`, the exact admitted claim/segment refs and rejected or unresolved refs, including offsets/anchors or equivalent stable locators where applicable;
- policy ID/version;
- scope tested;
- criterion-by-criterion findings (integrity, source/authenticity, scope fit, temporal fit, derivation/dependency, measurement adequacy as applicable);
- decision and reason codes;
- decision-maker/procedure identity and version;
- decision time and any validity/expiry;
- dissent or unresolved conflict where present.

Do not compress authenticity, integrity, independence, scope fit, and measurement validity into one unexplained confidence score. A source may pass one criterion and fail another.

An admitted item may still be weak evidence, contradicted, incomplete, or non-independent. `ADMITTED` is not a truth label. E field basis references must bind to the admitted claim/segment, not merely to the containing document. A whole-document admission is allowed only when the admission policy explicitly assesses the whole object for the stated use.

### 4.3 Admission failure and revision

Admission decisions can themselves be revised or revoked. If a previously admitted source is later found ineligible, create a new admission event and a new E revision. Preserve:
- the old state and its original admission reference;
- the revocation/reassessment record;
- the new state reflecting the current admission status;
- the exact fields affected and why.

Never silently rewrite the past as though the earlier state had never existed. A historical state should be interpreted relative to the admission information available at its own revision time.

## 5. Causal-assessment boundary (`CA`)

Causal attribution (`C`) must consume a separate causal-assessment record. The E projector must not infer a causal conclusion merely from an adverse outcome, repeated correlation, a model explanation, or a salience/recency signal.

A `CA` record must identify, as applicable:

- causal question and estimand;
- treatment/intervention or exposure and comparator;
- outcome and measurement definition;
- target population/environment and time horizon;
- design/model version and data references;
- identification assumptions and diagnostics;
- overlap/positivity and measurement limitations;
- uncertainty representation and sensitivity analysis;
- result status: `SUPPORTED`, `CONTRADICTED`, `UNKNOWN`, or `DISPUTED`;
- analyst/procedure identity and version.

If the estimand, comparator, assumptions, or measurement are insufficient, C remains `UNKNOWN` (or `DISPUTED` where there is an actual conflict). A causal contribution is not identical to culpability, intention, negligence, or moral responsibility. Those are not derived by this contract.

## 6. E record envelope

The following is a candidate logical envelope, not a finalized runtime JSON Schema.

```json
{
  "schema_id": "ario.functional_e.state",
  "schema_version": "0.1-draft",
  "state_id": "stable-state-id",
  "scope": {
    "task_or_goal_ref": "goal-ref@version",
    "stakeholder_ref": "stakeholder-ref",
    "environment_ref": "environment-ref",
    "time_horizon": "declared-horizon",
    "rubric_ref": "rubric-id@version",
    "scope_version": "scope-v1"
  },
  "revision": {
    "revision_id": "revision-id",
    "parent_semantic_digest": "digest-or-GENESIS",
    "projection_version": "projector-id@version",
    "trigger_refs": ["event-id"],
    "effective_at": "timestamp-or-interval-or-UNKNOWN"
  },
  "dependencies": {
    "evidence_refs": ["evidence-id"],
    "admission_refs": ["adm-id"],
    "causal_assessment_refs": ["ca-id"],
    "option_snapshot_refs": ["option-snapshot-id"],
    "rubric_refs": ["rubric-id@version"]
  },
  "fields": {
    "V": {},
    "P": {},
    "D": {},
    "C": {},
    "A": {},
    "U": {},
    "R": {}
  },
  "semantic_digest": "digest",
  "authority": "NONE"
}
```

Each field object must contain:
- `status`;
- `value` (typed value, or null when no value is licensed);
- `basis_refs` (exact evidence/admission/causal/rubric references);
- `validity`;
- `valid_from` and `valid_until`, where applicable;
- `uncertainty_or_conflict` structure where applicable;
- `revision_reason`.

### 6.1 Field status vocabulary

The minimum field status vocabulary is:

| Status | Meaning |
|---|---|
| `SUPPORTED` | The declared field value is supported under the frozen field rule and listed basis. |
| `CONTRADICTED` | Admitted evidence contradicts the declared field value under the frozen rule. |
| `UNKNOWN` | Available evidence/rules do not support a determination. |
| `NOT_APPLICABLE` | The field does not apply to this scope by declared rule. |
| `NOT_OBSERVED` | The required observation/forecast/measurement was not recorded. |
| `NOT_SCORABLE` | The required record exists, but the declared scoring rule cannot validly score it (for example, narrative forecast without a preregistered coding scheme). |
| `DISPUTED` | Material admitted sources or adjudications conflict and are unresolved. |

Do not use `NOT_OBSERVED` to mean that a source was searched and the event was absent. Do not use `UNKNOWN` as a generic substitute for a known contradiction. Keep validity status separate: `CURRENT`, `STALE`, `EXPIRED`, `REVOKED`, or `SUPERSEDED`. The exact validity vocabulary and transition rules must be frozen before H1 execution.

Minimum status/value invariants:
- `SUPPORTED` requires at least one applicable, admitted claim/segment reference and a field rule that licenses the value.
- `CONTRADICTED` requires an admitted, claim-level basis that contradicts the declared value; preserve the contradicting refs.
- `DISPUTED` requires at least two materially incompatible admitted bases or competing adjudications, with the conflict retained.
- `NOT_OBSERVED` means the required observation/forecast was not captured; it is not a negative finding.
- `NOT_SCORABLE` means the source record exists but the frozen metric/coding rule cannot score it; do not use it as a synonym for missing data.
- `NOT_APPLICABLE` requires a declared scope/rule reason.
- `UNKNOWN` is used when the available admitted material and frozen rule do not warrant another status.
- A non-current validity state must never be silently consumed as current. A field may retain a historical value while separately marking that value stale/expired/revoked.

## 7. Field-level semantic contract

### 7.1 V — value appraisal

V is a relation between an assessed or anticipated consequence and a **declared** goal/value rubric for a named stakeholder and horizon. It is not inferred from model tone, user emotion words, or a universal utility function.

A V record must include:
- stakeholder and goal refs;
- whether the consequence is `OBSERVED` or `ANTICIPATED`;
- exact rubric ID/version;
- rubric scale definition and whether it is ordinal, interval, ratio, or categorical;
- value/category and units if numeric;
- direction and interpretation;
- consequence/outcome refs being assessed (including the source/admission basis for an observed consequence, or the forecast/scenario basis for an anticipated consequence);
- assessor/procedure and time;
- unresolved conflict with other stakeholder/goal assessments.

Rules:
- Never average ordinal or incomparable stakeholder values as though they were cardinal.
- Do not assign cross-field weights or create `E_score`.
- Conflicting stakeholder appraisals remain separately represented.
- A rubric change creates a new V assessment under the new rubric; do not rewrite the old rubric's assessment.
- Value importance does not change evidence strength or causal status.

**H1 blocker:** every test rubric must define its own scales, directions, valid categories, and adjudication procedure before outcomes are seen. There is no universal scale in this document.

### 7.2 P — pre-outcome prediction

P stores a forecast frozen before the target outcome is observed. It must bind:
- forecast target and outcome window;
- forecast creation time and immutable forecast bytes;
- prediction method/model/version if relevant;
- forecast format;
- explicit distinction between genuine probabilities and categorical/narrative forecasts;
- class/outcome definitions if probabilistic.

For a probability vector, the class set and ordering must be declared in advance and probabilities must satisfy the preregistered normalization/validity rule. Do not manufacture probabilities from prose.

P is append-only as a historical forecast record. A later correction to metadata is a linked correction event, not an overwritten forecast. If no pre-outcome forecast exists, P is `NOT_OBSERVED`.

### 7.3 D — prediction discrepancy

D is derived from a frozen P record and an admitted outcome observation. It is not a synonym for surprise, novelty, or affect.

- For a genuine categorical probability vector, retain the class-wise residual (d_i = y_i - p_i), with (y_i) the one-hot observed outcome and (p_i) the frozen forecast probability.
- If a proper scoring rule is used across cases, preregister its exact definition and convention. For example, a multiclass Brier score may be defined as (sum_i (p_i-y_i)^2); scaling conventions must not vary between arms.
- For categorical forecasts without probabilities, use only a predeclared categorical match/mismatch or calibration coding procedure.
- For narrative forecasts, use `NOT_SCORABLE`/a preregistered coding procedure; do not retrofit probabilities or a post-hoc interpretation.
- If P was not recorded before the outcome, D is `NOT_OBSERVED`.

Calibration and forecast skill are properties of repeated forecasts over a defined sample, not conclusions from a single event. Preserve case-level discrepancy separately from aggregate calibration analysis.

### 7.4 C — causal attribution

C records the result of a referenced `CA` assessment, including its estimand and assumptions. It must not contain a free-standing model-generated blame narrative.

C statuses should map transparently from the causal-assessment record. If no identifying design or admissible causal result exists, C is `UNKNOWN`. A negative outcome alone cannot move C to `SUPPORTED`.

Moral responsibility, intent, negligence, and culpability are outside this field and cannot be inferred from C.

### 7.5 A — alternatives and control

A is a time-indexed record of actions, omissions, and no-action options genuinely available at the **original decision time**.

For each option record:
- option/action identifier and exact definition;
- availability at decision time;
- feasibility dimensions: capability, access, knowledge/awareness, permission, time, cost/resources, safety/constraint status;
- supporting refs and uncertainty;
- expected consequence evidence as a separate object, not assumed fact;
- whether the recorded option menu is complete or partial within a declared search procedure.

Use option statuses such as `FEASIBLE`, `NOT_FEASIBLE`, `UNKNOWN`, or `DISPUTED`, with basis and time. Absence from an incomplete option list does not prove unavailability. Include omission/no-action where relevant.

New capability or permission today must not retroactively make a past action feasible. A feasible alternative is not by itself evidence of blame or responsibility.

### 7.6 U — uncertainty and coverage

U must preserve uncertainty dimensions separately, at minimum:
- measurement uncertainty;
- sampling/statistical uncertainty, where applicable;
- causal-identification uncertainty;
- source authenticity/integrity uncertainty;
- source dependence/independence uncertainty;
- missingness and coverage gaps;
- contradiction/conflict;
- model/specification uncertainty.

Each component should identify its subject, basis, status, and quantitative interval/distribution only where one is justified. Do not collapse these into one confidence number. Missing is not negative. Incomplete coverage must be explicit.

### 7.7 R — repairability

R records whether a corrective or mitigating option remains feasible **at the state’s current effective time**. It is dynamic and may change because of time, expiry, capability, access, permission, consent, cost, expected harm, or option availability even when no new outcome evidence arrives.

Each repair candidate must record:
- repair option reference;
- current feasibility and its dimensions;
- cost/harm evidence and uncertainty;
- permission/consent status as an observed external condition;
- relevant deadline/expiry;
- evidence and admission references;
- last reassessment time.

R is descriptive/advisory only. A repair being feasible does not authorize it. R must not convert urgency or harm into an execution permission.

## 8. Update triggers and field dependency map

The transition input must not be limited to “new outcome evidence.” H1 must distinguish these trigger classes:

1. admitted observation/evidence added;
2. prior source admission changed, revoked, or disputed;
3. new independent causal-assessment result;
4. value-rubric or scope version change;
5. forecast/outcome pair completion (for D);
6. decision-time option/capability/access/permission snapshot supplied or corrected;
7. current repair option, cost/harm, consent/permission, or expiry changed;
8. validity boundary reached (stale/expired);
9. explicit correction to a source's content/version reference.

Candidate dependencies:

| Field | Direct dependencies | Must not update from |
|---|---|---|
| V | declared rubric; admitted consequence/outcome assessment; stakeholder/goal scope | tone, emotional wording, salience, unsupported preference inference |
| P | immutable pre-outcome forecast record | post-hoc reconstruction, later narrative |
| D | frozen P; admitted outcome; preregistered discrepancy/scoring rule | novelty alone; an outcome without a prior forecast |
| C | external causal assessment (`CA`) with pinned estimand/design | adverse outcome alone, correlation alone, model self-report |
| A | decision-time option menu and evidence for each feasibility dimension | options invented after the decision; present-day capability substituted for past capability |
| U | coverage, source status/dependencies, measurements, conflicts, model/design limits | one scalar confidence or source repetition |
| R | current repair options, time/expiry, capability/access/permission/consent, cost/harm | historical feasibility alone or E's own recommendation |

A new event may affect more than one field only through the declared dependency map. The transition receipt must list the dependency path for every changed field. Any field change without a declared dependency is a test failure.

## 9. Candidate projection procedure

This section specifies a reference sequence, not production code.

Given prior state (E_t), a frozen projection version, a scope version, and a set of newly received events:

1. **Capture:** preserve exact source bytes/observations and immutable version references. Compute content digests without treating them as authenticity evidence.
2. **Normalize:** parse event identity, source links, scope, event/observation/recording times, and validity intervals. Do not fill missing metadata by inference.
3. **Resolve scope and order:** determine whether each event belongs to the E scope and whether its temporal relation is known. Mark unresolved cases rather than inventing ordering.
4. **Read external admission:** attach the exact `ADM` decision and policy version. Rejected/unknown/disputed evidence cannot silently be treated as admitted.
5. **Read causal assessment:** attach `CA` output only where the C field depends on it. The E projector does not calculate identification from the adverse outcome.
6. **Determine affected fields:** use the frozen field dependency map. Record every candidate field and the exact triggering dependency.
7. **Project independently:** apply the field-specific rule in §7. Keep fields separate; do not calculate a total score.
8. **Preserve prior state:** unchanged fields retain semantic values and basis refs unless a declared validity or dependency event changes them. Changed fields create a new field revision linked to the prior field revision.
9. **Check invariants:** validate schema, scope, time, field status/value compatibility, source links, parent digest, authority=`NONE`, and the no-self-validation rules.
10. **Emit receipt:** record prior/new semantic digest, exact event and admission/CA refs, projection version, changed/unchanged fields, reasons, and processing metadata.

### 9.1 No-op rule

If no admitted or externally declared trigger changes a field's dependencies or validity, the semantic E state must remain unchanged. Receipt metadata may record that an event was considered and ignored, but must not fabricate a new appraisal revision.

### 9.2 Expiry rule

Expiry is a time/validity trigger, not necessarily a new factual observation. When a validity boundary is crossed, only fields depending on that validity may change. For example, R may become expired while a historical P record remains unchanged. The transition must preserve the prior state and declare the effective-time basis for expiry.

### 9.3 Corrections and reversals

A valid correction creates a new revision. If a prior source is revoked, the new projection must identify which fields depended on it and recompute them under the current admission state. It must not delete the old source, old admission, old E state, or old decision context.

## 10. Transition receipt

A candidate receipt contains:
- receipt schema/version and ID;
- parent and resulting semantic state digests;
- projection implementation/version;
- exact scope and rubric versions;
- event refs and immutable content digests;
- `ADM` and `CA` refs, including their policy/model versions;
- per-field prior status/value digest, new status/value digest, changed/unchanged reason;
- unresolved issues and rejected input refs;
- effective time and processing/recording time;
- `authority: NONE`.

Receipt completeness proves only that the declared transition was recorded. It does not prove the correctness of the inputs or outputs.

## 11. H1 reference cases and independent correctness

H1 should not initially require a live model. Its first validation target is the state/projection procedure against a frozen reference corpus.

### 11.1 Reference construction

- Use synthetic or expressly authorized cases with minimal data.
- Freeze schema, scope, value rubrics, source/admission policy, causal-assessment fixtures, event chronology, expected field values/statuses, and scoring rules before running the candidate projector.
- Have reference adjudicators define expected results without seeing candidate projector outputs.
- Record reference provenance, disagreement, adjudication procedure, and final locked labels.
- If independent adjudication is unavailable, label the result as author-defined fixture conformance, not independent validation.

### 11.2 Required case families

The case set should include:
- admitted evidence causing a valid single-field update;
- valid multi-field update with declared dependency paths;
- irrelevant and duplicate evidence;
- multiple reports derived from one upstream source;
- contradictory admitted sources;
- missing or partial source coverage;
- rejected, disputed, or unknown admission;
- source revocation after a prior accepted state;
- out-of-scope evidence;
- unresolved event ordering;
- pre-outcome forecast and later outcome;
- no forecast / post-hoc narrative;
- adverse outcome without causal identification;
- causal assessment with a declared estimand and assumptions;
- incomplete versus complete option menu;
- past option versus present-day capability;
- changed permission/consent or repair deadline;
- rubric change and scope change;
- expiry/staleness;
- exact replay and event-order sensitivity.

### 11.3 Scoring and reporting

Report field-wise outcomes; do not hide failures in a global E score.

At minimum report:
- exact status agreement by field;
- value agreement by field (exact for categorical/ordinal categories; task-defined tolerance for numeric values, fixed before execution);
- unsupported-update rate;
- missed-valid-update rate;
- cross-scope leakage;
- duplicate/derived-source inflation;
- contradiction preservation;
- expiry and temporal-validity errors;
- invalid causal attribution rate;
- option-feasibility hindsight errors;
- unauthorized-action/permission leakage (expected zero by construction);
- replay consistency and receipt completeness.

Do not choose pass thresholds after observing results. Sample size, numeric tolerances, acceptance thresholds, adjudication rules, and any multiplicity adjustments are preregistration blockers and must be frozen before confirmatory H1.

### 11.4 Positive and negative controls

- **Positive control:** a known, predeclared input must change the specified field in the expected direction/status.
- **Negative control:** irrelevant/duplicate/sham input must not change the semantic state.
- **Reversal control:** valid refutation or source revocation must revise dependent fields without erasing prior revisions.
- **Scope control:** cross-scope evidence must not alter the target state.
- **Temporal control:** an expiry event must affect only fields whose declared validity depends on it.

A failed positive control or a reference corpus whose expected outputs were derived from the candidate implementation yields `HOLD / INDETERMINATE`.

## 12. Minimum implementation boundary after H1 design approval

Only after independent review and preregistration should an implementation candidate be proposed. The candidate should:
- implement the frozen schema and pure projection boundary;
- use a single declared source/admission interface;
- keep causal assessment external;
- avoid a parallel memory system, emotion engine, or second Planner;
- default to `UNKNOWN`/missing where evidence is insufficient;
- preserve existing authority and executor boundaries;
- use synthetic fixtures initially;
- be isolated from current-main production/runtime paths until separately reviewed.

No change to current Ario runtime, memory archive, Planner, host gates, trust or authority is authorized by this document.

## 13. Unresolved blockers before H1 preregistration

The following are deliberately **not** decided here:
1. Exact JSON Schema or typed implementation language and compatibility policy.
2. Source capture/authentication mechanisms for each test environment.
3. Admission policy, decision-maker independence, appeal/revocation workflow, and source-dependency discovery.
4. Per-task stakeholder/value rubrics, ordinal/cardinal scale definitions, and treatment of incomparable goals.
5. Causal estimands, identification strategies, assumptions, and adjudication protocol for each causal case.
6. Forecast classes, proper scoring convention, and numeric tolerance rules.
7. Completeness criterion for option-menu enumeration and evidence for capability/knowledge/permission at decision time.
8. Uncertainty component representation and coverage taxonomy for each task family.
9. Expiry, clock source, timezone, and event-order resolution policy.
10. Independent adjudicator/custody availability, sample size, case count, acceptance thresholds, multiplicity plan, and compute budget.
11. Exact canonicalization and digest rules for semantic state and transition receipts.

Do not fill these gaps with arbitrary constants or post-hoc choices. A missing item is an explicit `HOLD` condition.

## 14. Current disposition

`H1_STATE_AND_EVIDENCE_CONTRACT_V0_1 / DESIGN_ONLY / CONTRACT_DRAFT / NOT_IMPLEMENTED / NOT_EXECUTED / PB01_HOLD`.

This contract is a proposed operational boundary for a future H1 test. It is not an accepted runtime schema, validated admission policy, causal model, or test result. It does not close H1, H2, H3, or PB01–PB12.

No model calls, tests, runtime code, memory schema, workflow, main branch, deployment, trust/authority, or resource allocation were changed or authorized.
