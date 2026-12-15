# Functional E v0.2 — Source Recovery and Crosswalk

**Record date:** 2026-12-16  
**Record type:** Source-recovery receipt and bounded source crosswalk  
**Scope:** Original v0.2 DOCX; causal-cognition working papers v1.0/v2.0; pinned PR #513 source texts; PR #547 v0.1.1 proposal.  
**Disposition:** `SOURCE_BYTES_HASH_MATCH / CROSSWALK_COMPLETED_AT_DESIGN_LEVEL / W1_OVERALL_OPEN / DESIGN_ONLY / NO_GO_FOR_IMPLEMENTATION`

> This record supersedes the earlier “not rehashed here / not reproduced here” statements only for the specific owner-held DOCX bytes inspected on 2026-12-16. It does not authenticate the upstream source account or the reviewer’s identity, and it does not turn a proposal into a normative specification.

## 1. Recovery receipt

The owner-held copy was found on the connected Windows device in:

`C:\Users\xx4773\Downloads\Functional_E_Consolidated_Preregistration_Readiness_Report_v0_2.docx`

| Item | Observed result |
|---|---|
| Filename | `Functional_E_Consolidated_Preregistration_Readiness_Report_v0_2.docx` |
| File size | 55,980 bytes |
| SHA-256 | `04368c048e216ac6396246b97b600d8a4cefb48d881153a819bca4b6d7d6e0ec` |
| Expected historical/reviewer-reported SHA-256 | Same value |
| Hash command | Windows PowerShell `Get-FileHash -LiteralPath <path> -Algorithm SHA256` |
| File metadata | Windows file metadata reports creation and modification within approximately one second on 2026-12-14 (local display); this is not proof of download provenance. |
| Internal DOCX structure | 559 body children; 407 paragraphs; 23 tables; 0 embedded images; ZIP integrity check passed. |
| Report's own version/date | v0.2; 14 December 2026. |
| 54-page claim | NOT independently verified. The cached `docProps/app.xml` page count is not reliable for rendered pagination; no Word/PDF pagination render was used in this pass. |

**Byte-identity result:** `MATCHED_TO_REPORTED_SHA256`. The DOCX bytes currently in the owner-held Downloads path exactly match the SHA-256 previously reported in the review/archive trail.

**Provenance limit:** the local file’s existence and matching hash establish that the inspected bytes match the reported digest. They do not establish who supplied the file, the original storage account/path, the reviewer’s identity, or an authenticated chain of custody. Record source origin as `OWNER_HELD_COPY / ORIGIN_NOT_INDEPENDENTLY_AUTHENTICATED`, not as externally authenticated source custody.

The original Markdown file was not located or rehashed in this pass. Its historical digest remains reviewer-reported:
`c979c41c68580884d694170de2c6f0f8ee2fa47a5cf07737e11c23c51ece03af`.

## 2. Direct inspection findings

The recovered DOCX identifies itself as *Ario Functional E — Consolidated Preregistration Readiness Report*, version 0.2, dated 14 December 2026. It is a readiness/review report based on the pinned PR #513 research text; it is not a replacement H1 schema or a new normative state contract.

Direct content/structure checks found:

- The report says its 44 “rounds” are desk-based critique/refinement cycles, not 44 experiments, independent replications, external peer reviews, or formal verification runs.
- Its executive conclusion is a design-stage programme, not preregistration-ready; it expressly says no accepted runtime schema, empirical validation, independent implementation challenge, or preregistration-ready statistical protocol has been established.
- The report preserves H1/H2/H3 as separate claims and keeps L4 optional and separate.
- It preserves the seven distinct E fields `V/P/D/C/A/U/R`, prohibits a universal scalar E score, and separates ADM, CA, E projection, Planner consumption, and host/executor control.
- It explicitly leaves normative schema, field rubrics, causal identification, option-menu completeness, temporal trust, concurrency, receipts, independent reference labels, sampling, precision, and thresholds unresolved.
- It states that H2's primary outcome is independently scored task/stakeholder decision quality; raw proposal divergence is secondary.
- It confines the report-side Jaccard contrast to a proposed inert/sham-control predictive-signal audit. It is not the H2 primary estimand.
- It labels the H3 invocation/result matrix and the Jaccard audit as proposed amendments, not pinned source requirements.
- It presents `Q_0.90(|D|)` as a proposed within-environment repeatability target and says it is not present in the pinned H1/H2/H3/L4 sources; it remains `NOT_IDENTIFIED` pending design and validation.
- Its final disposition remains `DESIGN_REVIEW_ONLY / NOT_PREREGISTRATION_READY` and `DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / PB01_HOLD / NO_GO_FOR_IMPLEMENTATION`.

### 2.1 R10 / REP-07 / REP-B structural reproduction

The earlier residual audit recorded R10 as `ACCEPTED_AS_REPORTED / NOT_REPRODUCED_HERE`. With the recovered bytes, the defect is now independently reproduced at the DOCX table-structure level:

- In the REP-07 row, the equation fragment is distributed across separate table cells (the extracted cell text includes `Q_0.90(`, `D`, and `)` in separate cells).
- In the REP-B row, the corresponding `Q_0.90(` / `D` parts are also split across separate cells.
- The body paragraph separately contains the expression `Q_0.90(|D|)`; that does not repair the table layout or identify the estimand.

R10 reproduction status is therefore updated to `REPRODUCED_FROM_HASH_MATCHED_DOCX`. The equation's scientific/statistical adequacy remains unvalidated and `NOT_IDENTIFIED`; the table defect does not validate Q90, its CI, a tolerance, or any pass threshold.

## 3. Three-layer source crosswalk

### 3.1 Broad causal-cognition working papers

| Source | Representation | Relationship to seven-field Functional E |
|---|---|---|
| `Ario_Causal_Experience_and_Evolution_of_Thought.docx`, v1.0 working paper, 2 Dec 2026, 11 pages, 105,111 bytes | Equation (4): `E_t = f_e(B_t,A_t,Y_t,V_t,C_t,H_t)`. | A broad causal-experiential model/function over experience-related inputs. It is not a one-to-one definition of the seven H1 fields. |
| `Ario_Causal_Experience_and_Evolution_of_Thought_v2.docx`, v2.0 expanded working paper, 2 Dec 2026, 19 pages, 115,768 bytes | Retains the broader causal-experiential model family and adds equation (10): `E_t = {(party, criterion, prediction, observation, attribution, scope)}`. | A party/criterion-level appraisal representation. It is a six-element abstraction and must not be silently equated with, or substituted for, the seven-field H1 record. |

These manuscripts address the wider causal-experiential architecture, plural parties, values, observed/predicted consequences, attribution, memory, and inquiry. Their representations and the H1 seven-field contract operate at different abstraction levels. This is a **crosswalk requirement**, not sufficient evidence of a contradiction. No source-proven one-to-one mapping among `B/A/Y/V/C/H`, the six-tuple, and `V/P/D/C/A/U/R` was found. The manuscripts also bound their reported evidence to authored/synthetic or limited reference mechanisms; they do not establish phenomenal affect or integrated live-agent performance.

### 3.2 Pinned PR #513 source texts and recovered v0.2

| Object | Pinned source status | What v0.2 confirms or leaves open |
|---|---|---|
| Whole E | Parent hypothesis v0.1 and H1 contract define a structured, scope-bound, source-attributed vector/record with seven distinct fields; no scalar E score or default weights. | Confirms keeping `V/P/D/C/A/U/R` separate and rejects universal scalarization. Does not finalize a runtime schema, all field algorithms, rubrics, or compatibility matrix. |
| V | Declared rubric, stakeholder and horizon; scales and adjudication are per task. | Keeps stakeholder-specific rubrics and incomparable values separate; actual rubrics/scales remain open. |
| P | **Source conflict:** parent hypothesis v0.1 §2.2 bundles the pre-outcome forecast and later observed result in P; H1 contract §7.2 defines P as an immutable forecast-only record. | v0.2 discusses the need for trusted pre-outcome chronology and warns that backdated forecasts invalidate a P/D discrepancy claim. It does not resolve the parent/H1 semantic conflict. |
| D | Parent hypothesis and H1 contract define a class-wise residual for genuine categorical probability forecasts: `d_i = y_i - p_i`. | v0.2 preserves the P/D chronology boundary and identifies missing trusted clock-source policy. It does not close class registry, proper scoring, numeric tolerance, dependence, calibration, or missingness requirements. |
| C | H1 requires a separate external causal-assessment record (CA); an outcome or narrative alone cannot establish causal attribution. | v0.2 expressly preserves the separate CA boundary and leaves estimands, designs, assumptions, diagnostics, and uncertainty unresolved. |
| A | H1 uses A for decision-time feasible alternatives/control; ADM is a separate evidence-admission object. | v0.2 preserves admission/projection separation and flags incomplete option menus and decision-time feasibility evidence. |
| U | H1 represents uncertainty and source coverage as distinct dimensions, not one confidence scalar. | v0.2 requires separate uncertainty, missingness, conflict, and coverage treatment; the final typed representation remains open. |
| R | H1 R is current repairability, not authority to act. | v0.2 keeps the seven fields separate and preserves the no-authority boundary; dynamic repairability rules remain a design blocker. |

**P disposition:** the conflict is still real in the pinned v0.1 sources and is not resolved by the recovered v0.2 readiness report. PR #547 v0.1.1 selects the H1-contract forecast-only interpretation, while explicitly recording the parent-hypothesis divergence. That remains a proposal-level choice, not recovered historical v0.2 truth.

### 3.3 Missing metric definitions and proposal additions

| Object | Recovered v0.2 result | PR #513 pinned sources | PR #547 v0.1.1 result |
|---|---|---|---|
| `Δπ` | No occurrence found in the DOCX text. | No definition/formula found in the inspected parent hypothesis, H1 contract, decomposition, L4, or consolidation master. | New proposal-level policy-change estimand; primary policy object is the distribution of parser-mapped committed outputs under a frozen decoder. Not recovered from v0.2; remains proposed and methodologically open. |
| `R_gap` | No occurrence found in the DOCX text. | No definition/formula found in the inspected pinned source set. | New proposal-level directed-exploration measure with separate opportunity and gap oracles. It is not H1 field `R` (repairability). Not recovered from v0.2; remains proposed and open. |
| TOST / `±Δ` | No occurrence of `TOST` found; no numerical equivalence margin or selection rule is supplied. | The source set requires that practical-effect/equivalence choices be predeclared, but does not give a numeric `Δ` or externally justified selection rule. | v0.1.1 requires external/task-utility justification and prospective freezing; it does not adopt a numerical margin. W1 remains open. |
| H3 invocation/result matrix | Explicitly classified in v0.2 as a report-side proposed amendment, not a pinned source requirement. | Not a two-field normative schema in the inspected H1/H3 sources. | Proposal may use distinct state/measurement semantics, but that does not retroactively make the v0.2 matrix a historical source requirement. |
| Jaccard | Proposed only as an inert/sham-control signal audit; H2 primary outcome remains independent decision quality. | The decomposed H2 primary outcome is task/stakeholder-specific decision quality; no Jaccard primary estimand is specified. | Must remain a bounded control diagnostic, not a replacement H2 primary outcome. |
| `Q_0.90(|D|)` | Present as a **candidate amendment** for within-environment repeatability; expressly `NOT_IDENTIFIED` pending run×case design, incomplete-pair estimator, assumptions, run count, exchangeability window, quantile error, and CI coverage. Table cells in REP-07 and REP-B are corrupted as described in §2.1. | Not present in pinned H1/H2/H3/L4 sources. | Not adopted as a source fact; still requires independent derivation/simulation and cannot serve as a validated gate. |

**Absence interpretation:** the exact-string checks were run over the extracted DOCX text, with case-insensitive search for `TOST` and direct search for `Δπ` and `R_gap`. Their absence in this report does not prove those symbols never appeared in any separate, uninspected primary source. The v0.1.1 document itself acknowledges that it does not recover the missing v0.2 equations; this recovered report confirms that it contains no `Δπ` or `R_gap` definition.

## 4. Source and review status

| Component | Updated status |
|---|---|
| Owner-held v0.2 DOCX bytes | `FOUND / SHA256_MATCH` |
| Reviewer-reported DOCX digest | Independently recomputed from the file in Downloads; exact match |
| Upstream account/transfer chain and reviewer identity | `UNKNOWN / NOT_AUTHENTICATED` |
| Original v0.2 Markdown bytes | `NOT_RECOVERED / HISTORICAL_DIGEST_ONLY` |
| 54-page pagination claim | `REPORTED / NOT_VERIFIED` |
| REP-07 / REP-B structural defect | `REPRODUCED` |
| v0.2 normative equation for `Δπ` / `R_gap` | `ABSENT_FROM_THIS_REPORT` |
| TOST numerical margin | `NOT_SPECIFIED` |
| W1 source-recovery subtask | `SATISFIED_FOR_HASH-MATCHED_OWNER-HELD-DOCX` |
| W1 overall | `OPEN / HOLD` — policy definitions, external/task-utility margin rationale, power/precision and independent methodological review remain open. |

## 5. No change to project gate

This source-recovery and crosswalk record is documentation-only. It does not adopt PR #547 v0.1.1, change PR #513 source text, implement a runtime schema, execute tests or experiments, authorize preregistration, alter workflows/rulesets/authority/trust, change `main`, or request a merge.

The programme remains:

`NOT_PREREGISTRATION_READY / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / PB01_HOLD`

`NOT_READY / NO_GO_FOR_IMPLEMENTATION`
