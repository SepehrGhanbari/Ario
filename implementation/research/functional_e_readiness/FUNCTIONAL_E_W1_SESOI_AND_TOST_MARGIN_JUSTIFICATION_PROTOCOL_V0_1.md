# Functional E W1 — SESOI, Task-Utility Anchor, and TOST Margin Derivation Protocol

**Version:** 0.1 (prospective design protocol)  
**Date:** 2026-12-16  
**Author / research owner:** Sepehr Ghanbari  
**Status:** `PROPOSAL_ONLY / NOT_ADOPTED / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / W1_OPEN / PB01_HOLD`  
**Source basis:** recovered owner-held Functional E v0.2 DOCX (SHA-256 match recorded below); PR #513 pinned research sources; PR #547 v0.1.1 proposal; Issue #543 W1.  
**Purpose:** define a defensible, auditable process for selecting practical-effect floors and TOST equivalence bounds. This document deliberately assigns **no numeric margin, alpha, power target, sample size, or pass threshold**.

> This protocol does not declare a margin frozen. It defines the evidence and decision procedure required before one can be proposed and independently reviewed. It is not a normative Functional E contract, preregistration, statistical analysis plan, or implementation authorization.

## 1. Controlling source facts and unresolved boundary

### 1.1 Recovered v0.2 report

The owner-held copy of *Functional_E_Consolidated_Preregistration_Readiness_Report_v0_2.docx* was directly hashed on 2026-12-16. Its 55,980-byte file SHA-256 is:

`04368c048e216ac6396246b97b600d8a4cefb48d881153a819bca4b6d7d6e0ec`

This matches the previously reviewer-reported digest. The result confirms the identity of the inspected owner-held bytes against that digest; it does not authenticate the upstream source account, reviewer identity, transfer chain, or 54-page rendered pagination. The original Markdown was not recovered.

The recovered report:
- preserves H1, H2 and H3 as separate research claims, with L4 optional and separate;
- keeps the seven E fields `V/P/D/C/A/U/R` distinct and rejects a universal scalar E score;
- retains the separation between raw source, provenance, evidence admission (ADM), causal assessment (CA), E projection, Planner consumption, and host/executor control;
- states that H2's primary outcome is independently scored, task- and stakeholder-specific decision quality;
- identifies Jaccard and the H3 invocation/result matrix as report-side proposed amendments, not pinned normative source requirements;
- treats `Q_0.90(|D|)` as a proposed repeatability amendment that remains `NOT_IDENTIFIED`;
- supplies no definition of `Δπ`, `R_gap`, TOST, a numeric `±Δ`, or an externally justified practical-effect threshold.

The detailed evidence and source crosswalk are recorded in [the 2026-12-16 v0.2 recovery crosswalk](FUNCTIONAL_E_V0_2_SOURCE_RECOVERY_CROSSWALK_2026-12-16.md).

### 1.2 Pinned source and proposal distinction

The pinned PR #513 parent hypothesis and H1 state/evidence contract disagree on P: the parent text bundles a forecast and later outcome, while H1 defines P as the immutable pre-outcome forecast. Recovered v0.2 does not resolve that conflict. PR #547 v0.1.1 selects the H1 forecast-only convention as a proposal-level choice; it is not recovered historical truth.

The seven-field H1 record is a design proposal, not an accepted runtime schema. The broad causal-cognition working papers v1.0/v2.0 contain broader E representations at different abstraction levels. They must not be silently collapsed into the H1 seven-field record.

### 1.3 What W1 actually requires

Issue #543 W1 requires:
1. exact source/version recovery and a source-grounded E equation/parameter register;
2. operational definitions for `Δπ` and `R_gap`, including units, denominators, eligible populations, and interpretation limits;
3. an externally/task-utility-justified minimum practical effect and deterministic rule for choosing TOST bounds `±Δ`;
4. isolation of development/pilot calibration from confirmatory data;
5. power and sensitivity assessment over plausible margins and variance assumptions; and
6. no post-outcome equation or margin retuning.

Recovery of the DOCX satisfies only the source-retrieval subtask for the hash-matched owner-held copy. It does not close the remaining W1 requirements.

## 2. Do not collapse five different statistical objects

A single symbol `Δ` must not be used to conceal distinct decision questions. The final margin register must distinguish at least:

| Object | Question | Required definition |
|---|---|---|
| SESOI / minimum practical effect | What is the smallest effect on a named outcome that would matter for the stated task, stakeholder, and horizon? | An externally/task-utility anchored value on that outcome's scale, with evidence and rationale. |
| Equivalence bounds | What range of differences is small enough to count as practically negligible for a specific contrast? | Lower and upper bounds `Δ_EQ,L` and `Δ_EQ,U`; symmetric `±Δ_EQ` only where symmetry is justified. |
| Non-inferiority / harm boundary | How much loss or degradation can be tolerated in one direction? | A separately justified one-sided margin and direction. It is not inferred from the equivalence margin. |
| Absolute arm floor | What minimum performance must each arm attain before a contrast can be called successful? | A per-arm threshold tied to the task and safety requirements. Two poor arms cannot pass by being similar. |
| Operational failure / missingness boundary | At what failure or unobserved-outcome level does the intended estimand become untrustworthy or unevaluable? | A separate failure rule derived from identifiability and precision, not from the TOST margin. |

The numerical values may differ by endpoint, task, stakeholder, time horizon, and target population. A universal margin across H1, H2, H3, `Δπ`, `R_gap`, and all E fields is not supported.

## 3. Estimand-first rule

No margin is selected until the exact estimand is written. Each estimand record must name:

- claim namespace and source/version;
- treatment, comparator, and intervention fidelity;
- target population and task family;
- randomization unit, analysis unit, cluster/trajectory structure, and weighting target;
- outcome, scale, unit, direction, and measurement procedure;
- stakeholder/value rubric and time horizon;
- opportunity/decision eligibility and denominator;
- treatment-blind availability/action-support strata, where applicable;
- handling of STOP/ABSTAIN, INVALID, NOT_RUN, NOT_EVALUABLE, timeout, missing receipt, and other intercurrent or unobserved states;
- primary estimator, uncertainty procedure, missingness strategy, and sensitivity analyses;
- claim ceiling and interpretation of an effect in either direction.

This follows the general estimand principle that the treatment effect of interest must be precisely defined before aligning design, estimator, and sensitivity analysis. ICH E9(R1) is a clinical-trial guideline and is **not** being imported as binding regulation for Ario; only its general discipline of aligning estimand, estimator, intercurrent-event strategy, and sensitivity analysis is used here.

## 4. Derive the task-utility anchor before looking at confirmatory outcomes

### 4.1 Required anchor

For each primary task outcome, identify an anchor that answers:

**What smallest change would alter a real decision about whether this system, intervention, or research result is worth using, continuing, or studying, after accounting for its costs and risks?**

Potential anchor forms include:
- a minimum change in raw task units, such as a prespecified decision-quality category or error count;
- a minimum reduction in a defined harmful or costly error;
- a stakeholder-validated improvement in a declared task rubric;
- a cost-effectiveness trade-off between a measured benefit and added compute, latency, human review, maintenance, or failure risk;
- a theoretically derived, quantitatively falsifiable change;
- where application utility is not directly measurable, a justified basic-research utility tied to the value of resolving the specified scientific question, rather than to the effect observed in a pilot.

The anchor must identify who values the outcome, which consequences count, the time horizon, the unit of benefit/cost, and how disagreement or incommensurable stakeholder values are retained. A post hoc preference statement, an unvalidated single E score, or the research owner's intuition alone is insufficient.

### 4.2 Evidence hierarchy for an anchor

Prefer, in order, the strongest available and relevant evidence:

1. An objective task constraint or decision threshold with an independently verifiable basis.
2. A pre-existing external benchmark or validated decision rule that applies to the same task, population, scale, and horizon.
3. An independently elicited stakeholder or domain-expert anchor, collected with a documented procedure before confirmatory outcomes and analyzed with uncertainty/disagreement retained.
4. A cost-benefit model using externally defensible values for benefit, harm, resources, and implementation cost.
5. A falsifiable theoretical prediction with a clear quantitative bridge to the task outcome.

A literature-wide average effect, a generic Cohen's d convention, or a convenient sample-size target is not by itself an anchor for practical relevance. If no defensible anchor is available, the relevant margin remains `UNKNOWN`; it must not be invented.

### 4.3 Anchor validation

The anchor record must include:
- source or elicitation protocol;
- source date/version and exact reference;
- target stakeholder/task population and transfer limits;
- measurement reliability and resolution;
- assessor qualifications and conflicts;
- disagreement, uncertainty, and sensitivity to plausible alternative interpretations;
- why smaller changes would not change the practical decision;
- why larger changes would change it;
- independent non-author review outcome.

For stakeholder outcomes that are not commensurable, preserve separate anchors and margins. Do not average or weight them into one threshold without a prior, externally justified trade-off rule.

## 5. Separate process metrics from task utility

### 5.1 `Δπ` — policy revision

PR #547 v0.1.1 proposes `Δπ` as the change in the distribution of parser-mapped, committed terminal outputs under the frozen output procedure, including `INVALID`. It is a policy-process measure. It is not, by itself, evidence of better decisions, learning, useful change, or a positive E contribution.

For a frozen action/output-support stratum, a policy-distribution change can be translated to expected task utility only if:
- the output categories have a frozen, independently justified task-utility mapping;
- utility scores apply to the same task, stakeholder, horizon, and action-support stratum;
- `INVALID` has an explicit, justified treatment in the utility model;
- the utility map is applied identically to E and comparator arms;
- the analysis preserves the frozen randomization/analysis unit and cluster weighting; and
- uncertainty in both the policy distribution and utility map is propagated.

A candidate utility projection is `ΔEU = Σ_b u(b) τ_Δπ(b)`, within a single commensurable stratum, where `u(b)` is the prospectively frozen utility of a committed output category and `τ_Δπ(b)` is the treatment contrast for its policy revision. This is an analysis template only. It is not authorized until the output utility map, scale, units, and stakeholder scope are independently justified. If actions are incomparable, retain the vector or separate strata; do not scalarize them.

A scalar TOST may be used only for a prospectively designated scalar utility contrast (or a separately justified scalar process contrast). If the primary claim is vector-valued, use a prespecified simultaneous/global decision procedure with its own error control. Do not run separate unadjusted component TOSTs and then select the passing action.

### 5.2 `R_gap` — causal-gap-directed probe selection

PR #547 v0.1.1 proposes `R_gap` as a measure of selection alignment: among predeclared eligible opportunities, how often is the committed canonical probe a member of the independently frozen target-probe set? It is not decision quality, value of information, valid acquisition, evidence admission, correct E revision, or warranted action.

A higher `R_gap` has practical meaning only if a separate validated chain demonstrates what that probe selection yields. The utility bridge must distinguish at least:
1. target-aligned probe selection;
2. successful execution/acquisition;
3. independently admitted, decision-relevant information;
4. justified field-specific E revision;
5. any downstream decision-quality or harm/cost consequence.

The utility model must account for probe costs, latency, risk, unavailable actions, failed acquisition, and the possibility that STOP is the rational decision despite being a non-success for the narrow selection-alignment metric. The same-opportunity reference selector and oracle base rate must be used. The observed-case ratio `R_gap,obs` is not a substitute for the assigned-population ITT contrast or its missingness bounds.

If the mapping from `R_gap` to task utility is not empirically or theoretically justified, retain `R_gap` as a descriptive/secondary process endpoint. Do not assign it an independent utility threshold or claim that a raw increase is beneficial.

### 5.3 No automatic shared floor

The practical-effect floor for H2 decision quality, the process-effect criteria for `Δπ`, and the directed-selection criteria for `R_gap` are separate. A numeric change in one cannot be transferred to another by unit conversion alone. Any bridge between them must be specified, supported, and independently reviewed.

## 6. Deterministic margin-selection procedure

For each confirmatory estimand, apply this ordered procedure:

1. **Freeze the estimand.** Complete Section 3 and verify that the target is identified by the proposed design.
2. **Freeze the task anchor.** Complete Section 4 before examining confirmatory outcomes. Record whose utility is represented and which costs/harms are included.
3. **Map to the endpoint scale.** State the smallest raw-unit difference on the primary outcome corresponding to the anchor. Preserve ordinal/categorical outcomes where conversion to a continuous scale is not justified.
4. **Derive equivalence bounds.** Set `Δ_EQ,L` and `Δ_EQ,U` from the practical meaning of negligible difference for that exact contrast. Use symmetric `±Δ_EQ` only if losses in both directions are equally negligible on the declared scale. Otherwise use asymmetric bounds or the appropriate one-sided non-inferiority/superiority formulation.
5. **Test measurement resolution.** Verify that the outcome can measure differences at the proposed bound with adequate reliability and precision. Measurement noise does not itself justify widening the margin.
6. **Record absolute floors and harm limits separately.** A contrast passes only if the applicable arm floors and safety/harm rules also pass.
7. **Lock the margin-selection rule.** Record the exact anchor-to-margin mapping, assumptions, data sources, calculations, version, owner decision, and independent reviewer response. The rule must be deterministic enough that another analyst applying the same inputs reaches the same bound.
8. **Power/precision and operating-characteristic analysis.** Using independent variance/reliability assumptions, simulate or calculate power, interval width, coverage, false-equivalence risk, and sensitivity across plausible margins and variance structures. Include clustering, repeated decisions, non-normality, missingness, and multiplicity as applicable.
9. **Feasibility check.** If the justified margin requires a sample/resource commitment that cannot be met, report the design as underpowered/infeasible or narrow the claim prospectively. Do not widen the margin to make the available sample appear adequate.
10. **Independent review and freeze.** A qualified non-author methodologist/statistician reviews the anchor, the bound, the estimand, and the operating characteristics before confirmatory data are accessed. Then freeze the protocol and hash it.
11. **No retuning.** After confirmatory outcome access, no equation, endpoint, anchor, margin, alpha, exclusion, model, or stopping rule may be changed for the purpose of obtaining a favorable classification. A needed change creates a new prospective version and new confirmatory data.

### 6.1 What pilot data may and may not do

Development/pilot data may inform:
- variance components and dependence;
- measurement reliability and range;
- plausible missingness mechanisms;
- simulation inputs for power/precision;
- feasibility of the sampling or measurement procedure.

Pilot data must not be used to choose a margin by selecting the value that makes the observed result equivalent, significant, non-inferior, or affordable. A pilot-derived anchor-to-utility mapping is permissible only if it is isolated from confirmatory data, prospectively specified, and independently validated on separate calibration/validation data. If the only supporting evidence for a margin is the same pilot effect whose magnitude the margin is intended to judge, the margin remains `NOT_JUSTIFIED`.

## 7. TOST decision rule and statistical safeguards

For a scalar estimand `θ` with independently justified lower and upper equivalence bounds `Δ_EQ,L < Δ_EQ,U`, TOST tests:

- `H01: θ ≤ Δ_EQ,L`;
- `H02: θ ≥ Δ_EQ,U`;

against the equivalence alternative `Δ_EQ,L < θ < Δ_EQ,U`. Both one-sided nulls must be rejected at the prospectively specified one-sided alpha. Equivalently, the corresponding `100(1−2α)%` confidence interval must fall wholly inside the bounds, under the stated test/model assumptions.

The nominal alpha is not fixed by this document. The full confirmatory family across endpoints, stakeholders, tasks, action strata, and secondary/primary status must have an explicit multiplicity/gatekeeping plan. The two tests that constitute one TOST are not the same issue as multiplicity across several separately confirmatory endpoints.

A statistically non-significant difference from zero is not evidence of equivalence. A failed TOST is not proof of a meaningful difference; it may be inconclusive because the interval is too wide. A TOST result does not rescue a failed arm floor, an adverse harm endpoint, an unidentified estimand, a compromised sham, or a missing independent reference.

## 8. Outcome-specific margin register — currently unresolved

| Candidate endpoint | Role in present design lineage | Required anchor before a numeric margin | Current status |
|---|---|---|---|
| H1 field/state conformance | H1 primary correctness outcome; field × frozen event/change unit | Independent reference labels, error severity, scope and field-specific acceptance criteria; TOST is not automatically appropriate for categorical conformance | `NO_NUMERIC_MARGIN / REFERENCE_AND_ACCEPTANCE_RULE_OPEN` |
| H2 task/stakeholder decision quality | H2 primary outcome | Task-specific utility/harm rubric, stakeholder and horizon, decision threshold, measurement reliability, comparator and per-arm floors | `NO_NUMERIC_MARGIN / ANCHOR_OPEN` |
| `Δπ` policy output contrast | Process/secondary endpoint unless separately justified otherwise | Frozen utility mapping of committed outputs within action-support stratum; otherwise vector/process reporting only | `NO_NUMERIC_MARGIN / UTILITY_BRIDGE_OPEN` |
| `R_gap` selection alignment | Process/secondary endpoint unless separately justified otherwise | Same-opportunity comparator plus independently validated link from target-probe selection through admitted information/revision to task utility, net of probe cost/risk | `NO_NUMERIC_MARGIN / UTILITY_BRIDGE_OPEN` |
| H3 inquiry-to-E outcome | H3 randomized ITT total-effect target, if fully specified | Predeclared joint success rule, opportunity denominator, observability and missingness assumptions; no post hoc scalarization | `NO_NUMERIC_MARGIN / COMPOSITE_AND_MISSINGNESS_OPEN` |
| Repeatability `Q_0.90(|D|)` | Candidate report-side amendment, not a pinned source requirement | Independently identified future-run estimand, exchangeability window, variance model, run×case design, missing-pair analysis and coverage validation | `NOT_IDENTIFIED / NOT_A_TOST_MARGIN` |

## 9. W1 closure evidence

W1 may be considered for independent closure review only when all of the following exist:

1. Source/claim register with the recovered v0.2 DOCX hash match, the unrecovered Markdown, provenance limitation, and exact #513/#547 source pins.
2. Versioned E equation/field/parameter register, including source status, units, ranges, engineered/measured/fitted status, update order, dependencies, and unresolved source divergence for P.
3. Versioned operational `Δπ` and `R_gap` definitions with frozen denominators, populations, support/cluster units, missing states, and interpretation ceilings.
4. Task-utility anchor record for every primary task/stakeholder endpoint.
5. Explicit process-to-utility bridge for `Δπ` and `R_gap`, or a decision to retain them as process-only secondary/descriptive outcomes.
6. Outcome-specific SESOI, TOST bounds, harm boundaries, absolute arm floors, and a deterministic selection rule — with numeric values only where supported.
7. Independent variance/reliability assumptions, reproducible power/precision and sensitivity report, and operating-characteristic simulation.
8. Multiplicity, randomization, estimator, missingness/MNAR, clustering, stopping, and no-retuning plan.
9. Qualified non-author methodological review with identity, qualifications, conflict disclosure, source-access record, review output, and response matrix.
10. Explicit owner decision to freeze the normative version. Review agreement is not itself owner adoption.

Until then, the margin register remains `UNKNOWN`, W1 remains `OPEN / HOLD`, and confirmatory preregistration remains `NO_GO`.

## 10. Independent methodological basis

These sources support the **methodological process**, not any Ario-specific numeric margin:

1. Lakens, D., Scheel, A. M., & Isager, P. M. (2018). *Equivalence Testing for Psychological Research: A Tutorial*. Advances in Methods and Practices in Psychological Science, 1(2). [DOI: 10.1177/2515245918770963](https://doi.org/10.1177/2515245918770963). Explains TOST/SESOI, objective and cost-benefit anchors, pre-outcome selection, asymmetric bounds, and the distinction between raw and standardized bounds.
2. Anvari, F., & Lakens, D. (2021). *Using anchor-based methods to determine the smallest effect size of interest*. Journal of Experimental Social Psychology, 96, 104159. [DOI: 10.1016/j.jesp.2021.104159](https://doi.org/10.1016/j.jesp.2021.104159). Provides a documented anchor-based approach and emphasizes the assumptions behind translating an external anchor into a meaningful measurement change.
3. Giner-Sorolla, R., Montoya, A. K., Reifman, A., Carpenter, T., Lewis, N. A. Jr., Aberson, C. L., Bostyn, D., Conrique, B., Ng, B. W., Schoemann, A. M., & Soderberg, C. (2024). *Power to Detect What? Considerations for Planning and Evaluating Sample Size*. Personality and Social Psychology Review, 28(3), 276–301. [DOI: 10.1177/10888683241228328](https://doi.org/10.1177/10888683241228328). Recommends cost-effectiveness/practical-effect assumptions for novel research, and sensitivity/precision approaches rather than convenient effect-size inputs.
4. International Council for Harmonisation (2019). *ICH E9(R1): Addendum on Estimands and Sensitivity Analysis in Clinical Trials*. [Official guideline](https://database.ich.org/sites/default/files/E9-R1_Step4_Guideline_2019_1203.pdf). Clinical-trial scope; used here only as a general reference for aligning estimand, estimator, intercurrent-event strategy, and sensitivity analysis, not as binding regulation for Ario.

## 11. Current disposition

`PROPOSAL_ONLY / NOT_ADOPTED / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / W1_OPEN / PB01_HOLD`

No numeric margins, practical-effect floors, alpha, sample sizes, or power targets are selected. No independent reviewer has yet accepted this scope. No implementation, test, experiment, confirmatory preregistration, merge, workflow/ruleset, trust/authority, or production action is authorized or performed by this document.

**W1 conclusion:** `PARTIAL_SOURCE_RECOVERY / MARGIN_NOT_JUSTIFIED / INDEPENDENT_REVIEW_NOT_SECURED / OPEN_HOLD`.
