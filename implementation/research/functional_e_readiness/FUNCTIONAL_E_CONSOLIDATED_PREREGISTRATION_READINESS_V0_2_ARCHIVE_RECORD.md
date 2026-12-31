# Functional E — v0.2 Preregistration-Readiness Archive Record

**Record date:** 2026-12-14  
**Record type:** Conversation-derived repository archive / handoff summary  
**Disposition:** `NOT_READY / NOT_PREREGISTRATION_READY / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / PB01_HOLD / NO_GO_FOR_IMPLEMENTATION`

> **Archival limitation:** The original v0.2 Markdown and DOCX deliverables from the prior handoff were not available in the active workspace when this repository record was prepared. This document preserves the principal findings and decisions from the retained handoff summary. It is **not byte-identical to the original v0.2 report**, is not a substitute for its full parameter register, and must not be represented as a verbatim restoration.

## 1. Decision

Functional E remains a research design. The reviewed designs can still produce a confirmatory-looking pass while the stated estimand is false, conditional on a selected subset, or unidentified. The remaining work is substantive: close identification, independence, admission, chronology, missingness, and adversarial false-pass paths before freezing any confirmatory experiment.

The review does not establish claim truth, successful identification, implementation conformance, or preregistration readiness. No experiment or runtime test is claimed. No runtime schema, implementation, workflow, authority, trust, production, or `main` state was changed by the v0.2 review summarized here.

## 2. Exact source and baseline identities

Three Git identities must remain distinct:

| Role | SHA | Meaning |
|---|---|---|
| PR #513 base / merge base | `57f1674d790ff21e6d6923409573217739deb5b1` | Common ancestor for the research branch comparison. |
| PR #513 research head | `0832f14c1a9628cdb28fb996812b4a5d94c4a773` | Snapshot from which the pinned research texts were read. |
| Runtime `main` HEAD, rechecked 2026-12-14 | `00fbddf289f395a41d219377ffc746f971f6d188` | Runtime/main baseline; not interchangeable with the research head. |

Recorded comparison: `57f1674d...` to runtime `main` was 141 ahead / 0 behind. The research head and runtime `main` had diverged: research head 113 ahead / 141 behind, with `57f1674d...` as merge base.

Pinned blobs at PR #513 head:

| Document | Path | Blob SHA |
|---|---|---|
| H1 state/evidence contract | `implementation/research/ARIO_FUNCTIONAL_E_H1_STATE_EVIDENCE_CONTRACT_V0_1.md` | `6ce06181c0e1082b9e932c3afb6acb54c7d10624` |
| H1–H3 decomposition | `implementation/research/ARIO_FUNCTIONAL_E_DECOMPOSED_HYPOTHESES_V0_1.md` | `e0861659475a13c8c3e99c0fbabc92610c58721f` |
| L4 emergence discriminator | `implementation/research/ARIO_FUNCTIONAL_AFFECT_EMERGENCE_DISCRIMINATION_V0_1.md` | `14407efc6629d3bb67b38d2a6875ee3ae56e45d5` |
| Consolidation master | `Resources/ARIO_COGNITIVE_CONSOLIDATION/CONSOLIDATION_MASTER_EN_FA.md` | `b8d5794b80d598b57ec3b96788417c92ad91178b` |

H1–H3 are research-design material, not an accepted runtime schema or implemented runtime integration.

## 3. Review provenance and attribution

The critique attributed by the owner to Grok was reported as reading H1 §§1–14, H1–H3 decomposition §§1–10, and L4 §§1–11 at PR head `0832f14...`; no experiments were reported. Its status is `USER_ATTRIBUTED / PROVENANCE_NOT_INDEPENDENTLY_VERIFIED`. Model/product version, original prompt and hash, execution environment, tool access, and independent custody of reads were not authenticated. Treat it as useful adversarial input, not independent human peer review or execution evidence.

GitHub comment rounds 33–44 were found under the owner account `SepehrGhanbari`. Account attribution does not prove the underlying authoring model or independent authorship; these comments are not 12 independent reviewers or independent human approvals.

Still missing: an independent statistician/methodologist, an independent H1 implementer or separately authored reference implementation, and independent source/admission adjudicators with expected-output custody.

## 4. Cross-cutting adjudications

- H1 implementation agreement is necessary but insufficient. Expected outputs must be independently adjudicated and blinded to candidate outputs; shared fixture generators or pseudocode can create correlated agreement and false conformance.
- Jaccard leakage/overlap, an H3 two-dimensional invocation/result matrix, and Q90 repeatability were not normative requirements in the pinned source. They remain `PROPOSED_AMENDMENT / NOT_IDENTIFIED`, not stabilized gates.
- “No critical contradiction” is not an operational gate until criticality and no-waiver consequences are defined. Use `CRITICAL / HIGH / LOW`; a CRITICAL finding cannot be silently waived.
- ADM is eligibility, not truth. Digest equality is not authenticity or source independence. A receipt is not correctness. Keep `UNKNOWN` where evidence or identification is absent.

## 5. H1 — state/evidence projector

Principal false-pass paths and required closure:

1. **Admission versus projection:** a correct projector can faithfully apply a false ADM record. Admission needs an independent audit and oracle.
2. **Shared ancestry:** repeated sources with a common upstream dependency are not independent corroboration. Unknown dependency coverage stays `UNKNOWN`.
3. **Context leakage:** a parser may use rejected neighboring text to interpret an admitted segment. Add fixtures proving that non-admitted context cannot influence projection.
4. **Backdated forecasts:** self-declared earlier timestamps can make post-outcome forecasts look prospective. Until trusted capture chronology and clock assumptions exist, forecast-discrepancy claims remain unresolved.
5. **Revocation closure:** rubric, CA, option, and policy inputs may be hidden dependencies. Recompute every dependent field; do not assume unlisted edges are absent.
6. **Concurrency and partial order:** an ordered harness may avoid simultaneous or incomparable events. Add true concurrency/partial-order fixtures; arrival order is not event order.
7. **Receipt replay:** an internally consistent receipt can accompany edited stored state. Independently replay from parent state and named inputs, then compare recomputed state, stored bytes, and receipt result digest.

A separate projector does not independently re-infer admission or causality; it remains bounded by supplied ADM/CA records.

## 6. H2 — decision-quality experiment

The primary outcome remains independently scored, stakeholder- and task-specific **decision quality**. Raw proposal change is secondary. Jaccard is not the primary outcome and may only be considered as a sham/inert-control diagnostic after its meaning is frozen.

Unresolved safeguards:

- A sham that matches format, length, and status may still leak oracle/template information. Test its semantic inertness.
- Truncation and position effects may remove case facts or a control marker; audit the retained content in each arm.
- Incommensurable stakeholders must not be collapsed into one scalar A*; report separate outcomes or restrict the estimand to commensurable cases.
- Complete-pair analysis under outcome-related missingness is not automatically a population estimand. Equal marginal failure rates do not solve MNAR selection.
- A hand-built discriminating suite supports only a finite-suite conditional claim, not deployment-population effectiveness.
- A near-zero paired delta can hide high absolute failure in both arms; set a per-arm absolute operational cap.
- Bootstrap coverage with few task-family clusters is uncertain; simulate the actual planned cluster structure instead of importing a universal threshold.

## 7. H3 — inquiry and evidence generation

Freeze the target claim/field before assignment as a deterministic function only of pretreatment inputs; selecting it using treatment-model inquiry output creates post-treatment selection bias.

- Separate ADM code is not enough: independence must cover information ancestry, tools, credentials, prompts, and custody. Reject treatment-generated evidence from an independent admission path.
- Log expiry, rubric changes, and concurrent ADM triggers so they are not misattributed to inquiry treatment.
- If observation probability is zero, IPW weights are undefined/infinite. Hold or prospectively change the estimand/population; do not silently trim.
- Randomization can identify a total effect on a fully observed, predeclared composite under assumptions; it does not by itself identify natural/path-specific mediation.
- Direct replay does not alone solve treatment-induced mediator–outcome confounding.
- `NOT_RUN` and `NOT_EVALUABLE` are observed process outcomes/non-successes and remain in the ITT denominator. Missing receipts are missing outcomes and need an explicit estimator/sensitivity treatment.

## 8. Repeatability

A frozen provider/API snapshot supports only within-snapshot repeatability, not repeatability after a later snapshot. Run-by-case treatment heterogeneity can be misattributed by an additive variance model; with one pair per run×case, all components may not be separately identifiable. Add replication or label the result as composite variance. Heavy tails, skew, boundary effects, and nonstationarity can defeat Gaussian-bootstrap coverage; simulate the actual design. Logging missing pair IDs does not cure latent-effect-dependent missingness: use a justified MAR/positivity estimator plus MNAR tipping bounds, or report `NOT_IDENTIFIED`. Q90 remains a proposed amendment, not a source requirement.

## 9. L4 — emergence discrimination

- Map candidate patterns to source, prompts, and policy before outcomes; a metric that rewards a programmed inquiry→E→Planner loop is not evidence of emergence.
- A scripted positive control must fail the emergence discriminator.
- Monolithic prompt deletion is not constituent-preserving ablation. Use separable modules and logged I/O boundaries; prompt ablation alone is insufficient.
- Freeze optimization budget, model class, human-edit parity, and resource ledger.
- Audit cache, tool, retrieval, freshness, expiry, and other intervention side channels.
- E4-C recurrence versus matched non-recurrence on a predeclared scale is primary; a factorial interaction is secondary and cannot alone pass L4.
- Same-generator or pretrained holdouts are not independent structural holdouts. Require independent generation/custody, defined structural distance, and pretraining-overlap audit.

L4 is optional and cannot elevate H1–H3 results into claims about emergence, sentience, or consciousness.

## 10. Minimum readiness work and handoff

Before reconsidering preregistration readiness:

1. Close critical specification and identification blockers across H1, H2, H3, repeatability, and L4 with versioned normative text.
2. Freeze estimands, units, outcomes/scoring, population, exclusions, missing-data strategy, positivity, multiplicity, and sensitivity analyses before outcome access.
3. Establish independent expected-output and source/admission adjudication custody; blind adjudicators where required.
4. Obtain independent statistician/methodologist review of estimands, assumptions, missingness, clustering, and operating characteristics under the actual design.
5. Obtain an independent H1 reference/implementation route with separate provenance and no candidate-derived oracle.
6. Validate source/dependency closure, chronology, revocation, concurrency, and replay boundaries.
7. Derive thresholds from defensible operating-characteristic analysis; do not invent arbitrary numeric cutoffs.
8. Keep H1/H2/H3/repeatability/L4 claim ceilings separate; no component pass substitutes for another's missing evidence.

**Qwen handoff:** formally audit the full pinned sources against the v0.2 decisions; classify each point as source error, accepted, qualified, rejected, or unresolved; identify only material residual false-pass paths, not stylistic preferences.

**Grok follow-up (optional):** search only for new/residual false-pass paths. Record prompt, model/product version, tool access, source SHAs, date, and output bytes where possible; otherwise retain the provenance limitation above.

## 11. Repository status and explicit non-claims

At the time checked, PR #513 was `OPEN / DRAFT / NOT MERGED`, head `integration/cognitive-consolidation-20261205` at `0832f14...`, base `main` at recorded base SHA `57f1674...`. Runtime `main` was `00fbddf...`. This record belongs on a separate research branch; it is not a request to merge PR #513 or change `main`.

No result here proves Functional E, consciousness, sentience, welfare, identity continuity, or ontology. Preserve: Memory ≠ Truth; ADM eligibility ≠ truth; digest equality ≠ authenticity/independence; receipt ≠ correctness; Self-model ≠ Self; Presence ≠ ontology proof; Revision ≠ Erasure. “Poetry is free; factual claims are not.” Prefer `EVIDENCED`/`AUDITABLE` over unqualified `PROVED`/`VERIFIED`.

## 12. Historical checksums of prior deliverables

The previous handoff recorded these digests for the original v0.2 files. They were not revalidated here and are **not** checksums for this reconstructed archive record:

- Original Markdown: `c979c41c68580884d694170de2c6f0f8ee2fa47a5cf07737e11c23c51ece03af`
- Original DOCX: `04368c048e216ac6396246b97b600d8a4cefb48d881153a819bca4b6d7d6e0ec`

**End of archive record.**