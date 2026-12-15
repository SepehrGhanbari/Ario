# Functional E — Legacy Interaction and Current Hypothesis Bridge

**Version:** 0.1  
**Date:** 2026-12-16  
**Author / research owner:** Sepehr Ghanbari  
**Document type:** prospective research-organization proposal  
**Status:** `PROPOSAL_ONLY / NOT_ADOPTED / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / W1_OPEN / PB01_HOLD`  
**Base:** `main` at `00fbddf289f395a41d219377ffc746f971f6d188`

> This document connects two research tracks without treating them as the same experiment. It preserves the historical factorial question and maps it to the current Functional E hypotheses. It does not report a positive result, freeze an outcome or margin, authorize an experiment, or authorize implementation.

## 1. Owner direction recorded on 2026-12-16

The research owner has directed that the earlier memory-plus-revision question remain active rather than being archived, and that it be developed alongside the newer Functional E tests. The owner's expected direction is that the combined condition should produce an additional practical benefit.

That direction is a research priority and a directional hypothesis. It is **not evidence** that the combined condition has already performed better. The result remains unknown until the four conditions, outcome, scale, and analysis are identified and tested.

## 2. Two tracks, two different questions

### Track A — the historical memory × revision interaction

The historical claim is recorded in the current claim crosswalk as:

- `RH-LEGACY-H2 / FE-INT-AB`
- Historical shorthand: `I_AB`
- Proposed clearer label for new records: `I_MS` (with `I_AB` retained as the historical alias).
- Proposed factor names for clarity:
  - `M`: auditable memory OFF / ON
  - `S`: SCM+RERE revision OFF / ON

The working four-condition layout is:

| Condition | Auditable memory (M) | SCM+RERE revision (S) |
|---|---:|---:|
| 00 | OFF | OFF |
| 10 | ON | OFF |
| 01 | OFF | ON |
| 11 | ON | ON |

The exact factor definitions and historical coding still need to be tied to the original factorial protocol. The M/S names above preserve the owner-side clarification recorded in the [PR #542 interaction note](https://github.com/SepehrGhanbari/Ario/pull/542#issuecomment-7752151134); they are not claimed to be recovered verbatim from the missing original protocol.

**Question:** Does turning memory and revision on together improve the chosen outcome by more than the sum of their separate effects would predict?

For an outcome where higher values mean better performance, the candidate additive interaction is:

```math
I_{MS}^{add} = (\mu_{11}-\mu_{10})-(\mu_{01}-\mu_{00})
             = \mu_{11}-\mu_{10}-\mu_{01}+\mu_{00}.
```

Here, `μ_ms` is the average of the same prespecified outcome in the condition where M=m and S=s. A positive value would mean that the effect of adding revision is larger when auditable memory is present than when it is absent (equivalently, the memory effect is larger when revision is present).

This formula is only a candidate until the outcome and its scale are recovered and justified. If lower values mean better performance, the direction must be reversed or the outcome must be prospectively recoded. For binary outcomes, risk-difference, risk-ratio, and odds-ratio interactions are different questions; one primary scale must be selected before results are seen. If stakeholders' outcomes cannot be combined fairly, report a vector of interactions rather than inventing one weighted score.

**Important:** a positive interaction alone does not prove that condition 11 is better than both 10 and 01, or that either component helps on its own. Those comparisons and the minimum acceptable performance of each arm must also be declared. The practical size of the interaction matters; a statistically detectable but trivial interaction is not automatically useful.

### Track B — the current Functional E research programme

The current programme separates three claims:

| Claim | Plain-language question | What it does not prove |
|---|---|---|
| `D513-H1-STATE` | Can the E record be updated correctly from the admitted evidence, without inventing facts or changing fields that should stay the same? | That the Planner uses E or makes better decisions. |
| `D513-H2-EC` | Does supplying an accepted E record change the Planner's raw proposal in the predicted cases and improve or preserve independently scored decision quality? | That inquiry can independently find useful new evidence and revise E. |
| `D513-H3-IR` | Can an inquiry find useful evidence, have it independently admitted, and cause only the justified E fields to be revised? | That the revised E improves later decisions; that requires a separate H2 test. |

### 2.1 The old and new H1/H2/H3 numbering must not be mixed

The ResearchHub review preserved in [Issue #543's source-record comment](https://github.com/SepehrGhanbari/Ario/issues/543#issuecomment-7715655772) described an earlier three-hypothesis layout. This mapping is based on the reviewer's recorded description; the original ResearchHub proposal artifact itself has not been authenticated here, so this is a source-bounded historical crosswalk rather than a claim that the original proposal bytes were recovered:

| Earlier ResearchHub label | Earlier question |
|---|---|
| Legacy H1 | Reciprocal causal influence: memory/cognition to E and E back to cognition. |
| Legacy H2 | Non-additivity in the 2×2 auditable-memory × SCM+RERE-revision factorial. This is `RH-LEGACY-H2 / FE-INT-AB`. |
| Legacy H3 | Whether the proposed organization generalizes beyond the engineered E representation in held-out environments and against rival baselines. |

The later D513 decomposition uses the same numbers for different, more narrowly separated questions:

| Current D513 label | Current question |
|---|---|
| `D513-H1-STATE` | Correct construction and revision of the E record. |
| `D513-H2-EC` | Causal contribution of accepted E to the Planner and independent decision quality. |
| `D513-H3-IR` | Inquiry leading to independently admitted evidence and a justified E revision. |

**These labels are not interchangeable just because their numbers match.**

- Legacy H1 was a broad reciprocal claim. The current H2 and H3 examine specific pathways separately; neither alone is the whole old reciprocal claim.
- Legacy H2 is the factorial interaction retained as Track A. It is not current D513-H2-EC.
- Legacy H3 was a broader generalization/construct-discrimination question. It is not current D513-H3-IR. Some of its work is related to the later comparator and held-out-environment work (including W5), but it has no automatic one-to-one replacement.
- Current D513-H1-STATE is a state-correctness foundation. It should not be retroactively substituted for Legacy H1.

For all new records, use the full qualified identifiers (`RH-LEGACY-H1`, `RH-LEGACY-H2 / FE-INT-AB`, `RH-LEGACY-H3`, and `D513-H1-STATE`, `D513-H2-EC`, `D513-H3-IR`). Do not write a bare "H1", "H2", or "H3" when the source generation is unclear.

The current metric proposal adds two process measures:

- **`Δπ`** describes how the policy's distribution over available actions changes under a defined comparison. It is a measure of policy change, **not** a reward or proof of better decisions.
- **`R_gap`** describes whether the system selects probes that address independently identified information gaps. It is not the E field `R` (repairability), and a useful-looking probe is not by itself proof of better downstream decisions.

For H2, the primary outcome remains blind, independent, task- and stakeholder-specific **decision quality**. Raw proposal changes and `Δπ` remain process/secondary outcomes unless a separately identified claim gives them primary status. For H3, successful inquiry requires admitted, decision-relevant evidence and the expected field-specific E revision; the model's explanation of why it asked a question is not evidence that the question was useful.

## 3. How the two tracks connect — and where they must stay separate

The two tracks are related because both ask whether memory and revision capabilities contribute to better task performance. But their treatments and claims differ:

| Question | Track A: `FE-INT-AB / I_AB` | Track B: current Functional E |
|---|---|---|
| Main intervention | Memory OFF/ON × SCM+RERE revision OFF/ON | Accepted E record, E delivery to Planner, and/or randomized inquiry policy |
| Main target | Extra effect from combining two system components | Correct E construction; E-to-Planner contribution; inquiry-to-E revision |
| Candidate main outcome | Not yet recovered or identified (`Y` UNKNOWN) | H1 field-level reference correctness; H2 independent decision quality; H3 admitted evidence plus justified E revision |
| Process measures | Not yet recovered from the historical factorial source | `Δπ`, `R_gap`, raw proposal changes, inquiry and evidence lineage |
| Main unresolved issue | Exact four-cell source, outcome, scale, coding, and interaction margin | W1 definitions, utility anchors, statistical plan, model readiness, sham/input fidelity, and independent review |

A positive Track A result would support an interaction between the two tested components on its declared outcome and scale. It would **not**, by itself, establish H1, H2, or H3.

A positive H2 result would support an incremental contribution of the tested E representation and Planner delivery path. It would **not**, by itself, establish the historical memory × revision interaction.

A positive H3 result would support the tested inquiry-to-evidence-to-E-revision path. It would not show that E subsequently improves decision quality unless that downstream effect is tested separately under H2.

The results must therefore be reported separately. Do not combine them into one overall “Functional E passed” score.

## 4. Evidence status of the reported historical “zero interaction”

A previous report was described as showing zero interaction. The inspected files at the pinned PR #513 head included bounded synthetic composition/seam harnesses and result artifacts. Those inspected artifacts did not contain the four factorial cells, a defined outcome `Y`, the four cell means, or a calculation of `I_AB`.

Therefore, the inspected material does not substantiate the reported zero-interaction claim. This does not prove that no other historical source exists; it means the source has not yet been matched to the factorial claim.

Current status:

```text
ZERO_INTERACTION_REPORT =
  REPORTED /
  FACTORIAL_SOURCE_ARTIFACT_NOT_MATCHED_IN_INSPECTED_SET /
  OUTCOME_SCALE_UNKNOWN /
  NOT_I_AB_EVIDENCE_YET
```

The source check is recorded in the [PR #542 evidence note](https://github.com/SepehrGhanbari/Ario/pull/542#issuecomment-7752171975). Do not describe the historical claim as a confirmed zero interaction, and do not treat it as evidence against the old hypothesis.

## 5. Proposed order of work

The two tracks can be developed in parallel at the document/design level. Their evidence gates remain separate.

### Track A — recover and define the old factorial test

1. Find the original factorial protocol or the closest preserved source and record its exact path, version, commit/hash, and provenance.
2. Confirm the operational meaning of M and S, including exactly what is turned on/off in each condition.
3. Recover the primary outcome `Y`, its scoring rubric, scale, stakeholder/task scope, and time horizon. If the source does not define these, mark them UNKNOWN and create a prospective successor design without pretending it is historical recovery.
4. Define the four cell means, primary interaction scale, estimand, randomization and analysis units, repeated-case/seed/environment handling, and arm-performance floors.
5. Anchor the smallest practically meaningful interaction to task utility before confirmatory outcomes are available. Do not choose or widen a margin because the available sample makes a result pass.
6. Set the positive, negative, inconclusive, and feasibility-failure interpretations. A failed capacity/readiness gate is not a theoretical null.

### Track B — validate the current Functional E pathway

1. Continue W1 source/equation and metric definition work; do not assign numeric margins until the outcome and task-utility anchor are justified.
2. Keep H1 state correctness as the foundation for later E use; reference labels and update rules must be frozen before testing candidate outputs.
3. Design H2 with E_ON, E_ABLATION, CONTENT_EQUIVALENT_CONTEXT, STATIC_CONTROLLER, GUIDED_INSTRUCTION, VERSION_TRACE where needed, and a provenance-safe SHAM_E. Capture the exact effective input actually consumed.
4. Keep blind independent decision quality as H2's primary outcome. Report `Δπ` separately as policy-process evidence; never call every policy change an improvement.
5. Design H3 separately with cognitive inquiry, yoked/scripted inquiry, no-information, sham/irrelevant inquiry, and direct evidence replay. Count only independently admitted decision-relevant evidence and the expected E revision.
6. Keep `R_gap` as a gap-directed inquiry measure. Do not use it as a substitute for H3's complete evidence-and-revision outcome or for H2 decision quality.

### Integrated interpretation

Only after each claim has its own identified intervention, outcome, controls, and decision rule may a later report discuss whether the results jointly support a broader memory–revision–evaluation pathway. Mixed results remain mixed; they are not averaged into a pass.

## 6. What remains UNKNOWN / HOLD

The following are deliberately not supplied by this proposal:

- the historical primary outcome `Y` and its scale;
- the original four-cell data, cell means, sample sizes, and analysis code;
- the final canonical name and exact operational definitions for the historical factors;
- a task-utility anchor and smallest meaningful interaction;
- alpha, sample size, power, variance, dependence, and multiplicity rules;
- whether the old factorial result can be recovered from any other source;
- final normative adoption of the current `Δπ` and `R_gap` proposals;
- W3-qualified independent human methodological review and independent scoring/custody;
- any authorization to run a confirmatory experiment or implement the proposed pathway.

No numeric interaction margin, equivalence bound, power target, sample size, or performance threshold is selected here.

## 7. Source map

1. [PR #513 — pinned research baseline](https://github.com/SepehrGhanbari/Ario/pull/513), head `0832f14c1a9628cdb28fb996812b4a5d94c4a773`:
   - `ARIO_FUNCTIONAL_E_HYPOTHESIS_V0_1.md` (blob `33a55b2e981849f6a6334ef5ce1fb535070d72be`);
   - `ARIO_FUNCTIONAL_E_DECOMPOSED_HYPOTHESES_V0_1.md` (blob `e0861659475a13c8c3e99c0fbabc92610c58721f`);
   - `ARIO_FUNCTIONAL_E_H1_STATE_EVIDENCE_CONTRACT_V0_1.md` (blob `6ce06181c0e1082b9e932c3afb6acb54c7d10624`).
2. [PR #547 — current E metric/state proposal](https://github.com/SepehrGhanbari/Ario/pull/547), head `4e2a46e3e6c58124bcef64ed93ee2bbfbe8ed986`, file blob `0356fc17ee874fb9fb97b4c9e465e0f4f310ce5b`.
3. [Issue #543 — W1–W4 work-package record](https://github.com/SepehrGhanbari/Ario/issues/543).
4. [Issue #543 — preserved ResearchHub description of the earlier H1/H2/H3 labels](https://github.com/SepehrGhanbari/Ario/issues/543#issuecomment-7715655772).
5. [PR #542 — owner-side historical interaction note](https://github.com/SepehrGhanbari/Ario/pull/542#issuecomment-7752151134).
6. [PR #542 — source check for the reported zero-interaction result](https://github.com/SepehrGhanbari/Ario/pull/542#issuecomment-7752171975).

## 8. Disposition and non-authorization

`PROPOSAL_ONLY / NOT_ADOPTED / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / W1_OPEN / PB01_HOLD`

This document is a research-design bridge only. It does not alter the bodies or source files of PR #513, PR #542, PR #547, Issue #543, or `main`. It does not select numeric margins, authorize model calls, run tests or experiments, alter runtime/schema/workflow code, change trust/authority, or authorize production deployment. A separate owner decision is required before normative adoption, preregistration, or confirmatory execution.
