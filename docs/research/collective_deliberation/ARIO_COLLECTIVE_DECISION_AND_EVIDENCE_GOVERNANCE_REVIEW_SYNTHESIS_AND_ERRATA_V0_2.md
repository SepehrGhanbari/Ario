# Ario — Collective Decision and Evidence Governance
## Independent Review Synthesis and Controlled Errata v0.2

**Prepared:** 2026-12-24  
**Project author, architect, and decision owner:** Sepehr Ghanbari  
**Repository:** SepehrGhanbari/Ario  
**PR:** https://github.com/SepehrGhanbari/Ario/pull/572  
**Prior foundation:** ARIO_COLLECTIVE_DECISION_AND_EVIDENCE_GOVERNANCE_RESEARCH_FOUNDATION_V0_2.md  
**Current foundation:** ARIO_COLLECTIVE_DECISION_AND_EVIDENCE_GOVERNANCE_RESEARCH_FOUNDATION_V0_3.md  
**Prior errata:** ARIO_COLLECTIVE_DECISION_AND_EVIDENCE_GOVERNANCE_REVIEW_SYNTHESIS_AND_ERRATA_V0_1.md  
**Pinned base:** 00fbddf289f395a41d219377ffc746f971f6d188  
**Reviewed PR head:** 49efa90a8d9a55a4b9a77d90332f247f5b5eeec9  
**New Foundation v0.3 commit:** aae014846449498a99ba2308caba5e00b28cb575  
**Status:** DOCUMENTATION_ONLY / REVIEW_SYNTHESIS / RESEARCH_ONLY / NOT_PREREGISTERED / NOT_IMPLEMENTED / NOT_VALIDATED / NO_RUNTIME_CHANGE / TRUST_ACTIVATION=NO_GO / PRODUCTION=NO_GO

---

## 1. Purpose and authority

This v0.2 errata record continues the controlled review trail after Foundation v0.2. It consolidates the later Qwen-attributed response and follow-up reviewer reports, distinguishes confirmed source facts from methodological proposals and coverage limitations, and records the corrections incorporated into Foundation v0.3.

This record is not a vote, certification, approval, or substitute for the project owner's decision. Agreement among reviewers is not counted as independent corroboration unless their information paths and dependencies are established. The continued technical review performed by ChatGPT/Ava uses the same review lineage as the preceding review; additional source checks do not make it independent provider-level or human corroboration. Qwen text remains manually relayed and unauthenticated through a Qwen provider API.

Foundation v0.3 is a new versioned review layer. This errata does not rewrite Foundation v0.1, Foundation v0.2, or the historical correspondence records v0.1–v0.11. Future corrections must remain separately visible.

## 2. Review inputs and limits

The synthesis considered:

- Foundation v0.2 at PR head 49efa90a8d9a55a4b9a77d90332f247f5b5eeec9.
- Controlled Errata v0.1 at the same head.
- The Qwen-attributed response supplied by Sepehr, which accepted the earlier EVSI sign correction and agreed that HOLD thresholds/terminal disposition and Stage-C semantics should remain bounded/open.
- A continued source-level inspection of the complete pinned Foundation v0.2 and implementation files at base 00fbddf.
- A further review report that could not retrieve the raw errata URL and saw only a partial Foundation text. Its missing-file and missing-formula claims are treated as coverage/retrieval limits unless confirmed against the complete pinned files.
- CodeRabbit's prior review and unresolved threads from the earlier PR head. No new CodeRabbit review on 49efa90 was present at the time this revision was prepared.

This was a static/documentation and source-inspection review. No tests were run or rerun. No runtime execution, source-code modification, schema change, CI change, branch-protection change, signer/key operation, trust activation, or production action occurred.

## 3. Corrections incorporated into Foundation v0.3

| ID | Finding | v0.3 disposition |
|---|---|---|
| V3-R01 | Ordinary EVSI must not combine information value with result-dependent removal of feasible actions. | Section 21.6 uses the same fixed authorized action set before and after information. Policy/option-set effects are reported separately. |
| V3-R02 | EVSI requires coherent predictive/posterior distributions, one decision perspective/value function, one-shot design, and explicit time/cost treatment. | Section 22.1 states the assumptions and distinguishes sequential/adaptive or population estimands. |
| V3-R03 | Monte Carlo error conditional on one model is not a bound over parameter/model/value/cost uncertainty. | Sections 9.3, 21.6, and 22.1 require component-specific uncertainty reporting and limit dominance claims to the uncertainty actually covered. |
| V3-R04 | A HOLD cap could be bypassed by issuing a new finite measure at expiry or changing identifiers/actors. | Section 22.2 applies one cumulative cap to the same exposure episode and bars successor HOLD chaining after the cap. |
| V3-R05 | “Terminate” ambiguously referred either to ending HOLD or stopping the underlying action. | Sections 21.8 and 22.2 distinguish lift HOLD, modify action, stop action, and a predeclared successor protective measure within the same cap. |
| V3-R06 | HOLD initiation authority and bounded triage ownership/deadline were not explicit enough. | Section 22.2 distinguishes request from activation, requires predeclared authorized roles, and separately bounds triage. The incomplete-warning emergency pause remains unresolved. |
| V3-R07 | Proceeding harms and HOLD harms need symmetric comparison. | Section 22.2 requires a common population, time horizon, outcome definition, alternatives, and uncertainty basis; rights remain hard constraints. |
| V3-R08 | “Reasonable accessibility” appeared as though it were a factual timestamp. | Sections 6.5 and 22.3 use earliest evidenced access time, label retrospective reconstruction, and keep normative discoverability in Axis B. Material uncertain times remain UNKNOWN. |
| V3-R09 | A single Evidence.independence_status value does not identify its comparator. | Sections 3.2 and 22.4 treat the field as an unscoped declaration absent an external comparator; pairwise methods remain future research. |
| V3-R10 | Foundation v0.2 omitted the bounded existing RERE-01 Agent/Workflow and explicit report-only bridge path. | Sections 21.11 and 22.5 map Agent, Workflow, caller-supplied Planner inspection, explicit report-only ledger import, and non-admission boundaries. |
| V3-R11 | Snapshot codecs qualify the earlier persistence description but do not create an append-only audit journal. | Sections 16.2, 21.11, and 22.5 identify source-monitoring and cognitive-memory snapshot codecs and their caller-managed/inactive-recovery limits. |
| V3-R12 | The VERIFIED_EMPIRICAL wording did not say that expected SHA-256 values are optional caller inputs. | Sections 21.11 and 22.5–22.6 state that supplied bytes are hashed, but expected-hash comparison occurs only when expected values are supplied; identical assertion and active-source constraints remain. |
| V3-R13 | The RERE-01 v0.4 note's named base and CI status differ from the PR base. | Sections 21.11 and 22.5 state that the note names base ba4fa6e0… and says CI pending; file presence at 00fbddf is not a CI pass at that commit. |
| V3-R14 | The Foundation provenance table was not navigable to the v0.1–v0.11 records. | Section 17 now links each correspondence record using a relative repository path. |
| V3-R15 | Inherited wording such as “three independent axes,” “Illusion of control,” and the old result-dependent EVSI formulas could be misread as current rules. | The current v0.3 copy updates the old wording/formulas and establishes Sections 21–22 as controlled current interpretation. v0.1 and v0.2 remain preserved. |

## 4. Source facts rechecked at the pinned base

### 4.1 RERE-01 inspection path

The following facts are source-grounded at base 00fbddf:

- implementation/rere_agent_revision.py exposes inspect_revision, reads two caller-pinned snapshots through the bounded regular-file reader, checks recovery and append-prefix consistency, and returns revision_status as VERIFIED_EXTENSION or EXACT_REPLAY for structural comparison while leaving claim truth, freshness, and source authentication UNKNOWN and evidence_authorized_for_real_memory=false.
- implementation/ario_agent.py includes inspect_rere_revision in its bounded allowlist and dispatches it to inspect_revision.
- implementation/ario_workflow.py lists the tool among read-only actions and constrains both paths to the workspace.
- implementation/ario_planner.py accepts the revision inspection only as a caller-supplied payload and compiles it into a Workflow; Planner does not autonomously select it.
- implementation/ARIO_BOUNDED_AGENT_RUNTIME_V1.md documents the bounded comparison, caller pins, no snapshot write, no real-memory admission, and no automatic Planner action.
- implementation/core/ledger_memory_bridge.py includes the tool in NATIVE_INSPECTION_REPORT_TOOLS. The default report-only set is enabled when the bridge creates its own SourceMonitoringGuard; a caller-injected guard with report_only_tools omitted gets an empty default set and needs explicit opt-in. On explicit ingestion of a native Agent STEP_OBSERVED event, the semantic node defaults to RECORDED, but a differing assertion for the same semantic concept can produce CONTESTED. The report remains on the unverified ledger-report path. This does not authenticate the runner, establish truth/independence, or admit evidence.

This is a bounded Agent/Workflow capability plus an explicit report-only import path. It is not merely a disconnected sidecar. It is also not a general belief-revision engine, automatic memory migration, evidence-admission path, trusted audit service, or production authority.

### 4.2 RERE-01 v0.4 and historical test status

The pinned PR base contains the v0.4 note and assessment_history_v1.py. However, the note itself names a different base commit, ba4fa6e0e83d48a340322b439072d1c7cad710d9, and says CI was pending. Its presence at 00fbddf does not establish that those checks passed at 00fbddf. The v0.2 comparator's historical counts remain historical and were not rerun.

### 4.3 Source monitoring and snapshots

At the pinned base:

- record_empirical_observation always computes hashes over caller-supplied execution-lock/stdout bytes, but checks expected_execution_lock_sha256 and expected_stdout_sha256 only when the respective optional values are supplied.
- VERIFIED_EMPIRICAL assignment remains constrained to an allowlisted tool, exit code zero, and the exact canonical tool-exit assertion.
- evaluate_claim_promotion requires an active verified empirical observation with an identical assertion; it does not establish natural-language entailment or source authentication.
- source_monitoring_snapshot.py can encode/decode bounded source-attribution history. Recovered verified labels remain historical and are not active verification authority in the new process.
- memory_snapshot.py can encode/decode bounded cognitive-memory and source-monitoring state using a caller-supplied expected digest. It returns inactive recovery candidates; it is not an append-only audit journal or independent custody mechanism.

### 4.4 Adjacent source-dependence mechanisms added to the current Foundation map

The current Foundation v0.3 source map now also identifies three bounded mechanisms at the same pinned base:

- `implementation/core/audit_engine.py` can raise `EVIDENCE_INFLATION` when multiple evidence records declared `INDEPENDENT` share represented/reached ancestry. This checks declared graph relationships; it does not detect every undeclared copy or establish positive independence.
- `implementation/undeclared_copy_dependence_probe.py` is a synthetic agreement-excess probe. Its signals are explicitly inferred-dependence signals, not evidence, source authentication, or a positive independence finding; its thresholds and synthetic worlds are not calibrated real-world criteria.
- `implementation/source_dependence_diagnostic.py` compares caller-supplied source values against a caller-supplied reference and reports shared discordance. The reference is not authenticated; the output leaves independence, dependence, and claim truth UNKNOWN and performs no automatic status downgrade or evidence admission.

These additions improve source-map completeness but do not close the positive-independence method question in Section 6.

## 5. Coverage limits and rejected overreach

1. **“EVSI equations are absent.”** This is not accepted as a defect. The complete Foundation v0.2 contains both utility and loss expressions in Section 21.6. The report that did not find them had only partial accessible text. The pinned full file is longer and contains the equations. This is a retrieval/coverage limit, not evidence of a missing formula.
2. **Errata file not retrievable through one raw URL.** The file is present at the pinned repository path and was readable through the repository file endpoint. Failure of one raw URL does not establish that the file is absent or that its corrections were not made.
3. **Automatic Stage-C to Axis-A aggregation.** This suggestion is not adopted. Stage C is challenge/triage vocabulary and Axis A is a separate, versioned epistemic assessment. Automatic aggregation would erase the separation in Section 21.3. Without a separate preregistered aggregation study, retain the distinction and UNKNOWN.
4. **Satisficing versus marginal VOI precedence.** This remains openly unresolved under Section 21.7. No universal precedence is introduced.
5. **Proportionate discoverability.** This remains a normative research question. The revision separates observed/reconstructed access facts from the normative assessment; it does not invent a universal effort score.
6. **Emergency incomplete-warning HOLD.** This remains unresolved. A high-severity but structurally incomplete warning does not automatically activate HOLD.
7. **Review lineage.** The follow-up technical review was written through the same ChatGPT/Ava review path as the prior review. It contains fresh source-level checks but is not independent corroboration. Manually relayed Qwen and other reviewer text is attributed as supplied, not authenticated.

## 6. Matters deliberately left unresolved

- The numerical cumulative HOLD maximum and a compatible fallback when no competent authority is available.
- Whether an urgent incomplete warning may ever justify a narrowly bounded protective pause.
- The normative threshold, burden of proof, and review adjudication for proportionate inquiry.
- How to measure pairwise source/model dependence when upstream data and model paths are inaccessible.
- Precedence between satisficing and positive marginal VOI.
- Appeal adjudication when no independent adjudicator was named in advance.
- Rights, consent, affected-party representation, and legal authority for decisions outside repository project governance.

## 7. Version and archive boundary

### 7.1 Preserved archive-rendering issue

The historical v0.10 correspondence file `ARIO_LAYERED_STOPPING_RULE_AND_INTEGRATED_STRESS_TEST_QWEN_FOLLOWUP_V0_10.md` retains an unclosed YAML code fence beginning at line 536. This is a Markdown-rendering defect in the preserved archive, not an active stopping rule. The file remains unchanged to preserve the original record. Readers should use the current Foundation v0.3 interpretation and this notice rather than treating the subsequent archived prose as YAML. Any corrected reader-friendly rendering must be a separate, visibly versioned companion; the historical file must not be silently rewritten.

- Foundation v0.1 remains historical and unchanged.
- Foundation v0.2 remains an unchanged prior controlled draft.
- Correspondence records v0.1–v0.11 remain historical and unchanged.
- Foundation v0.3 is a new current review layer; it does not rewrite earlier documents.
- This errata v0.2 supplements errata v0.1; it does not delete or replace its historical review findings.
- Relative links added to Foundation v0.3 improve navigation without altering correspondence files.

The original follow-up added two Markdown documents, taking the PR from fourteen to sixteen changed files. This corrective update modifies only the existing Foundation v0.3 and Errata v0.2 documents and adds no file paths. The static review itself did not run tests. Separately, before this corrective update, GitHub Actions completed code-regression, restore/manifest, and synthetic self-audit workflows successfully on PR head `c7813d9`; those runs do not validate the conceptual research framework, and any CI result for the new documentation head must be checked independently. No implementation, schemas, runtime, memory behavior, evidence admission, identity, calibration, HOLD controller, authority mechanism, key/signer, trust root, ruleset, branch protection, Genesis, trust activation, or production system changed.

## 8. Review conclusion

Foundation v0.3 is a stronger documentation baseline because it no longer treats result-dependent action-set effects as ordinary EVSI, prevents HOLD renewal by relabeling the same exposure, records bounded RERE-01 Agent/Workflow and report-only bridge facts, and distinguishes snapshot recovery from durable audit.

It remains DRAFT / FOR REVIEW / RESEARCH_ONLY / NOT_PREREGISTERED / NOT_IMPLEMENTED / NOT_VALIDATED. It is not a standard, preregistration, execution authorization, runtime specification, trust activation, or production approval. PR #572 must remain Draft / Open / Unmerged unless Sepehr separately decides otherwise.

## 9. Pinned source references

- https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/rere_agent_revision.py
- https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ario_agent.py
- https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ario_workflow.py
- https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ario_planner.py
- https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ARIO_BOUNDED_AGENT_RUNTIME_V1.md
- https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/core/ledger_memory_bridge.py
- https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/core/source_monitoring.py
- https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/core/source_monitoring_snapshot.py
- https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/core/memory_snapshot.py
- https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/research/rere01/assessment_history_v1.py
- https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/research/rere01/RERE_01_V04_RECOVERABLE_HISTORY.md
