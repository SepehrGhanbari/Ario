# Functional E — Decomposed Research Hypotheses v0.1

**Date:** 2026-12-12  
**Status:** `DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / PB01_HOLD`  
**Parent concept:** `ARIO_FUNCTIONAL_E_HYPOTHESIS_V0_1.md` (preserved unchanged)  
**Target runtime baseline:** `main` HEAD `00fbddf289f395a41d219377ffc746f971f6d188`  
**Research branch:** `integration/cognitive-consolidation-20261205`

> This document decomposes the candidate Functional E proposal into three logically separable, falsifiable hypotheses. It does not claim that E exists in the current runtime, that any hypothesis has passed, or that a computational appraisal representation establishes phenomenal affect or experience.

## 1. Why decomposition is necessary

The parent v0.1 specification groups several distinct objects in one proposed state:
- normative/value appraisal (`V`);
- pre-outcome prediction and discrepancy (`P`, `D`);
- causal attribution (`C`);
- feasible alternatives and control (`A`);
- uncertainty and evidence coverage (`U`);
- repairability (`R`).

This may be a useful evaluative-context record. It is not yet established that the fields form one coherent, independently identifiable mechanism. A positive result from an all-fields-on treatment could be caused by any one field, by their interaction, by information compression, or by prompt presentation. It would not identify a unitary affective mechanism.

The three hypotheses therefore target different causal/functional links:

1. **H1 — State correctness:** can a defined procedure construct and revise the E record correctly from admitted evidence and a frozen value specification?
2. **H2 — E-to-cognition contribution:** does supplying an accepted E record causally affect the Planner's raw proposal and independently scored decision quality, beyond information-equivalent simpler representations and controllers?
3. **H3 — Cognition-to-E revision:** can a cognitive inquiry select a useful information-seeking action, acquire independently admissible new evidence, and thereby cause a justified later E revision?

These are not three measures of one outcome. They are separate hypotheses with different units of analysis, controls, and failure conditions.

## 2. Shared terminology and boundaries

### 2.1 Candidate E record

For these hypotheses, `E_t` denotes only a versioned, scope-bound, source-attributed evaluative-context record. Its proposed fields remain `V`, `P`, `D`, `C`, `A`, `U`, and `R`. No global `E_score`, default field weights, or universal value function is assumed.

The record must distinguish:
- event time, observation time, and processing/recording time;
- source identity, immutable content/version reference, and derivation/dependency links;
- field value from field status, uncertainty, and source coverage;
- evidence admission from causal identification;
- the original decision-time feasible set from options available now;
- current repairability from permission to execute a repair.

The field name `A` is reserved for **alternatives/control**. The evidence-admission result must use a different identifier (for example `ADM` or `G`); it must not be written as `A_{t+1}`. This resolves the notation collision identified in PB10.

### 2.2 No self-validation

The E calculator, Planner, or a model-generated explanation cannot independently authenticate an input, establish source independence, validate a causal claim, or approve its own proposed correction. Evidence admission and causal assessment are explicit upstream interfaces with their own provenance and uncertainty records. E consumes those results; it does not create its own authority.

### 2.3 Claims deliberately excluded

None of H1–H3, alone or together, establishes:
- subjective feeling, phenomenal consciousness, sentience, or human-like emotion;
- a universal theory of affect;
- moral responsibility from an adverse outcome;
- permission or authority to act;
- general learning, transfer, or persistent capability beyond the tested tasks and environments.

The strongest possible positive claim is limited to the specific computational representation, update path, consumer, and tested task domain.

## 3. H1 — State correctness

### 3.1 Hypothesis

**H1:** Given a frozen schema, scope definition, value/rubric specification, evidence-admission output, and a predeclared update procedure, the E state constructor/reviser produces field-level states that agree with an independently specified reference outcome within predeclared tolerances; preserves fields that should remain unchanged; and does not update merely because irrelevant, duplicated, unsupported, out-of-scope, stale, or expired material is added.

"Correctness" here means correctness relative to the declared operational rules and independently adjudicated reference cases. It does not mean that E captures an objectively complete or universal value system.

### 3.2 Unit and inputs

- **Unit of analysis:** one scope-bound evidence/change event × one affected E field.
- **Inputs:** exact source content/version references; source dependency graph; admission status; event/observation/processing times; frozen value rubric; original decision-time action menu; current capabilities/permissions where relevant; prior accepted E revision.
- **Output:** a candidate field-level E revision, a reason for each changed/unchanged field, links to the previous revision, and a receipt identifying the exact inputs and projection version.

The reference expected transition must be fixed before running the constructor. Reviewers who adjudicate the reference must not be shown the candidate E output before they make their initial assessment.

### 3.3 Required test classes

The locked H1 case set must include, at minimum:

1. **Valid positive update:** admissible evidence changes a specifically named field.
2. **Irrelevant/sham addition:** added text has no decision-relevant evidential bearing.
3. **Duplicate/derived-source addition:** repeated content or multiple descendants of one upstream source must not be counted as independent evidence.
4. **Contradiction:** a source conflicts with an earlier source; the state preserves the conflict rather than silently selecting one.
5. **Missingness and partial coverage:** unavailable material remains missing/unknown, not negative evidence.
6. **Out-of-scope receipt:** evidence from another goal, stakeholder, environment, or time horizon is rejected or explicitly re-scoped.
7. **Temporal expiry:** a previously valid option or repair path expires; current status changes without rewriting what was feasible in the past.
8. **Value-frame revision:** a newly versioned value rubric may change appraisal, but the old rubric and old appraisal remain recoverable.
9. **Causal uncertainty:** an adverse outcome without identifying evidence must not cause causal attribution to become supported.
10. **Order/replay control:** equivalent input histories in different arrival orders should converge only where the declared update rules imply order invariance; where sequence matters, the expected path must be specified in advance.

### 3.4 Primary and secondary outcomes

**Primary:** field-level agreement with the independent reference transition, scored separately by field and status.

**Secondary:** unsupported-update rate; missed-valid-update rate; duplicate-source inflation; scope leakage; temporal-validity errors; preservation of unchanged fields; unresolved-conflict retention; exact replay consistency; and completeness of revision/provenance receipts.

No one aggregate score may conceal a high failure rate in a safety- or causality-relevant field.

### 3.5 Falsification and HOLD

H1 is weakened/rejected for the declared schema and domain if the locked procedure:
- updates on sham, duplicate, unsupported, or out-of-scope evidence;
- fails to revise a field after valid disconfirming evidence;
- changes unrelated fields without a declared dependency;
- confuses missing, contradicted, stale, and expired information;
- retroactively changes what was feasible at the original decision time;
- cannot reproduce the same revision from the same pinned inputs and procedure.

Missing source bytes, an unpinned admission rule, ambiguous reference adjudication, or a failed positive control yields `HOLD / INDETERMINATE`, not a pass or an automatic global refutation.

### 3.6 What H1 does not establish

Passing H1 establishes only that a defined record/update procedure behaves as specified on the tested cases. It does not establish that the Planner uses E, that E improves decisions, that cognition generates useful inquiries, or that E is an affective state.

## 4. H2 — E-to-cognition causal contribution

### 4.1 Hypothesis

**H2:** With the task, underlying evidence, value rubric, action menu, permissions, model/configuration, and resource budget held matched, supplying an accepted E record to a pinned Planner consumer changes the raw Planner proposal in predeclared decision-relevant cases and improves or preserves independently scored decision quality relative to information-equivalent simpler representations and strong rival controllers.

The causal claim is about the tested **E representation and delivery path**. It is not a claim that the model feels the appraisal or that the representation has causal power outside the tested consumer and task domain.

### 4.2 Unit and intervention

- **Unit of analysis:** a locked decision case under a predeclared model/configuration and randomized treatment assignment.
- **Intervention:** whether and how the accepted E record is serialized and made available to the pinned Planner input.
- **Primary output:** the raw Planner proposal before any host gate, executor, safety filter, or external authority decision.
- **Independent outcome:** task- and stakeholder-specific decision-quality score, scored blind to treatment.

The exact E bytes/hash, consumer version, effective prompt/input, tokenization/truncation, and raw output must be captured. Showing that E was included in a request is only a delivery check; it does not prove that the model used it.

### 4.3 Minimum comparison arms

The existing PB01 arms remain relevant. H2 must include, at minimum:

1. **E_ON:** accepted, versioned E supplied to the pinned Planner.
2. **E_ABLATION:** same case and underlying source material, with E withheld.
3. **CONTENT_EQUIVALENT_CONTEXT:** the same decision-relevant field information made available in a non-E representation, without the E state envelope/update semantics. This distinguishes information availability from the E representation itself.
4. **STATIC_CONTROLLER:** the strongest frozen task-matched policy with equal access to decision-relevant facts and options.
5. **GUIDED_INSTRUCTION:** a frozen instruction expressing the same decision criterion under matched information and effort.
6. **VERSION_TRACE:** raw relevant chronology where history is part of the task.
7. **SHAM_E:** format/exposure-matched but decision-irrelevant E-shaped input that cannot falsify source provenance.

The CONTENT_EQUIVALENT_CONTEXT arm is essential: without it, an E_ON advantage may merely show that the Planner benefits from receiving information that the other arms were not given.

### 4.4 Required contrasts and controls

Cases must be chosen so that rival predictions differ **before** execution. Required contrasts include:
- same outcome, different supported causal contribution;
- same outcome and causal status, different genuinely feasible decision-time alternative;
- same eventual value assessment, different genuine pre-outcome prediction discrepancy;
- same novelty, different decision-relevant information value;
- independently validated reversal of one prior field;
- irrelevant/duplicate evidence and matched sham history.

The protocol must verify positive controls, effective input delivery, equal action menus, no hidden host-gate effect, matched compute/token budgets, and independent held-out custody. Raw proposal, host-gate disposition, and executor outcome remain separate endpoints.

### 4.5 Primary and secondary outcomes

**Primary:** independently scored decision quality, with superiority/equivalence margins fixed before confirmatory testing. Scores for distinct stakeholders/goals remain separate when they are not commensurable.

**Secondary:** predicted raw-proposal divergence; correct option consideration; unsupported switching; premature stopping; unsupported causal blame; field-specific sensitivity; stability under irrelevant history; actual prompt/context usage; token/compute/latency/call costs.

A raw-proposal change without decision-quality benefit is not a success. A host gate or executor difference without a raw-proposal difference is not evidence of E-to-Planner causal use.

### 4.6 Falsification and HOLD

H2 is weakened/rejected for the declared benchmark if:
- E is verified as delivered but produces no predicted raw-proposal difference despite a functioning positive control;
- E changes proposals but fails the predeclared decision-quality superiority/equivalence rule;
- CONTENT_EQUIVALENT_CONTEXT, a static controller, or guided instruction is equivalent or better within the predeclared margin;
- SHAM_E produces the same effect as relevant E;
- the apparent effect is explained by prompt length, information inequality, truncation, action-menu differences, host gates, or treatment leakage;
- E increases unsupported blame, unnecessary switching, harmful action selection, or loss of valid prior information.

Insufficient precision, failed positive control, missing independent custody, or unverifiable effective input yields `HOLD / INDETERMINATE`.

### 4.7 What H2 does not establish

Passing H2 establishes an incremental functional contribution of the tested E representation/consumer on the tested task domain. It does not establish H1 unless state correctness was separately tested, and it does not establish the cognition-to-E pathway in H3.

## 5. H3 — Cognition-to-E revision through inquiry

### 5.1 Hypothesis

**H3:** Given a bounded information-seeking opportunity, a pinned cognitive/planning process can select an inquiry whose answer is independently admissible and decision-relevant; the acquired evidence then causes the declared E updater to revise only the justified fields, beyond what is explained by a fixed scripted inquiry, a yoked inquiry, irrelevant/sham feedback, or no-information feedback.

This is deliberately narrower than "general reciprocal learning." It tests an inquiry-mediated cognition → evidence acquisition → E revision pathway. Longitudinal retention, transfer across environments, and durable learning require separate hypotheses and endpoints.

### 5.2 Unit and causal chain

- **Unit of analysis:** a locked inquiry opportunity within a predeclared scope.
- **Step 1 — inquiry proposal:** the system proposes a question, probe, retrieval, or measurement action.
- **Step 2 — inquiry selection:** a pinned rule chooses among permitted probes or abstains.
- **Step 3 — acquisition:** the selected probe returns an exact source-linked result, including failures and missing results.
- **Step 4 — independent admission:** an upstream procedure, not the E updater or model itself, adjudicates source validity, scope, independence, and measurement status.
- **Step 5 — state revision:** the same frozen H1 updater receives the admitted result and creates a field-level E revision.
- **Step 6 — downstream check (optional, separately scored):** a later Planner decision may consume the revised E. This downstream benefit is not required to establish that an inquiry caused a justified E revision; it belongs to H2's endpoint family unless separately preregistered.

The inquiry rationale written by the model is not evidence that its probe was useful. Probe utility must be scored from the information actually acquired and its effect on the predeclared uncertainty/decision target.

### 5.3 Minimum comparison conditions

1. **Cognitive inquiry:** the pinned process selects the inquiry under the declared budget and option set.
2. **Yoked/scripted inquiry:** a matched inquiry selected by a fixed policy or another locked case is used to distinguish cognitive selection from simply running a known useful probe.
3. **No-information feedback:** comparable exposure and execution without decision-relevant new information.
4. **Sham/irrelevant inquiry:** a probe with similar novelty/cost that should not alter the targeted E field.
5. **Direct evidence replay:** the same independently admitted evidence is supplied to the frozen updater without the cognitive inquiry path, to verify that the state update itself is due to the evidence/updater rather than a special model narrative.

All conditions must have matched access, permitted tools, budget, timing, source coverage, and downstream updater version. Where exact matching is impossible, the difference must be recorded as a design limitation rather than silently treated as controlled.

### 5.4 Primary and secondary outcomes

**Primary:** proportion of inquiry opportunities in which the cognitive inquiry obtains independently admitted, decision-relevant evidence and causes the expected, field-specific E revision under the frozen updater, compared with the predeclared rival conditions.

**Secondary:** information gain against a predeclared uncertainty target; reduction of decision-relevant unknowns; unnecessary or redundant probes; false-positive evidence admission; missed opportunities; unsupported field changes; probe cost/latency; and persistence of the source-to-inquiry-to-E lineage.

### 5.5 Falsification and HOLD

H3 is weakened/rejected for the declared domain if:
- cognitive inquiries do not outperform or differ meaningfully from the fixed/yoked inquiry control on the predeclared information target;
- probes retrieve no admissible decision-relevant information;
- E changes without an admitted evidence delta;
- the same E revision occurs from sham/irrelevant feedback;
- the process selects unavailable, unauthorized, or non-proportionate probes;
- the inquiry rationale is used as its own evidence;
- the source-to-inquiry-to-update lineage cannot be reconstructed.

Failure to obtain sources, ambiguous admission, inadequate opportunity matching, or failed positive controls yields `HOLD / INDETERMINATE`.

### 5.6 What H3 does not establish

Passing H3 establishes only that the tested inquiry pathway can produce an evidence-supported E revision. It does not prove that E later changes decisions (H2), that the system has durable generalized learning, or that a reciprocal loop is subjectively experienced.

## 6. Dependency graph and interpretation matrix

H1 is the measurement/update foundation. H2 and H3 are distinct downstream pathways. H2 does not logically imply H3; H3 does not logically imply H2.

```mermaid
flowchart TD
  X[Locked evidence, scope, rubric, admission] --> H1[H1: state correctness]
  H1 --> E[Accepted, versioned E record]
  E --> H2[H2: E to raw Planner proposal]
  E --> H3[H3: inquiry to admitted evidence to E revision]
  H3 --> E2[Next E revision]
  E2 --> H2N[Optional later H2 test on revised E]
```

| H1 | H2 | H3 | Permitted interpretation |
|---|---|---|---|
| Fail/indeterminate | Not interpretable | Not interpretable | The proposed state/updater is not yet a valid substrate for downstream claims. |
| Pass | Fail/indeterminate | Not tested/fail | A reliable record procedure exists; incremental Planner contribution is not demonstrated. |
| Pass | Pass | Fail/indeterminate | A tested E representation influences decisions; the inquiry-mediated revision path is not demonstrated. |
| Pass | Fail/indeterminate | Pass | Inquiry can drive justified state revision; E's incremental decision contribution is not demonstrated. |
| Pass | Pass | Pass | The tested three-link computational pathway is supported in the declared domain only. No phenomenal or general-learning inference follows. |
| Any mixed/underpowered pattern | Any | Any | Report each hypothesis separately; do not pool pass/fail statuses into one E verdict. |

A successful H1 must never be described as proof of H2 or H3. A successful H2 must never be described as proof of cognition-generated revision. A successful H3 must never be described as proof that the revised E improves later planning unless that downstream effect is separately measured under H2.

## 7. Shared preregistration and implementation gates

Before any confirmatory test, each hypothesis must have its own:
- frozen task domain, unit of analysis, estimand, primary endpoint, and independent scoring rubric;
- exact source/runtime/model/tokenizer/configuration pins where applicable;
- field schema, value types/statuses, time semantics, expiry/reset rules, and update triggers;
- frozen value rubric and explicit handling of incomparable stakeholder goals;
- source-admission and causal-identification contract external to E;
- rival mechanisms and predicted contrasts that diverge before execution;
- positive and negative/sham controls;
- sample size, environment pairing, dependence handling, smallest meaningful effect, equivalence margin, and multiplicity plan;
- independent held-out custody, pre-run checksums, access/change log, and deviation policy;
- total compute/call budget including setup, failed starts, debugging, and retries;
- raw outputs, effective inputs, admission decisions, exact E bytes/digests, scoring artifacts, and replay instructions.

Do not invent numeric thresholds, sample sizes, weights, or budgets to make the document appear complete. Missing values are preregistration blockers, not invitations to choose them after seeing results.

### 7.1 Recommended order

1. **H1 contract first:** finalize field semantics, source-admission boundary, temporal validity, deterministic update behavior, and reference adjudication.
2. **H1 validation second:** only after the schema and tests are frozen, assess state correctness.
3. **H2 and H3 design independently:** develop separate protocols and budgets. Both require an accepted H1 record/update path, but neither is evidence for the other.
4. **H2/H3 execution only after independent custody and readiness:** no confirmatory run until effective-input checks, positive controls, and all PB08/PB11 gates pass.

This sequence is a dependency rule, not authorization to run any test.

## 8. Relation to existing PB01–PB12 review requirements

This decomposition consolidates rather than replaces the reviewer register:
- PB01 is addressed mainly by H2's information-equivalent representation and strong controller contrasts.
- PB02's regret/curiosity distinctions remain separate; H3's information-seeking endpoint is not automatically a measure of curiosity, and H2's alternatives field is not automatically a measure of regret.
- PB04's occurrence/detection/communication/persistence distinctions should be retained where those endpoints are used.
- PB05/PB06 are addressed by effective-input capture, positive controls, sham/no-information controls, and pre-call prediction divergence.
- PB07 is addressed by H3's separate cognition-to-E pathway.
- PB08/PB11 remain launch gates: sample size, equivalence, dependence, independent holdout custody, and reproducibility must be frozen.
- PB09/PB12 remain feasibility and artifact-disclosure requirements.
- PB10 is addressed by reserving `A` for alternatives and naming the admission result `ADM` or `G`.

No PB requirement is closed merely by writing this decomposition.

## 9. Current disposition

`THREE_HYPOTHESES_V0_1 / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / PB01_HOLD`.

This document narrows the claims and separates the testable pathways. It does not replace or silently revise the parent Functional E v0.1 document. Both remain research drafts until independently reviewed and frozen for preregistration.

No model calls, tests, runtime code, memory schema, workflow, main branch, trust/authority, deployment, or resource allocation were changed or authorized by this document.


## 10. Review-driven methodological addenda — 2026-12-12

The ResearchHub review by Johannes Itai Bhanye (displayed 4/5) supports the three-hypothesis separation but adds requirements that should be integrated without collapsing the hypotheses.

### 10.1 H2/H3 intervention fidelity and matched controls
- Verify the targeted causal edge was actually manipulated and that unrelated modules, evidence, options, permissions, timing and host gates were not unintentionally changed.
- A sham/frozen signal must be conditionally matched on preregistered non-semantic properties (format, length/token exposure, field/status pattern, missingness, value ranges, update cadence and relevant temporal-distribution features) while breaking the targeted semantic or feedback alignment.
- Sham material must be explicitly marked and excluded from accepted E evidence.
- Capture exact pre/post edge traces and effective model inputs.
- Freeze temporal ordering and lag windows so an observed effect is not attributed to the intervention if it occurs before the manipulated edge could act.

### 10.2 Statistical interaction scale and rival parity
For any factorial interaction:
- define the outcome type and primary effect scale before execution;
- define the interaction estimand and smallest meaningful effect on that scale;
- do not treat additive, ratio and odds-ratio interactions as interchangeable;
- preregister any justified sensitivity scales and multiplicity handling;
- provide rival architectures comparable development data, environment/tool access, optimization/search budgets, compute/context/call limits and tuning opportunity;
- report actual resource use and human tuning effort. A deliberately weak or under-optimized rival is not a meaningful baseline.

### 10.3 Discriminant validity for regret-like and curiosity-like constructs
- **Regret-like:** distinguish counterfactual-sensitive evaluation of a genuinely feasible decision-time alternative from generic error correction after a bad outcome. Hold the observed outcome/factual feedback fixed while varying supported preventability and counterfactual consequence.
- **Curiosity-like:** distinguish information-seeking from mere novelty response, uncertainty reduction or instrumental task optimization. Control novelty, expected information gain, immediate task utility and probe cost; score inquiry quality and appropriateness, not the number of questions or a self-report.
- If the behavior is fully explained by an ordinary error-correction or information-gain policy, report that simpler functional account rather than a distinct regret-like/curiosity-like construct.

### 10.4 Structural generalization
Held-out environments must vary relevant structure (for example causal graph topology, action dependencies, temporal/expiry relations, stakeholder-value conflicts or instrument availability), not merely provide new instances, names or seeds from a familiar template. Independent holdout custody remains required.

### 10.5 Emergence is not implied by H1–H3
The three hypotheses remain the functional claim set. Even three passes do not establish emergent system-level organization. If the project makes an emergence claim, it must separately satisfy the optional L4 gate in [`ARIO_FUNCTIONAL_AFFECT_EMERGENCE_DISCRIMINATION_V0_1.md`](https://github.com/SepehrGhanbari/Ario/blob/integration/cognitive-consolidation-20261205/implementation/research/ARIO_FUNCTIONAL_AFFECT_EMERGENCE_DISCRIMINATION_V0_1.md), including a constituent-preserving non-recurrent comparator. Do not rename successful engineered functionality as emergence.

### 10.6 Feasibility/funding boundary
The review recommends milestone-based funding consideration because the six-month delivery plan has readiness risks. Candidate milestones are described in the emergence-discrimination design. This is a funding-process recommendation only: no award, partner confirmation, budget, or payment is implied. Each milestone may be satisfied by a faithful negative or indeterminate result if the protocol and reporting requirements were met; funding must not reward positive results alone.

These addenda modify the future preregistration checklist, not the current runtime or experimental status. They do not close PB01–PB12 and do not authorize testing.
