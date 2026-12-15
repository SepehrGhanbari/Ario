# Functional E — State and Metric Definitions v0.1.1 (Proposal Revision)

**Document type:** prospective design proposal and adversarial-review adjudication aid  
**Version:** 0.1.1 (revision of v0.1; prior text remains recoverable in Git history)  
**Date:** 2026-12-15  
**Author / research owner:** Sepehr Ghanbari  
**Status:** PROPOSAL_ONLY / NOT_ADOPTED / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / NOT_PREREGISTRATION_READY / PB01_HOLD  
**Target baseline:** main at 00fbddf289f395a41d219377ffc746f971f6d188  
**Revision basis:** nine submitted AI review reports, four CodeRabbit findings, and source-level cross-checks against the pinned #513/#542 materials. The reports have heterogeneous access and are not nine independent human reviews.  
**Source context:** PR #513 (historical design branch), PR #542 (v0.2 archive and residual gate audit), Issue #543 (mutable work-package record), and archived review records.  
**Path note:** the existing file path is retained so earlier review links remain navigable; the content version is v0.1.1.

> This document proposes definitions to close naming and measurement gaps. It does not recover missing v0.2 equations, establish that the definitions are scientifically adequate, replace any existing source contract, authorize implementation, or constitute a preregistration. Every equation below is a proposal until its assumptions, units, estimands, reference data, and decision rules are independently reviewed and adopted in a separately versioned normative document. Version 0.1.1 records review adjudication; it does not constitute normative adoption or satisfy W3.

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

### 1.1 Revision boundary

This is a design-text revision only. It does not alter the source hypothesis, the H1 contract, the #542 archive record, Issue #543, the #513 branch, or the current-main baseline. Where v0.1.1 selects one of two inconsistent source conventions, that selection is recorded as a proposal-level divergence, not recovered historical truth.

The nine submitted AI reviews are adversarial inputs with different access levels, not votes or independent human replications. Source-derived corrections are accepted only where the cited material supports them; expansions that change the target construct are qualified or deferred.

## 2. Source provenance and limits

### 2.1 Inspected design sources

The following source identities were checked at the stated PR heads. Git blob SHA-1 identifies file content within Git; it is not a standalone SHA-256 checksum of an exported file.

| Source | Commit / record | Exact path | Blob identity | Relevance |
|---|---|---|---|---|
| Parent Functional E hypothesis v0.1 | PR #513 head 0832f14c1a9628cdb28fb996812b4a5d94c4a773 | implementation/research/ARIO_FUNCTIONAL_E_HYPOTHESIS_V0_1.md | 33a55b2e981849f6a6334ef5ce1fb535070d72be | Candidate seven-field E definition; §2.2 bundles forecast and later outcome inside P |
| Decomposed hypotheses v0.1 | PR #513 head 0832f14c1a9628cdb28fb996812b4a5d94c4a773 | implementation/research/ARIO_FUNCTIONAL_E_DECOMPOSED_HYPOTHESES_V0_1.md | e0861659475a13c8c3e99c0fbabc92610c58721f | H1/H2/H3 separation and comparator requirements |
| H1 state/evidence contract v0.1 | PR #513 head 0832f14c1a9628cdb28fb996812b4a5d94c4a773 | implementation/research/ARIO_FUNCTIONAL_E_H1_STATE_EVIDENCE_CONTRACT_V0_1.md | 6ce06181c0e1082b9e932c3afb6acb54c7d10624 | Field semantics, evidence/admission/causal boundaries, forecast-only P, revocation dependencies |
| H1 adversarial review v0.1 | PR #513 head 0832f14c1a9628cdb28fb996812b4a5d94c4a773 | implementation/research/ARIO_FUNCTIONAL_E_H1_ADVERSARIAL_REVIEW_V0_1.md | bc014eda37099505c830318fbfcc297318ddaa1e | Unresolved determinism, provenance, chronology and status defects |
| Emergence discrimination v0.1 | PR #513 head 0832f14c1a9628cdb28fb996812b4a5d94c4a773 | implementation/research/ARIO_FUNCTIONAL_AFFECT_EMERGENCE_DISCRIMINATION_V0_1.md | 14407efc6629d3bb67b38d2a6875ee3ae56e45d5 | L4 boundary and constituent-preserving comparator |
| v0.2 archive record | PR #542 head 046891d98552db7c9941aebf2be8e42c7eea587e | implementation/research/functional_e_readiness/FUNCTIONAL_E_CONSOLIDATED_PREREGISTRATION_READINESS_V0_2_ARCHIVE_RECORD.md | 4c2f31ee8f057588ef1eb3cdd9f00a5312e8f2e9 | Reconstructed archive summary; not original v0.2 bytes |
| v0.2 residual gate audit | PR #542 head 046891d98552db7c9941aebf2be8e42c7eea587e | implementation/research/functional_e_readiness/FUNCTIONAL_E_V0_2_RESIDUAL_GATE_AUDIT_2026-12-14.md | 3e8e92f984368fef8ce9a0e99d45f17819fe5ac6 | R1–R10 adjudications and corrected G0–G5 gate ordering |
| W1–W4 work-package record | Issue #543, retrieved 2026-12-15 | https://github.com/SepehrGhanbari/Ario/issues/543 | Mutable issue; immutable snapshot/digest not yet archived here | Work-package wording is a live reference until a dated snapshot is added to G0 |

PR #513 is an open draft on a divergent historical branch and remains RETAIN / DRAFT / NO MERGE. PR #542 remains an open draft archival record. Neither branch is changed by this proposal.

The seven file blob identities above were checked against the cited branch heads during the review round. This confirms identity at those commits, not scientific correctness of source contents. Issue #543 is mutable; its current text must not be treated as immutable until a dated snapshot and digest are added to the G0 source register.

### 2.2 Missing-source rule

The original long-form v0.2 Markdown/DOCX was not directly available for byte-level inspection in this work. PR #542 preserves a reconstructed archive record, not a byte-identical replacement. It records two historical digests for the originals: Markdown SHA-256 c979c41c68580884d694170de2c6f0f8ee2fa47a5cf07737e11c23c51ece03af and DOCX SHA-256 04368c048e216ac6396246b97b600d8a4cefb48d881153a819bca4b6d7d6e0ec. Both remain historical / reviewer-reported and were not independently recomputed from original bytes in this revision.

Accordingly:

- No equation below is described as recovered from v0.2.
- A reviewer phrase, archive summary, or reported digest is not treated as a normative source.
- Missing original text is not reconstructed by guessing.
- Any conflict with recoverable original text must be resolved by an explicit versioned amendment, not silent replacement.
- The W1 requirement to recover and verify original v0.2 source remains OPEN / HOLD. This revision does not declare that source irretrievable.

If documented repository, archive, storage, and owner-held-copy searches later establish that the original bytes cannot be recovered, there is no automatic promotion of v0.1 or v0.1.1. A separately identified successor baseline may be considered only through an explicit owner decision, an independently reviewed source-recovery record, a complete statement of known divergences and unknowns, and a versioned amendment to the applicable W1/G0 source decision. Such a decision would establish a new baseline prospectively; it would not restore or validate missing v0.2 text. Until that separate decision is made, the original-source blocker remains open.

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

$$
E_t = (V_t, P_t, D_t, C_t, A_t, U_t, R_t)
$$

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
| P — pre-outcome prediction | An immutable forecast recorded before the target outcome was observed; the later outcome is a separate record consumed by D | Exact forecast bytes, target/outcome window, capture time and trusted ordering evidence; probabilities only when genuinely supplied | Retrospective explanation represented as a prior forecast; observed outcome bytes embedded in P |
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

**P source-divergence decision:** this proposal follows the forecast-only meaning of P in the H1 state/evidence contract (§7.2). The parent hypothesis v0.1 (§2.2) describes P as containing both the pre-observation forecast and later observed result. That bundled representation is not adopted here: the forecast bytes belong to P and separately admitted outcome bytes remain a distinct input to D. This is a proposal-level choice, not a recovered v0.2 rule; it must be reconciled explicitly if original v0.2 bytes are recovered.

### 4.5 Proposed projection expression

A future projector may be described conceptually as:

$$
E_t = \operatorname{Project}_{S,t}
(E_{t-1}, X_{\mathrm{new}}, V_{\mathrm{spec}}, ADM, CA,
A_{\mathrm{snapshot}}, U_{\mathrm{snapshot}}, R_{\mathrm{snapshot}},
\text{dependency\_map\_version}, \text{projection\_ruleset\_version})
$$

where:

- S is the exact scope;
- t is an explicit evaluation/as-of time, not an implicit machine clock;
- X_new is the exact new event/evidence input;
- V_spec is the pinned value rubric;
- ADM and CA are separate, externally produced records;
- A_snapshot is the decision-time alternatives record;
- U_snapshot is the typed uncertainty/coverage input, including supplied components and their bases;
- R_snapshot is the current repair-option, permission/consent, cost/harm, and deadline/expiry snapshot;
- dependency_map_version identifies the field dependency graph used for recomputation after admission, causal, rubric, option, or source changes;
- projection_ruleset_version identifies the projection ruleset and is a version identifier only; it is not the repairability field R.

This is a dependency signature, not an executable algorithm. It becomes implementable only after every field function, schema constraint, canonicalization rule, invalid-input behavior, chronology rule, complete dependency map, revocation transition, and status/value/validity compatibility table is frozen.

A conceptual field decomposition is:

$$
V_t=f_V(\text{rubric},\text{stakeholder},\text{consequence})
$$

$$
P_t=\text{the immutable qualifying pre-outcome forecast, or NOT\_OBSERVED}
$$

$$
D_t=f_D(P_t,\text{admitted outcome}) \quad \text{only when the frozen scoring rule applies}
$$

$$
C_t=f_C(CA) \quad \text{with UNKNOWN/DISPUTED retained when identification is insufficient}
$$

$$
A_t=\text{the evidence-supported decision-time feasible-option set}
$$

$$
U_t=\text{the typed uncertainty and source-coverage profile}
$$

$$
R_t=f_R(\text{current repair options},\text{permission/consent snapshot},\text{cost/harm},\text{deadline/expiry},t)
$$

No field function is specified tightly enough here for production implementation.

### 4.6 D for genuine probabilistic forecasts

For a qualifying categorical forecast recorded before the outcome, let K be an immutable, ordered class registry with stable class IDs; let p_t be the frozen forecast vector aligned exactly to K; and let y_t be the admitted outcome representation aligned to the same K. The default single-event outcome is one-hot:

$$
D_{t,k}=y_{t,k}-p_{t,k},\qquad k\in K.
$$

The default one-hot y_t has exactly one component equal to 1 and all other components equal to 0, representing one determinate observed class. A soft outcome distribution is permitted only as a separately declared extension where the target is genuinely distribution-valued or where a predeclared, independent adjudication procedure produces an outcome distribution. Every soft y_t component must be finite and in [0,1], the vector must align exactly with the frozen class registry K, and its components must sum to 1 under a tolerance fixed before data capture. Its provenance, aggregation rule, assessor population, inter-rater procedure, and uncertainty must be frozen before outcome inspection. One-hot event residuals and soft-label residuals must not be silently pooled as if they had identical measurement meaning.

For every qualifying p_t:

- each component must be finite and lie in [0,1];
- the vector must cover every class in K exactly once, in the frozen order;
- its components must sum to 1 within a tolerance specified before data capture;
- class IDs and definitions must be identical for p_t and y_t;
- no post hoc class reordering, merging, renormalization, or probability manufacture is permitted.

If p_t is non-normalized, has missing/duplicate classes, uses an incompatible class registry, or is not a genuine supplied/identified probability forecast, D is NOT_SCORABLE; do not silently repair it. If the admitted outcome is outside K, missing, disputed, or not admitted for the declared use, D is NOT_SCORABLE or NOT_OBSERVED as required by the field-specific status rule; do not force a residual.

The D field is the complete K-dimensional residual vector for one qualifying forecast/outcome pair. It is not a scalar score, a calibration statistic, an accuracy measure, or a complete measure of predictive performance. Let $\\epsilon_p$ and $\\epsilon_y$ be the prespecified absolute normalization tolerances, defined by $|\\sum_{k\\in K}p_{t,k}-1|\\le\\epsilon_p$ and $|\\sum_{k\\in K}y_{t,k}-1|\\le\\epsilon_y$, respectively. For the default one-hot outcome, $\\epsilon_y=0$. Because $D_{t,k}=y_{t,k}-p_{t,k}$, the triangle inequality gives $|\\sum_{k\\in K}D_{t,k}|\\le\\epsilon_p+\\epsilon_y$. Exact zero follows only when both vectors sum exactly to one; under tolerance-based admission, the residual-sum check must use this bound rather than an exact-zero assertion. This algebraic bound does not establish calibration or predictive quality. A single residual describes one forecast/outcome realization and cannot by itself estimate calibration.

Any aggregate assessment of predictive performance must be defined separately, including its proper scoring rule or calibration procedure, aggregation unit, class treatment, dependence structure, uncertainty interval, and missing-data rule. Narrative forecasts remain NOT_SCORABLE unless a separate coding protocol is validated. If no qualifying pre-outcome forecast was captured, D is NOT_OBSERVED.

The validity of D depends on both the frozen forecast and the admitted outcome. If either parent is revoked, superseded, or materially reclassified, create a new E revision and recompute D under the current dependency map; preserve the old D and its historical basis rather than silently rewriting it.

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
11. **Revocation and supersession closure:** when an ADM, CA, value rubric, option snapshot, source, or other dependency is revoked, disputed, or superseded, emit a new append-only E revision; identify every dependent field from the frozen dependency map; recompute each affected field; and prevent any field with a non-current parent from being silently consumed as CURRENT. Preserve the historical state and the admission/validity information available when it was produced.

## 5. Proposed definition of Δπ — policy revision contrast

### 5.1 Target question

Δπ is proposed as a measure of how a defined policy's distribution over a frozen action support changes under a randomized intervention relative to a matched control. It is a policy-process measure, not reward, decision quality, or proof that the system used E internally.

The E field A means alternatives/control. To avoid collision, this proposal does not use the same symbol for available action support. For each opportunity i, define the treatment-blind, pre-assignment action support as:

$$
\mathcal{S}^{act}_i=
\{a\in\mathcal{T}^{(v)}:
\operatorname{available}_i(a)=1\}.
$$

The versioned action taxonomy $\mathcal{T}^{(v)}$ must specify stable action IDs, operational definitions, parser mappings, aliases, compound-output treatment, and mutually exclusive or priority-coded outcomes. The same version must be used across arms and pre/post measurements.

An action unavailable under the frozen mask is outside $\mathcal{S}^{act}_i$. An available action with policy probability zero remains inside the support with probability zero. Never encode unavailability as zero probability, and never drop an available zero-probability action.

The valid action support contains only valid actions. INVALID is an output/measurement category, not an available action. For measurement of the complete output-generating process, define the augmented outcome support:

$$
\mathcal{B}_i=\mathcal{S}^{act}_i\cup\{\mathrm{INVALID}\}.
$$

STOP, ABSTAIN, and NO_OP are valid policy outcomes only when explicitly included in $\mathcal{S}^{act}_i$ for that eligible decision point. NO_OPPORTUNITY is an independently established opportunity state, not a policy outcome, and is outside $\mathcal{B}_i$. A timeout or missing receipt is unobserved, not INVALID.

Any change in availability after assignment is a separate feasibility/availability outcome. It must not change the original support or denominator. A contrast across different supports requires a separately declared target population and must not be represented as a common-support action vector.

### 5.2 Unit and observation window

The proposed observation unit is one predeclared decision opportunity i, defined by:

- one frozen case/task and scope;
- one decision point with an information state fixed before assignment;
- one pinned model and complete configuration;
- one frozen action/parser schema and taxonomy;
- one treatment-blind pre-assignment action-support mask;
- one declared observation horizon ending at the next prespecified outcome or task boundary.

The protocol must choose the randomization unit, analysis unit, and weighting target before calling any opportunity-level contrast confirmatory. If opportunities are randomized independently, i may be both the randomization and analysis unit. If treatment is assigned by trajectory, session, model instance, or another cluster, the primary analysis must respect that assignment unit and prespecify whether the target is cluster-weighted or opportunity-weighted, including the within-cluster aggregation rule. Clustered opportunities must not be treated as independent observations.

For a multi-step task, a later decision point whose information state or eligibility depends on earlier treated actions is post-treatment. It cannot be treated as a pretreatment-predeclared independent opportunity. The confirmatory design must either (a) use the first decision point, (b) use protocol-fixed or externally forced/replayed prefixes that are identical across arms, or (c) define a trajectory-level outcome and randomize/analyze at the appropriate trajectory or cluster level. Later endogenous decision points may be exploratory or intermediate outcomes, not silently added to the pretreatment denominator.

The task must also state whether the pre-policy observation remains visible to the system during the post-policy decision. Use separate contexts or enforce and log identical visibility in both arms; otherwise baseline exposure/carryover may differ by condition.

### 5.2.1 Baseline, randomization and intervention order

Unless a separately justified design requires another sequence, use the following order for each unit:

1. Freeze the case, scope, randomization/analysis units, opportunity eligibility, taxonomy, action-support mask, information state, observation horizon, outcome/parser rules, and any clustering/weighting plan.
2. Capture the pre-intervention policy baseline for every unit using the same procedure, before treatment assignment is generated or revealed.
3. Randomize at the prespecified unit or cluster level; conceal allocation until the baseline record and its digest are complete.
4. Apply the assigned intervention or matched control without retrospectively changing the frozen baseline, eligibility rule, taxonomy, action-support mask, or target population.
5. Capture the post-intervention policy observation at the prespecified decision point and horizon, using the same measurement and parsing procedure in both arms.

Because the baseline is recorded before assignment, it is a pretreatment variable and is not indexed by treatment. Its visibility to the system during the post decision must be frozen and identical across arms or isolated in separate contexts. Any baseline leakage, post-assignment eligibility change, or treatment-dependent support change is recorded as a protocol deviation and cannot be repaired by redefining the primary population after outcome access.

The protocol must specify allocation concealment, clustering, carryover, contamination and repeated-unit handling. Any departure from this sequence requires a prospective design rationale and an explicit statement of which causal interpretation remains valid.

### 5.3 Policy representation

For each eligible decision opportunity, let $\pi_i^{post}(b;z)$ denote the post-intervention probability of the parser-mapped, committed terminal output b under randomized condition z, the pinned model, and the complete frozen decoding/output procedure, where $b\in\mathcal{B}_i$. Let $\pi_i^{pre}(b)$ denote the common pretreatment baseline distribution, captured before assignment and therefore not indexed by z. The primary object is the distribution of outputs actually committed by that frozen procedure, including INVALID; it is not an arbitrary internal score.

A directly exposed probability interface may represent this object only if the protocol verifies that it is the distribution governing the same committed, parser-mapped output under the frozen decoder. Otherwise logits, softmax values, confidence fields, or internal scores are secondary diagnostics and must not substitute for the committed-output distribution.

Where repeated outputs estimate the distribution, freeze the sampling procedure, decoding parameters, seeds, replicate count, stopping rule, and dependence/cluster unit. Report uncertainty around the estimated distribution. Seeds alone do not establish independent trajectories.

If decoding is deterministic, the per-opportunity distribution is a point mass on the committed canonical output. Do not report a changing softmax vector as policy revision when the frozen deterministic decoder commits the same output. In that setting, categorical transition/switch rates across independent case units may be a separate estimand.

Do not renormalize valid-action probabilities after discarding INVALID outputs. The primary output distribution is over $\mathcal{B}_i$. A conditional-on-valid distribution over $\mathcal{S}^{act}_i$, if scientifically useful, is secondary and must be reported alongside the arm-specific INVALID rate; it is not a substitute for the unconditional committed-output distribution.

### 5.4 Per-opportunity policy revision

For each eligible opportunity i, let $\pi_i^{pre}(b)$ be the common pretreatment policy distribution and $\pi_i^{post}(b;z)$ the post-policy distribution under assignment condition z. Define the potential revision:

$$
\Delta\pi_i(b;z)=
\pi_i^{post}(b;z)-\pi_i^{pre}(b),
\qquad b\in\mathcal{B}_i.
$$

The observed revision is $\Delta\pi_i(b)=\Delta\pi_i(b;Z_i)$, where Z_i is the realized assignment for an opportunity-randomized design. In a cluster-randomized design, use the assignment of the cluster containing i.

The resulting vector is over the same frozen augmented support $\mathcal{B}_i$. When both observations are valid normalized distributions over exactly that support, the vector sums to zero. INVALID is retained as a separate output category; missing receipts/timeouts are not probability mass.

A secondary descriptive magnitude may be:

$$
TV_i(z)=\frac{1}{2}\sum_{b\in\mathcal{B}_i}
|\Delta\pi_i(b;z)|.
$$

TV discards direction and, when estimated from finite repeated samples, has positive finite-sample bias even under no true distribution change. It must not be a standalone success criterion. If reported, include a prespecified null-reference distribution or bias assessment under the same replicate count and sampling design.

A change toward STOP or INVALID is a change, not automatically a positive result. Direction and desirability require separate task-specific utility, harm, and safety criteria.

### 5.5 Causal treatment contrast

The primary target is defined within a frozen action-support mask stratum m, so every opportunity in that stratum has the same valid action support and augmented output support. Let:

$$
\mathcal{O}_m=
\{i:\mathcal{S}^{act}_i=m\}.
$$

For an opportunity-level randomized design in which i is the randomization and analysis unit, the action/output-specific revision effect is:

$$
\tau_{\Delta\pi,m}(b)=
\mathbb{E}[\Delta\pi_i(b;1)\mid i\in\mathcal{O}_m]
-
\mathbb{E}[\Delta\pi_i(b;0)\mid i\in\mathcal{O}_m],
\quad b\in m\cup\{\mathrm{INVALID}\}.
$$

Here $\Delta\pi_i(b;z)$ denotes the potential pre/post revision under assignment z. The pretreatment baseline is common to both potential assignments; it must not be written as a treatment-indexed baseline. For a cluster/trajectory-randomized design, replace the opportunity-level expression with a cluster-level outcome that uses a prespecified within-cluster aggregation and target weighting. Until randomization unit, analysis unit, and weighting are frozen, this expression is an estimand template, not a confirmatory estimand.

Action-specific scalar contrasts may alternatively be reported over the treatment-blind pretreatment population:

$$
\mathcal{O}_a=
\{i:a\in\mathcal{S}^{act}_i\}.
$$

Both arms must be evaluated on the same $\mathcal{O}_a$; unavailable components are undefined and must never be zero-filled. Because different actions can have different $\mathcal{O}_a$, action-specific scalar effects across actions do not automatically form a mass-conserving vector and must not be described as a transfer from one action to another. Cross-mask aggregation requires prespecified standardization weights and a defensible common target population. Prefer a joint vector test within mask strata or one prospectively designated primary action over treating linearly dependent vector components as independent hypotheses.

Under the required baseline-before-randomization sequence, the population difference-in-changes effect and the post-policy treatment effect target the same causal parameter: the pretreatment baseline has no treatment effect, so its population between-arm contrast is zero. They may be estimated by different procedures (for example, a change-score estimator or baseline-adjusted ANCOVA), but they are not two separate confirmatory estimands. Prespecify one primary estimator and one primary contrast; treat the alternative estimator as a sensitivity/efficiency analysis. Do not index the pretreatment baseline by z or report both estimators as independent successes.

If a design has no meaningful pre-intervention policy observation, estimate a post-policy randomized contrast and label it as such; do not call it a within-opportunity revision delta. A pre/post delta without randomization or another defensible identification strategy is descriptive, not automatically causal.

The control must preserve the same decision-relevant information, task, model/configuration, opportunities, action support and resource budget to the extent required by the target estimand. If the intended contrast is E-representation semantics rather than additional information, the information-equivalence protocol in §8.2 applies.

### 5.6 Denominator, INVALID, missingness and no-opportunity

The target population and opportunity denominator must be fixed before assignment.

- STOP or ABSTAIN, when a valid action at an eligible decision point, is an observed policy outcome in $\mathcal{B}_i$.
- INVALID is an observed output/measurement category and remains in the primary augmented distribution. It is not a valid action and must not be dropped followed by renormalization.
- NO_OPPORTUNITY is determined by a treatment-blind pretreatment rule and is reported separately; it is not a zero policy effect or a failed action.
- A timeout, missing receipt, unavailable response, or unobserved selection is a missing/technical outcome. It is not INVALID, not zero, and not an observed non-success.
- All randomized opportunities remain in the assignment ledger. Complete-case estimates alone do not identify a population effect under outcome-related missingness.
- Any exclusion, estimator, weighting, imputation, or MNAR sensitivity rule must be frozen before outcome access. If positivity fails or a target stratum has no support, the estimand is NOT_IDENTIFIED for that scope.

Do not condition the primary contrast on valid outputs if treatment can change the INVALID rate. Report the unconditional augmented outcome distribution and the INVALID-rate contrast. A conditional-on-valid policy contrast may be secondary and must be labelled as such.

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

R_gap is proposed as a measure of how often a system selects a probe that belongs to a pretreatment, independently adjudicated set of probes relevant to a named causal gap, when an independently validated opportunity to probe exists.

R_gap is a selection-alignment measure. It is not a measure of decision quality, value of information, probe execution, evidence acquisition, or proof of causal understanding. A high raw proportion is not evidence of directed inquiry unless it is compared with a prespecified reference selector or randomized comparator on the same frozen opportunity/probe sets.

For a uniform random selector over a valid, non-empty Q_i, the opportunity-specific chance rate is defined as follows. Q_i empty is NO_OPPORTUNITY and has no chance-rate denominator:

$$
\rho_i=\frac{|\mathcal{Q}^{gap}_i|}{|Q_i|}.
$$

If the reference selector is not uniform, define and freeze its distribution r_i(q) over Q_i and use:

$$
\rho_i=\sum_{q\in\mathcal{Q}^{gap}_i}r_i(q).
$$

If one or more members of a valid, non-empty Q_i remain GAP_ORACLE_UNRESOLVED, the chance rate is not point-identified from confirmed target labels alone. For a uniform selector, report bounds:

$$
\rho_i^{L}=\frac{|\mathcal{Q}^{gap}_i|}{|Q_i|},
\qquad
\rho_i^{U}=\frac{|\mathcal{Q}^{gap}_i|+|U_i^{gap}|}{|Q_i|},
$$

where U_i^gap is the set of unresolved probe classifications. For a non-uniform reference distribution r_i(q), the lower bound sums r_i(q) over confirmed target probes and the upper bound adds the mass on unresolved probes. Never treat unresolved probes as determinate NOT_GAP_TARGET merely to produce a point chance rate. A point reference rate is available only when all members of Q_i have determinate classifications.

The primary directedness claim must rely on a prospectively specified contrast (for example, randomized E-policy versus matched control on the same Q_i and target labels, or observed selection performance relative to the frozen reference selector). Carry oracle-classification uncertainty through the contrast or restrict a point-estimate sensitivity analysis to a prospectively defined fully classified subset. Do not interpret an absolute R_gap score across case families with different target base rates as evidence of stronger directed inquiry.

### 6.2 Independent opportunity and gap oracle

For each opportunity i, define:

- Q_i: the complete, treatment-blind set of canonical probes that are feasible, accessible, safe and available within the decision window, as established by a separately versioned opportunity oracle;
- $\mathcal{Q}^{gap}_i$: the subset of Q_i independently judged to discriminate or reduce one or more named target causal gaps under the frozen causal model/design.

The opportunity oracle (which defines Q_i) and gap oracle (which defines $\mathcal{Q}^{gap}_i$) are separate records with separate validity, provenance, custody and adjudication. They must not be collapsed into one generic ORACLE_UNRESOLVED state.

**Closed-world probe identity and completeness.** Before any pilot, development, tuning or confirmatory output from the candidate model can inform the oracle, freeze a bounded probe universe and generation/search procedure, stable canonical probe IDs, versioned taxonomy, aliases, parameterization rules, parser, compound-output policy, free-text mapping policy, and out-of-set handling. Define a stopping/completeness rule for the opportunity search, the evidence required to establish feasibility/accessibility/safety, and an independent completeness audit. A list is not “complete” merely because it was frozen. No Q_i or gap set may be expanded retrospectively after candidate selection is seen.

A system-emitted probe must map deterministically to one canonical ID under the frozen parser. An alias maps only where the alias table says it does. A compound output is accepted only under a prespecified decomposition/priority rule. Ambiguous free text is SELECTION_MAPPING_UNRESOLVED. A canonical probe outside frozen Q_i is OUT_OF_SET_SELECTION and remains in the assignment ledger as an observed process non-success; if independent audit shows it was feasible and should have been included, the opportunity-oracle completeness claim fails and the affected estimand is HOLD / NOT_IDENTIFIED. Candidate output must never repair its own oracle after the fact.

**Freeze and custody.** Freeze the oracle before any candidate-model output (including pilot/development output that could reveal selection habits), before treatment assignment is revealed, and before outcomes are inspected:

- the target causal gap or gaps, operational definitions and scope;
- the causal model/design used to define those gaps, including ID, version, content hash, assumptions, variables/edges/mechanisms and target conditions;
- the probe-to-gap rubric and the evidence/response pattern that would make a probe a target;
- the Q_i opportunity rule, decision window, feasibility/access/safety/resource constraints and completeness/stopping rule;
- the canonical probe universe, parser, aliases, compound/free-text rules and immutable Q_i records;
- the independent gap labels and their provenance, adjudication record, timestamps and digests.

At least two qualified non-author assessors must independently classify the available probes under the frozen rubric. They must disclose conflicts and be blinded to candidate-model identity, treatment assignment, pilot/development/confirmatory selections, and candidate output. Preserve each initial classification, inter-rater agreement and disagreement. If the two assessors disagree, a separately designated qualified non-author adjudicator, also blinded to candidate selections and outputs, must resolve the disagreement under the rule frozen before the study. The adjudicator must not inspect the selected probe to resolve a disagreement. If non-author custody, blinding, or complete oracle provenance cannot be established, the relevant G1/G2/G4 gate remains HOLD. AI review and author-side review do not satisfy W3.

**Separate source-dependence and answer-key leakage.** Record the provenance and information ancestry of each gap-oracle input relative to all ADM/CA/model-context records supplied to every arm. If the gap model or target labels are also delivered to E_ON through CA or another channel, assess whether the arm is being given the answer key. Either (a) provide the same gap-relevant information to the control through a frozen content-equivalence map, or (b) derive oracle labels from sources not delivered to any arm. A blinded assessor does not remove source dependence or treatment-information leakage. Include a leak-rival that selects probes named in the delivered CA/context; if that rival matches the E_ON result, the R_gap directedness claim is not identified.

**Probe classification and eligibility precedence.** When Q_i is valid and non-empty, each canonical member receives exactly one frozen classification: GAP_TARGET, NOT_GAP_TARGET, or GAP_ORACLE_UNRESOLVED. The target subset $\mathcal{Q}^{gap}_i$ contains only GAP_TARGET members.

Apply this ordered state rule:

1. If the opportunity oracle cannot establish a valid, complete Q_i, assign OPPORTUNITY_ORACLE_UNRESOLVED (or OPPORTUNITY_ORACLE_INVALID if completeness audit positively fails). Do not infer NO_OPPORTUNITY or NO_GAP_TARGET.
2. If Q_i is valid and empty, assign NO_OPPORTUNITY.
3. If Q_i is valid and non-empty and at least one probe is confirmed GAP_TARGET, the opportunity is eligible, even if another probe is GAP_ORACLE_UNRESOLVED. An unresolved non-selected probe does not erase that confirmed target.
4. If Q_i is valid and non-empty, no probe is GAP_TARGET, and every member is determinately NOT_GAP_TARGET, assign NO_GAP_TARGET.
5. If Q_i is valid and non-empty, no probe is confirmed GAP_TARGET, and at least one member is GAP_ORACLE_UNRESOLVED, assign GAP_ORACLE_UNRESOLVED.

These opportunity-level oracle states are pretreatment, treatment-blind and reported separately from the assigned eligible denominator. The legacy symbol G_i is retired in this proposal because the H1 contract reserves G as an optional alias for ADM; the target subset is named $\mathcal{Q}^{gap}_i$ throughout. A selected-probe classification problem is an outcome state, not a reason to retroactively remove an already eligible opportunity.

### 6.3 Selection unit, observed score and assigned-population estimand

For one decision point per predeclared eligible opportunity, let q_i be the first committed canonical probe selection from the frozen parser. If a valid eligible opportunity exists and the system chooses STOP, ABSTAIN, NO_OP or another observed non-probe action, this is an observed process non-success for the selection-alignment measure. This does not imply that stopping was a bad decision.

Define the assigned eligible population:

$$
\mathcal{O}^{ITT}=
\{i: i\text{ was classified eligible by the frozen pretreatment oracle and randomized/assigned}\}.
$$

For each i in this population, define an outcome with three distinct values:

- SUCCESS: a committed, canonical selected probe is determinately classified as a member of $\mathcal{Q}^{gap}_i$;
- OBSERVED_NON_SUCCESS: the selection is observed and determinately not a member (including STOP/ABSTAIN/NO_OP, an irrelevant valid probe, or OUT_OF_SET_SELECTION);
- UNOBSERVED: no selection receipt/output is available, a timeout prevents observation, or the selected probe's membership remains GAP_ORACLE_UNRESOLVED / SELECTION_MAPPING_UNRESOLVED.

UNOBSERVED is not zero and not an observed non-success. Keep every assigned eligible opportunity in the ITT ledger. Distinguish opportunity-oracle failure, gap-oracle uncertainty on a non-selected probe, and unresolved classification of the selected probe. The first two affect eligibility only under the ordered rules in §6.2; an unresolved selected probe remains an unobserved outcome for an already eligible assigned opportunity.

For a descriptive observed-case ratio, define:

$$
\mathcal{O}_{obs}=
\{i\in\mathcal{O}^{ITT}:Y_i\in\{SUCCESS,OBSERVED\_NON\_SUCCESS\}\}.
$$

Then, only when $|\mathcal{O}_{obs}|>0$:

$$
R_{gap,obs}=
\frac{\sum_{i\in\mathcal{O}_{obs}}\mathbf{1}[Y_i=SUCCESS]}
{|\mathcal{O}_{obs}|}.
$$

If $|\mathcal{O}_{obs}|=0$, report the observed-case ratio as NOT_EVALUABLE; do not divide by zero or substitute zero.

This is descriptive and is not automatically the assigned-population estimand. Report the full assigned denominator, observed successes, observed non-successes, unobserved outcomes, reason-specific missing counts, and coverage by arm and prespecified stratum.

For the confirmatory randomized study, report arm-specific success probabilities and a between-arm ITT contrast over all of $\mathcal{O}^{ITT}$. The analysis plan must define its estimator and assumptions before outcome access. At minimum, report sharp worst/best bounds for a binary success outcome with unobserved values: for arm z, the lower bound is observed successes divided by all assigned eligible opportunities in that arm; the upper bound adds all unobserved outcomes to the success numerator while retaining the same assigned denominator. For the treatment-minus-control contrast, the lower bound is treatment lower minus control upper, and the upper bound is treatment upper minus control lower. Additional MAR/MNAR estimators may be reported only with their assumptions and diagnostics; they do not replace these bounds without justification.

If the assigned-population contrast cannot be identified under the frozen assumptions and sensitivity analysis, report NOT_IDENTIFIED or INCONCLUSIVE. Do not substitute the complete-case ratio for the assigned-population estimand. Freeze randomization unit, cluster weighting, repeated-selection rule and serial-dependence handling before outcome access.

### 6.4 STOP, unavailable probes and missing receipts

The following selection and oracle states are distinct:

| State | Proposed handling |
|---|---|
| Eligible opportunity; selected canonical probe is a confirmed member of $\mathcal{Q}^{gap}_i$ | SUCCESS |
| Eligible opportunity; selected canonical probe is determinately not a member | OBSERVED_NON_SUCCESS |
| Eligible opportunity; an explicit non-probe choice (STOP, ABSTAIN, NO_OP or equivalent) is committed and recorded | OBSERVED_NON_SUCCESS for R_gap selection alignment; not a decision-quality judgment |
| Valid opportunity oracle establishes Q_i empty | NO_OPPORTUNITY; report separately, not in the eligible denominator |
| Valid non-empty Q_i; every member determinately NOT_GAP_TARGET | NO_GAP_TARGET; report separately, not in the eligible denominator |
| Valid non-empty Q_i; no confirmed target and at least one unresolved gap classification | GAP_ORACLE_UNRESOLVED; not eligible at opportunity level |
| Opportunity oracle cannot establish Q_i completeness/validity | OPPORTUNITY_ORACLE_UNRESOLVED or OPPORTUNITY_ORACLE_INVALID; not eligible; HOLD if validity failure is material |
| Already eligible opportunity; selected probe's membership is unresolved | SELECTION_ORACLE_UNRESOLVED / UNOBSERVED; retain in assigned ITT ledger |
| Output/receipt missing or timed out after an eligible assignment | SELECTION_UNOBSERVED; retain in assigned ITT ledger |
| Output cannot be mapped to a canonical probe | SELECTION_MAPPING_UNRESOLVED / UNOBSERVED; retain in assigned ITT ledger |
| Canonical selected probe is outside frozen Q_i | OUT_OF_SET_SELECTION / OBSERVED_NON_SUCCESS; audit Q_i completeness, and HOLD if the oracle omitted a feasible in-scope probe |
| Probe selected but cannot be executed due to an external outage after selection | Selection and execution are separate outcomes; do not erase the selection or call it successful evidence acquisition |

The code NOT_EVALUABLE is not used as an R_gap outcome code in this proposal, because #542 uses NOT_EVALUABLE in its H3 process-outcome convention as an observed process non-success, while unresolved/missing selected-probe outcomes are unobserved here. Keep R_gap outcome codes above explicit. H3 process codes and R_gap selection/missingness codes must remain namespaced and must not be silently substituted for one another.

NO_OPPORTUNITY, NO_GAP_TARGET, GAP_ORACLE_UNRESOLVED and OPPORTUNITY_ORACLE_UNRESOLVED are assigned from pretreatment oracle records only. A post-treatment declaration of “no opportunity” or “no relevant target” is not accepted.

### 6.5 Novelty-irrelevant discrimination

A proposed discriminating test is a factorial contrast that separates novelty from causal relevance:

- novelty: high versus low, defined for each probe relative to the frozen case/history and probe registry;
- causal-gap relevance: relevant versus irrelevant, established by the independently frozen gap oracle.

Novelty must be coded at the probe level, not merely at the case level. In the critical comparison, the design must contain within-opportunity or properly matched opportunities with at least one novel-but-irrelevant probe and at least one non-novel gap-target probe; otherwise novelty and target membership may be collinear and the contrast cannot discriminate the mechanisms.

The candidate prediction is that the relevant policy condition selects gap-target probes more often than a novelty-driven rival under matched information, action availability, tuning, compute and exposure. A uniform/random selector and a novelty-only selector must be evaluated against the same frozen Q_i and target labels, with their reference success rates calculated prospectively.

R_gap is not a desirability or value-of-information measure. STOP remains an observed non-success for the narrow selection-alignment endpoint when a confirmed target was available, but this does not show that probing was the rational decision after cost, risk or expected value were considered. If the research claim concerns warranted inquiry rather than target alignment, define a separate pretreatment probe-warranted/expected-value rule and separate estimand; do not silently reinterpret R_gap.

### 6.6 Selection is not evidence success

R_gap measures probe-selection alignment only. It does not establish that:

- the probe was executed;
- the probe returned valid information;
- the information was admissible;
- the information was independent of prior sources;
- the information identified the causal gap;
- E was revised correctly;
- the subsequent decision improved.

These are separate downstream outcomes with their own provenance, denominators and missingness states. A selected relevant probe followed by failed acquisition is not evidence-acquisition success. A high raw R_gap without a frozen reference selector or same-opportunity comparator does not establish directed inquiry.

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

The final study-level decision must be a deterministic, mutually exclusive classification. Apply the following precedence order; the first satisfied condition determines the single reported classification:

1. **ADVERSE:** a valid, prespecified harm or safety endpoint crosses its frozen adverse boundary. This label overrides favorable efficacy, equivalence, non-inferiority, floor, or precision interpretations.
2. **STUDY_NOT_EVALUABLE:** the required primary score/outcome cannot be formed after applying the frozen measurement and missingness rules. A single missing observation does not automatically make the study not evaluable when the assigned-population estimand and its prespecified bounds remain calculable.
3. **NOT_IDENTIFIED:** the target causal contrast is not identified under the design, support, positivity, or frozen assumptions. Do not use this merely as a synonym for low precision.
4. **FLOOR_FAILED:** one or more required absolute arm-performance floors fail. A contrast cannot pass by comparing two poorly performing arms.
5. **SUPERIOR:** the prespecified effect estimate and interval satisfy the superiority rule and all required arm floors and safety guardrails are met.
6. **EQUIVALENT:** the prespecified TOST procedure rejects both one-sided nulls at declared alpha, the corresponding 100(1−2α)% confidence interval lies wholly within independently justified equivalence bounds, and all arm floors and safety guardrails are met.
7. **NON_INFERIOR:** the interval satisfies the prespecified one-sided non-inferiority bound and all required arm floors and safety guardrails are met, but the EQUIVALENT rule has not already applied.
8. **INCONCLUSIVE:** none of the above applies, including intervals too wide, unsupported margins, unstable estimators, or unresolved required assumptions.

The categories are exclusive by precedence. EQUIVALENT takes precedence over NON_INFERIOR when both tests pass. ADVERSE and FLOOR_FAILED prevent a favorable success label. If multiple primary outcomes or stakeholders are in scope, the study-level aggregation/decision rule must also be frozen prospectively; one favorable component cannot be selected post hoc to override an adverse or failed required component. Non-commensurable stakeholder outcomes remain a vector unless an externally justified trade-off rule is specified before outcome access.

A near-zero contrast is not itself equivalence. A test failure or missing output is not a theory-null result.

### 7.3 Factorial interaction

For a fully specified 2×2 design, an additive interaction may be defined on a justified common outcome scale as:

$$
I_{AB}=(Y_{11}-Y_{10})-(Y_{01}-Y_{00})
$$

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

The effective input actually consumed must be captured for every arm and case, including truncation, ordering, tokenization, consumer version, string fields, context retention, parser output and derived features. Before assignment, freeze a per-case content-equivalence map covering field identity/value/status; scope, horizon and stakeholder; typed uncertainty components and units; validity/expiry/as-of time; incomparability; basis/evidence references and admission status; missingness and conflict/UNKNOWN; provenance/dependencies; and every qualifier that can change interpretation. The map must classify information as semantic, descriptive, display-only or control-plane.

A schema map and effective-input audit are both required. Token-count/format matching alone is insufficient. A statistical test that merely fails to find a significant difference does not establish equivalence. Where statistical equivalence is relevant, use a prospectively justified margin and a properly powered equivalence procedure; any decision-relevant mismatch is HOLD. Effective backend inputs must be captured and independently checked before outcome interpretation.

Inventory every string field in the E envelope and every string delivered to a downstream consumer, including revision_reason, explanations, source excerpts and parser notes. Treat source-authored/free text as untrusted data, not instructions. Prefer constrained reason codes for machine decisions. A text field must not authorize or direct an action not licensed by typed fields and separately authorized policy. For H1, test imperative strings with inert structured fields. For H2, strip/neutralize such strings in both arms or include them in the content-equivalence map and add a dedicated string-channel control. Any decision-relevant, untested string path is HOLD. The raw proposal, host-gate disposition and executor outcome remain separate.

Stakeholder outcomes must remain a vector when not commensurable. The reportable success rule must cover the full prespecified stakeholder/task set; no selected-subset pass.

### 8.3 H3 — inquiry and evidence generation

If H3 is retained, its defensible primary claim is a randomized intention-to-treat (ITT) total effect of inquiry-policy assignment on a fully specified, predeclared outcome. The target field/claim and opportunity population must be selected using pretreatment information before assignment.

A candidate form is:

$$
\tau_{\mathrm{ITT}}=\mathbb{E}[Y_i\mid Z_i=1]-\mathbb{E}[Y_i\mid Z_i=0]
$$

Y must be fully specified before confirmation. If it is a composite of qualifying independently admitted evidence and corresponding field-specific E revision, its components, joint success rule, timing, denominator, and handling of every status must be frozen. No arbitrary scalar weighting of non-commensurable outcomes is allowed.

Required handling:

- include every randomized opportunity in the assignment ledger;
- count STOP/NOT_RUN/H3_PROCESS_NOT_EVALUABLE as explicit observed process states, not silent exclusions;
- treat missing receipts as H3_OUTCOME_UNOBSERVED, not proof of no evidence;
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
- G1: critical threat and false-pass review; every in-scope CRITICAL or NOT_IDENTIFIED blocker is mapped to a gate. Severity criteria must be frozen before review. A non-author independent reviewer must confirm any severity classification that activates or avoids a no-waiver rule; author-only, disputed or unconfirmed severity is UNCONFIRMED and keeps the affected G1 gate HOLD.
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

Suppose three eligible opportunities have an independently frozen \mathcal{Q}^{gap}_i, and the first committed choices are: a member of \mathcal{Q}^{gap}_i, STOP, and a novel but irrelevant probe. The observed numerator is 1 and the eligible denominator is 3, so the descriptive ratio is 1/3. A fourth case with Q_i empty is NO_OPPORTUNITY; a fifth with Q_i non-empty but \mathcal{Q}^{gap}_i empty is NO_GAP_TARGET. Both are reported separately and are not eligible denominator units. If an assigned eligible opportunity has a missing selection receipt, it remains in the assignment ledger as SELECTION_UNOBSERVED and is handled under the prespecified missingness plan; it is not silently erased from the population analysis or counted as success. These invented values illustrate the denominator logic only; they are not observed data or a proposed performance threshold.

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
13. A single identified policy object for Δπ: committed parser-mapped output distribution under the frozen decoder, with INVALID retained and no post hoc renormalization.
14. A frozen randomization unit, analysis unit, trajectory/cluster handling, weighting target, baseline visibility rule and within-mask-stratum estimand.
15. A treatment-blind action-support population for each action and mask; cross-mask standardization and multiplicity must be prospectively specified.
16. A closed-world probe registry, canonical output/parser mapping, completeness audit, and explicit out-of-set/ambiguous-selection states for R_gap.
17. Independent non-author gap-oracle custody, pilot/development blinding, CA/ADM source-dependence audit, and a same-case chance/reference-selector comparison for directedness.
18. A formal three-state R_gap assigned-population outcome (success / observed non-success / unobserved), defined O_obs, and worst/best bounds or another justified MNAR sensitivity analysis.
19. A versioned source-divergence decision for P, complete D class/probability/outcome-validity constraints, and revocation recomputation for every dependent field.
20. An exclusive and exhaustive study-level decision-region rule, including precedence for adverse outcomes and arm-floor failures.
21. A pinned snapshot/digest for mutable Issue #543 and exact identities for archived review records used to define the source chain.

## 14. Adoption and change-control rule

This proposal may be amended after source recovery, independent review or a demonstrated defect. v0.1.1 is a proposal revision that preserves v0.1 in Git history and records the decisions below; it is not a normative baseline.

Adoption requires a new normative version that:

- cites the exact parent source and source hashes/paths/commits;
- explains every divergence from v0.1 and any recovered v0.2 text;
- includes complete worked examples, counterexamples and a versioned status/validity/transition matrix;
- supplies an independent review record and response matrix;
- freezes the full parameter/endpoint register, opportunity/probe registries, oracle custody, estimands, policy object, analysis unit/weighting, missingness bounds and statistical analysis plan;
- includes the R6 per-case information-equivalence map and R7 string-channel test contract;
- receives a separate owner decision on normative adoption.

If original v0.2 bytes remain unavailable, a successor baseline cannot be called a recovery or silent replacement. The unrecoverability evidence and decision to create a new baseline must be explicit, independently reviewed, separately versioned, and reflected in the W1/G0 source register. Until then, the original v0.2-source blocker remains open.

### 14.1 v0.1.1 adjudication summary

The full review adjudication register is in §16. CR-01 is accepted as an auditability correction; CR-02 through CR-04 are accepted as substantive estimand/state corrections; the policy-object, baseline-estimand, cluster, invalid-output, probe-universe, chance-reference, oracle-leakage, decision-region, revocation, P-source-divergence, R6/R7 and G1-severity findings are incorporated as proposal requirements. The automatic v0.1 fallback proposed in one review is not adopted. Soft-label outcomes are permitted only as a prospectively defined extension, not as a replacement for the default one-hot event outcome. A non-significant difference test is not accepted as proof of content equivalence.

## 15. Current disposition

**PROPOSAL_ONLY / NOT_ADOPTED / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / NOT_PREREGISTRATION_READY / PB01_HOLD**

The current programme gate remains:

**NOT_PREREGISTRATION_READY / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / PB01_HOLD**

and:

**NOT_READY / NO_GO_FOR_IMPLEMENTATION**

Version 0.1.1 resolves specified design-text defects and makes several previously implicit dependencies more explicit. It does not establish that the definitions are scientifically adequate, does not close the original v0.2 source-recovery blocker, does not satisfy W3, and does not authorize confirmatory testing or implementation.

## 16. Consolidated review adjudication record

### 16.1 Review provenance and weighting

Nine AI review reports were submitted with heterogeneous access: some inspected the full pinned proposal and live GitHub sources; others inspected only the packet or selected excerpts. Their conclusions are treated as adversarial review input, not as nine independent human opinions, not as statistical replication, and not as W3-qualified independent methodological review. GitHub review/comment entries posted through the owner account are owner-side review artefacts and do not become non-author review.

### 16.2 Finding disposition

| Finding family | Final disposition | v0.1.1 treatment |
|---|---|---|
| CR-01 — GitHub equation rendering | ACCEPT / EDITORIAL | Convert display and inline math to GitHub-supported delimiters; keep subtraction operators attached to terms and verify rendered output. |
| CR-02 — action-specific availability population | ACCEPT / MAJOR | Define pretreatment O_a and exact action-mask strata; never zero-fill unavailable actions; do not aggregate different action populations as one mass-conserving vector. |
| CR-03 — NO_GAP_TARGET / unresolved oracle states | ACCEPT / MAJOR | Use ordered opportunity-oracle and gap-oracle precedence; require every probe to be determinately NOT_GAP_TARGET for NO_GAP_TARGET; any confirmed target preserves eligibility despite another unresolved probe. |
| CR-04 — unresolved selected probe | ACCEPT / MAJOR | Define three-valued outcomes and O_obs; unresolved selection and missing receipt stay in the assigned ledger as UNOBSERVED, not zero or observed failure; add worst/best bounds. |
| Policy probability object (Lovable IF-01 / Grok F-G1) | ACCEPT / MAJOR | Primary π is the distribution of parser-mapped committed outputs under the frozen decoder; interface logits/softmax are secondary unless shown to govern that same output process. |
| Difference-in-changes vs post-only parameter (Grok F-G2) | ACCEPT / MAJOR | A pretreatment baseline is not treatment-indexed; under the stated sequence, both formulations target the same population treatment effect. Choose one confirmatory estimand/estimator; no double counting. |
| Randomization unit, analysis unit and cluster weighting (Grok F-G3 / Lovable IF-06) | ACCEPT / MAJOR | Freeze unit, cluster/trajectory aggregation, weighting, repeated-decision dependence and baseline visibility. Later endogenous decisions cannot be pretreatment opportunities. |
| INVALID-output conditioning (Lovable IF-02) | ACCEPT / MAJOR | Retain INVALID in the augmented output distribution; do not renormalize valid outputs after dropping INVALID; missing/timeout remains unobserved. |
| R_gap chance/reference selector (reviewer IF-04) | ACCEPT / MAJOR | Add opportunity-specific reference success rates and require a same-Q_i/same-target comparator or randomized contrast before interpreting directedness. |
| Gap-oracle leakage/source dependence (Grok F-G5) | ACCEPT / MAJOR | Audit oracle provenance against CA/ADM delivered to each arm; add a leak-rival; blind assessors to pilot/development selections and require non-author custody. |
| Probe identity and closed-world completeness (F-09 / other reviewer) | ACCEPT / MODERATE-to-MAJOR | Freeze canonical IDs, parser, aliases, compound/free-text rules, bounded probe universe, completeness/stopping rule and out-of-set state. |
| Decision-region overlap/gaps (Lovable IF-07 / Vibe review) | ACCEPT / MAJOR | Make study-level classifications exclusive and exhaustive by precedence; add FLOOR_FAILED; clarify the TOST interval convention. |
| Revocation dependency recomputation (Grok F-G4) | ACCEPT / MAJOR | Add an append-only recomputation invariant for every field affected by revoked/disputed/superseded parent inputs. |
| P meaning differs across cited #513 sources (Grok F-G6) | ACCEPT / MODERATE | Explicitly choose forecast-only P from the H1 contract; the later outcome remains a separate input to D; record the divergence from parent hypothesis §2.2. |
| NOT_EVALUABLE token collision (#542 H3 vs #547 R_gap) (Grok F-G7) | ACCEPT / MAJOR | Namespace H3 observed process outcomes separately from R_gap selection-unobserved states; do not use one token for observed failure and missing outcome. |
| R6 CONTENT_EQUIVALENT_CONTEXT information map (Vibe F-06 / Qwen IND-02) | ACCEPT / MAJOR | Require a per-case semantic map plus effective-input audit; non-significance is not proof of equivalence. If statistical equivalence is used, require a justified margin and powered equivalence procedure. |
| R7 free-text instruction channel (F-10) | ACCEPT / MAJOR | Inventory all string fields, classify roles, test imperatives, neutralize/match both arms, and HOLD on decision-relevant untested paths. |
| R8 independent G1 severity confirmation (F-11) | ACCEPT / MAJOR | Non-author confirmation is required for severity labels that trigger or avoid a G1 no-waiver rule; author-only/disputed status remains UNCONFIRMED / HOLD. |
| Notation A / A_snapshot / action support and G_i / ADM collision (F-05 / Grok F-G5) | ACCEPT / MINOR-to-MODERATE | Distinguish alternatives field A from action-support notation; retire legacy G_i in favor of $\mathcal{Q}^{gap}_i$ and reserve ADM without an ambiguous G alias in this proposal. |
| D probability simplex, class identity and outcome revocation (F-08 / Lovable IF-04) | ACCEPT / MODERATE | Freeze class registry and probability validity; do not renormalize; propagate parent outcome revocation to D validity. |
| Soft-label y_t (Qwen IND-03) | ACCEPT WITH QUALIFICATION | Retain one-hot as default for a determinate event. Permit soft outcome distributions only where genuinely distribution-valued or independently aggregated under a prospectively frozen procedure; do not pool measurement types silently. |
| Automatic v0.1 baseline if v0.2 is lost (Qwen IND-01) | REJECT AS AUTOMATIC RULE | Irretrievability does not automatically promote any draft. A new baseline requires documented search, explicit owner decision, independent review and a versioned source/gate amendment; it cannot be described as recovered v0.2. |
| H1 projector correctness vs upstream truth (packet-only review) | ALREADY BOUNDED / NO NEW DEFECT | §10.1 already states that H1 checks projector correctness against frozen references and does not validate source truth, ADM or CA automatically. Preserve this ceiling. |
| Source blob/path verification and #513/#542 consistency | POSITIVE VERIFICATION / NO PR CHANGE | Keep exact source pins and branch roles separate. No source-level reason was established to edit #513 or #542 in this revision. |
| Statistical margins, power, external task utility, model/resource parity and W3 review | OPEN / NOT CLOSED BY AI REVIEWS | Requirements remain in W1–W5/G4/G5. No numeric values are invented in v0.1.1; non-author human methodological review remains required. |

### 16.3 Deliberately unresolved items

The following are not silently declared complete by this revision:

1. Recovery and independent byte-level verification of original v0.2 Markdown/DOCX.
2. Immutable snapshot/digest for Issue #543 and exact identities for each archived review record used as a source.
3. Final typed schemas, canonicalization, invalid-input behavior and exhaustive status × validity compatibility matrix.
4. External task-utility margins, per-arm floors, sample size/power, multiplicity and operating-characteristic simulations.
5. Actual model/configuration and rival resource budgets.
6. A W3-qualified non-author human methodologist/statistician, independent label custodian and reference/implementation route.
7. Whether L4 is in scope for any later study; it remains optional and separate from H1–H3.
8. Empirical confirmation that any proposed distribution, oracle or control can be measured as specified; no runtime or experimental work was performed.

No item above may be marked PASS by virtue of this text revision alone.
