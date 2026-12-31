# Ario Research Continuity Handoff — 2026-12-15

**Owner / research architect:** Sepehr Ghanbari  
**Prepared:** 2026-12-15  
**Document status:** DOCUMENTATION_ONLY / HANDOFF_INDEX / NON_NORMATIVE  
**Baseline used for this handoff branch:** `main` at `00fbddf289f395a41d219377ffc746f971f6d188`  
**Purpose:** preserve the active research state, immutable source identities, review dispositions, open blockers, and next actions so continuation does not depend on finding old chat sessions.

> This is a navigation and continuity record. It is not a normative specification, scientific validation, implementation authorization, preregistration, or evidence that a research gate has passed. Always refresh live GitHub state before acting; issue and PR descriptions are mutable.

---

## 1. Read this first when resuming

The current primary workstream is the Functional E research/readiness programme. Start from these records, in this order:

1. [Issue #543 — Functional E review follow-up and W1–W4 readiness blockers](https://github.com/SepehrGhanbari/Ario/issues/543).
2. [PR #547 — Functional E metric and state definitions v0.1.1 proposal revision](https://github.com/SepehrGhanbari/Ario/pull/547).
3. [PR #542 — reconstructed v0.2 archive and residual gate audit](https://github.com/SepehrGhanbari/Ario/pull/542).
4. [PR #513 — pinned historical Functional E research baseline](https://github.com/SepehrGhanbari/Ario/pull/513).
5. [PR #546 — clean-checkout Stage 40–48 synthetic replay pipeline](https://github.com/SepehrGhanbari/Ario/pull/546), which is a related but separate reproducibility workstream.

The latest known state is recorded below. Do not assume an old chat summary is more current than the live PR, issue, branch, or file at its pinned SHA.

## 2. Non-negotiable scope and claim boundaries

- Ario is an auditable epistemic, memory, identity-continuity, and self-model revision framework. It is not a proof of consciousness, sentience, or phenomenal experience.
- Preserve the distinctions: Memory is not Truth; Revision is not Erasure; Self-model is not Self; Presence is not proof of ontology; UNKNOWN is a valid state.
- Prefer EVIDENCED / AUDITABLE over PROVED / VERIFIED unless the stronger wording is literally warranted.
- The Functional E work described here remains design/proposal work. Do not turn AI-review convergence, CI passes, archive receipts, or synthetic replay into scientific confirmation.
- Do not modify `main`, protected rulesets, production, runtime authority, trust activation, signing keys, or unrelated active branches under this handoff.
- No merge, implementation, runtime execution, experiment, confirmatory preregistration, or gate promotion is authorized by this document.
- Keep the user as owner/supervisor and approval authority. Do not invent a second human Code Owner or attribute credentials to AI reviewers.

**Controlling Functional E state:**

`PROPOSAL_ONLY / NOT_ADOPTED / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / NOT_PREREGISTRATION_READY / PB01_HOLD`

`NOT_READY / NO_GO_FOR_IMPLEMENTATION`

## 3. Live repository baseline and related PRs

### PR #547 — current Functional E proposal

- URL: https://github.com/SepehrGhanbari/Ario/pull/547
- State: OPEN / DRAFT / NOT MERGED.
- Base: `main`, SHA `00fbddf289f395a41d219377ffc746f971f6d188`.
- Branch: `research/functional-e-definitions-proposal-20261215`.
- HEAD: `4e2a46e3e6c58124bcef64ed93ee2bbfbe8ed986`.
- Current file: `implementation/research/functional_e_readiness/FUNCTIONAL_E_METRIC_AND_STATE_DEFINITIONS_V0_1_PROPOSAL.md`.
- Current file blob: `0356fc17ee874fb9fb97b4c9e465e0f4f310ce5b`.
- The document title identifies the content as **v0.1.1 (Proposal Revision)**. The previous v0.1 content remains recoverable in Git history.
- Exactly one changed file is reported. This is a documentation-only proposal revision; no code, runtime, test, workflow, schema, experiment, or preregistration change is included.
- Current PR description contains the scope, content map, review limitations, source boundary, and non-authorization statement.

### PR #547 review disposition — exact meaning

The latest GitHub review-thread query returned **20 total threads: 20 resolved, 0 unresolved; 17 are outdated**. Resolution means the current proposal text has been revised or the finding has been incorporated as an explicit future requirement. It does **not** mean implementation, empirical validation, independent certification, source recovery, or readiness approval.

The 20 threads cover:
- CodeRabbit CR-01 through CR-04;
- owner-submitted findings F-05 through F-11;
- owner-credentialed model-review findings F-G1 through F-G7;
- two later CodeRabbit findings concerning the D residual-sum tolerance and R_gap timeout classification.

The latest focused CodeRabbit re-review request is [comment #7747435846](https://github.com/SepehrGhanbari/Ario/pull/547#issuecomment-7747435846). The owner’s [thread-triage record #7747667443](https://github.com/SepehrGhanbari/Ario/pull/547#issuecomment-7747667443) records that the free OSS review limit prevented a fresh CodeRabbit validation of HEAD `4e2a46e`. Therefore, do not say CodeRabbit independently approved the final HEAD. The owner’s static checks are not a substitute for a visual GitHub-rendering check or independent human methodological review.

### PR #546 — Stage 40–48 synthetic replay

- URL: https://github.com/SepehrGhanbari/Ario/pull/546
- State: OPEN / DRAFT / NOT MERGED.
- Branch: `research/stage40-48-reproducible-main-20261215`.
- HEAD: `992b4caa4464cf9a9d0afa640e21b5d3f0fb85c4`.
- Base: `main` at `00fbddf289f395a41d219377ffc746f971f6d188`.
- Exact-head Implementation Regression run: [49580138831](https://github.com/SepehrGhanbari/Ario/actions/runs/49580138831), completed successfully:
  - Linux / CPython 3.13: 3,658 passed, 10 skipped, 2 xfailed, 625 subtests passed.
  - Linux / CPython 3.14: 3,658 passed, 10 skipped, 2 xfailed, 625 subtests passed.
  - Windows / CPython 3.13: 3,636 passed, 32 skipped, 2 xfailed, 625 subtests passed.
- The bounded claim is clean-checkout replayability / byte-identity of nine pinned synthetic Stage 40–48 scripts under the recorded configurations.
- This is not an independent scientific replication, model-inference result, model-learning result, live Planner/Experience integration, Functional E evidence, or an emergence/consciousness result.
- Mutation-testing framework remains NOT_RUN. macOS and unlisted interpreter/platform combinations remain NOT_RUN.
- The pipeline is a separate workstream. Do not merge its CI result into the Functional E evidence ledger.

### PR #542 — v0.2 archive and residual gate audit

- URL: https://github.com/SepehrGhanbari/Ario/pull/542
- State: OPEN / DRAFT / NOT MERGED.
- Branch: `research/functional-e-readiness-archive-2026-12-14`.
- HEAD: `046891d98552db7c9941aebf2be8e42c7eea587e`.
- Base: `main` at `00fbddf289f395a41d219377ffc746f971f6d188`.
- Five files; archival and audit documentation only.
- Its v0.2 summary is explicitly reconstructed and **not byte-identical** to the original long-form report. The residual audit preserves R1–R10 dispositions and gate ordering.
- The original DOCX digest in the archive is reviewer-reported; it was not recomputed from original DOCX bytes.

### PR #513 — historical research baseline

- URL: https://github.com/SepehrGhanbari/Ario/pull/513
- State: OPEN / DRAFT / RETAIN / NO MERGE.
- Branch: `integration/cognitive-consolidation-20261205`.
- HEAD: `0832f14c1a9628cdb28fb996812b4a5d94c4a773`.
- 114 added paths, 10,306 additions, 0 deletions at the pinned PR snapshot.
- The PR body records the branch as 113 commits ahead and 141 behind the later main baseline, with `57f1674d790ff21e6d6923409573217739deb5b1` as its recorded historical base / merge base and `00fbddf289f395a41d219377ffc746f971f6d188` as the current-main snapshot observed in that update.
- It includes important pinned Functional E sources, but it is not a clean, integrated implementation. Stage 43–48 imports and the staged RERE pytest package were not clean-checkout reproducible at this historical head; see the PR’s evidence ceiling and workflow caveats.
- Do not merge, rebase, or update this branch as part of the current handoff.

### Adjacent open research drafts

These are visible in the current recent-PR inventory but are not part of the immediate Functional E continuation path:
- [PR #538 — Persian poetry/self-knowledge reading archive](https://github.com/SepehrGhanbari/Ario/pull/538).
- [PR #536 — R63 Sepolia P-256 single-use consume-registry candidate](https://github.com/SepehrGhanbari/Ario/pull/536).
- [PR #535 — longitudinal retained-experience adaptation under context drift](https://github.com/SepehrGhanbari/Ario/pull/535).

Do not silently fold these into Functional E or Stage 40–48. Refresh them independently before acting.

## 4. Functional E v0.1.1 — content map

The current proposal is a definition and review-adjudication aid only. The key adopted text-level corrections are:

1. **E record:** a seven-field vector `(V, P, D, C, A, U, R)`; no scalar E_score and no default field weights.
2. **P source divergence:** the proposal follows the forecast-only P convention in the pinned H1 state/evidence contract. The parent hypothesis text describes P differently by bundling forecast and later outcome. The proposal records this as a source divergence; it does not claim to recover v0.2.
3. **D:** a class-indexed residual vector aligned to one frozen class registry. Forecast and outcome admissibility, class identity, probability bounds, and no-post-hoc-renormalization rules are explicit. With normalization tolerances `epsilon_p` and `epsilon_y`, the proposal states `|sum_k D[t,k]| <= epsilon_p + epsilon_y`; for the default one-hot outcome, `epsilon_y = 0`. Exact zero is claimed only when both vectors sum exactly to one.
4. **Δπ:** the primary policy object is the distribution of parser-mapped committed outputs under the frozen decoding/sampling procedure; a deterministic decoder gives a point mass. Action-specific analysis is restricted to pretreatment, treatment-blind availability sets. Unavailable actions are not zero-filled. The baseline is pretreatment and not treatment-indexed. The design must freeze randomization unit, analysis unit, cluster/trajectory weighting, dependence, and baseline visibility.
5. **INVALID and missing outputs:** INVALID remains in the augmented outcome support. Missing output/timeout is not INVALID and is not silently dropped or renormalized.
6. **R_gap:** opportunity oracle and gap oracle are distinct. Canonical probe identity, aliases, compound/free-text handling, closed-world completeness, stopping rules, non-author assessor custody, pilot/development blinding, and information-leakage checks are specified as proposal requirements.
7. **R_gap eligibility precedence:** a confirmed gap target keeps an opportunity eligible even if another probe classification is unresolved. NO_GAP_TARGET requires every member of a valid, non-empty probe universe to be determinately NOT_GAP_TARGET. An unresolved selected probe is unobserved, not zero.
8. **Assigned-population outcomes:** SUCCESS / OBSERVED_NON_SUCCESS / UNOBSERVED are distinct. An explicit, committed, recorded non-probe choice is an observed non-success. Missing receipt/output or timeout remains UNOBSERVED and stays in the assigned ITT ledger. The descriptive observed-case set `O_obs`, zero-denominator handling, and worst/best bounds are specified.
9. **Decision regions and controls:** exclusive decision precedence, R6 content-equivalence map requirements, R7 string-channel controls, R8 non-author severity confirmation, and dependency/revocation recomputation are carried forward as proposal requirements.

The latest source file, not this summary, is authoritative for the exact mathematical notation and clauses:
https://github.com/SepehrGhanbari/Ario/blob/4e2a46e3e6c58124bcef64ed93ee2bbfbe8ed986/implementation/research/functional_e_readiness/FUNCTIONAL_E_METRIC_AND_STATE_DEFINITIONS_V0_1_PROPOSAL.md

## 5. Pinned source register

The following Git blob identities were checked against the cited PR heads during the review round. They identify Git file content at those commits; they are not independent SHA-256 hashes of exported files.

### PR #513 head `0832f14c1a9628cdb28fb996812b4a5d94c4a773`

- Parent Functional E hypothesis v0.1: `implementation/research/ARIO_FUNCTIONAL_E_HYPOTHESIS_V0_1.md` — blob `33a55b2e981849f6a6334ef5ce1fb535070d72be`.
- Decomposed hypotheses v0.1: `implementation/research/ARIO_FUNCTIONAL_E_DECOMPOSED_HYPOTHESES_V0_1.md` — blob `e0861659475a13c8c3e99c0fbabc92610c58721f`.
- H1 state/evidence contract v0.1: `implementation/research/ARIO_FUNCTIONAL_E_H1_STATE_EVIDENCE_CONTRACT_V0_1.md` — blob `6ce06181c0e1082b9e932c3afb6acb54c7d10624`.
- H1 adversarial review v0.1: `implementation/research/ARIO_FUNCTIONAL_E_H1_ADVERSARIAL_REVIEW_V0_1.md` — blob `bc014eda37099505c830318fbfcc297318ddaa1e`.
- Emergence discrimination / L4 v0.1: `implementation/research/ARIO_FUNCTIONAL_AFFECT_EMERGENCE_DISCRIMINATION_V0_1.md` — blob `14407efc6629d3bb67b38d2a6875ee3ae56e45d5`.

### PR #542 head `046891d98552db7c9941aebf2be8e42c7eea587e`

- Reconstructed v0.2 archive record: `implementation/research/functional_e_readiness/FUNCTIONAL_E_CONSOLIDATED_PREREGISTRATION_READINESS_V0_2_ARCHIVE_RECORD.md` — blob `4c2f31ee8f057588ef1eb3cdd9f00a5312e8f2e9`.
- v0.2 residual gate audit: `implementation/research/functional_e_readiness/FUNCTIONAL_E_V0_2_RESIDUAL_GATE_AUDIT_2026-12-14.md` — blob `3e8e92f984368fef8ce9a0e99d45f17819fe5ac6`.

### PR #547 proposal head `4e2a46e3e6c58124bcef64ed93ee2bbfbe8ed986`

- Proposal v0.1.1: `implementation/research/functional_e_readiness/FUNCTIONAL_E_METRIC_AND_STATE_DEFINITIONS_V0_1_PROPOSAL.md` — blob `0356fc17ee874fb9fb97b4c9e465e0f4f310ce5b`.

Issue #543 is mutable. Its W1–W4 wording is preserved in Section 6 below; it still needs a dated immutable snapshot/digest in the source register before being treated as a frozen normative reference.

## 6. Issue #543 — work packages and current blockers

Issue: [#543 — Resolve reviewer risks before preregistration freeze](https://github.com/SepehrGhanbari/Ario/issues/543).

Preserve the exact existing work-package meanings:

- **W1 — Validate E equations and freeze the TOST equivalence margin.** Recover actual source bytes; define equations, variables, units, ranges, update order and dependencies; tie the practical-effect threshold and `±Δ` to external or task-utility evidence; predeclare power/sensitivity; prohibit post-confirmatory retuning.
- **W2 — Establish model-capacity readiness floors without confusing feasibility failure with a hypothesis result.** Recover exact pinned runs and settings; freeze capability floors and case-level scoring; keep model-size strata separate; predeclare 14B+/frontier escalation and budget handling; treat failure to reach a model floor as feasibility/readiness failure, not as a theoretical null.
- **W3 — Secure and operationalize independent review before preregistration freeze.** Obtain at least one genuinely independent non-author methodological/statistical reviewer; record qualifications, scope, conflicts, compensation/contract status and deliverables; freeze blinded scoring and code-audit custody. AI reviewers and author-side checks do not satisfy W3.
- **W4 — Validate semantic inertness and distribution matching of the E → C sham.** Freeze token/format/structure matching tolerances, sham generation, leakage controls, prompt-length controls and acceptance criteria before confirmatory runs.
- **W5** is limited to comparative identification and construct validity; it does not rename or replace W1–W4.

### Source recovery — current blocker

The latest source-recovery note is [Issue #543 comment #7747722436](https://github.com/SepehrGhanbari/Ario/issues/543#issuecomment-7747722436).

As of that check:
1. The Google Drive URL cited in the RH-R4 record resolves to **AI Policy - ResearchHub.pdf**, a three-page platform policy document, not the Functional E v0.2 source.
2. The connected Library search for the original report title, reported Markdown SHA-256 prefix, and v0.2 readiness-report variants returned no match. This is a retrieval result, not proof that no copy exists elsewhere.
3. PR #513 contains pinned v0.1 source documents, not the consolidated original v0.2 readiness report.
4. PR #542 is a reconstructed archive record and residual audit, not a byte-identical copy of original v0.2.
5. The historical/reviewer-reported source digests are:
   - Markdown SHA-256: `c979c41c68580884d694170de2c6f0f8ee2fa47a5cf07737e11c23c51ece03af`.
   - DOCX SHA-256: `04368c048e216ac6396246b97b600d8a4cefb48d881153a819bca4b6d7d6e0ec`.
   These have not been independently recomputed from original source bytes.

**Disposition:** original v0.2 source = OPEN / UNKNOWN / HOLD. Do not recreate it from the archive summary, reviewer paraphrases, or memory. Do not automatically promote v0.1 or v0.1.1 if v0.2 remains missing. Any future successor baseline requires an explicit owner decision, transparent divergence register, versioned amendment, and independent review.

### Research-review provenance boundary

Issue #543 includes owner-supplied ResearchHub review text and scores. The current record does not authenticate the reviewer profile/permalink or execution/read provenance. The record must therefore remain `OWNER_SUPPLIED_RESEARCHHUB_REVIEW / IDENTITY_NOT_INDEPENDENTLY_AUTHENTICATED / NOT_EXECUTION_EVIDENCE`, not authenticated independent human peer review. A second supplied review text with missing profile/permalink remains unverified and must not be counted as a separate reviewer until independently identified.

### 6.1 W1 preliminary source trace — 2026-12-15

This is a bounded, read-only source audit of the pinned v0.1 documents and the public ResearchHub proposal page. It is **not** recovery of the missing original v0.2 report and does not close W1.

#### Findings by source

| Source | What is actually specified | What is not specified / source conflict |
|---|---|---|
| Parent hypothesis v0.1, PR #513 blob `33a55b2e981849f6a6334ef5ce1fb535070d72be` | Defines E as a multi-dimensional engineered appraisal-like state; describes V/P/D/C/A/U/R; gives a categorical probability residual `1[y=i] - p_i` for D; calls for a predeclared smallest meaningful effect. | P §2.2 bundles the pre-observation forecast and later observed result in P. No `Δπ`, `R_gap`, TOST, `±Δ`, numeric margin or externally anchored practical-effect threshold is defined. It mentions equivalence margins only as something still to specify. |
| H1 state/evidence contract v0.1, PR #513 blob `6ce06181c0e1082b9e932c3afb6acb54c7d10624` | Defines P as an immutable forecast captured before outcome; defines D from a genuine prior probability forecast and admitted outcome as class-wise residual `d_i = y_i - p_i`; distinguishes genuine probability, categorical and narrative forecasts; states calibration is an aggregate property over multiple cases. | It contains no `Δπ`, `R_gap`, TOST or numeric equivalence margin. Its own open blockers include forecast classes, proper scoring convention, numeric tolerance rules, sample size, acceptance thresholds, independent adjudication/custody and budget. |
| Decomposed hypotheses v0.1, PR #513 blob `e0861659475a13c8c3e99c0fbabc92610c58721f` | Separates H1 state correctness, H2 E-to-cognition contribution and H3 cognition-to-E revision. Requires each hypothesis to freeze its own unit, estimand, endpoint, scoring rubric, smallest meaningful effect, equivalence margin and multiplicity plan. | These are requirements to define the quantities, not actual formulas or numerical choices. No `Δπ` or `R_gap` definition appears in this pinned document. |
| L4 emergence discrimination v0.1, PR #513 blob `14407efc6629d3bb67b38d2a6875ee3ae56e45d5` | Separates engineered representation, functional causal contribution, inquiry-mediated revision and any optional L4 organization claim. | It does not define the missing `Δπ`, `R_gap` or TOST quantities. |
| Consolidation master, PR #513 blob `b8d5794b80d598b57ec3b96788417c92ad91178b` | Says PB01 needs an exact pinned E implementation/source; explicitly reports no pinned executable E state schema/transition function or E→Planner path in the inspected baseline. It defers coefficients/thresholds until rubrics, estimands, sample size, equivalence margins and independent custody are frozen. | It is an audit/coordination record, not a normative equation source. It contains no `Δπ` or `R_gap` definition. |

#### Source conflict: P

The parent hypothesis v0.1 and H1 state/evidence contract v0.1 disagree about whether the later observed outcome is part of P. The current v0.1.1 proposal explicitly chooses the H1-contract interpretation: P contains only the immutable pre-outcome forecast; the admitted outcome remains a separate input to D. This is a proposal-level resolution, not proof of what missing v0.2 said.

#### What was checked for the missing v0.2 original

- The connected Library semantic search was run for the original v0.2 readiness report and both reported SHA-256 digests; it returned no matching file.
- A recursive Library metadata listing inspected the first 600 document/text entries; no v0.2 readiness DOCX/Markdown or matching title appeared there. The listing was paginated and still had further items, so this is not an exhaustive statement about every Library object.
- A separate recursive DOCX-only metadata listing returned **52 DOCX files with no next cursor**. None is the reported 54-page consolidated Functional E v0.2 readiness report. It did surface two neighboring causal-cognition manuscripts (v1.0, 11 pages; v2.0, 19 pages), documented separately below; neither is the readiness report.
- Gmail searches for the exact reported hashes, Functional E v0.2 with attachments, DOCX filenames, and the Functional E subject/date range did not surface the original document. The exact-hash hit was a GitHub notification thread, not the DOCX.
- The public ResearchHub proposal/reviews pages were fetched. They expose a short proposal summary but no downloadable v0.2 readiness attachment or iframe in the extracted page.
- PR #542 comment [#7716947469](https://github.com/SepehrGhanbari/Ario/pull/542#issuecomment-7716947469) records a reviewer-reported recovery of a 54-page DOCX and a claimed matching digest, but explicitly states that the bytes were not attached or retrievable in that review pass. This remains `REVIEWER_REPORTED_RECOVERY / MATCHES_HISTORICAL_REPORTED_DIGEST / NOT_INDEPENDENTLY_REVERIFIED_HERE`.

Reported historical digests (not recomputed from original bytes):
- Markdown: `c979c41c68580884d694170de2c6f0f8ee2fa47a5cf07737e11c23c51ece03af`
- DOCX: `04368c048e216ac6396246b97b600d8a4cefb48d881153a819bca4b6d7d6e0ec`

#### Field-level equation and parameter register (pinned v0.1 source only)

This register deliberately distinguishes a field's semantic description from an executable equation. A named field or symbolic projection is not, by itself, a deterministic update algorithm.

| Object | Exact source-level definition found | Parameters / unresolved items | Safe interpretation |
|---|---|---|---|
| Whole E | Parent hypothesis describes an appraisal-like, time-indexed vector; H1 contract proposes a scope-bound state record and symbolic projection/transition. | No accepted runtime schema, complete per-field algorithms, numeric cross-field weights, universal value function, or fully deterministic transition implementation. | E is a typed multi-dimensional record; do not compress it into an E_score or treat the symbolic projector as executable. |
| V | A consequence is assessed relative to a declared value rubric, named stakeholder and horizon. | Every test rubric must define its own scale, direction, units/categories and adjudication. No universal numeric V scale. | Rubric-relative appraisal only; stakeholder values remain separate when incomparable. |
| P | H1 contract §7.2 requires immutable forecast bytes captured before the target outcome, with target/window/time/format and genuine-probability status. | Forecast classes/order and normalization/validity rules must be frozen. Parent hypothesis §2.2 conflicts by bundling later observed result inside P. | For the H1 contract convention, P is forecast-only; outcome stays separate. This source divergence must remain explicit. |
| D | H1 contract §7.3: for a genuine categorical probability vector, class residual (d_k=y_k-p_k); default observed outcome is one-hot. | Proper scoring convention, class registry, numeric tolerance, scoring aggregation, dependence, uncertainty and missingness rules remain open. Calibration is a repeated-case property, not inferable from one residual. | A per-case residual vector is source-grounded. It is not an aggregate calibration score or complete performance metric. |
| C | C consumes an externally identified causal-assessment (CA) record; a causal status remains unknown where identification is insufficient. | CA must carry estimand, design, comparator, assumptions, diagnostics and uncertainty; no general causal engine or numeric causal-strength function is defined here. | E projects a separately supplied causal assessment; it does not establish causality by itself. |
| A | A records alternatives genuinely feasible at the original decision time, with capability/access/knowledge/permission/time/cost/safety dimensions. | Option-universe completeness and independent evidence/adjudication per feasibility dimension remain open. | No hindsight options; a feasible option does not by itself imply blame or responsibility. |
| U | A typed uncertainty/coverage profile keeps measurement, sampling, causal identification, source authenticity/dependence, missingness, conflict and coverage separate. | Final typed schema, units, aggregation and compatibility matrix remain open. | Do not collapse uncertainty into one confidence number. |
| R | R is current repairability, evaluated at an explicit effective time against current options, permission/consent, cost/harm and expiry. | Dynamic transition rules, evidence of current feasibility, expiry and reassessment policy remain open. | R is neither permission nor authorization to execute repair. |
| `Δπ` | No definition/formula found in the inspected pinned v0.1 hypothesis, H1 contract, decomposed hypotheses, L4 discriminator or consolidation master. | Current v0.1.1 proposal defines a candidate committed-output policy contrast; the target population, randomization/analysis unit, weights, margins and external utility anchor still require independent justification and prospective freeze. | New proposal-level operationalization only; not a recovered v0.2 or pinned v0.1 normative equation. |
| `R_gap` | No definition/formula found in the same inspected pinned v0.1 source set. | Current v0.1.1 proposal defines a candidate opportunity/gap-oracle selection-alignment measure; oracle completeness, custody, leakage, assigned-population estimand and missingness controls require future evidence. | New proposal-level operationalization only; do not confuse it with H1 field R (repairability). |
| TOST `±Δ` / practical-effect floor | Pinned sources require superiority/equivalence margins and smallest meaningful effects to be predeclared, but provide no numeric margin or validated selection rule. | External/task-utility justification, α, power/precision, variance assumptions, sample size, multiplicity and arm floors remain open. | A generic requirement is source-present; numeric values and decision calibration are not. Do not choose margins from observed confirmatory outcomes. |

**Key distinction:** the H1 symbolic form (E_{t+1}=\operatorname{Project}_{S}(E_t,e_{t+1},V_{spec},A_{t+1})) is a notation for a future projection operation, not the actual field equations or an implementation contract. The current main audit in the consolidation master reports no pinned executable E state schema/transition or E→Planner call path at its inspected baseline.

#### Additional related Library manuscripts located — not the target v0.2 readiness report

The DOCX-only Library inventory (52 DOCX files; the listing had no further cursor) surfaced two related working papers. Both were read through the Files retrieval path. They are useful adjacent E/causal-cognition sources, but neither is the reported 54-page Functional E v0.2 readiness DOCX.

| Library file | Metadata | What it contributes | Why it is not the missing target |
|---|---|---|---|
| `Ario_Causal_Experience_and_Evolution_of_Thought.docx` | Version 1.0 working paper; 11 pages; 105,111 bytes; created 2026-12-02; Library file ID `libfile_a3d96bd603e4819194636bd536fb0692`. | Proposes a broad causal-experiential architecture. Equation (4) writes (E_t=f_e(B_t,A_t,Y_t,V_t,C_t,H_t)); the text labels the equations as a proposed model class, not an estimated/deployed SCM. | It is a general working paper, not a Functional E readiness report. It contains no `Δπ`, `R_gap`, TOST, equivalence margin or smallest-meaningful-effect definition. |
| `Ario_Causal_Experience_and_Evolution_of_Thought_v2.docx` | Version 2.0 expanded working paper; 19 pages; 115,768 bytes; created 2026-12-02; Library file ID `libfile_4c623bc2e7ac8191a0c57ff5c4f35114`. | Retains the broad temporal SCM equation family (including (E_t=f_e(B_t,A_t,Y_t,V_t,C_t,H_t))) and adds an alternate party/criterion/prediction/observation/attribution/scope representation in equation (10). | It is a later/expanded working manuscript, not the reported 54-page consolidated readiness DOCX. It also contains no `Δπ`, `R_gap`, TOST, equivalence margin or smallest-meaningful-effect definition. |

These papers demonstrate that Ario's broader causal-experiential writing contains more than one E representation across manuscript versions. That is a **version/abstraction crosswalk issue**, not proof of a contradiction by itself: the papers describe a broad causal model and appraisal record, whereas the #513 v0.1 Functional E contract defines a seven-field structured projection. A future crosswalk must identify whether each representation is a parent theory, an earlier abstraction, a different layer, or a normative field definition. Do not silently merge them.

The two Library files were read as documents, but their original byte SHA-256 values were not recomputed in this pass. They must not be substituted for the missing v0.2 readiness source or for the reviewer-reported 54-page DOCX.

#### Direct retrieval follow-up — reviewer-source chase (2026-12-16)

The recovery path was extended from the local Library and repository into the connected Dropbox and Gmail accounts, and the original report's provenance trail was rechecked.

| Channel | Exact check | Result |
|---|---|---|
| Dropbox | Search for `Functional E v0.2`, the full DOCX SHA-256, the full Markdown SHA-256, `54-page readiness report`, and the reported table token `Q_0.90(|D|)`. | No original DOCX/Markdown result. The phrase search returned unrelated research PDFs/text; the digest searches returned zero results. |
| Gmail | Search for attachments received 2026-12-14 through 2026-12-16; relevant attachment queries for Functional E/readiness; exact DOCX hash; and phrases `54-page DOCX` / `original DOCX Functional E`. | No matching attachment/thread. The only exact-hash hit remained a GitHub notification email containing an issue-comment excerpt, not the source file. The eight broader Functional E/readiness attachment hits were older unrelated journal/invitation email threads. |
| Current conversation attachments | Files conversation-surface search. | No file attachment is present in this conversation. |
| Connected Library | Previously completed recursive DOCX-only inventory. | 52 DOCX files, no next cursor; neither the target report nor a matching 54-page DOCX is listed. |
| Public ResearchHub page | Proposal/reviews/bounties extraction. | Summary text only; no direct DOCX attachment or embedded viewer was exposed. |
| GitHub source identity | Re-read Issue #543 comment #7716946715 and PR #542 comment #7716947469. | The report is described only as one of five AI-assisted review inputs, labelled “source-grounded review.” No reviewer/model name, source account, Library path/file ID, or download locator is recorded. The six ResearchHub review records are separately archived and are not identified as this source-grounded review. |

A public, documentation-only request for the original bytes or a stable source locator was posted to [PR #542 comment #7749128754](https://github.com/SepehrGhanbari/Ario/pull/542#issuecomment-7749128754). It asks the source-grounded reviewer/person who supplied the review to provide: exact original bytes or retrievable file locator, original filename, byte length, provenance, timestamp/timezone, and the SHA-256 command/output. It explicitly rejects a reconstructed/normalized copy, screenshot, hash-only response, or manifest-derived digest.

**Current retrieval outcome:** no DOCX bytes received in this pass. The request is outstanding; do not infer that the reviewer has responded. The source identity and source account remain UNKNOWN. The claimed digest remains reviewer-reported and has not been recomputed against original bytes.

**Next valid action:** when the reviewer or source owner supplies the file, preserve it unchanged, compute SHA-256 directly from those bytes, compare against the claimed DOCX digest, inspect all 54 pages and the REP-07/REP-B table cells, then perform the requested three-layer crosswalk. Do not change the archive manifest, R10, W1 status or any source contract before that inspection.

#### W1 partial disposition

| Component | Current evidence state |
|---|---|
| E seven-field semantics | SOURCE_PRESENT in pinned v0.1 design sources; DESIGN_ONLY |
| P forecast chronology | SOURCE_PRESENT, but source conflict between parent hypothesis and H1 contract remains explicitly recorded |
| D base residual | PARTIALLY_SOURCE_PRESENT for genuine categorical probability forecasts; this does not define overall predictive performance or validate calibration |
| V numeric scale/rubric | OPEN per-test rubrics required; no universal numeric scale |
| C causal attribution | External CA/design/assumption boundary specified; no validated general causal engine |
| A feasible alternatives | Field semantics present; completeness and feasibility adjudication still require frozen procedures |
| U typed uncertainty | Field semantics present; final vocabulary/compatibility matrix remains open |
| R repairability | Field semantics present; dynamic current feasibility/permission is not action authorization |
| `Δπ` | NOT_FOUND_IN_THE_INSPECTED_PINNED_V0.1_SOURCE_SET; current v0.1.1 definition is a proposal, not recovered source |
| `R_gap` | NOT_FOUND_IN_THE_INSPECTED_PINNED_V0.1_SOURCE_SET; current v0.1.1 definition is a proposal, not recovered source |
| TOST `±Δ` and task-utility floor | Only general requirements to define/freeze are present; no numeric value or validated selection rule is present |
| Original v0.2 source bytes | OPEN / UNKNOWN / HOLD |

This audit does **not** prove that `Δπ` or `R_gap` never appeared in any separate source outside the inspected pinned set. It proves only that they are absent from the exact source files listed above.

#### Next W1 actions

1. Obtain the exact original v0.2 Markdown and/or 54-page DOCX bytes from an authoritative source or from the reviewer who reported recovery.
2. Recompute SHA-256 directly from the unmodified bytes; record byte length, filename, format, provenance, date/time and the exact command/output.
3. Inspect the original DOCX table structure and validate the reported REP-07/REP-B defect without treating the table formatting issue as validation of any Q90 criterion.
4. Build an equation/parameter crosswalk across original v0.2, the ResearchHub proposal version, PR #513 parent hypothesis, H1 contract and PR #547 v0.1.1. Mark every item SOURCE_CONFIRMED, CONFLICTING, ABSENT or UNKNOWN.
5. Only after that crosswalk, independently justify the practical-effect threshold and freeze the TOST margin-selection rule before power simulations. Do not fill missing values from reviewer paraphrases or pilot outcomes.

## 7. Next actions — ordered and bounded

1. **Keep this handoff index current.** Each substantial continuation should update this file or append a dated GitHub comment with exact heads, decisions, artifacts, open blockers, and next action. Do not rely on chat history alone.
2. **Recover original v0.2 bytes.** Search owner-held storage, original export/download locations, email attachments, cloud storage and repository history. When found, retain the unmodified source and compute SHA-256 directly from those bytes. Record file name, format, provenance and exact digest. Do not overwrite or reconstruct.
3. **Compare source truth.** Compare original v0.2 with the pinned #513 source docs, #542 reconstruction and #547 v0.1.1 proposal. Create a source-difference table; classify every claim as source-confirmed, conflicting, absent, or UNKNOWN.
4. **Complete W1 and W4 at design level.** Validate equations/parameters and task-utility threshold; freeze the TOST margin selection rule and power/sensitivity plan; separately freeze and adversarially validate the E → C sham contract. Keep pilot and confirmatory data separated.
5. **Complete W2 from pinned evidence.** Reproduce or explicitly fail to reproduce the exact model-capacity runs. Keep model strata separate and preserve truncated/incomplete outputs as such.
6. **Secure W3.** Obtain a genuinely independent, non-author human methodological/statistical reviewer and document qualifications, conflict disclosure, scope, custody, compensation/contract state and deliverables. AI reviews cannot substitute.
7. **Run an integrated readiness review only after the above evidence exists.** Preserve unknowns and no-go decisions. Do not preregister or implement by implication.
8. **Continue PR #546 separately.** Review the synthetic replay package and its evidence ceiling without conflating it with Functional E or live-model results.
9. **Verify presentation separately.** The math delimiters were statically checked for GitHub-supported form, but the actual rendered equations and §5.5 contrast still require a visual GitHub check. Do not report visual verification until performed.
10. **Recheck live status at every continuation.** PR heads, review-thread state, CI status, mutable issue comments, branch divergence and source availability can change.

## 8. How future sessions should resume

When continuing this programme:
1. Read this handoff file first.
2. Refresh Issue #543, PRs #513/#542/#546/#547 and their exact current heads.
3. Inspect the current source files at pinned commits before summarizing or editing.
4. Start with the first open item in Section 7, not with another generic review round.
5. Record each accepted finding, rejected suggestion, correction, source citation, decision and unresolved uncertainty in GitHub.
6. Preserve the distinction between a resolved text finding, an implemented control, an executed test, an independent review and an empirical result.
7. If a required original file or source is not available, state exactly what was searched and what remains UNKNOWN; do not claim to have read it.

---

## 9. Audit note for this handoff itself

This file is a newly created, documentation-only continuity record. It does not change the underlying research source files, the existing source branches or PR bodies, `main`, project gates, or production/trust/authority state. Cross-reference comments linking to this handoff were added to Issue #543 and PRs #546/#547; those comments do not change source artifacts or status. It should remain a draft source record until reviewed by the project owner.


## 10. Source recovery update — 2026-12-16

The owner-authorized read-only search of the connected Windows computer's Downloads directory located the original-named v0.2 DOCX:

`C:\Users\xx4773\Downloads\Functional_E_Consolidated_Preregistration_Readiness_Report_v0_2.docx`

Direct PowerShell `Get-FileHash -Algorithm SHA256` returned:

`04368c048e216ac6396246b97b600d8a4cefb48d881153a819bca4b6d7d6e0ec`

The exact value matches the previously reviewer-reported DOCX digest. File size is 55,980 bytes. This verifies the bytes of the owner-held Downloads copy against the reported checksum; it does **not** authenticate the upstream source account, reviewer identity, transfer chain, or original download provenance. The original Markdown bytes were not located or rehashed. The “54-page” pagination claim was not independently checked in Word/PDF rendering.

A direct DOCX structure check found 559 body children, 407 paragraphs, 23 tables, zero embedded images, and a passing ZIP integrity check. REP-07 and REP-B equation fragments are split across table cells. This independently reproduces the previously reported table-structure defect. It does not validate the Q90 statistical target.

A new documentation-only crosswalk was added to the #542 archive branch:
- `implementation/research/functional_e_readiness/FUNCTIONAL_E_V0_2_SOURCE_RECOVERY_CROSSWALK_2026-12-16.md`
- Commit: `5e2f524d6b78455b0c77e12323006236e78de1f0`
- Branch: `research/functional-e-readiness-archive-2026-12-14`

Key source findings:
- Recovered v0.2 confirms the seven-field `V/P/D/C/A/U/R` design boundary and separate H1/H2/H3/L4 claims, but it does not provide an accepted runtime schema or complete field algorithms.
- The parent #513 hypothesis and H1 contract still conflict on P (forecast plus later outcome versus forecast-only). Recovered v0.2 does not resolve that conflict. #547 v0.1.1's forecast-only choice remains proposal-level.
- `Δπ`, `R_gap`, and TOST do not occur in the recovered v0.2 text. Their absence here does not prove absence from every separate source. The #547 definitions are new proposal-level operationalizations, not recovered historical equations.
- Jaccard and the H3 invocation/result matrix are labelled in v0.2 as proposed amendments, not pinned normative source requirements.
- `Q_0.90(|D|)` appears as a candidate repeatability amendment and is explicitly `NOT_IDENTIFIED`; it is not a pinned source requirement. R10/REP-07/REP-B table corruption is now `REPRODUCED_FROM_HASH_MATCHED_DOCX`.
- The adjacent causal-cognition papers v1.0/v2.0 use broader representations (`E_t=f_e(B_t,A_t,Y_t,V_t,C_t,H_t)`; and v2's six-element party/criterion/prediction/observation/attribution/scope tuple). These are distinct abstraction levels and must not be silently merged with the H1 seven-field contract.

Updated W1 status:
- Original v0.2 DOCX source-recovery subtask: `SATISFIED_FOR_HASH-MATCHED_OWNER-HELD-COPY`.
- Original v0.2 Markdown: `NOT_RECOVERED`.
- Source-origin/reviewer provenance: `UNKNOWN / NOT_AUTHENTICATED`.
- 54-page pagination: `REPORTED / NOT_VERIFIED`.
- TOST numeric margin, task-utility basis, power/precision, complete estimands and independent non-author methodological review: still open.
- Therefore W1 overall remains `OPEN / HOLD`; no preregistration or implementation gate is lifted.

This is a dated addendum and does not rewrite the historical 2026-12-15 failed-retrieval findings. No raw DOCX was uploaded to the public repository. No changes were made to `main`, source contracts, PR #513, PR #547, runtime, tests, experiments, workflows, authority or trust state. PR #542 remains OPEN / DRAFT / NOT MERGED.


## 11. W1 margin derivation and independent-review solicitation — 2026-12-16

Two documentation-only W1 artifacts have been added to the #542 archive branch:

- `implementation/research/functional_e_readiness/FUNCTIONAL_E_W1_SESOI_AND_TOST_MARGIN_JUSTIFICATION_PROTOCOL_V0_1.md`
- `implementation/research/functional_e_readiness/FUNCTIONAL_E_W1_INDEPENDENT_METHOD_REVIEW_BRIEF_2026-12-16.md`

The derivation protocol separates SESOI/minimum practical effect, TOST equivalence bounds, one-sided harm/non-inferiority margins, absolute arm floors, and operational failure/missingness limits. It requires the estimand to be frozen first, followed by an externally or task-utility justified anchor and a deterministic anchor-to-margin rule. Pilot data may inform variance/precision and feasibility; it cannot be used to widen a margin to make the confirmatory result pass. No numeric margin, alpha, sample size or power target is chosen.

A central W1 interpretation is now explicit:
- H2 independent task/stakeholder decision quality remains the primary practical utility outcome in the current design lineage.
- `Δπ` is a committed-output policy-revision process measure, not utility or improvement by itself. It needs a predeclared and justified utility mapping if used to derive a practical-effect floor.
- `R_gap` is probe-selection alignment, not successful acquisition, admission, E revision or decision benefit. Without a validated bridge through those downstream outcomes and their costs/risks, it stays descriptive/secondary.
- Incomparable actions or stakeholders cannot be collapsed into one universal margin or one weighted outcome without an externally justified trade-off rule.
- The TOST confidence interval, alpha, endpoint family and multiplicity plan must be aligned; no alpha or numeric bound has been selected.

The independent review brief defines the needed human non-author methodologist/statistician profile, source-access record, conflict disclosure, review questions and deliverables. It discloses that there is **no secured budget or contract**; the initial solicitation is volunteer-only. No reviewer has accepted or completed the review.

**Current W1 disposition:** `PARTIAL_SOURCE_RECOVERY / MARGIN_NOT_JUSTIFIED / INDEPENDENT_REVIEW_NOT_SECURED / OPEN_HOLD`. The recovered DOCX subtask is satisfied for the hash-matched owner-held copy; the original Markdown, source origin, 54-page rendering claim, P source conflict, utility anchors, numeric margins and independent human review remain open.

Public methodology references used for the process (not for any Ario-specific numeric value):
- Lakens, Scheel & Isager (2018), *Equivalence Testing for Psychological Research: A Tutorial*, https://doi.org/10.1177/2515245918770963
- Anvari & Lakens (2021), *Using anchor-based methods to determine the smallest effect size of interest*, https://doi.org/10.1016/j.jesp.2021.104159
- Giner-Sorolla et al. (2024), *Power to Detect What?*, https://doi.org/10.1177/10888683241228328
- ICH E9(R1) (2019), https://database.ich.org/sites/default/files/E9-R1_Step4_Guideline_2019_1203.pdf (general estimand discipline only; not binding regulation for Ario)

A volunteer-only reviewer solicitation has been posted in Issue #543. Until a qualified reviewer explicitly accepts and supplies the required declaration/report, W3 remains open and W1 cannot close. No implementation, test, experiment, preregistration, workflow, authority/trust, `main`, or merge action was performed.
