# Ario — Collective Decision and Evidence Governance
## Independent Review Synthesis and Controlled Errata v0.1

**Prepared:** 2026-12-24  
**Project author, architect, and decision owner:** Sepehr Ghanbari  
**Repository:** SepehrGhanbari/Ario  
**PR:** [#572](https://github.com/SepehrGhanbari/Ario/pull/572)  
**Reviewed foundation:** [Research Foundation v0.1](https://github.com/SepehrGhanbari/Ario/blob/99118c4e74351b5be85b85752a355d7c4203fdfa/docs/research/collective_deliberation/ARIO_COLLECTIVE_DECISION_AND_EVIDENCE_GOVERNANCE_RESEARCH_FOUNDATION_V0_1.md)  
**Base:** 00fbddf289f395a41d219377ffc746f971f6d188  
**Reviewed PR head:** 99118c4e74351b5be85b85752a355d7c4203fdfa  
**Status:** DOCUMENTATION_ONLY / REVIEW_SYNTHESIS / RESEARCH_ONLY / NOT_PREREGISTERED / NOT_IMPLEMENTED / NOT_VALIDATED / NO_RUNTIME_CHANGE / TRUST_ACTIVATION=NO_GO / PRODUCTION=NO_GO

---

## 1. Purpose and authority

This record consolidates reviewer observations supplied during review of PR #572. It distinguishes source-verifiable defects, methodological gaps, proposed corrections, and questions intentionally left open.

It is not a vote, certification, approval, or substitute for the project owner's decision. Agreement among reviewers is not counted as independent corroboration unless their information paths and dependencies are established. The identity or authenticity of manually relayed reviewer text is not inferred where it is unavailable.

This errata record does not rewrite the historical correspondence records v0.1–v0.11. It records how later review changes the current research interpretation. Foundation v0.2 is a controlled revision/navigation layer; Foundation v0.1 remains available as the prior version.

## 2. Review inputs and limits

The synthesis considered:

- The complete Foundation v0.1 at PR head 99118c4e74351b5be85b85752a355d7c4203fdfa.
- The twelve files listed by GitHub under PR #572 at that head: eleven correspondence/archive records and one Foundation v0.1.
- The CodeRabbit review and its five unresolved inline threads, including the EVSI formula, false-HOLD metric, prospective-memory journal digest, YAML fence, and Spiekermann DOI:
  - [CodeRabbit PR review summary](https://github.com/SepehrGhanbari/Ario/pull/572#issuecomment-8010667448)
  - [EVSI formula thread](https://github.com/SepehrGhanbari/Ario/pull/572#discussion_r5039185002)
  - [False-HOLD metric thread](https://github.com/SepehrGhanbari/Ario/pull/572#discussion_r5039184984)
  - [Prospective Memory digest thread](https://github.com/SepehrGhanbari/Ario/pull/572#discussion_r5039185012)
  - [YAML fence thread](https://github.com/SepehrGhanbari/Ario/pull/572#discussion_r5039184994)
  - [Spiekermann DOI thread](https://github.com/SepehrGhanbari/Ario/pull/572#discussion_r5039184973)
- The project-owner-submitted review comment on PR #572.
- Additional review reports relayed in the conversation. They are treated as review inputs; their model identity, independent origin, and complete provenance are not assumed.
- Pinned implementation sources at base 00fbddf289f395a41d219377ffc746f971f6d188, including schema, source monitoring, prospective memory, RERE-01 v0.2, and later RERE-01 research artifacts present in that repository snapshot.

This was a static/documentation review. No tests were run or rerun. No runtime, implementation, trust, key, signer, ruleset, or production behavior was changed.

## 3. Confirmed findings and disposition

| ID | Finding | Disposition |
|---|---|---|
| R01 | v0.9 allows U to mean either utility or loss while using a maximization formula. | Accepted. Clarify utility maximization and add a separate loss-minimization formula. |
| R02 | Research independence labels are not crosswalked to the existing schema enum. | Accepted. Add a non-equivalence crosswalk; fixture-only independence never maps to runtime INDEPENDENT. |
| R03 | Axis C combines objective-relative evaluation, observation status, and unknown causation. | Accepted. Split observation, objective-relative evaluation, observation status, and causal attribution. |
| R04 | Stage C does not say whether its labels are triage triggers or final epistemic outcomes. | Accepted. Scope Stage C to challenge/triage; require a separately versioned Axis-A assessment. |
| R05 | EVSI bounds, interval comparisons, ENBS scale, and model assumptions are under-specified. | Accepted as a methodological limitation; require an explicit estimand, perspective, population, horizon, utility/loss, action set, predictive model, and bound type. |
| R06 | Probabilistic VOI and deep Knightian/model-set uncertainty are mixed. | Accepted. Expected-value VOI is undefined where no defensible probability model and value function are adopted. |
| R07 | Satisficing, information value, overlap handling, and meta-reasoning stopping lack precedence. | Partially accepted. No universal precedence is invented; mark it unresolved and require an external predeclared meta-reasoning budget in any future protocol. |
| R08 | HOLD lacks a complete authority, expiry, extension-cap, and terminal-disposition contract. | Accepted as an unresolved governance defect. Clarify DISSENT, HOLD_REQUESTED, HOLD_ACTIVE, and VETO. |
| R09 | HOLD criteria can miss cumulative/subgroup harm and high-severity but incomplete warnings. | Accepted as an open design tension. Add bounded triage without equating triage with authentication or automatic HOLD authority. |
| R10 | Proportionately discoverable information is not yet a reproducible ex-ante review standard. | Accepted as unresolved. Require time-bounded reconstruction and dimension-level reasons; prohibit a single effort score from determining the verdict. |
| R11 | The RERE-01 source boundary is too narrow if read as the complete repository snapshot. | Accepted with qualification. Keep v0.2 historical figures, but identify later v0.3/v0.4 artifacts present at the pinned base. |
| R12 | VERIFIED_EMPIRICAL and HOLD_* code tokens may be over-read as broader research concepts. | Accepted. Describe VERIFIED_EMPIRICAL narrowly as a tool-exit predicate over self-reported bytes, not proposition truth or source authentication; error-name strings are not procedural HOLD. |
| R13 | Prospective Memory digest wording implies broader file integrity than the code provides. | Accepted. SHA-256 covers canonical intention records, not the full journal envelope or file bytes; it is not a signature. |
| R14 | v0.7 false-HOLD metric treats dependent-only evidence as false by definition. | Accepted. Score against the declared HOLD threshold; track source dependence separately. |
| R15 | v0.10 YAML fence is not closed. | Accepted as an archive formatting erratum; historical file is not silently rewritten. |
| R16 | Spiekermann DOI is incorrect. | Accepted. Correct DOI: 10.1017/S0266267121000043; journal issue is 2022, online publication was in 2021. |
| R17 | Foundation cites the PROV-O Proposed Recommendation rather than the final Recommendation. | Accepted. Use the W3C Recommendation dated 30 April 2013. |
| R18 | Qwen manual relay needs an explicit fidelity boundary. | Accepted. Distinguish verbatim preserved messages from summaries or reconstructed wording. |
| R19 | Shared model error, minority protection, appeal, and calibration procedures are not operationalized. | Retained as research questions. No vote weights, calibrated privileges, or model-independence claims are introduced. |
| R20 | Real lock-in and sunk-cost bias, and monitoring failure and illusion of control, are conflated. | Accepted. Distinguish structural exit costs from sunk-cost bias; rename the monitoring/stop-authority failure mode. |

## 4. Corrections to reviewer overreach or incomplete coverage

1. **PR file count:** A report described PR #572 as adding only the Foundation. GitHub's changed-file listing at the pinned head showed twelve Markdown files: eleven correspondence records plus Foundation v0.1. The one-file description is not accepted.
2. **Historical RERE-01 counts:** The v0.2 research note contains the cited historical figures (19/19 synthetic controls and 5 PASS / 7 FAIL / 3 NOT_IMPLEMENTED for its broader real-candidate framing). The defect is not that the historical note is necessarily false; it is that Foundation §16.4 did not sufficiently contextualize later RERE-01 artifacts present at the pinned base.
3. **Later RERE-01 artifacts:** The pinned base includes RERE_01_V04_RECOVERABLE_HISTORY.md, RERE_01_V03_POSTHOC_EXPERIMENT.json, RERE_01_V03_RESEARCH_NOTE_FA.md, and assessment_history_v1.py. The v0.4 note documents bounded post-hoc corrections and an isolated sidecar, not a generalized engine or real-memory admission path. Do not cite an English v0.3 note that is not present.
4. **Partial-page review:** A report that could not retrieve all of §11 is limited to its visible range. It cannot establish that the unseen section is absent.
5. **Severity labels:** Different reviewers assigned different severities to overlapping issues. Severity differences are not resolved by majority count. The v0.2 foundation records substance and disposition rather than averaging reviewer labels.
6. **EVSI characterization:** The v0.9 formula is a conventional maximization-form EVSI if U is utility to maximize. The documented defect is that the record also permits U to mean a loss without changing the optimization operator and sign.
7. **Independence:** Schema enum INDEPENDENT is a representable declaration, not proof or automatic runtime verification.

## 5. Controlled archive errata

The original v0.1–v0.11 records remain historical and unchanged by this record. These corrections may be applied only through separately visible, explicitly authorized revisions:

- **v0.5:** Clarify that the prospective-memory journal digest covers the canonical JSON serialization of the intentions array, not all envelope fields or exact file bytes. It is not a signature.
- **v0.7:** Remove dependent-only from the false-HOLD numerator as an automatic condition. Evaluate whether the HOLD met its declared materiality/plausibility/consequence threshold; report dependence separately.
- **v0.9:** Clarify utility-maximization versus loss-minimization EVSI. State estimand, action set, predictive distribution, perspective, affected population, horizon, and cost accounting.
- **v0.10:** Close the YAML code fence after the example so following prose and references render as Markdown.
- **v0.11 and Foundation v0.1:** Correct the Spiekermann DOI to 10.1017/S0266267121000043; cite the journal issue as 2022 and optionally note the 2021 online date.
- **Foundation v0.1:** Cite PROV-O at https://www.w3.org/TR/prov-o/, the W3C Recommendation of 30 April 2013.

These archive corrections are recorded here; the historical files have not been silently rewritten.

## 6. Matters deliberately left unresolved

- The normative threshold for proportionate inquiry and who bears the burden of proof.
- Precedence between satisficing and positive marginal EVSI.
- Whether and how a non-probabilistic model set can be challenged for incompleteness.
- The evidence/plausibility threshold for a temporary HOLD when a warning is high-consequence but structurally incomplete.
- Who adjudicates an appeal when no independent adjudicator was designated. No second human Code Owner is created by this document.
- Rights, consent, legal authority, affected-party representation, and conflicts among hard constraints.
- Calibration, error-correlation measurement, common training-data bias, and the limits of model-lineage declarations.
- Protection of good-faith but ultimately incorrect minority warnings from retaliation.
- A prospective way to measure cumulative and subgroup harm across repeated decisions.

## 7. Review conclusion

Foundation v0.1 is retained as a historical first synthesis. Foundation v0.2 adds controlled interpretive corrections and explicitly labels unresolved design tensions. Neither document is a standard, preregistration, implementation specification, runtime authorization, or production approval.

No tests were run as part of this review synthesis. No source code, schema, runtime, security, keys, trust, branch protection, or production system was changed. PR #572 remains Draft / Open / Unmerged.

## 8. Selected pinned source references

- [Core schema at base](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/core/schema.py)
- [Source monitoring at base](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/core/source_monitoring.py)
- [Prospective memory at base](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/core/prospective_memory.py)
- [RERE-01 v0.2 research note at base](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/research/rere01/RERE_01_V02_RESEARCH_NOTE.md)
- [RERE-01 v0.3 post-hoc experiment at base](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/research/rere01/RERE_01_V03_POSTHOC_EXPERIMENT.json)
- [RERE-01 v0.4 recoverable-history note at base](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/research/rere01/RERE_01_V04_RECOVERABLE_HISTORY.md)
- [RERE-01 assessment history at base](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/research/rere01/assessment_history_v1.py)

## 9. External reference corrections

- Spiekermann, Kai. “Good reasons for losers: lottery justification and social risk.” Economics & Philosophy 38(1), 108–131 (2022; published online 12 April 2021). DOI: 10.1017/S0266267121000043. [Publisher record](https://www.cambridge.org/core/journals/economics-and-philosophy/article/good-reasons-for-losers-lottery-justification-and-social-risk/32BA61DF3384546EFFD56AF864D36C29)
- W3C. PROV-O: The PROV Ontology. W3C Recommendation, 30 April 2013. [Final Recommendation](https://www.w3.org/TR/prov-o/). The 12 March 2013 page is a Proposed Recommendation, not the final publication.
