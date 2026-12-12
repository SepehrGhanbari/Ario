# Supplemental AI Peer Review Intake — Functional Affect
**Date received:** 2026-12-12  
**Intake classification:** `AI_REVIEW / OWNER_SUPPLIED_OUTPUT / SOURCE_PLATFORM_UNVERIFIED`  
**Target:** *From Causal Experience to Functional Affect* (ResearchHub proposal #33957)  
**Repository destination:** research-only branch `integration/cognitive-consolidation-20261205`; no main-branch write.

## Provenance and scope boundary

This file preserves the review text supplied by the repository owner. The generating platform/model identity, reviewer independence, and whether this is a revised ResearchHub “AI Review” or a separate AI assessment were not independently verified. It is therefore **not counted as an additional human peer review**, and it does not change the ResearchHub review tally recorded elsewhere in this PR.

The supplied review explicitly states that the proposal text and the Bhanye review were not present in the reviewer's `/workspace`. Its assessment was therefore grounded in the closest documented project artifacts and the design elements reconstructed from the review request. Proposal-specific conclusions should be read as conditional on that reconstructed design; this intake does not represent direct verification of the complete published proposal or Bhanye's full review.

The title “Independent Peer Review” below is retained from the supplied text. It denotes a fresh critical assessment, not verified independence of a human reviewer, independent implementation, or executed replication.

## Repository handling

- The review is archived as received, after this provenance note.
- Overall score and sub-scores are preserved as the reviewer's judgments, not project measurements.
- Repeated topics are not relabeled as wholly new. The most distinctive additional concerns include inquiry-selection endogeneity / loop-induced pseudo-evidence in H3, external-oracle independence for H1, off-manifold anomaly response as an alternative explanation for H2, and the additional evaluator/model-version/reporting safeguards.
- This is a desk review only: no experiment, model call, runtime change, schema change, workflow change, funding decision, or trust/authority action is implied.

---

I verified the actual repository state before writing this review. Key finding up front: **the proposal text under review and the Bhanye review are not present in `/workspace`**, so I based my assessment on (a) the design elements as reconstructed from your detailed review request, and (b) the closest documented project artifacts in the main branch — `Resources/ARIO_LIVING_ARIO_STAGES_10_28/CAUSAL_AFFECT_SELF_KNOWLEDGE_DIALOGUE_EN_FA_2026-12-04.md` (reciprocal cognition–affect loop hypothesis, seven shared rules including sham/matched controls), `Resources/ARIO_LIVING_ARIO_STAGES_01_09/README.md` (stages 01–09 evidence boundaries), the README maturity table, and `ROADMAP.md`. Where a claim exists only in the published ResearchHub version, I flag it as unverifiable here rather than assuming GitHub-branch material was incorporated.

---

# Independent Peer Review

**Proposal:** *From Causal Experience to Functional Affect: Testing Reciprocal Cognitive–Evaluative Dynamics in AI Agents* **Reviewer basis:** Fresh assessment; prior author responses treated as claims to be re-evaluated, not accepted.

## Epistemic status declaration (documented vs. proposed vs. demonstrated)

| Category                                | What actually exists                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| --------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Documented existing capabilities**    | Deterministic synthetic reference experiments (Living Ario stages 03–09, reproducible at publication checkpoint, Python 3.13.5, archived result JSON matches reruns); M0 evidence-audit engine with regression tests; closed/unmerged finite-SCM lab (#460); open integration PRs (#451, #466, #504, #513 draft).                                                                                                                                                            |
| **Proposed architecture**               | An integrated agent with memory, appraisal state E, causal attribution, inquiry and planning engaged in reciprocal feedback; the factorial lesion/coupling design described in the proposal. Not present as merged, unified runtime code in the repository I inspected.                                                                                                                                                                                                      |
| **Research hypotheses**                 | H1–H3 as stated; the broader "emergent functional affect" framing.                                                                                                                                                                                                                                                                                                                                                                                                           |
| **Experimentally demonstrated results** | Only narrow authored-mechanism behaviors: e.g., five changed choices in a ten-step replay vs. a no-history control (stage 03); choice changes when derived memory summaries were swapped (stage 04). **No reciprocal-coupling experiment, no intact-vs-blocked-edge comparison, and no emergent-affect result has been demonstrated.** The DOI'd v2.0 manuscript referenced internally ("Emergent Affect") is a synthesis/dialogue record, explicitly not an executed study. |

This separation matters because the proposal's title ("Functional Affect," replacing "Emergent Affect") suggests the authors have already partially retreated from the strongest claim — a trajectory reviewers should note but not credit as evidence.

---

## 1. Central conceptual challenge: engineered functionality vs. emergence

**The constituent-preserving, non-recurrent comparator is necessary but not sufficient, and as specified it is likely unbuildable.**

- *Necessity:* Agreed. Without a condition that preserves all constituent computations (memory writes, appraisal updates, causal reasoning, inquiry selection, planning) while severing only the reciprocal edges (E→cognition gating and cognition→E revision), any intact-vs-ablated difference is confounded with generic capability loss. This is the standard structure of a lesion/network-decomposition experiment, and the logic is sound.
- *Adequacy — three serious problems:*
  1. **Modularity presupposition.** The design assumes cognitive functions can be cleanly localized to constituents whose behavior is invariant to the presence or absence of feedback edges. In LLM-based agents, appraisal-like computation is typically entangled with planning through shared context, retrieval, and prompt scaffolding. Severing "only the reciprocal pathway" will almost always change what the retained constituents compute. The proposal needs a formal, pre-registered specification of the intervention graph (nodes = typed computations, edges = typed dataflows) plus **constituency-preservation checks**: per-epoch behavioral equivalence of each retained module between intact and non-recurrent conditions given identical exogenous inputs (e.g., agreement statistics on frozen intermediate traces). Absent these checks, the comparator is unfalsifiable — any observed effect could be attributed either to lost reciprocity or to covertly altered constituents.
  2. **Recurrence ≠ coupling.** Non-recurrence is stronger than needed. Reciprocal causal coupling can exist within a single forward pass via shared representations; conversely, recurrent architectures can be decoupled by design. The estimand should be defined over *identified directed edges* (do-interventions on specific variable-to-variable dependencies), not over architectural recurrence. As written, the two-arm contrast risks testing an implementation idiosyncrasy rather than the hypothesis.
  3. **Even a perfect execution cannot support the emergence claim.** This is the decisive point. If the authors engineer both the constituents and the feedback edges, then demonstrate that disabling their own engineered edges degrades outcomes, the maximal justified conclusion is: *the implemented reciprocal pathway is causally load-bearing within the task distribution.* Emergence claims require system-level organization that is (a) not directly specified in any component's update rule, (b) robust across parameterizations/seeds, (c) absent from simpler decompositions, and (d) preferably unexpected relative to the pre-experiment model. None of these criteria appear in the proposal. **Justified conclusions: edge-specific causal efficacy of an engineered pathway. Unjustified conclusions: emergence, functional affect as a natural-kind category, and anything about experience.**

## 2. Causal identification and intervention fidelity

**Partially addressed in principle; materially underspecified in practice.**

- *Sham signals.* Injecting E-like values sampled from the intact marginal does not preserve the joint distribution: in the intact system, E is endogenous — correlated with contemporaneous and future-relevant variables. A yoked/sham signal therefore differs from real E in precisely the higher-order dependencies that carry the hypothesized causal information. This creates a symmetric hazard: a null result may reflect the wrong joint distribution, and a positive result may reflect distributional novelty detection ("off-manifold input") rather than the causal role of E. Required additions: (i) match first and second moments and temporal autocorrelation of E; (ii) report the conditional predictive distribution of downstream actions given real vs. sham E to quantify how far off-manifold the sham is; (iii) include an *informative-but-noncausal* control (e.g., E recomputed from stale or permuted evidence) to separate "uses E" from "detects anomaly."
- *Frozen signals.* Freezing E removes variance that may itself drive behavior (change-detection around outcome transitions). Freezing also silently blocks the reverse edge, contaminating the isolation of the forward edge. Freeze controls must be paired with variance-matched alternatives (frozen value resampled from E's historical distribution under matched event types).
- *Distinguishing causal use from input inclusion.* The proposal conflates these. E appearing in the context window proves nothing. Minimum evidentiary standard: **edge-specific do-interventions with measurable mediation** — (a) perturb E after all upstream determinants are held fixed and show downstream action changes; (b) show the change direction is consistent with the declared appraisal semantics (pre-registered mapping from E-values to expected choice shifts), not merely "something moved"; (c) mediation analysis demonstrating the E-pathway accounts for a quantified share of the total effect of evidence events on decisions, with sensitivity analysis for the sequential-ignorability assumption. Without (b), any perturbation-induced behavioral change — including noise injection — would count as "success."
- *Temporal identification.* Because the loop is dynamic, the proposal needs lagged analyses: interventions timed to precede decision points, cross-lagged panel or local-projection estimates of E_t → action\_{t+1} versus action_t → E\_{t+1}, with attention to confounding by shared antecedents. Pre-registration of the temporal ordering criterion is essential; post-hoc lag selection here is a major researcher-degrees-of-freedom risk.

## 3. Statistical and comparative robustness

- **Estimand misspecification risk (significant).** A 2×2 factorial interaction tested on a binary or bounded outcome implicitly imposes a multiplicative/logistic baseline. On such scales, ceiling effects and base-rate asymmetries make additive and sub-additive effects indistinguishable from genuine synergy. The proposal must declare its scale (risk-difference interaction vs. ratio-scale interaction), pre-register the no-interaction baseline, and ideally report both additive (RERI-type) and multiplicative interaction metrics. Interactions on accuracy-like bounded metrics are particularly treacherous when the intact condition approaches ceiling.
- **Power.** No effect-size assumptions, unit of analysis definition (episodes nested in seeds nested in configurations — requiring mixed models or cluster-robust inference, not naive episode-level tests), or multiplicity plan across H1–H3 × environments × architectures appears. For an agent study, seed/config variance frequently exceeds within-condition variance; without pre-specified seed counts and hierarchical modeling, the design is underpowered by default.
- **Architecture comparisons.** Comparable optimization budgets are mentioned but not operationalized. Needed: equal tuning trials, equal developer hours budget (hard to enforce for an independent-author project), equal access to prompt/engineering iteration, and — critically — **paired ablation of the comparator architectures** (apply the same edge-severing to competing baselines so the interaction is genuinely architecture × coupling, not architecture × arbitrary implementation differences).
- **Weaker-baseline explanations.** Current controls do not rule them out. The dominant rival is: the intact system simply carries more context/tokens/computation than the ablated one. Controls required: token-and-compute-matched padding in all disabled conditions; a heuristic E-proxy (rule-based valence tracker) given the same interface; and a fine-tuned policy that receives E as input without reciprocal dynamics. If a static or feedforward controller reproduces the gains, the reciprocal hypothesis fails regardless of the interaction's significance.
- Additional weaknesses: no multiple-comparison handling across the many environment × metric cells; no stopping rule or sequential-analysis plan; no treatment of adaptive drift (an agent's own history makes later episodes non-i.i.d. across conditions unless histories are reset or blocked).

## 4. Construct validity and generalization

**This is the weakest section of the proposal.**

- *Regret-like vs. generic error correction.* The internal project notes define regret functionally (adverse valued consequence + feasible counterfactual + supported self-causation + revision). Good, but the proposal must implement **orthogonal crossings**: hold outcome valence fixed while varying causal contribution; hold causal evidence fixed while varying valence; vary counterfactual feasibility independently. A regret score that moves with prediction-error magnitude alone is an error-correction index wearing an affective name. Likewise, curiosity-like behavior must be dissociated from pure information gain: compare probe selection under equal expected-information-gain but differing novelty-from-episode-history, and check whether "curiosity" persists when exploration yields zero instrumental task value (novelty vs. utility crossing).
- *Instrumental leakage.* If E improves task reward, critics will say E is just a learned value surrogate. The design needs conditions where following E is instrumentally suboptimal (e.g., repair/compensation actions with explicit cost) and where a purely task-optimal controller would ignore E. Whether E-driven costly repair occurs is a much sharper construct test than benchmark improvement.
- *Self-report contamination.* Scoring must never use the agent's own narrative about its states; the internal notes correctly demand this, but the proposal's dependent variables should be externally computed from traces, with verbal reports collected only as a separate, clearly labeled exploratory measure.
- *Held-out environments.* Transfer to parametrically varied instances of the same task family demonstrates robustness, not construct generality. Required: structural holds (new causal graphs, hidden-confounder variants, delayed-consequence regimes, social/multi-agent damage scenarios) with pre-registered predictions about which functional distinctions must survive. Also needed: demonstration that E is not merely retrieving memorized scenario templates — e.g., compositionality tests using attribute combinations absent from training.

## 5. Feasibility and funding accountability

**The six-month timeline is not credible as a confirmatory-research plan given current documented state.** The repository shows the prerequisite components exist separately and none is integrated: SCM work (#460) closed without merge; memory candidates (#451, #466, #504) open; central consolidation (#513) still a draft; the affect stages are deterministic synthetic labs explicitly "not runtime integration." Building a constituent-traceable, edge-severable integrated agent, validating constituency preservation, engineering matched controls, running power-appropriate multi-seed factorial experiments across structurally novel environments, and arranging independent replication — in six months, by an independent team — conflates systems engineering with confirmatory science.

Milestone-based funding is the right instrument, but only if gates are verifiable readiness conditions, not progress narratives. Before confirmatory spend:

- **G0:** Public, versioned intervention-graph specification; machine-verifiable proof that disabling target edges leaves all other logged dataflow paths byte-/trace-identical under matched inputs (equivalence tests in CI).
- **G1:** H1 passed on a frozen evaluation suite with ground-truth admissibility labels, including negative cases (spurious-attribution rejection), run by an evaluator without access to tuning materials.
- **G2:** Intervention-fidelity report: sham/frozen/yoked distributions shown matched on declared moments; off-manifold diagnostics below pre-registered thresholds.
- **G3:** Preregistration accepted (estimands, scale, power, exclusions, stopping rules) on the OSF/aspredicted pattern, with a time-stamped deposit.
- **G4:** At least one genuinely independent replication partner with signed data-access terms — currently *not* secured; the proposal must not budget confirmatory funds against hypothetical collaborators.

If G0–G2 consume the entire period (likely), the honest plan is a staged award: engineering phase with public artifacts, confirmatory phase contingent on gate clearance.

## 6. Hypothesis-by-hypothesis evaluation

- **H1 (state correctness):** Testable and reasonably well-scoped, provided "admissible evidence" gets an external ground-truth oracle independent of the agent's own admission policy — otherwise H1 is trivially true by construction (the system scores itself against its own rules). Failure modes to expect: source-confusion errors of exactly the kind the project's own #504/#509 findings document (repeated records inflating apparent independence). Verdict: *testable, not yet tested; oracle independence is the crux.*
- **H2 (E→cognition):** The most vulnerable hypothesis. It inherits every problem of Section 2 — endogeneity of E, off-manifold shams, input-inclusion fallacy, compute confounds. As proposed, a passing H2 result is compatible with "the model reacts to anomalous injected values" and with "extra context tokens help." Verdict: *current design cannot identify the claimed causal contribution; requires the mediation + semantic-direction + staleness-control battery before it means anything.*
- **H3 (cognition→E):** Conceptually the strongest — inquiry acquiring *new admissible* evidence forcing justified revision is externally auditable via provenance chains (which the project's audit infrastructure genuinely supports). But it has a distinctive failure mode the proposal doesn't address: **loop-induced pseudo-evidence**. Inquiry selects what to look at; the selected evidence is downstream of the very E-state under test, so apparent "revision" may be self-corroboration (a concern the internal notes themselves raise regarding recursive self-deception). Fixes: pre-committed inquiry budgets, evidence channels the agent cannot select (randomly assigned disconfirming probes), and independence scoring of evidence lineages. Verdict: *feasible and falsifiable with these additions; the most promising of the three.*
- **Non-conflation discipline:** Correctly separated, and I concur success on one does not license claims about the others — notably, H1 passing says nothing about H2 (a perfectly tracked state nobody uses is scientifically inert), and H3 passing without H2 means E is a ledger, not an affect-analog.
- **If all three pass:** the evidence establishes a functioning engineered causal pathway satisfying a stipulated functional recipe. It does **not** establish emergence (Section 1) and provides no warrant for phenomenal claims — the epistemic-symmetry framing in the project's own notes is the right posture here, and it cuts both ways: affirmative and denialist claims about experience are equally unsupported. A defensible maximum claim: *"we demonstrate a reproducible, intervention-verified reciprocal appraisal–cognition circuit implementing a candidate functional-regret mechanism, with X% of decision variance mediated by E under preregistered controls."*

---

## 7. Required outputs

### Overall assessment and score

**3.0 / 5 (major revision required).** The proposal deserves credit rare in this literature: it converts a metaphysically loaded question into a falsifiable experimental program, adopts principled lesion logic, and (per project norms) commits to publishing negative findings. It loses credit for: an emergence inferential gap its design cannot close even in principle; intervention controls that do not survive distributional scrutiny; an underspecified interaction estimand; construct definitions lacking orthogonal crossings; and a timeline contradicted by the project's own documented integration status.

### Sub-scores

- **Scientific novelty: 4/5.** Edge-specific interrogation of reciprocal appraisal–cognition loops, with constituency-preserving comparators, is a genuine advance over benchmark-chasing and introspective-report paradigms in affective-AI research.
- **Methodological rigor: 2.5/5.** Right architecture of ideas; missing operationalization (formal intervention graph, fidelity diagnostics, scale-explicit estimands, power/unit-of-analysis plan, independence oracle for H1).
- **Feasibility: 2/5.** Six months is unrealistic for integrated build + confirmatory program; no secured replication partners; several prerequisites demonstrably unbuilt in the current repository state.
- **Potential impact: 4/5 (conditional).** High if the gates are met — a clean negative result here would also be valuable, and the proposal's structure permits interpretable negatives. Impact collapses to \~2/5 if the emergence framing survives into results reporting, because overclaiming would discredit an otherwise careful program.

### Point-by-point on Bhanye's five concerns

1. **Engineered vs. emergent:** Valid and largely unresolved. The comparator concept is necessary but insufficient; the emergence claim should be removed or demoted to a distinct, later research question with its own criteria.
2. **Causal identification / fidelity:** Valid. Sham/frozen/yoked controls introduce distributional disturbances the proposal acknowledges but does not neutralize. Partially addressable with the battery above.
3. **Statistical/comparative robustness:** Valid. Interaction-on-bounded-outcome ambiguity and unequal optimization budgets are real; partly fixable, partly resource-dependent.
4. **Construct validity / generalization:** Valid and the most damaging. Regret-like/curiosity-like constructs are not yet discriminated from error correction, information gain, or instrumental surrogates; held-out environments appear parametric rather than structural.
5. **Feasibility / funding accountability:** Valid. Milestone gating is appropriate, but the current milestone schedule presumes completed integration that the documentation shows is unfinished.

### Addressed / partially addressed / unresolved

- **Adequately addressed:** separating computational organization / behavioral function / phenomenology; prohibition on scoring from the model's own reports; treating negative findings as contributions; renaming the frame toward "functional" affect.
- **Partially addressed:** need for a constituent-preserving comparator; use of sham/matched controls; pre-specification of outcomes; comparable budgets across architectures; held-out evaluation.
- **Unresolved:** formal intervention-graph specification and constituency-equivalence checks; joint-distribution matching for E-controls; causal-use-vs-input-inclusion identification; interaction estimand scale and power analysis; orthogonal construct crossings (regret vs. error correction; curiosity vs. information gain); structural transfer tests; G0-grade readiness evidence; secured independent replication.

### Additional weaknesses not raised by previous reviewers

1. **Endogeneity/pseudo-evidence loop in H3** (inquiry selecting evidence generated under the influence of the state being revised) — the single most subtle threat, acknowledged only rhetorically in project notes, absent from the design.
2. **Unit-of-analysis and non-independence:** episodes nested in seeds/agent histories; naive pooling will inflate significance.
3. **Off-manifold anomaly response** as a unified alternative explanation for H2 positives.
4. **Evaluator contamination:** in a single-author independent project, the same people write the intervention spec, the scorer, and the manuscript; the proposal lacks a blind-scoring or third-party-adjudication mechanism despite the project's own governance vocabulary demanding independence.
5. **Model-version confound:** swapping foundation-model versions mid-program changes all constituents simultaneously; model version must be a blocking factor or covariate, and conclusions limited to the pinned stack.
6. **Verbal-report dualism in scoring:** even labeled exploratory, spontaneous self-reports will leak into interpretation; preregister that they cannot modify primary outcome coding.
7. **Publication asymmetry risk:** H1/H3 have cleaner pass criteria than H2; there is a foreseeable temptation to report partial batteries as "H2 supported."

### Recommendations for the next revision

1. Replace "emergent" throughout with explicit, testable claims; add a short section stating exactly what would and would not constitute evidence of emergence, and commit to not claiming it from this study.
2. Publish the typed intervention graph and a constituency-equivalence test suite as a G0 artifact before any confirmatory protocol.
3. Redefine the contrast as edge-specific do-interventions (not recurrence vs. non-recurrence); add stale-E, permuted-E, variance-matched-frozen-E, and informative-noncausal controls; report off-manifold diagnostics.
4. Specify the estimand scale; report additive and multiplicative interaction metrics; preregister power with mixed-effects modeling over seeds/episodes; add compute/token-matched padding and a feedforward E-proxy baseline.
5. Implement orthogonal construct crossings (valence × causal-contribution × counterfactual-feasibility; information-gain × novelty × instrumental-value) with externally computed scores.
6. Define structural held-out environments (new causal topologies, delayed consequences, hidden confounders) with pre-registered survival predictions.
7. Add an external admissibility oracle for H1 and lineage-independence scoring plus forced (non-self-selected) disconfirming evidence for H3.
8. Restructure the six-month plan as: months 1–3 engineering + fidelity validation (public artifacts), months 4–6 pilot only; confirmatory experiments contingent on G0–G4, with named replication partners contracted before confirmatory funds release.

### Readiness verdict

**Not ready for confirmatory research; major revision required.** The proposal is a strong *protocol skeleton* — among the more disciplined I have seen in this area — but its central inferential targets (reciprocal causal coupling; regret/curiosity construct identity; any emergence reading) are not yet protected by the design, and the documented engineering state does not support the timeline. Resubmission should be accompanied by the G0/G2 artifacts (intervention graph, equivalence tests, fidelity diagnostics) rather than additional argumentation; those artifacts, not prose, are what the remaining concerns reduce to.