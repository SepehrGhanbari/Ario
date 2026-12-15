# Functional E W1 — Independent Methodological Review Brief

**Issued:** 2026-12-16  
**Request status:** `OPEN / REVIEWER_NOT_YET_IDENTIFIED_OR_ACCEPTED`  
**Review mode:** Independent, non-author, design-only review  
**Funding status:** No review budget or contract is currently secured. The initial request is for a qualified volunteer review only; no compensation is promised. Any later paid engagement requires separate owner approval and confirmed funding.  
**Programme status:** `NOT_PREREGISTRATION_READY / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / PB01_HOLD / NO_GO_FOR_IMPLEMENTATION`

## 1. Why this review is requested

Functional E is an experimental design programme, not an established runtime mechanism or evidence of affect/consciousness. Its seven-field H1 design record is `(V,P,D,C,A,U,R)`. The current v0.1.1 document also proposes operational definitions for `Δπ` (policy revision) and `R_gap` (causal-gap-directed probe selection). Those definitions are prospective proposals, not recovered historical equations from v0.2 and not empirically validated.

The original-named v0.2 DOCX was recovered as an owner-held copy and its SHA-256 was independently recomputed. The digest matches the previously reported value. The original Markdown remains unrecovered; source-origin/reviewer identity and the claimed 54-page rendered pagination remain unverified. Recovered v0.2 does not define `Δπ`, `R_gap`, TOST, or a numeric equivalence margin. The P meaning conflict between the parent hypothesis and the H1 contract remains unresolved by v0.2.

The specific question for the reviewer is whether a defensible, task-utility-based practical-effect and TOST-margin derivation is possible for the intended estimands, and what evidence must be supplied before any numeric margin may be frozen.

## 2. Required reviewer profile

The lead reviewer must be a **human, non-author, non-development-team** methodologist/statistician with demonstrated experience in several of the following:

- equivalence and non-inferiority testing, TOST, SESOI, and practical-effect justification;
- randomized estimands, causal contrasts, and intervention/control design;
- power, precision, operating-characteristic simulations, and multiplicity;
- clustered/repeated/trajectory data and missing-data/MNAR sensitivity;
- decision analysis, task utility, or measurement/construct validity for behavioral or AI evaluation.

The reviewer must disclose relevant qualifications, institutional/independent role, financial or professional interests, prior collaboration, access to project work, and any other potential conflict. Merely using a different AI model, submitting a review under the author's account, or being a co-author/contributor is not independent W3 review.

A second specialist may be consulted for task utility or AI evaluation, but this does not replace the lead statistical/methodological review.

## 3. Materials provided for review

The reviewer should receive the following exact, pinned materials:

1. Recovered owner-held v0.2 DOCX — SHA-256 `04368c048e216ac6396246b97b600d8a4cefb48d881153a819bca4b6d7d6e0ec`; 55,980 bytes. The hash-match establishes byte identity to the previously reported digest, not source-account or transfer provenance.
2. [W1 SESOI / task-utility / TOST-margin protocol v0.1](FUNCTIONAL_E_W1_SESOI_AND_TOST_MARGIN_JUSTIFICATION_PROTOCOL_V0_1.md).
3. [2026-12-16 v0.2 source recovery crosswalk](FUNCTIONAL_E_V0_2_SOURCE_RECOVERY_CROSSWALK_2026-12-16.md).
4. PR #513 pinned parent hypothesis v0.1 and H1 state/evidence contract v0.1 at head `0832f14c1a9628cdb28fb996812b4a5d94c4a773`.
5. PR #547 v0.1.1 proposal at head `4e2a46e3e6c58124bcef64ed93ee2bbfbe8ed986`.
6. Issue #543 W1 wording and current source-recovery status.

The reviewer must record exactly which artifacts, versions, source paths, hashes, and dates were actually inspected. Missing documents or inaccessible sources must be reported as `UNKNOWN`, not reconstructed.

## 4. Review questions

### A. Source/equation validity

1. Does the seven-field E record have sufficient source support for the proposed W1 interpretation? Which parts are source-confirmed, conflicting, absent, or unknown?
2. Does the recovered v0.2 report add any normative equation or parameter definition, or does it primarily preserve and adjudicate design decisions?
3. Is the P forecast/outcome conflict correctly retained as unresolved? Does any wording incorrectly state that v0.2 resolved it?
4. Are the proposed `Δπ` and `R_gap` definitions operationally complete with respect to units, opportunity populations, denominators, action/probe support, time horizon, missingness, cluster/trajectory unit, and identification assumptions?
5. Do any formulas imply utility, benefit, directed inquiry, or causal understanding beyond what their outcome actually measures?

### B. Task-utility anchor and practical-effect floor

1. Is the proposed distinction among SESOI, equivalence bounds, non-inferiority/harm margins, arm floors, and operational-failure limits statistically and decision-theoretically sound?
2. What kind of external or task-specific anchor is required for each primary endpoint? Is the proposed evidence hierarchy defensible?
3. What is the minimum acceptable evidence for a cost-benefit or stakeholder-utility anchor?
4. Can a defensible mapping from `Δπ` to decision utility be established without scalarizing incomparable actions/stakeholders? If yes, specify the necessary assumptions and measurement. If not, should `Δπ` remain a process-only secondary/vector endpoint?
5. Can a defensible mapping from `R_gap` to task utility be established without confusing probe selection with valid acquisition, independent admission, E revision, or downstream decision benefit? If not, should `R_gap` remain descriptive/secondary?
6. Are any of the proposed examples, utility models, or thresholds liable to introduce post-treatment selection, hindsight, or outcome-dependent margin choice?

### C. TOST and statistical decision rules

1. Are the proposed TOST nulls, interval rule, and interpretation correct for the intended scalar estimand?
2. Is the selected `100(1−2α)%` confidence-interval convention correctly aligned with the one-sided alpha, assumptions, and multiplicity plan?
3. Where are asymmetric bounds preferable to symmetric `±Δ`?
4. Which outcomes are eligible for TOST, and which require a vector/global procedure, ordinal/categorical conformance rule, or a different analysis?
5. Are `Δπ` vector components or different stakeholder/action strata being inappropriately tested as independent confirmatory hypotheses?
6. How should multiplicity be controlled across outcomes, tasks, stakeholders, actions, strata, and confirmatory contrasts?
7. What variance/reliability and missingness assumptions are needed for credible power/precision and coverage simulation?

### D. Bias protection and feasibility

1. Is the pilot/development versus confirmatory separation adequate?
2. Are pilot data allowed only for precision/variance and feasibility inputs, or is any proposed anchor mapping itself at risk of circular calibration?
3. Is the rule “do not widen a margin to make the available sample pass” sufficiently explicit?
4. What should happen if a defensible margin is too narrow for available resources: redesign, narrow the claim, report a feasibility result, or retain `HOLD`?
5. Are sample-size, resource, power, precision, and coverage requirements proportionate to the actual design and independent unit count?

## 5. Required deliverables

Please return a concise but inspectable review package containing:

1. **Reviewer declaration:** name, affiliation/independent status, relevant experience, conflicts, prior involvement, and whether the review is paid or voluntary.
2. **Source access record:** exact files/commits/hashes inspected, access limitations, and any materials not read.
3. **Claim-by-claim findings:** `ACCEPT`, `QUALIFY`, `REJECT`, or `UNKNOWN`, with exact section/line references and reasoning.
4. **Margin derivation audit:** for each primary estimand, identify (a) utility anchor, (b) outcome scale, (c) candidate SESOI/bounds if defensible, (d) assumptions, (e) independent evidence needed, and (f) whether a numeric margin is currently justified. Do not invent a number where the anchor is absent.
5. **Statistical analysis recommendations:** TOST applicability, confidence-interval rule, multiplicity, estimator, randomization/analysis unit, missingness, and power/precision.
6. **Residual false-pass paths:** only material threats to identification, decision utility, equivalence interpretation, or margin selection. Separate critical blockers from later non-blocking refinements.
7. **Disposition:** `READY_FOR_MARGIN_FREEZE`, `READY_WITH_CONDITIONS`, or `NOT_READY / HOLD`, with explicit conditions.
8. **Review response matrix:** a table mapping each reviewer finding to owner response and final status.

The reviewer is asked to review the method and the evidence required to justify margins. The reviewer is **not** asked to select an arbitrary numeric margin, certify the scientific truth of Functional E, approve implementation, or authorize an experiment.

## 6. Independence and custody conditions

- The author must not edit the reviewer's findings or present an author-generated summary as the reviewer's original report.
- Preserve the original reviewer deliverable unchanged, with date, version, and digest when supplied as a file.
- The reviewer should be blinded to confirmatory outcomes and, where practical, to pilot effect estimates that could bias margin selection. If pilot outputs must be seen to assess measurement variance, record that access separately and keep the margin/anchor decision grounded in external utility evidence.
- Any disagreement, limitation, or unreviewed source remains explicit. A reviewer cannot certify a source they were not given.
- AI model output can be used as an adversarial aid but does not satisfy the human non-author W3 requirement.
- One reviewer cannot be treated as independent source/admission adjudicator, blinded task scorer, holdout custodian, and implementer simultaneously without a documented conflict/role-separation analysis.

## 7. Funding and schedule disclosure

At issuance, the project has **no secured budget or contract** for this review. The initial request is volunteer-only. A potential reviewer must be told this before accepting. No work, deliverable, or compensation should be presumed. If a qualified volunteer is not secured before the relevant preregistration freeze, W3 remains open and the project stays on hold. Any paid review requires separate owner approval and funds actually secured.

No fixed calendar promise is requested. The review can be accepted or declined without pressure.

## 8. Contact / response route

A qualified reviewer may respond through the public GitHub Issue #543 discussion or use an agreed private channel after first identifying their intended role and conflicts. Do not send private user data or any confirmatory outcome data. The review is limited to public design materials and source artifacts listed in Section 3.

- Issue: https://github.com/SepehrGhanbari/Ario/issues/543
- W1 protocol: `FUNCTIONAL_E_W1_SESOI_AND_TOST_MARGIN_JUSTIFICATION_PROTOCOL_V0_1.md`
- Source crosswalk: `FUNCTIONAL_E_V0_2_SOURCE_RECOVERY_CROSSWALK_2026-12-16.md`

## 9. Current disposition

`REVIEWER_NOT_YET_IDENTIFIED_OR_ACCEPTED / NO_BUDGET_SECURED / W3_OPEN / W1_OPEN / PB01_HOLD`

Posting this brief is a solicitation, not proof that a reviewer has accepted, completed, or independently approved the work. No preregistration, implementation, test, experiment, workflow, trust/authority change, or merge is authorized by this brief.
