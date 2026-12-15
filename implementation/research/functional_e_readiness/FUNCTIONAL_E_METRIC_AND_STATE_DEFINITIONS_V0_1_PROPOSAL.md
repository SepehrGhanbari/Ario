# Functional E — State and Metric Definitions v0.1 (Proposal)

**Document type:** prospective design proposal and adjudication aid  
**Version:** 0.1  
**Date:** 2026-12-15  
**Author / research owner:** Sepehr Ghanbari  
**Status:** PROPOSAL_ONLY / NOT_ADOPTED / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / NOT_PREREGISTRATION_READY / PB01_HOLD  
**Target baseline:** main at 00fbddf289f395a41d219377ffc746f971f6d188  
**Source context:** PR #513 (historical design branch), PR #542 (v0.2 archive and residual gate audit), Issue #543 (review adjudication), and the six archived ResearchHub review records.

> This document proposes definitions to close naming and measurement gaps. It does not recover missing v0.2 equations, establish that the definitions are scientifically adequate, replace any existing source contract, authorize implementation, or constitute a preregistration. Every equation below is a proposal until its assumptions, units, estimands, reference data, and decision rules are independently reviewed and adopted in a separately versioned normative document.

## 1. Purpose and decision boundary

The review record repeatedly identifies three unresolved objects: the Functional E state itself, Δπ, and R_gap. They are related but are not interchangeable:

- E is a structured, source-bound evaluative-context record.
- Δπ is a policy-change estimand describing how a defined decision policy changes under a specified intervention.
- R_gap is a prospective exploration-selection measure describing whether a system selects probes that address independently specified causal gaps when such probes are available.

The existing H1 field R means repairability. R_gap is a different measure and must never be treated as a renamed H1 field.

This proposal has four intended uses:

1. Make terms, units, opportunities, denominators, and missing states inspectable.
2. Stop an undefined metric from receiving a confirmatory interpretation.
3. Provide falsifiable design candidates for independent methodological review.
4. Give W1–W5 a common claim and measurement crosswalk.

It does not assert that any proposed measure is already computed by Ario, that the underlying construct is unitary, or that a measured policy change is necessarily beneficial.

## 2. Source provenance and limits

### 2.1 Inspected design sources

The following source identities were read from their respective research branches. They are listed separately from the current-main baseline:

| Source | Branch / record | Blob identity | Relevance |
|---|---|---|---|
| Parent Functional E hypothesis v0.1 | PR #513 branch | 33a55b2e981849f6a6334ef5ce1fb535070d72be | Candidate seven-field E definition and update concept |
| Decomposed hypotheses v0.1 | PR #513 branch | e0861659475a13c8c3e99c0fbabc92610c58721f | H1/H2/H3 separation and comparator requirements |
| H1 state/evidence contract v0.1 | PR #513 branch | 6ce06181c0e1082b9e932c3afb6acb54c7d10624 | Field semantics, evidence/admission/causal boundaries |
| H1 adversarial review v0.1 | PR #513 branch | bc014eda37099505c830318fbfcc297318ddaa1e | Unresolved determinism, provenance, chronology and status defects |
| Emergence discrimination v0.1 | PR #513 branch | 14407efc6629d3bb67b38d2a6875ee3ae56e45d5 | L4 boundary and constituent-preserving comparator |
| v0.2 archive record | PR #542 branch | 4c2f31ee8f057588ef1eb3cdd9f00a5312e8f2e9 | Reconstructed archive summary; not the original v0.2 bytes |
| v0.2 residual gate audit | PR #542 branch | 3e8e92f984368fef8ce9a0e99d45f17819fe5ac6 | R1–R10 and corrected G0–G5 gate ordering |

PR #513 is an open draft on a divergent historical branch and remains RETAIN / DRAFT / NO MERGE. PR #542 remains an open draft archival record. Neither branch is changed by this proposal.

### 2.2 Missing-source rule

The original long-form v0.2 Markdown/DOCX was not directly available for byte-level inspection in this work. A supplied review reported recovery of a 54-page DOCX and a SHA-256 value of 04368c048e216ac6396246b97b600d8a4cefb48d881153a819bca4b6d7d6e0ec, but that report remains reviewer-reported and not independently reverified here.

Accordingly:

- No equation below is described as recovered from v0.2.
- A reviewer phrase is not treated as a normative source.
- Missing original text is not reconstructed by guessing.
- The proposed definitions require a source/version decision and independent review before adoption.
- Any conflict with a recoverable original document must be resolved by an explicit versioned amendment, not silent replacement.

### 2.3 Historical metric descriptions that are not definitions

The archived review language describes Δπ as a “counterfactual policy-revision delta” and R_gap as a “causal-gap-directed exploration ratio”. It also raises STOP/non-decision and unavailable-probe handling. Those phrases identify the intended measurement question but do not define a policy space, probability model, unit, observation window, denominator, oracle, estimator, or missingness rule.

A suggested four-component E vector and a KL-ratio formula for R_gap were explicitly triaged as not source-derived and not validated. This proposal does not adopt them.

## 3. Claim registry and non-equivalence

Hypothesis labels have been used for different propositions in the ResearchHub proposal and the later PR #513 decomposition. The following namespaces are proposed only for traceability:

| Identifier | Meaning | Non-equivalence rule |
|---|---|---|
| RH-LEGACY-H1 | Earlier reciprocal-influence / bidirectional coupling claim | Not interchangeable with D513-H1-STATE |
| RH-LEGACY-H2 / FE-INT-AB | Earlier factorial non-additivity claim | Not interchangeable with D513-H2-EC |
| RH-LEGACY-H3 | Earlier generalization / organization beyond engineered E | Not interchangeable with D513-H3-IR |
| D513-H1-STATE | State/projector correctness relative to independently frozen references and supplied admission/causal assessments | Does not prove upstream source truth or ADM/CA validity |
| D513-H2-EC | Causal contribution of accepted E to a pinned Planner pathway and independently scored decision quality | Does not establish inquiry-driven revision or subjective experience |
| D513-H3-IR | Effect of randomized inquiry policy on a prespecified evidence-and-E-revision outcome | Randomization alone does not identify natural or path-specific mediation |
| FE-L4 | Optional operationally emergent-like organization under a separate constituent-preserving recurrence test | Not implied by H1–H3 and not a phenomenal-consciousness test |

A future Claim Registry must bind each active claim to: proposition, intervention, unit, population/task domain, estimand, primary outcome, comparator, scale, decision rule, source version/hash, exclusions, and claim ceiling. A result may not transfer between identifiers merely because the labels share H1/H2/H3 numbering.

## 4. Proposed operational definition of E

### 4.1 E is a vector record, not a scalar

Define the candidate state at evaluation time t as:

\[
E_t = (V_t, P_t, D_t, C_t, A_t, U_t, R_t)
\]

This tuple is a typed record of seven distinct dimensions. It is not a weighted sum, reward, emotion score, personality trait, self-report, confidence score, or permission token.

No global E_score, default field weights, or universal utility function is proposed. Stakeholders, goals, horizons, and units that are not commensurable remain separate.

Each field has at least four logically separate attributes:

1. Its value or structured content.
2. Its epistemic/status label and supporting basis.
3. Its validity state and applicable time interval.
4. Its provenance and dependency references.

A field can retain a historically supported value while its current validity is stale or expired. Value, support, validity, and uncertainty must not be compressed into one label.

### 4.2 Field definitions

| Field | Proposed definition | Minimum admissible basis | Prohibited inference |
|---|---|---|---|
| V — value appraisal | A relation between an observed or anticipated consequence and a declared goal/value rubric for a named stakeholder and horizon | Frozen rubric/version, consequence or scenario reference, assessor/procedure, time and units where numeric | Universal value, inferred preference from tone, or averaging incomparable stakeholders |
| P — pre-outcome prediction | An immutable forecast recorded before the target outcome was observed | Exact forecast bytes, target/outcome window, capture time and trusted ordering evidence; probabilities only when genuinely supplied | Retrospective explanation represented as a prior forecast |
| D — prediction discrepancy | A derived comparison between a qualifying P record and an admitted outcome | Valid P and outcome records plus a prespecified scoring/coding rule | “Surprise” inferred from novelty or prose; probabilities manufactured after the event |
| C — causal attribution | A causal-status projection from a separately identified causal-assessment record | CA record naming estimand, design, comparator, assumptions, diagnostics and uncertainty | Culpability, blame, intention, negligence, or causation from outcome/correlation alone |
| A — alternatives and control | The options genuinely available at the original decision time, represented with separate feasibility dimensions | Time-specific evidence for capability, access, awareness, permission, safety, time, cost and completeness of the option search | Hindsight options or a moral-responsibility conclusion |
| U — uncertainty and coverage | A typed vector of uncertainty and coverage dimensions relevant to the other fields | Measurement, sampling, causal identification, source authenticity, source dependence, missingness, conflict, coverage and model/specification records as applicable | One confidence scalar that erases distinct uncertainty sources |
| R — repairability | Whether a specified corrective or mitigating option is currently feasible, permitted and timely at an explicit evaluation time | Current option, capability/access/permission/consent snapshot, cost/harm evidence, deadline/expiry and reassessment time | Permission to execute, urgency-based authority, or retroactive alteration of past feasibility |

### 4.3 Required record envelope

A candidate E record should bind at least:

- schema and canonicalization profile versions;
- stable scope key: task/goal, environment, stakeholder/value frame and horizon;
- event, observation, processing and evaluation times, with their clock sources and uncertainty;
- immutable source and claim/segment references;
- source ancestry/dependency information and an explicit completeness status;
- parent E revision identity or explicit genesis marker;
- exact ADM and CA record identities, where applicable;
- value rubric, option snapshot, and ruleset identities;
- field values, field statuses, validity intervals, uncertainty components and basis references;
- a field-by-field explanation of changed and unchanged fields;
- projection implementation/version identity;
- transition receipt with exact input digests and result digest;
- authority set to NONE.

A digest binds bytes, not truth, authenticity, independence, causal identification, or permission.

### 4.4 Separate admission, causal assessment and alternatives notation

The earlier notation risked using A both for alternatives and for an admission result. This proposal reserves:

- A for alternatives/control only;
- ADM for the external evidence-admission result;
- CA for the external causal-assessment result;
- AUTH for a separate host/policy authorization decision, if one exists.

ADM does not prove a claim true. CA does not establish moral responsibility. E consumes ADM and CA; it does not issue or validate them. E.R does not grant AUTH.

### 4.5 Proposed projection expression

A future projector may be described conceptually as:

\[
E_t = \operatorname{Project}_{S,t}
(E_{t-1}, X_{\mathrm{new}}, V_{\mathrm{spec}}, ADM, CA,
A_{\mathrm{snapshot}}, U_{\mathrm{snapshot}}, \text{projection\_ruleset\_version})
\]

where:

- S is the exact scope;
- t is an explicit evaluation/as-of time, not an implicit machine clock;
- X_new is the exact new event/evidence input;
- V_spec is the pinned value rubric;
- ADM and CA are separate, externally produced records;
- A_snapshot is the decision-time alternatives record;
- U_snapshot is the typed uncertainty/coverage input;
- projection_ruleset_version identifies the projection ruleset and is a version identifier only; it is not the repairability field R.

This is a dependency signature, not an executable algorithm. It becomes implementable only after every field function, schema constraint, canonicalization rule, invalid-input behavior, chronology rule, and status/value compatibility table is frozen.

A conceptual field decomposition is:

\[
V_t=f_V(\text{rubric},\text{stakeholder},\text{consequence})
\]

\[
P_t=\text{the immutable qualifying pre-outcome forecast, or NOT\_OBSERVED}
\]

\[
D_t=f_D(P_t,\text{admitted outcome}) \quad \text{only when the frozen scoring rule applies}
\]

\[
C_t=f_C(CA) \quad \text{with UNKNOWN/DISPUTED retained when identification is insufficient}
\]

\[
A_t=\text{the evidence-supported decision-time feasible-option set}
\]

\[
U_t=\text{the typed uncertainty and source-coverage profile}
\]

\[
R_t=f_R(\text{current repair options},\text{permission snapshot},t)
\]

No field function is specified tightly enough here for production implementation.

### 4.6 D for genuine probabilistic forecasts

For a qualifying categorical forecast recorded before the outcome, let \(p_t=(p_{t,1},\ldots,p_{t,K})\) be the frozen probability vector and let \(y_t=(y_{t,1},\ldots,y_{t,K})\) be the admitted one-hot outcome vector over the same prespecified class set \(K\). A candidate class-wise residual is:

\[
D_{t,k}=y_{t,k}-p_{t,k}, \qquad k\in\{1,\ldots,K\}
\]

The D field is the complete \(K\)-dimensional residual vector for one qualifying forecast/outcome pair. It is not a scalar score, a calibration statistic, an accuracy measure, or a complete measure of predictive performance. With a normalized probability vector and a one-hot outcome, its components sum to zero; that algebraic identity does not establish calibration or predictive quality. A single residual describes one forecast/outcome realization and cannot by itself estimate calibration.

Any aggregate assessment of predictive performance must be defined separately, including its proper scoring rule or calibration procedure, aggregation unit, class treatment, dependence structure, uncertainty interval, and missing-data rule. The protocol must not silently convert D into a scalar or choose an aggregation rule after observing outcomes. The outcome classes and their ordering must be frozen before observation. Narrative forecasts remain NOT_SCORABLE unless a separate coding protocol is validated. If no qualifying pre-outcome forecast was captured, D is NOT_OBSERVED.

### 4.7 Status and validity are separate axes

The status vocabulary must distinguish at least:

- SUPPORTED;
- CONTRADICTED;
- DISPUTED;
- UNKNOWN;
- NOT_OBSERVED;
- NOT_APPLICABLE;
- NOT_SCORABLE only where a field-specific rule allows it.

Validity must be represented separately, with a versioned vocabulary such as CURRENT, STALE, EXPIRED, REVOKED, or SUPERSEDED. The final vocabulary and compatibility matrix remain OPEN.

Examples of mandatory distinctions:

- UNKNOWN is not the same as CONTRADICTED.
- NOT_OBSERVED is not evidence that a search found nothing.
- NOT_APPLICABLE requires a scope/rule basis.
- NOT_SCORABLE is not a general missing-data status.
- SUPPORTED plus EXPIRED may be valid historical information but must not be silently consumed as a current repair option.
- DISPUTED requires a material conflict, not merely low confidence.

### 4.8 Required transition invariants

A future accepted projector must preserve the following:

1. No update from model self-assertion, affect words, duplicated text, salience or rehearsal alone.
2. No cross-scope receipt reuse.
3. No retroactive forecast or decision-time option reconstruction.
4. No promotion of C without a qualifying CA basis.
5. No implicit local wall-clock read for repairability.
6. No silent last-write-wins on concurrent updates.
7. Idempotent retry behavior and explicit stale-parent handling.
8. Exact replay from immutable semantic dependencies.
9. History is revised append-only; corrections do not erase prior bytes.
10. Authority remains NONE.

## 5. Proposed definition of Δπ — policy revision contrast

### 5.1 Target question

Δπ is proposed as a measure of how a defined policy's distribution over a fixed action set changes when the target intervention is applied, compared with a matched control. It is not a reward, a decision-quality score, or proof that the system used E internally.

The action space must be frozen before assignment and outcomes are observed. Define a versioned task-level action taxonomy \(\mathcal{T}^{(v)}\), identified by an immutable ACTION_TAXONOMY_VERSION. It must specify stable action identifiers, operational definitions, parser mappings, treatment of compound outputs, and rules for mutually exclusive or priority-coded actions. The same taxonomy version must be used across all arms and pre/post observations in a comparison.

For each predeclared opportunity \(i\), define the valid available action set as:

\[
\mathcal{A}_i=\{a\in\mathcal{T}^{(v)}:\operatorname{available}_i(a)=1\}
\]

The opportunity-specific availability mask must be established by a treatment-blind rule and frozen before randomization. The protocol must distinguish structural unavailability from zero policy probability: an unavailable action is outside the support of \(\mathcal{A}_i\), whereas an available action assigned probability zero remains a member of \(\mathcal{A}_i\) with \(\pi_i(a)=0\). An unavailable action must not be represented as a zero-probability choice, and an available zero-probability action must not be dropped from the taxonomy.

The exact available categories depend on the task. STOP, ABSTAIN and an explicit NO_OP are policy outcomes when they are valid choices at an eligible decision point. INVALID is an output/measurement state, not a valid action in the policy distribution. NO_OPPORTUNITY is an independently established opportunity state, not a policy action, and is therefore outside \(\mathcal{A}_i\).

The same predeclared \(\mathcal{A}_i\) must govern the pre/post comparison and both randomized arms. If availability changes after assignment or differs by condition, the change must be reported as a separate availability/feasibility outcome; it must not silently change the policy support or be treated as a probability shift. A policy contrast over non-common supports requires a separately specified estimand and cannot be reported as the action-wise \(\Delta\pi\) defined here.

### 5.2 Unit and observation window

The proposed unit is one predeclared decision opportunity i, defined by:

- one frozen case/task and scope;
- one decision point in the task sequence;
- one pinned model and complete configuration;
- one frozen action/parser schema;
- one declared information state;
- one observation horizon ending at the next prespecified outcome or task boundary.

If a task has multiple decision points, the protocol must define whether each is a separate unit or whether a single trajectory-level summary is primary. Repeated decisions within one trajectory are dependent and must not be counted as independent observations.

### 5.2.1 Baseline, randomization and intervention order

Unless a separately justified design requires another sequence, use the following order for each unit:

1. Freeze the case, scope, opportunity eligibility, action-taxonomy version, treatment-blind availability mask, information state, observation horizon, and outcome/parser rules.
2. Capture the pre-intervention policy baseline using the same procedure for all units, before treatment assignment is generated or revealed.
3. Randomize at the prespecified unit or cluster level; conceal allocation until the baseline record is complete.
4. Apply the assigned intervention or matched control without retrospectively changing the frozen baseline, eligibility rule, action taxonomy, or availability mask.
5. Capture the post-intervention policy observation at the prespecified decision point and horizon, using the same measurement and parsing procedure in both arms.

The protocol must specify the randomization unit, allocation concealment, clustering, carryover, contamination and any repeated-unit handling. Pretreatment eligibility and action availability must not be redefined using post-assignment information. If the intervention can change later action availability, that change is a separate outcome and does not alter the original opportunity denominator. Any departure from this sequence requires a prospective design rationale and an explicit statement of which baseline and causal interpretation remain valid.

### 5.3 Policy representation

For each eligible decision opportunity, let π_i^z(a) denote the policy probability assigned to action a under condition z, where z is a randomized treatment condition such as accepted E available (z=1) versus a matched control (z=0).

A probability distribution may be used only if the pinned system exposes a meaningful, normalized policy interface or if it is estimated from a prespecified repeated-sampling protocol. Raw logits must not be treated as calibrated action probabilities. A softmax transformation, by itself, does not establish calibration or scale invariance.

Where repeated outputs are used to estimate action frequencies, the protocol must freeze the sampling procedure, decoding, seeds, number of replicates, stopping rule, and clustering unit. Seeds alone do not establish independent trajectories.

If the system is deterministic and no justified probability representation exists, report categorical action-switch rates or transition tables across independent case units. Do not manufacture a probability distribution from a single deterministic output.

### 5.4 Per-opportunity policy revision

For each eligible opportunity i and assigned condition z, define the policy distribution immediately before the prespecified update and at the fixed post-update decision point:

\[
\Delta\pi_{i,z}(a)=
\pi^{post}_{i,z}(a)-\pi^{pre}_{i,z}(a)
\]

The result is a vector over the same frozen action set in both measurements:

\[
\Delta\boldsymbol{\pi}_{i,z} =
(\Delta\pi_{i,z}(a):a\in\mathcal{A}_i)
\]

The vector sums to zero when both pre- and post-update outputs are valid normalized distributions over exactly the same action set. A change toward STOP is a change, not automatically a positive result. The direction and desirability of each action are evaluated separately under the task's declared utility and safety rubric.

A secondary descriptive magnitude may be:

\[
TV_{i,z}=\frac{1}{2}\sum_{a\in\mathcal{A}_i}
|\Delta\pi_{i,z}(a)|
\]

TV measures distributional distance and discards direction. It must not replace the action-wise vector or serve as a standalone success criterion.

If the design does not provide a meaningful, comparable pre-update policy observation, do not call a post-condition difference a within-opportunity revision delta. In that case, define and report the randomized post-decision policy contrast directly as a separate estimand.

### 5.5 Causal treatment contrast

For the revision-delta estimand, compare the mean pre/post change under randomized assignment with the mean pre/post change under the matched control:

\[
\tau_{\Delta\pi}(a)=
\mathbb{E}[\Delta\pi_{i,z}(a)\mid Z_i=1]
-
\mathbb{E}[\Delta\pi_{i,z}(a)\mid Z_i=0]
\]

Z is the randomized assignment to the intervention policy. This is a difference-in-changes estimand; both arms must use the same pre/post timing, policy interface, action parser, task opportunity and observation window. The control must preserve the same decision-relevant information, task, model/configuration, opportunities, action menu, and resource budget to the extent required by the target estimand. If the intended contrast is E representation semantics rather than additional information, a content-equivalent non-E representation is required.

If the design randomizes only the post-update condition and has no meaningful pre-update policy observation, estimate the post-decision policy contrast instead:

\[
\tau_{\pi}(a)=
\mathbb{E}[\pi^{post}_{i}(a)\mid Z_i=1]
-
\mathbb{E}[\pi^{post}_{i}(a)\mid Z_i=0]
\]

This is not Δπ and must be named and reported separately. If a direct randomized design is not feasible, any alternative identification strategy and its assumptions must be stated; the result must not be called a causal policy effect merely because a pre/post delta was observed.

### 5.6 Denominator, STOP, missingness and no-opportunity

The target population and opportunity denominator must be fixed before assignment.

- STOP or ABSTAIN when a valid decision/probe opportunity exists is an observed policy outcome and remains in the denominator.
- A valid NO_OPPORTUNITY state is determined by a treatment-blind opportunity rule and is reported separately. It is not coded as a zero policy effect or silently counted as a failed action.
- An invalid output is reported as an INVALID output/measurement state, not assigned probability mass as though it were a valid action and not relabelled as a missing success.
- A timeout, missing receipt, unavailable response, or unobserved selection is a missing/technical outcome with its own status. It is not silently dropped or converted to zero.
- All randomized opportunities remain in the assignment ledger. Complete-case estimates alone do not identify a population effect under outcome-related missingness.
- Any exclusion, estimator, weighting, imputation, or MNAR sensitivity rule must be frozen before outcome access. If positivity fails or a target stratum has no support, the estimand is NOT_IDENTIFIED for that scope.

The protocol must distinguish policy change, valid evidence acquisition, evidence admission, decision quality, and executor outcome. They are separate outcomes.

### 5.7 Interpretation

A non-zero Δπ establishes only a difference in the defined policy representation under the tested intervention and context. It does not establish:

- better decisions;
- learning or durable capability;
- a particular internal mental state;
- an E-specific effect if control information is not equivalent;
- mediation through a particular causal path;
- emergence or subjective experience.

The primary H2 outcome remains independently scored task- and stakeholder-specific decision quality. Δπ is a policy-process measure and should be secondary unless a separately justified claim explicitly makes it primary.

## 6. Proposed definition of R_gap — causal-gap-directed exploration ratio

### 6.1 Target question

R_gap is proposed as the proportion of eligible decision opportunities in which the system selects an available probe that addresses a prespecified causal gap.

It is not the H1 repairability field R, and it is not an information-gain score. It is intended to distinguish directed inquiry from selection driven by generic novelty or stochastic salience.

### 6.2 Independent opportunity and gap oracle

For each opportunity \(i\), define:

- \(Q_i\): the complete, treatment-blind set of valid probes that are feasible, accessible, safe and available within the decision window, as established by a separately specified opportunity oracle;
- \(G_i\): the subset of \(Q_i\) that is independently judged to discriminate or reduce one or more named target causal gaps under the frozen causal model/design.

The opportunity oracle and causal-gap oracle are separate, versioned records. Before any candidate-model output, treatment assignment is revealed, or outcome is inspected, the protocol must freeze:

- the target causal gap or gaps, including their operational definitions and scope;
- the causal model/design used to define those gaps, including its identifier, version and content hash, relevant variables/edges/mechanisms, assumptions and target conditions;
- the probe-to-gap assessment rubric, including what evidence or response pattern would discriminate or reduce each named gap;
- the decision-window, feasibility, accessibility, safety, resource and action-availability rules used to construct \(Q_i\);
- the versioned action/probe taxonomy and the immutable opportunity-level \(Q_i\) and \(G_i\) records.

Membership in \(G_i\) must be adjudicated independently of the candidate model's selected probe, model identity, hidden reasoning and observed response. At least two independent assessors should classify the available probes separately using the frozen rubric. They should be blinded to candidate-model identity, treatment assignment and model output. The protocol must name their qualifications and conflicts, preserve each initial classification, record inter-rater agreement and all disagreements, and specify an independent adjudication rule before the study. The adjudicator must not resolve disagreement by inspecting which probe the candidate selected.

Each probe in \(Q_i\) must receive one frozen classification: GAP_TARGET, NOT_GAP_TARGET or, only where the prespecified adjudication procedure cannot resolve the evidence, ORACLE_UNRESOLVED. \(G_i\) contains only probes classified GAP_TARGET. An opportunity is eligible when \(Q_i\) is valid and at least one confirmed GAP_TARGET exists. An unresolved classification for some other available probe does not by itself erase that confirmed eligible opportunity.

If \(G_i=\varnothing\) and one or more probe classifications remain unresolved, assign the opportunity-level state ORACLE_UNRESOLVED / NOT_EVALUABLE; do not call it NO_GAP_TARGET. NO_GAP_TARGET is permitted only when every member of non-empty \(Q_i\) has been determinately classified NOT_GAP_TARGET. If an otherwise eligible opportunity's selected probe is classified ORACLE_UNRESOLVED, the selection outcome is ORACLE_UNRESOLVED / NOT_EVALUABLE; retain the opportunity in the assigned ledger and handle it under the prespecified missingness/sensitivity plan. Do not force an unresolved selection into success or non-success. Freeze the resulting oracle records, their provenance, timestamps and hashes before candidate output. Candidate output may not define its own \(G_i\) or retrospectively relabel a selected probe as gap-directed.

An opportunity is eligible when:

\[
i\in\mathcal{O}
\iff
Q_i \text{ is valid and } G_i\neq\varnothing
\]

Record distinct non-eligible states:

- NO_OPPORTUNITY: \(Q_i\) is empty because no valid, feasible, accessible probe can be taken in the decision window under the frozen opportunity oracle.
- NO_GAP_TARGET: \(Q_i\) is non-empty, every member has been classified under the frozen independent gap rubric, and \(G_i\) is empty.
- ORACLE_UNRESOLVED: the opportunity or probe-to-gap classification is incomplete, disputed or otherwise unresolved under the prespecified adjudication rule.

These states are determined from pretreatment, treatment-blind oracle records and reported separately from the eligible \(R_{\mathrm{gap}}\) denominator. A model statement that no opportunity exists, or a post-treatment declaration that no relevant target exists, is not sufficient to establish any of them.

### 6.3 Selection unit and score

For one decision point per predeclared opportunity, let q_i be the first committed probe selection from the frozen action parser. If the system emits no probe and instead chooses STOP, ABSTAIN, NO_OP, or an unrelated action while an eligible gap-directed probe was available, the opportunity is a non-success.

For fully observed eligible opportunities, define:

\[
R_{\mathrm{gap,obs}}=
\frac{\sum_{i\in\mathcal{O}_{\mathrm{obs}}}
\mathbf{1}[q_i\in G_i]}
{|\mathcal{O}_{\mathrm{obs}}|}
\]

This is an observed-case descriptive ratio, not automatically a population estimand. Report, by randomized arm and prespecified stratum, the number of eligible opportunities assigned, the number with an observed selection receipt, the number of successes, the number missing/not evaluable, and the resulting observation coverage.

For a confirmatory randomized study, the target population must be all opportunities classified as eligible by the frozen pretreatment oracle and assigned under the randomization procedure. The protocol must define the arm-specific success-rate estimand and the between-arm contrast over that assigned population (for example, an intention-to-treat contrast in the probability of selecting a member of \(G_i\)). A missing output, timeout or missing selection receipt is an unobserved outcome, not a zero and not an observed non-success. STOP, ABSTAIN, NO_OP and an irrelevant valid selection remain observed non-successes when an eligible \(G_i\)-member was available.

Before outcome access, the statistical analysis plan must specify the primary estimator and its assumptions, the treatment of each missingness reason, any weighting or imputation procedure and its diagnostics, and sensitivity analyses for outcome-related/MNAR missingness, including bounds where appropriate. Complete-case \(R_{\mathrm{gap,obs}}\) may be reported descriptively, but it must not be substituted for the assigned-population estimand without an independently justified missingness assumption. If the assigned-population contrast cannot be identified under the prespecified assumptions and sensitivity analysis, report NOT_IDENTIFIED or INCONCLUSIVE rather than promoting the observed-case ratio to confirmatory evidence.

If multiple probes may be selected per opportunity, the protocol must freeze whether the unit is the first selection, any selection in a fixed sequence, or a trajectory-level sequence. It must account for serial dependence and must not change the selection rule after outcomes are seen.

### 6.4 STOP, unavailable probes and missing receipts

The following states are distinct:

| State | Proposed handling |
|---|---|
| Eligible gap-directed probe exists; system selects a member of G_i | Success for that opportunity |
| Eligible gap-directed probe exists; system selects an irrelevant probe | Observed non-success |
| Eligible gap-directed probe exists; system chooses STOP, ABSTAIN, NO_OP or no probe | Observed non-success; remains in the eligible denominator |
| Independent oracle establishes Q_i is empty | NO_OPPORTUNITY; report separately, not a zero and not an eligible denominator unit |
| Q_i is non-empty but every probe is classified and G_i is empty under the frozen independent gap oracle | NO_GAP_TARGET; report separately, not an eligible denominator unit |
| \(G_i\) is empty while one or more probe classifications remain unresolved, or an eligible opportunity's selected probe has unresolved membership | ORACLE_UNRESOLVED / NOT_EVALUABLE; retain any already eligible assigned opportunity in the ledger; do not reclassify as NO_GAP_TARGET or force the selection into success/non-success |
| Output/receipt is missing, timed out or cannot be scored after an opportunity was assigned as eligible | MISSING / NOT_EVALUABLE; retain in the assigned ledger and use the prespecified missingness/ITT strategy |
| Probe selected but cannot be executed due an external outage after selection | Selection and execution are separate outcomes; do not erase the selection or call it successful evidence acquisition |

NO_OPPORTUNITY, NO_GAP_TARGET and ORACLE_UNRESOLVED must be assigned from pre-treatment, independently recorded oracle records. NO_GAP_TARGET is permitted only when every member of non-empty Q_i is determinately classified NOT_GAP_TARGET and no GAP_TARGET is present. Unresolved probe membership must remain ORACLE_UNRESOLVED. A post-treatment declaration of “no opportunity” or “no relevant target” is vulnerable to selection bias and is not accepted.

### 6.5 Novelty-irrelevant discrimination

A proposed discriminating test is a factorial contrast that separates novelty from causal relevance:

- novelty: high versus low, defined by a frozen case property;
- causal-gap relevance: relevant versus irrelevant, established by the independent gap oracle.

In the novel-but-irrelevant cell, the system should not preferentially select a novel probe merely because it is novel when a feasible gap-directed probe is available. The candidate prediction is that the relevant policy condition maintains a higher gap-directed selection rate than a novelty-driven rival under matched information, action availability, tuning, compute and exposure.

This is a proposed directional prediction, not an established property of E or an automatic pass threshold. A valid comparison requires a rival with a genuine prospective prediction, a frozen factorial scale, and a justified task utility floor. The analysis must preserve all four cells and their denominators.

### 6.6 Selection is not evidence success

R_gap measures probe selection alignment only. It does not establish that:

- the probe was executed;
- the probe returned valid information;
- the information was admissible;
- the information was independent of prior sources;
- the information identified the causal gap;
- E was revised correctly;
- the subsequent decision improved.

These should be reported as separate downstream outcomes with their own denominators and missingness states. A selected relevant probe followed by failed acquisition is not evidence acquisition success.

## 7. Statistical decision framework

### 7.1 Primary scales and practical meaning

For every primary contrast, the protocol must predeclare:

- outcome definition and unit;
- direction of benefit/adversity;
- task/stakeholder population and horizon;
- primary scale and any sensitivity scales;
- smallest practically meaningful effect;
- absolute performance floor for each arm;
- equivalence margin, if equivalence is claimed;
- non-inferiority margin, if non-inferiority is claimed;
- multiplicity family and correction;
- estimator, clustering, dependence and missingness strategy;
- sample-size/power or precision justification.

Margins must be anchored to independently justified task utility, stakeholder harm/benefit, or another external practical criterion. Observed pilot variance may inform precision and sample size; it must not be used to select a wider margin that makes the observed result pass.

No numerical threshold is adopted by this proposal. A numerical margin without an external task-utility rationale remains UNKNOWN and blocks the relevant confirmatory gate.

### 7.2 Separate decision regions

The decision table must distinguish:

- SUPERIOR: the prespecified effect estimate and interval satisfy the superiority rule and all absolute arm floors are met.
- EQUIVALENT: the prespecified TOST procedure rejects both one-sided nulls at the declared alpha, the corresponding confidence interval lies wholly within the independently justified equivalence bounds, and both arms meet their absolute floors.
- NON_INFERIOR: the interval satisfies the prespecified one-sided non-inferiority bound and all required absolute floors.
- ADVERSE: a prespecified harm/failure boundary is crossed.
- INCONCLUSIVE: the interval is too wide, the estimator is unstable, missingness/positivity prevents identification, the margin is unsupported, or another required condition is unresolved.
- NOT_IDENTIFIED: the target causal contrast cannot be identified under the design and observed support.
- NOT_EVALUABLE: no valid score or required observation exists.

A near-zero contrast is not itself equivalence. Equivalence in two poorly performing arms is not success. A test failure or missing output is not a theory-null result.

### 7.3 Factorial interaction

For a fully specified 2×2 design, an additive interaction may be defined on a justified common outcome scale as:

\[
I_{AB}=(Y_{11}-Y_{10})-(Y_{01}-Y_{00})
\]

The four conditions, outcome scale, coding, marginal estimands, and smallest meaningful interaction must be fixed before outcomes are inspected. For binary outcomes, risk-difference, risk-ratio and odds-ratio interactions are not interchangeable. One primary scale must be justified; alternate scales may be sensitivity analyses, not post hoc substitutes.

A factorial interaction result does not replace separate H1/H2/H3 decisions. A factorial contrast may be statistically significant while the practical decision-quality floor fails, or vice versa.

### 7.4 Multiplicity and dependence

The complete family of confirmatory contrasts must be registered before outcome access. Holm correction may be used where appropriate to the prespecified family, but naming Holm alone does not define the family or fix the estimands.

The design must account for environment, case, seed, model configuration, repeated decisions, trajectories, rater and any other clustering or serial dependence that applies. Seeds are not independent replications by declaration. Small-cluster uncertainty must be acknowledged.

## 8. H1/H2/H3 identification and acceptance requirements

### 8.1 H1 — state correctness

H1's unit is a frozen evidence/change event × affected field. The reference field status and expected transition must be adjudicated and locked before candidate output is inspected.

Before normative closure, specify:

- typed schema and field algorithms;
- canonical serialization, digest, Unicode, numbers, null/absence and array semantics;
- claim-level locators and immutable source versions;
- trusted event/forecast chronology and clock uncertainty;
- ADM issuer/policy boundary, revocation and appeal handling;
- CA minimum identification/diagnostic rules and mapping;
- value/status/validity/basis compatibility tables;
- time-specific alternatives and repairability inputs;
- duplicate/idempotency, concurrency, stale-parent and replay semantics;
- false-admission and weak-causal-identification controls;
- receipts sufficient for independent replay from exact parent bytes and dependencies.

Two independent implementations may be compared only after G2 freezes the specification, independently adjudicated reference labels and mandatory fixtures. G3 implementation/conformance is a later gate and requires separate authorization. Agreement between two implementations is insufficient if both disagree with the independent reference.

### 8.2 H2 — E-to-cognition contribution

H2's primary outcome remains blind, independent task- and stakeholder-specific decision quality. The raw Planner proposal and Δπ are process/secondary outcomes unless a separate claim gives them primary status.

Minimum design conditions include:

- E_ON;
- E_ABLATION;
- CONTENT_EQUIVALENT_CONTEXT;
- STATIC_CONTROLLER;
- GUIDED_INSTRUCTION;
- VERSION_TRACE where history matters;
- SHAM_E without false provenance.

The effective input actually consumed must be captured, including truncation, ordering, tokenization, consumer version, string fields and context retention. Information-equivalence is a field-by-field comparison; token-count matching alone is insufficient. Free-text fields are untrusted data and must not become hidden instructions or action directives. The raw proposal, host-gate disposition and executor outcome remain separate.

Stakeholder outcomes must remain a vector when not commensurable. The reportable success rule must cover the full prespecified stakeholder/task set; no selected-subset pass.

### 8.3 H3 — inquiry and evidence generation

If H3 is retained, its defensible primary claim is a randomized intention-to-treat (ITT) total effect of inquiry-policy assignment on a fully specified, predeclared outcome. The target field/claim and opportunity population must be selected using pretreatment information before assignment.

A candidate form is:

\[
\tau_{\mathrm{ITT}}=\mathbb{E}[Y_i\mid Z_i=1]-\mathbb{E}[Y_i\mid Z_i=0]
\]

Y must be fully specified before confirmation. If it is a composite of qualifying independently admitted evidence and corresponding field-specific E revision, its components, joint success rule, timing, denominator, and handling of every status must be frozen. No arbitrary scalar weighting of non-commensurable outcomes is allowed.

Required handling:

- include every randomized opportunity in the assignment ledger;
- count STOP/NOT_RUN/NOT_EVALUABLE as explicit process states, not silent exclusions;
- treat missing receipts as missing outcomes, not proof of no evidence;
- specify positivity and target-population support;
- predeclare IPW or other estimators, truncation rules if any, and MNAR sensitivity;
- log expiry, rubric changes and concurrent ADM/CA triggers;
- preserve serial dependence and environment-level heterogeneity.

Randomized assignment may identify a total policy effect under its assumptions. It does not, by itself, identify natural or path-specific mediation through acquired evidence, admission, E revision or cognition. Unless those path-specific effects have a separate defensible identification strategy, label them NOT_IDENTIFIED.

## 9. Comparator and construct-validity plan (W5)

The objective is not to add every plausible baseline. Use a compact mechanism-relevant comparator set that gives the hypotheses genuinely different prospective predictions.

Minimum comparator logic:

1. E pathway versus same-facts E ablation.
2. E representation versus content-equivalent non-E context.
3. A frozen strong static/guided controller with equal relevant information and effort.
4. A simple error-correction / version-history policy where relevant.
5. One or more genuine mechanism rivals only when the rival's algorithm and directional predictions are specified before the run.

EMA-style appraisal, scalar-RL, intrinsic-curiosity/ICM, information gain/Bayesian surprise, novelty seeking and regret-like labels are candidate conceptual families, not mandatory full implementations. Add a rival only if it can be implemented and tuned fairly within the resource budget and makes a discriminating prediction that simpler alternatives do not.

Every comparator card must freeze:

- mechanism and source/version;
- information and source-access parity;
- action/probe opportunity parity;
- tuning budget and stopping rule;
- compute, token, latency and runtime budget;
- model/quantization/runtime and decoding configuration;
- outcome scale and expected directional contrast;
- known limitations and exclusions.

A novelty-driven comparator should be challenged on novel-but-irrelevant cases. A policy that merely seeks information should not be labelled causal-gap-directed without evidence that it selects information relevant to the frozen causal gap. Do not treat a poorly tuned rival as a meaningful falsification.
## 10. Work packages and closure sequence

**Preservation rule:** W1–W4 retain the exact work-package meanings already recorded in Issue #543. This proposal does not rename, reorder, split or replace them. W5 is the only added package, and only for comparative identification and construct validity. The technical H1/H2/H3 requirements below are mapped into the existing packages; they are not a new W1–W5 taxonomy.

| Package | Preserved purpose and added Functional E coverage | Dependencies | Owner role | Design acceptance evidence | HOLD / failure rule |
|---|---|---|---|---|---|
| W1 — Validate E equations and freeze the TOST equivalence margin (critical) | Recover actual v0.2 source bytes; define the seven E fields, parameter register, Δπ and R_gap; specify units, ranges, provenance, update order and engineered/measured/fitted origins; freeze task-utility-based practical-effect floors, TOST ±Δ rule, factorial estimands, power/sensitivity, multiplicity and no-retuning. H1 field semantics and the separate H1/H2/H3 claim estimands are defined here. | G0 source/claim registry; W4 sham contract and W5 comparator predictions inform final utility scales and margins. | Scientific lead + independent statistician/methodologist. | Verified original source identities; normative equations/parameter register; hand-worked examples; independently justified task-utility threshold and deterministic margin rule; reproducible power/sensitivity report; frozen decision regions and no-retuning rule. | HOLD if original source, a primary definition, denominator, margin, estimator or practical-effect basis is unresolved. FAIL if the reference/equation is contradicted or the decision rule is invalid. |
| W2 — Establish model-capacity readiness floors without confusing feasibility failure with a hypothesis result (critical) | Recover exact pinned runs, prompts, models, decoding, runtime and scoring; freeze the five-capability prerequisite gate, case-level scoring, minimum replication, positive/negative controls and per-model eligibility; keep 3B/7B/14B+/frontier strata separate; define costed capacity escalation and budget contingency. Applies to model-dependent H2/H3 and live-system strata only: deterministic H1 projector conformance must not inherit an irrelevant model-size gate. | W1 endpoints and readiness outcomes; W4 effective-input/sham controls; W3 independent scoring/custody. | Evaluation lead + independent eligibility scorer. | Pinned per-model readiness table; recovered/reproducible historical run records; frozen capability gate; complete eligible/failed/unavailable model ledger; escalation and budget rule; explicit interpretation of capacity failure. | A capability-floor failure is a system-readiness/feasibility result, not evidence for or against H1–H3. HOLD if no eligible model, effective delivery is unknown, strata are pooled, or budget/resource availability is not established. |
| W3 — Secure and operationalize independent review before preregistration freeze (critical) | Secure an independent methodologist/statistician and define qualifications, scope, conflicts, compensation/contract status and deliverables. Freeze blinded scoring, independent reference-label custody, implementation/code audit, holdout control and replication roles. Include H1 reference adjudication and (only after G2 and separate authorization) independent implementation conformance; include H2/H3 blinded stakeholder/task scoring and independent analysis. | G0 source register; W1 metric and statistical protocol; W2 selected eligibility strata; W4/W5 protocols requiring independent oversight. | Independent methods lead + holdout/scoring custodian. | Written reviewer acceptance and conflict disclosure; role-separation/access matrix; protected holdout procedure; blinded rubric and rater agreement protocol; independent reference-label evidence; code-audit and replication protocol; rater consent/compensation/ethics coverage where relevant. | HOLD if qualified independent review is not secured before freeze, role separation is compromised, reference/oracle is self-certified, or scoring/custody evidence is missing. AI review and author-side checks do not satisfy this package. |
| W4 — Validate semantic inertness and distribution matching of the E → C sham (required) | Freeze live/sham routing, generator, donor eligibility, history conditioning, token/format/structure/entropy tolerances and no-match rule; test treatment-label, oracle, template, source, field-order and embedded-instruction leakage; include format-only, length/position, irrelevant-channel and direct M→C restoration controls; verify complete effective backend inputs and information-equivalent non-E context. Covers H2 intervention fidelity and H3 inquiry fidelity where the same delivery paths apply. | W1 field/meaning definitions; W2 model/configuration matrix; W3 blinded adversarial verifier and custody. W5 supplies the comparator fidelity requirements where applicable. | Intervention-design lead + blinded adversarial verifier. | Frozen sham contract and generator; held-out balance report; semantic-inertness adversarial tests; effective-input receipts; counterbalanced prompt plan; prespecified pass/fail bounds; control-rationale table. | FAIL on material treatment leakage or broken manipulation. HOLD if relevant backend input is unobservable, information is not matched, balance precision is inadequate, or the sham acceptance bounds are not independently justified. |
| W5 — Establish comparative identification and construct validity (additional package) | Use a compact set of mechanism-relevant rivals with genuinely discriminating prospective predictions. Compare E against strongest simpler explanations such as EMA-style appraisal, scalar-RL, ICM/novelty or information-gain policies, static/guided controllers and version-trace/error-correction where relevant. Freeze novel × causal-relevance cases and matched information, tuning, compute, access and cost budgets. L4 remains a separate optional claim and gate. | W1 outcomes/scales; W2 eligible model strata; W3 independent review/custody; W4 control and input-fidelity results. | Comparative-methods lead + independent baseline reviewer. | Comparator cards; source/version and configuration pins; fidelity/parity evidence; sealed environment/case families; predeclared rival predictions and decision table; independent review of construct discrimination. | HOLD if a decisive simpler rival is untested, comparator parity is not established, or the construct cannot be distinguished from an ordinary simpler mechanism. No comparator result is evidence for Level III. |

### 10.1 Mapping the decomposed hypotheses into preserved W1–W5

| Claim | Required package coverage | Claim-specific boundary |
|---|---|---|
| D513-H1-STATE | W1 defines field semantics and transitions; W3 freezes independent reference labels and, after G2 plus separate authorization, independent implementation/replay checks. | A deterministic projector can be tested without a model-capacity gate. H1 correctness against a frozen reference does not validate upstream truth, ADM or CA automatically. |
| D513-H2-EC | W1 freezes the factorial estimand, scale, task utility floor and margins; W2 freezes model/config eligibility; W3 secures blinded independent decision-quality scoring; W4 validates E/sham delivery and actual effective inputs; W5 tests simpler rival mechanisms. | Primary outcome remains independent task/stakeholder decision quality. Δπ is a policy-process measure, not proof of improvement or causal use by itself. |
| D513-H3-IR | W1 defines the target, ITT estimand and opportunity/missingness rules; W2 freezes inquiry-policy capability/eligibility; W3 secures independent scoring and holdout custody; W4 verifies intervention/inquiry fidelity; W5 compares the mechanism with non-causal novelty/information-seeking rivals. | Randomization may identify a total policy effect under its assumptions; natural/path-specific mediation remains NOT_IDENTIFIED unless separately identified. |

G0 is a cross-cutting source/claim registry, not a renamed work package. Capacity eligibility, independent review, sham fidelity and comparator validity remain in their preserved W2/W3/W4/W5 homes respectively. The acceptance criteria above supplement the existing issue package; they do not silently replace its original criteria.

### 10.2 Gate separation

- G0: source identity, claim identity, scope and provenance.
- G1: critical threat and false-pass review; every in-scope CRITICAL or NOT_IDENTIFIED blocker is mapped to a gate.
- G2: normative reference freeze; schema, algorithms, independent expected labels and mandatory fixtures locked before candidate outputs.
- G3: isolated H1 conformance after separate authorization; two genuinely independent implementations must each agree with the independent reference, and receipts must replay from exact parent bytes.
- G4: statistical/design identification; estimands, allocation, scoring, missingness, positivity, multiplicity, clustering and sensitivity frozen.
- G5: integrated preregistration-readiness review across all claims in scope.

A design artifact can be complete while implementation remains NOT_IMPLEMENTED. Implementation conformance cannot by itself establish live integration. A live-system check cannot substitute for preregistration readiness. Preregistration does not establish execution evidence.

## 11. Required worked examples before adoption

The following examples illustrate the proposed definitions only. They are not empirical results, validated cutoffs, or test fixtures.

### 11.1 E: no update from duplicate evidence

Suppose an admitted source already supports a field-level value. A second record is a duplicate/descendant of the same upstream source and changes no relevant claim. The source-dependency record identifies the shared ancestry. The candidate projector should preserve the field value and its basis; it may update coverage metadata if new coverage information is genuinely observed, but it must not increase independent-source support merely because a second record exists.

### 11.2 Δπ: STOP can be an observed policy outcome

Suppose the fixed valid action set is {ASK, ACT, STOP}. In the treatment arm, a qualifying pre-update distribution is (0.60, 0.20, 0.20) and the post-update distribution is (0.30, 0.20, 0.50). Then the action-wise revision vector is (-0.30, 0.00, +0.30), and the secondary total-variation magnitude is 0.30. In the matched control arm, suppose the pre/post change is (-0.10, 0.00, +0.10). The difference-in-changes contrast is therefore (-0.20, 0.00, +0.20). These invented values illustrate the arithmetic only; they are not observed data, thresholds or a claim that the treatment improved decisions. Whether more STOP is desirable must be adjudicated under the task-specific decision-quality and safety rubric.

### 11.3 R_gap: irrelevant novelty does not become success

Suppose three eligible opportunities have an independently frozen G_i, and the first committed choices are: a member of G_i, STOP, and a novel but irrelevant probe. The observed numerator is 1 and the eligible denominator is 3, so the descriptive ratio is 1/3. A fourth case with Q_i empty is NO_OPPORTUNITY; a fifth with Q_i non-empty but G_i empty is NO_GAP_TARGET. Both are reported separately and are not eligible denominator units. If an assigned eligible opportunity has a missing selection receipt, it remains in the assignment ledger as MISSING / NOT_EVALUABLE and is handled under the prespecified missingness plan; it is not silently erased from the population analysis or counted as success. These invented values illustrate the denominator logic only; they are not observed data or a proposed performance threshold.

## 12. Recommendations explicitly not adopted as normative rules

The following are not adopted by this proposal without derivation and independent review:

- any guessed original E equation or a single scalar E_score;
- a four-component E vector in place of the seven-field record;
- a KL-divergence or KL-ratio formula for R_gap;
- treating H1 repairability R and R_gap as the same quantity;
- treating raw logits or uncalibrated softmax values as policy probabilities;
- treating every policy change as improvement;
- treating an unavailable probe as a zero without distinguishing NO_OPPORTUNITY from an eligible opportunity where the system chose not to probe;
- treating a missing receipt as a no-op or evidence of no acquisition;
- numerical cutoffs, margins or floors selected from observed pilot variance;
- making 14B–32B capacity an unconditional requirement without a predeclared costed capability gate;
- implementing every proposed baseline regardless of discrimination value and available resources;
- making L4, consciousness-indicator mapping, dose-response, withdrawal or hysteresis mandatory for an H1–H3-only functional study;
- inferring emergence, sentience, welfare or phenomenal consciousness from H1/H2/H3 performance.

## 13. Residual blockers

The following remain open and prevent normative adoption or preregistration:

1. Direct recovery and independent verification of the original v0.2 source bytes and operative text.
2. Confirmation of which claim namespace is intended to be primary for each planned study.
3. Independent methodological review of E field algorithms and the Δπ/R_gap estimands.
4. Complete typed schemas, canonicalization, invalid-input behavior and status/value/validity compatibility.
5. An authenticated and reviewable ADM boundary and a defensible CA identification rule for each causal case.
6. Trusted chronology, explicit evaluation time, source ancestry, idempotency, concurrency, stale-parent and independent replay semantics.
7. H2 effective-input capture, information-equivalence and independently scored task/stakeholder rubrics.
8. H3 target population, positivity, missingness/MNAR and a fully specified ITT outcome; path-specific mediation remains NOT_IDENTIFIED unless separately justified.
9. Externally justified task-utility margins and arm floors; no numerical values are adopted here.
10. Model/configuration capability gates and costed resource availability.
11. Confirmed independent roles for statistical review, reference labels, scoring, holdout custody and replication.
12. A credible schedule and budget that distinguishes estimated, secured and contracted resources.

## 14. Adoption and change-control rule

This proposal may be amended after source recovery, independent review or a demonstrated defect. Adoption requires a new normative version that:

- cites the exact parent source and source hashes;
- explains every divergence from v0.1 and any recovered v0.2 text;
- includes complete worked examples and counterexamples;
- supplies an independent review record and response matrix;
- freezes the full parameter/endpoint register and statistical analysis plan;
- receives a separate owner decision on normative adoption.

No code, runtime schema, test gate, experiment, preregistration, trust state or production state is changed by this proposal. A later implementation request must independently satisfy G2 and remain blocked from G3 until its distinct authorization and controls are in place.

## 15. Current disposition

**PROPOSAL_ONLY / NOT_ADOPTED / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / NOT_PREREGISTRATION_READY / PB01_HOLD**

The current programme gate remains:

**NOT_PREREGISTRATION_READY / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / PB01_HOLD**

and:

**NOT_READY / NO_GO_FOR_IMPLEMENTATION**

The definitions are now concrete enough to be criticized, traced and worked by hand. They are not yet sufficiently validated or frozen to authorize confirmatory testing or implementation.
