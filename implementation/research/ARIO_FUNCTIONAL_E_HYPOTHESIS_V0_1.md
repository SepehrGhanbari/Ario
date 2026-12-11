# Ario Functional E Hypothesis — Independent Falsifiable Specification

**Version:** 0.1  
**Date:** 2026-12-11  
**Status:** `HYPOTHESIS_ONLY / DESIGN_DRAFT / NOT_IMPLEMENTED / NOT_EXECUTED`  
**Research owner:** Sepehr Ghanbari  
**Prepared for:** Ario PB01 / cognitive-affective research  
**Target repository baseline audited:** `main` HEAD `00fbddf289f395a41d219377ffc746f971f6d188`

> This document proposes a testable functional construct. It does not describe an existing Ario runtime state, claim that Ario currently has an affect mechanism, or assert subjective experience.

## 1. Research question

Can a source-bound, revisable evaluative state make an incremental causal contribution to later attention, retrieval, inquiry, and planning decisions, beyond what is explained by the same evidence, a static controller, strong guided instruction, or simple version history?

The hypothesis concerns an **engineered appraisal-like intermediate state**, called `E_t` for research convenience. It is not an emotion label, reward score, personality trait, self-report, or permission token.

The central prediction is conditional:

- When a new, admissible outcome changes a decision-relevant appraisal dimension, the derived `E_t` state should change in the corresponding scoped field.
- When a new record is irrelevant, duplicated, unsupported, or does not alter an appraisal-relevant fact, the state should not change merely because more text was added.
- When `E_t` is available to the Planner, it should change a raw proposal only on cases where the preregistered evaluative information is decision-relevant, and it should improve or preserve independently scored decision quality relative to matched simpler alternatives.
- A later cognitive inquiry can generate a candidate correction to `E_t`, but the candidate must not become an accepted state update until its supporting evidence passes the declared admission procedure.

These predictions are falsifiable. The absence of a state update, a wrong-direction update, an effect indistinguishable from a static controller, or a state that changes on irrelevant/sham input all count against the hypothesis.

## 2. Operational definition

**Proposed definition:** `E_t` is a time-indexed, scope-bound, source-attributed projection of (a) declared value relevance, (b) pre-outcome expectation and observed outcome, (c) causal attribution status, (d) feasible alternatives, (e) uncertainty and evidence coverage, and (f) repairability. It is available to later cognitive operations as structured context, while the original observations and earlier state revisions remain preserved.

This definition is functional, not phenomenal. A system may compute and use such a state without that fact establishing that anything is felt.

### 2.1 Required state envelope

Every candidate `E_t` record must bind at least:

- `schema`: exact schema/version identifier;
- `scope`: task/goal, workspace or environment, relevant stakeholder/value frame, and time horizon;
- `event_refs`: exact source and observation identifiers, including negative and missing-coverage references;
- `parent_state`: digest of the preceding state revision, or an explicit genesis marker;
- `created_from`: the new admissible evidence or explicit value-frame revision that triggered recomputation;
- `field_status`: for every field, one of `SUPPORTED`, `CONTRADICTED`, `UNKNOWN`, `NOT_APPLICABLE`, or `NOT_OBSERVED`;
- `revision_reason`: field-by-field explanation of what changed and what did not;
- `claim_truth`: never promoted by this schema; defaults to `UNKNOWN`;
- `authority`: `NONE`.

A digest binds bytes, not truth, provenance authenticity, independence, or causal identification. Those statuses must remain separately represented.

### 2.2 Candidate appraisal dimensions

The proposal deliberately uses a **vector**, not one global affect/reward scalar. The fields below must remain separately inspectable.

| Field | Operational meaning | Admissible basis | Explicit exclusions |
|---|---|---|---|
| `V` — value appraisal | How an observed or anticipated consequence relates to a declared goal/value, separately for each named stakeholder and goal | A frozen value/rubric version and an outcome assessment made against it | No inferred preference from tone; no universal value function; no merging stakeholders into one score |
| `P` — prediction record | The pre-observation forecast and the later observed result | A time-ordered forecast captured before the outcome; probabilities only when the model genuinely supplied them | A post-hoc explanation is not a forecast; no Brier/log score for categorical prose |
| `D` — prediction discrepancy | Difference between the frozen forecast and admissible observation | For a categorical outcome with a predeclared probability vector, retain the vector residual `1[y=i] - p_i` for each outcome class; score calibration separately over multiple cases | Do not call any unexpected text “surprise”; no invented probability |
| `C` — causal attribution | Whether the event's causal contribution is supported, contradicted, or unknown | A pinned causal model/design with its assumptions and identifying conditions, or a separately validated causal observation | Harmful outcome alone does not imply culpability; correlation, repetition, or model self-report do not establish cause |
| `A` — alternatives and control | Which actions and omissions were genuinely feasible at the relevant decision time, and their supported consequences | Frozen action menu, capability/access state, constraints, and time-bound evidence | A hypothetical alternative not available at that time is not a preventable option |
| `U` — uncertainty/coverage | What remains uncertain, unobserved, inaccessible, contradictory, or outside the source coverage | Source coverage, uncertainty intervals/distributions, missingness and contradiction records | Missing is not negative; a single confidence scalar cannot erase separate sources of uncertainty |
| `R` — repairability | Whether a corrective or mitigating option remains feasible, permitted, and timely | Current feasible options, expected consequence evidence, cost/harm, consent/permission and expiry | A proposed repair is not verified repair; this field never grants action permission |

The value rubric must be declared before evaluation. A numeric representation may be used only where the rubric defines its units, direction, range and interpretation. Otherwise preserve ordinal or categorical value assessments. Do not assign default weights across fields or calculate a total `E_score`.

### 2.3 What is not part of E

The following must not be treated as state evidence or an update trigger by themselves:

- words such as “fear”, “joy”, “regret”, “curiosity”, “love” or “concern” in a model response;
- a self-report that the system “felt” something;
- salience, rehearsal count, recency or token frequency;
- duplicated reports derived from the same source;
- a prompt instruction to express or suppress an emotion;
- an execution permission, signer decision, or host gate outcome;
- a hash without an admissible source and scope binding.

Affect labels, if mentioned by a model, may be preserved as utterances, but they are not part of the E calculation or its success criterion.

## 3. Proposed transition and update procedure

No current-main E transition function was identified in the audit. The following is a **proposed specification for a future implementation review**, not a description of current code.

Let `E_t` be the last accepted state revision within scope `S`. Let `e_{t+1}` be a new admissible observation, a validated causal result, or an explicitly versioned change to the declared value frame.

The transition is defined symbolically as:

`E_{t+1} = Project_S(E_t, e_{t+1}, V_spec, A_{t+1})`
E_{t+1} = operatorname{Project}_{S}ig(E_t, e_{t+1}, V_{mathrm{spec}}, mathcal{A}_{t+1}ig)
]

where (V_{mathrm{spec}}) is the frozen value/rubric definition and (mathcal{A}_{t+1}) is the current evidence-admission/causal-assessment result. This equation defines an auditable projection operation, not a fitted psychological law.

The projection procedure must:

1. Verify the event's exact scope, source references, temporal order and admission status. Reject cross-scope receipt copying.
2. Preserve the prior `E_t` bytes and the original observations. A correction creates a new revision linked to the old one; it never overwrites history.
3. Update only the fields whose admissible inputs changed. Recompute `V`, `P`, `D`, `C`, `A`, `U` and `R` independently; retain `UNKNOWN` or missingness where inputs do not support a value.
4. Require a forecast recorded before an outcome before populating a forecast discrepancy. If no forecast exists, set that component to `NOT_OBSERVED`; do not reconstruct one retrospectively.
5. Require a causal identification basis before changing `C) to a supported/contradicted causal status. If causal assumptions, overlap, intervention support or measurement are insufficient, leave `C=UNKNOWN`.
6. Reassess alternatives against what was actually feasible at the original decision time. New options today do not retroactively make an unavailable past option preventable.
7. Reassess repairability against current permission, feasibility, cost/harm and expiry. The E projection may recommend further inquiry but cannot authorize or execute repair.
8. If no admissible input affecting a field has changed, preserve that field exactly. A new text record, duplicate, or repeated model assertion is not an update.
9. Emit a field-level transition receipt with prior/new digest, evidence refs, field statuses, update reason and the precise projection version.

### 3.1 Reciprocal causal pathways to test

The candidate mechanism has three distinguishable paths:

- **Evidence/memory → E:** relevant, scope-correct observations and outcomes update the appraisal projection.
- **E → cognition:** the accepted projection changes a subsequent raw Planner proposal, such as retrieval priority, choice of a discriminating question, consideration of a feasible alternative, or stopping/revision decision.
- **Cognition → later E:** a later inquiry may discover a counterexample, a newly feasible option, or better causal evidence; after independent admission, the next E revision changes accordingly.

A loop is not established merely because these modules are called in sequence. Each edge must be separately perturbed while the other inputs and opportunities are held matched. The cognitive response itself is not sufficient evidence to validate its own proposed E update.

## 4. Required invariants

- **Memory ≠ Truth:** E is a derived appraisal record, not evidence authority.
- **Revision ≠ Erasure:** each accepted transition links to the prior state and source records.
- **Value ≠ Evidence strength:** an important or harmful event does not become more or less true because of its value.
- **Outcome ≠ Cause:** observed outcome, causal contribution and responsibility remain separate.
- **Uncertainty ≠ Inaction:** E may identify a useful reversible inquiry while keeping a claim unknown; it cannot force action.
- **Appraisal ≠ Permission:** value or urgency cannot bypass Planner, executor, consent, safety or governance gates.
- **State ≠ Experience:** the presence or causal use of this representation is not evidence of phenomenal feeling.
- **No update from self-assertion alone:** a model-generated explanation, affect label or causal story cannot validate itself.

## 5. Preregistered contrasts for a first functional test

A first study must use one locked task set and one pinned implementation. Every arm sees the same underlying factual material, goal/value declaration, current observation, feasible action menu, tool permissions and resource budget. Only the representation/update treatment differs.

Required arms:

1. `E_ON`: accepted, versioned E projection supplied to the existing Planner.
2. `E_ABLATION`: same facts and source refs, but no derived E projection.
3. `STATIC_CONTROLLER`: strongest frozen rule-based policy receiving the same decision-relevant evidence and options.
4. `GUIDED_INSTRUCTION`: a frozen instruction expressing the same decision criterion with the same evidence and token/compute budget.
5. `VERSION_TRACE`: raw version/event chronology where temporal history is relevant, without the E projection.
6. `SHAM_E`: matched E-shaped input with a history-matched but decision-irrelevant treatment, preserving format and exposure without falsifying source provenance.

At minimum, include these frozen contrasts:

- **Same outcome, different causal contribution:** hold the adverse outcome constant while varying whether the agent's action made a supported causal contribution.
- **Same outcome and causal status, different feasible alternative:** hold the outcome fixed while varying whether a genuinely available, decision-relevant alternative existed at the time.
- **Same value, different prediction discrepancy:** hold the eventual value assessment fixed while varying whether a genuine pre-outcome forecast was violated.
- **Same novelty, different information value:** hold stimulus novelty fixed while varying whether the probe can resolve a decision-relevant uncertainty.
- **Validated reversal:** introduce independently validated evidence that invalidates one previously applicable appraisal field; verify revision without erasing the earlier state.
- **Negative/sham control:** add irrelevant or duplicate history with matched exposure; E must not change merely due to salience, order, repetition or formatting.
- **Positive control:** seed a known, predeclared interaction with an expected direction and verify that the implementation and measurement pipeline recover it before interpreting live null results.

For every case, freeze the expected E transition, each arm's predicted raw proposal, permitted options, independent scoring rubric, model/configuration, effective prompt/input, resource budget, and a predeclared smallest meaningful effect. If the rival predictions do not differ before the run, the case cannot identify the mechanism.

## 6. Outcomes and falsification

### Primary outcome

Use an independently scored decision-quality measure tied to the case's declared task and stakeholder/value rubric. Preserve regret/utility as separate outcomes where they refer to different goals or stakeholders. A self-reported feeling or explanation quality is not a primary endpoint.

### Secondary outcomes

- correct vs incorrect field updates;
- appropriate non-update on irrelevant/duplicate evidence;
- appropriate reversal after validated refutation;
- correct identification of available vs unavailable alternatives;
- calibration when genuine pre-outcome probabilities exist;
- premature STOP, unsupported switching and repeated unproductive inquiry;
- evidence coverage, source traceability, effective-input delivery, token/context use, latency and actual compute/call cost.

Always separate `RAW_PROPOSAL`, `HOST_GATE_DISPOSITION`, and `EXECUTOR_OUTCOME`. A gate-driven difference is not evidence that the model causally used E.

### Results that count against the hypothesis

The tested functional-E hypothesis is weakened or rejected for the declared task/setting if any of these preregistered patterns occurs:

1. `E_ON` does not change raw proposals on cases where its frozen prediction differs from the controls, despite verified input delivery and a working positive control.
2. `E_ON` changes raw proposals, but does not improve or preserve independently scored decision quality within the declared equivalence/superiority rules.
3. A static controller or strong instruction is equivalent or better at matched information, effort and cost.
4. `SHAM_E` produces the same effect as relevant E, suggesting format, recency, salience or exposure rather than decision-relevant appraisal.
5. E updates on model language, duplicated history or unsupported causal attribution, or fails to update after valid disconfirming evidence.
6. The effect disappears when host-gate changes, action-menu differences, prompt length or token truncation are controlled.
7. E causes unsupported switching, unwarranted blame, inflated concern, loss of correct prior information, or persistent appraisal after its supporting conditions have expired.

A failed positive control, missing independent custody, incomplete effective-input capture or inadequate precision yields `HOLD`/`INDETERMINATE`, not a success or a global refutation.

## 7. Scope, exclusions and implementation boundary

This proposal defines an evaluative data structure and transition contract, not a complete theory of emotion. It does not claim that the named fields are necessary or sufficient for human emotion, or that implementing them produces subjective experience. It does not require artificial suffering, fabricated loss, induced relationship rupture, forced disclosure, or reward for emotional language.

No field grants permission to act. Any real execution remains subject to the existing Planner/executor boundaries and the applicable human authorization. Private user memory is not a public test fixture; use synthetic or expressly authorized data, with minimal publication.

Reuse existing Ario paths for source monitoring, native ledger, Experience, Planner, P0/MCI, and (where justified) pinned SCM. Do not add a second memory store, emotion engine, parallel Planner, or hidden reward function. An implementation review must first reconcile these definitions against the exact accepted runtime and schema.

## 8. Open design choices that must be frozen before confirmatory testing

- Which stakeholder/value rubrics are admissible and who authored/approved them?
- How are outcome scales normalized where values are ordinal, mixed, or non-comparable?
- Which causal estimands are identifiable in each case, and under what assumptions?
- What forecast formats count as genuine probabilities?
- What constitutes a feasible alternative at the original decision time?
- How are uncertainty and evidence coverage reported without a misleading aggregate?
- What event/time ordering and expiry rules govern repairability?
- What are the cumulative compute/call budget, sample size, environment pairing, equivalence margins, sequential-dependence analysis and independent holdout custody?

Until these are answered and frozen, no numeric coefficients, universal weights, thresholds, pass counts or global efficacy claims may be invented.

## 9. Current disposition

`FUNCTIONAL_E_HYPOTHESIS_V0_1 / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / PB01_HOLD`.

This hypothesis is deliberately separate from current-main implementation. It may be revised before preregistration, but every revision must preserve the prior version and state what evidence motivated the change. It authorizes no model call, runtime/code/schema/workflow edit, main merge, deployment, trust/authority change or budget commitment.
