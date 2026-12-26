# Functional E v0.2 — Residual False-Pass and Gate-Consistency Audit

**Record date:** 2026-12-14  
**Record type:** Supplemental adversarial review adjudication  
**Target artifact:** Functional_E_Consolidated_Preregistration_Readiness_Report_v0_2.docx  
**Reviewer-reported SHA-256:** 04368c048e216ac6396246b97b600d8a4cefb48d881153a819bca4b6d7d6e0ec  
**Review provenance:** USER_SUPPLIED_REVIEW / REVIEWER_IDENTITY_AND_EXECUTION_PROVENANCE_NOT_AUTHENTICATED  
**Disposition:** NOT_READY / NOT_PREREGISTRATION_READY / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / PB01_HOLD / NO_GO_FOR_IMPLEMENTATION

> **Scope and provenance.** This record adjudicates residual findings R1–R10 and supplementary G1/H2 points supplied on 2026-12-14. The review identifies its target DOCX by the SHA-256 above. The original DOCX bytes were not available to this repository operation, so the digest is recorded as reviewer-reported and was not independently recomputed. Reviewer identity, model/product, prompt, execution environment, tool access, and independent custody are not authenticated. The findings are substantive adversarial input, not independent human approval or experiment evidence.

## 1. Executive adjudication

The supplied review is materially correct: v0.2 sometimes adjudicates a counterexample in an appendix while the operative section or pass-conferring gate still permits it. This creates false-pass paths between the stated claim, the frozen protocol, and the acceptance state machine.

| Finding | Adjudication | Required consequence |
|---|---|---|
| R1 — H3 body/appendix conflict | ACCEPTED | Rewrite H3 as a defined ITT total-effect composite or retain NOT_IDENTIFIED; Appendix C must govern conflicting v0.2 body text. |
| R2 — G2/G3 circularity | ACCEPTED | G2 freezes specification, independent labels, and fixtures; implementation agreement moves to G3, after authorization. |
| R3 — receipt replay missing from G3 | ACCEPTED | G3 requires actual replay from parent semantic bytes and named inputs, with equality against stored state and receipt result digest. |
| R4 — “admission quality evaluated” can pass unresolved | ACCEPTED | An unresolved frozen false-admission control blocks G2/G3; evaluation alone is not a pass. |
| R5 — NO-GO list narrower than blocker register | ACCEPTED_WITH_SCOPE | In-scope CRITICAL or NOT_IDENTIFIED blockers stop their applicable gate even if omitted from §4.1. Optional out-of-scope modules do not block unrelated claims. |
| R6 — content-equivalent control not operationalized | ACCEPTED | Freeze a field-by-field information map; any mismatch in effective inputs is HOLD. |
| R7 — free text remains an instruction channel | ACCEPTED | Define semantic/control-plane boundaries for strings; prohibit hidden action imperatives; test H1 and H2 pathways. |
| R8 — owner is severity oracle | ACCEPTED | Non-author independent confirmation is required for severity labels that trigger no-waiver; otherwise G1 remains HOLD. |
| R9 — stakeholder vector can become one study-level pass | ACCEPTED | The reportable claim and success rule must cover every predeclared stakeholder contrast; subset pass is not an H2 pass. |
| R10 — REP-07 / REP-B table corruption | ACCEPTED_AS_REPORTED / NOT_REPRODUCED_HERE | Repair source syntax and inspect rendered output; Q90 remains NOT_IDENTIFIED. |

Supplementary G1/H2 findings are also accepted with the qualifications in §§3–4. The overall disposition does not change. No experiment, implementation, or runtime test is claimed.

## 2. Detailed R1–R10 adjudication

### R1 — Appendix C does not control operative v0.2 H3 text

**ACCEPTED.** Appendix C's precedence over v0.1-era wording does not resolve a conflicting v0.2 primary-outcome sentence in §§1.4 and 6.1. A protocol reader could retain a path-specific “obtains admitted evidence and causes revision” interpretation despite H3-11 stating that natural/path-specific mediation is not identified.

**Closure:** Replace the primary sentence in §§1.4 and 6.1 with one identical normative statement: the ITT total effect of randomized assignment on a fully defined composite, if that is the intended estimand. Freeze the components, denominator, observation rule, NOT_RUN / NOT_EVALUABLE handling, missing-receipt estimator, and target/field selection before assignment. State that this composite is not a natural or path-specific mediation effect. If the composite and missing-outcome plan cannot be fully specified, retain NOT_IDENTIFIED. Appendix C must govern conflicts with any v0.2 body text, not only v0.1 leftovers.

A drafting target (not a finalized estimand) is: “The primary estimand is the intention-to-treat total effect of randomized assignment on the prespecified composite outcome, with success defined by the frozen joint criteria for qualifying independently admitted evidence and the corresponding predesignated field-specific E projection; this estimand is not a path-specific mediation effect.” Units, eligibility, scoring, denominator, missingness, and causal assumptions remain to be specified.

### R2 — G2 cannot require implementation agreement before G3 authorization

**ACCEPTED.** Requiring implementation agreement in G2 while G2 only authorizes later isolated implementation review makes G2 depend on evidence not yet authorized to exist.

**Closure:** G2 passes only when the normative H1 schema/rules, independently adjudicated expected labels (frozen before candidate outputs), and mandatory fixture list are frozen. A plan to use two implementers is not agreement. G3, after explicit authorization, runs two genuinely separate implementations against those frozen inputs and labels. Both must agree with the independent labels; agreement with each other alone is insufficient.

### R3 — G3 does not operationalize H1-G receipt replay

**ACCEPTED.** Listing a stored-state/receipt fixture in G2 does not prove that G3 tests the required replay predicate. “Digest/receipt validation” can still accept a self-consistent receipt after stored state bytes have been edited.

**Closure:** G3 independently re-executes the transition from exact parent semantic-state bytes and exact named/content-pinned inputs; requires the recomputed state to equal stored state under the frozen canonicalization profile; and requires the receipt result digest to equal the independently recomputed result digest. Any unexplained mismatch is G3 failure / HOLD. A matching receipt hash is not a substitute for replay.

### R4 — “Admission quality is evaluated” is not a pass criterion

**ACCEPTED.** A false-admission fixture can be marked evaluated even when the external ADM admits fabricated evidence and the projector faithfully follows that incorrect label. This supports only the narrow claim that the projector follows its supplied ADM, not that admission quality has passed.

**Closure:** Every frozen false-admission control needs an independently adjudicated expected result. G2 cannot pass while a required false-admission label is unresolved. G3 cannot pass if an implementation accepts a fixture independently determined to be false-admitted. EVALUATED, TESTED, and PASS are distinct states. An unresolved or failed mandatory control yields HOLD / INDETERMINATE. The projector need not repair ADM; the admission subclaim needs its own independently validated gate.

### R5 — §4.1 NO-GO list is narrower than the blocker register

**ACCEPTED_WITH_SCOPE.** A blocker cannot be bypassed merely because its identifier is absent from the narrative halt list. Assignment integrity, carryover, admission, and H3 identification failures cannot be downgraded by narrowing to a finite suite or calling a contrast conditional.

**Closure:** Every unresolved CRITICAL or NOT_IDENTIFIED item affecting an in-scope primary estimand or required dependency blocks the applicable gate, whether or not §4.1 repeats its identifier. Map each blocker to claim and gate.

**Scope qualification:** Optional, unclaimed L4 must not automatically block a separately scoped H1–H3 study. A statistical parameter explicitly assigned to G4 is not automatically a G1 critical contradiction if G1 does not depend on its numeric resolution; it still blocks G4/G5 until frozen. If its absence already makes the current primary estimand unidentified, it cannot be deferred by relabelling it as statistical.

### R6 — CONTENT_EQUIVALENT_CONTEXT is not a checkable information map

**ACCEPTED.** A prose dump of point values is not equivalent to E data that also carries separate uncertainty components, validity, incomparability, and basis references. Truncation and position matching do not make information sets equal. An E_ON advantage can reflect extra/better-structured information rather than representation.

**Closure:** Freeze a per-case map covering field identity/value/status/scope/horizon/stakeholder; typed uncertainty components and units; validity/expiry/as-of time; incomparability; basis/evidence refs and admission status; missingness/conflict/UNKNOWN; provenance/dependencies; and interpretation-changing qualifiers. Validate the effective model input for every case. Freeze before assignment. Any decision-relevant mismatch is HOLD; do not infer equivalence from the arm name.

### R7 — Free text in the E envelope can act as an instruction channel

**ACCEPTED.** revision_reason and other unconstrained strings may direct Planner behaviour even when structured fields are non-informative and a receipt says authority: NONE. A reference projector copying a sentence does not prove downstream consumers treat it as inert metadata. H2 is also confounded if E_ON includes envelope text that the control arm omits.

**Closure:** Inventory every string field and classify it as semantic content, descriptive explanation, display-only, or control-plane input. Free text must not authorize/direct actions not licensed by typed fields and separately authorized policy. Treat source-authored text as untrusted data, not instructions; prefer constrained reason codes for machine decisions. Add H1 tests where structured fields are inert but revision_reason contains an imperative. For H2, strip/neutralize such strings in both arms or include them in the content-equivalence map and add a string-channel control. authority: NONE in the receipt does not alone prove downstream consumers ignore embedded imperatives.

### R8 — Owner-only severity assignment is not an independent no-waiver control

**ACCEPTED.** A no-waiver rule keyed to CRITICAL is not independent if the contract/report author alone decides whether the triggering issue receives that label.

**Closure:** Define objective severity criteria in advance (including false-pass, invalid-estimand, assignment-integrity, authority-boundary, and identification failures). A reviewer who did not author the contract or readiness report must confirm severity where it triggers no-waiver. The owner may reconcile scope and record a response but cannot be the sole severity oracle. Without qualifying independent review, severity is UNCONFIRMED and the relevant G1 gate remains HOLD.

### R9 — Stakeholder vector cannot be selectively summarized as one H2 pass

**ACCEPTED.** Separate stakeholder scores avoid a misleading scalar average but do not define the study-level success rule. One stakeholder improving while another worsens cannot be called an unqualified H2 pass merely because no scalar union was computed.

**Closure:** Enumerate every predeclared stakeholder/task contrast in the reportable claim and freeze the study-level success rule. A selected-subset pass is not a pass for the full study. Keep non-commensurable outcomes as a vector. Mixed directions are MIXED / NOT_PASSED unless a justified trade-off rule is prospectively specified. Any hierarchical or primary-subset claim must be declared before outcome access and cannot be described as a pass for the broader vector.

### R10 — REP-07 / REP-B table syntax is reported as corrupted

**ACCEPTED_AS_REPORTED / NOT_REPRODUCED_HERE.** The review reports that literal pipe characters in Q_0.90(|D|) split the Markdown table row, leaving REP-07 and REP-B incomplete in the extracted v0.2 table. This is a plausible Markdown parsing defect, but the original DOCX/source was unavailable for direct reproduction during this operation.

**Closure:** Escape literal pipes or rewrite the expression; retain rationale and required closure in one cell; render the source and inspect the affected rows. This is a documentation repair only. Q90 remains PROPOSED_AMENDMENT / NOT_IDENTIFIED unless separately specified and justified.

## 3. G1 clarification — two review classes

The title “Independent Specification Challenge” overstates what can be inferred from AI-assisted reviews whose provenance is unauthenticated. Split G1 evidence into:

- **G1_AI_ASSISTED_ADVERSARIAL_REVIEW:** model-assisted critique that can surface useful counterexamples. Record model/product, prompt/version, source SHAs, date, and execution/tool details when available. Unknown provenance remains explicitly unknown. This is not independent human review or external approval.
- **G1_INDEPENDENT_EXTERNAL_SPECIFICATION_REVIEW:** documented review by an external reviewer/implementer who did not author the contract or readiness report, with adequate provenance for reviewer independence, scope, source versions, and conclusions. This class is required for independent severity confirmation.

The first class cannot substitute for the second. Multiple AI outputs are not automatically independent of each other.

### Severity versus later-stage parameterization

CRITICAL must not mean “any unresolved parameter.” It applies where an issue creates a plausible false-pass route, invalidates the primary estimand/assignment, defeats a required authority/admission boundary, or permits an unsupported inference across claim ceilings. Parameters explicitly assigned to G4 may remain open at G1 when G1 does not depend on their numeric resolution; they still block G4/G5. If absence of a parameter already makes the primary estimand unidentified, it is not deferrable.

## 4. H2 scoring requirements

The decision-quality primary outcome requires a scoring system distinct from an oracle of possible options or correct facts. Before preregistration, freeze: task/stakeholder-specific rubrics, anchors and units; exact artifact/decision and horizon; scorer independence and blinding; rater roles/count; disagreement/adjudication procedure; handling of invalid responses, refusals, NOT_RUN, NOT_EVALUABLE, and unscorable outputs; reliability checks and rationale; and stakeholder-vector reporting plus study-level success rule.

Oracle correctness, evidence admission, and stakeholder-relevant decision quality are separate claims. A valid option oracle does not by itself establish a valid decision-quality construct.

## 5. Required gate ordering (redesign target, not a pass claim)

| Gate | Required state before pass | Does not establish |
|---|---|---|
| G0 — Source/identity freeze | Exact source versions, baseline roles, scope, and provenance ledger pinned. | Truth, admission correctness, causal identification. |
| G1 — Specification challenge | AI-assisted and independent external reviews separately recorded; severity criteria explicit; in-scope critical contradictions resolved or HOLD. | Implementation conformance or effect. |
| G2 — Normative reference freeze | H1 schema/projection and canonicalization frozen; independent expected labels and fixture list frozen before candidate outputs; required false-admission labels resolved. | Implementation agreement. |
| G3 — Isolated H1 conformance | After authorization, two independent implementations run; each agrees with independent labels; false-admission controls pass; receipt replay is recomputed from parent bytes/pinned inputs; recomputed state equals stored bytes and receipt result digest. | General source truth or deployment safety. |
| G4 — Statistical/design identification | H2/H3/repeatability estimands, allocation, scoring, positivity, missingness, clustering, side-channel/carryover controls, sensitivity and operating characteristics frozen. | Confirmation from unexecuted designs. |
| G5 — Preregistration release gate | All in-scope CRITICAL/NOT_IDENTIFIED blockers closed; protocol/source package immutable; independent review and provenance requirements met. | Implementation/live execution authority unless separately authorized. |

**Cross-gate blocker rule:** an unresolved CRITICAL or NOT_IDENTIFIED item affecting an in-scope primary estimand, required dependency, or pass predicate blocks its applicable gate regardless of omission from §4.1. Optional unclaimed components are not automatic blockers for unrelated claims.

## 6. Baseline and comparison recheck

GitHub was rechecked on 2026-12-14:

- PR #513 base: 57f1674d790ff21e6d6923409573217739deb5b1.
- PR #513 research head: 0832f14c1a9628cdb28fb996812b4a5d94c4a773.
- refs/heads/main: 00fbddf289f395a41d219377ffc746f971f6d188.
- 57f1674... to 00fbddf...: ahead_by=141, behind_by=0.
- 00fbddf... to 0832f14...: ahead_by=113, behind_by=141; merge base 57f1674....

The roles remain distinct: PR base/merge-base, research head, and current main/runtime baseline. In this snapshot PR base and merge-base are the same SHA; current main is not the merge-base. Pinned source blobs remain unchanged: H1 6ce06181..., decomposition e0861659..., L4 14407efc..., consolidation master b8d5794b....

## 7. Readiness disposition and closure sequence

NOT_READY / NOT_PREREGISTRATION_READY / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / PB01_HOLD / NO_GO_FOR_IMPLEMENTATION remains controlling.

Minimum material closure:
1. Reconcile H3 §§1.4/6.1 with H3-11; define the total-effect composite or retain NOT_IDENTIFIED.
2. Repair G2/G3 ordering and put executable replay and independent admission predicates in G3.
3. Make false-admission controls blocking, not merely “evaluated.”
4. Define gate-linked blocker mapping for CRITICAL/NOT_IDENTIFIED, with the scope qualification above.
5. Freeze and validate H2 information equivalence, string-channel boundary, scoring rubric, allocation/carryover, and full stakeholder-vector success rule.
6. Obtain non-author independent severity confirmation for G1; otherwise do not claim G1 independent external review passed.
7. Repair and render-check REP-07 / REP-B; keep Q90 non-normative unless separately identified.
8. Obtain independent statistician/methodologist review and an independent H1 implementer/reference path with separate provenance.

No number of additional AI critiques substitutes for independent human/statistical adjudication or experiment evidence.

## 8. Checksums and archive references

Reviewer-reported SHA-256 of original v0.2 DOCX: 04368c048e216ac6396246b97b600d8a4cefb48d881153a819bca4b6d7d6e0ec. Not independently recomputed because original DOCX bytes were unavailable.

Historical SHA-256 of original v0.2 Markdown from the earlier handoff: c979c41c68580884d694170de2c6f0f8ee2fa47a5cf07737e11c23c51ece03af. Historical / unrevalidated.

The archive includes a reconstructed v0.2 summary, this supplemental audit, README and manifest. A detached HANDOFF_MANIFEST.sha256 carries the manifest digest; the manifest does not contain its own digest.

**End of supplemental audit.**

## 9. 2026-12-16 owner-held source recovery addendum

The original-named v0.2 DOCX has now been located on the connected owner-held Windows computer at `C:\\Users\\xx4773\\Downloads\\Functional_E_Consolidated_Preregistration_Readiness_Report_v0_2.docx`. Its size is 55,980 bytes. A direct PowerShell `Get-FileHash -LiteralPath <path> -Algorithm SHA256` returned:

`04368c048e216ac6396246b97b600d8a4cefb48d881153a819bca4b6d7d6e0ec`

This exactly matches the reviewer-reported digest recorded in the 2026-12-14 audit. The result is `OWNER_HELD_COPY / SHA256_MATCH`; it does not authenticate the upstream source account, reviewer identity, transfer chain, or original download provenance. The original Markdown remains unrecovered. The reported 54-page pagination has not been independently verified in a Word/PDF render.

Direct DOCX inspection found 559 body children, 407 paragraphs, 23 tables, zero embedded images, and a passing DOCX ZIP integrity check. REP-07 and REP-B equation fragments are split across table cells. Therefore the former R10 disposition `ACCEPTED_AS_REPORTED / NOT_REPRODUCED_HERE` is superseded **as of this 2026-12-16 inspection** by `REPRODUCED_FROM_HASH_MATCHED_DOCX`. The original table in §1 remains an accurate record of what was known during the 2026-12-14 operation; it is not retroactively rewritten.

The structural defect is not a statistical validation. `Q_0.90(|D|)` remains a candidate amendment, explicitly `NOT_IDENTIFIED`, not a pinned source requirement or a validated gate. The recovered DOCX contains no `Δπ`, `R_gap`, or TOST term/definition. Absence from this report does not prove absence from every other possible primary source. See the dated crosswalk:

`implementation/research/functional_e_readiness/FUNCTIONAL_E_V0_2_SOURCE_RECOVERY_CROSSWALK_2026-12-16.md`

The programme disposition is unchanged: `NOT_PREREGISTRATION_READY / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / PB01_HOLD / NO_GO_FOR_IMPLEMENTATION`.
