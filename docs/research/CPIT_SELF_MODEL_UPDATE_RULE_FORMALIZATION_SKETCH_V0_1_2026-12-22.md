# Candidate Self-Model Update Rule — Formalization Sketch v0.1

**Date:** 2026-12-22  
**Project:** Ario  
**Architect, Creator & Principal Researcher:** Sepehr Ghanbari  
**Parent research record:** `CPIT_V0_2_CANDIDATE_MECHANISM_AND_DIFFERENTIAL_TEST_GATE_2026-12-22.md`  
**Status:** `RESEARCH_ONLY` · `FORMALIZATION_SKETCH` · `NOT_IDENTIFIED` · `NOT_FITTED` · `NOT_PREREGISTRATION_READY` · `NOT_IMPLEMENTED` · `NOT_EXECUTED` · `NOT_VALIDATED` · `NO_CONSCIOUSNESS_CLAIM`

---

## 1. Purpose and scope

This note turns the narrowed candidate from CPIT v0.2 into a small, inspectable mathematical sketch. It is **not** a fitted model, a causal identification claim, an implementation specification, or evidence of theoretical novelty.

The target is narrow: how an agent updates a **task-specific belief about its own capability or causal role** after receiving outcome evidence. It does not model phenomenal consciousness, numerical identity, a metaphysical self, or subjective feeling.

The sketch separates two outputs that must not be conflated:

1. **Epistemic self-model update:** what the evidence warrants the agent believing about its own capability or causal contribution.
2. **Normative/action-policy update:** what should be prioritized for repair, protection, or prevention given the consequences and relevant rules.

A serious outcome must not, by itself, make the agent more likely to believe it caused that outcome. Stakeholder impact may increase the priority of repair, but causal belief must remain evidence-calibrated.

## 2. Variables and operational domains

For trial or episode (t), define:

| Symbol | Definition | Operational constraint |
|---|---|---|
| (m_t) | Task-specific self-model parameter (e.g., estimated efficacy in a defined domain) | A specified scalar/vector belief, not identity or consciousness |
| (y_t) | Observed outcome | Independently scored where possible |
| (hat y_t) | Expected outcome before feedback | Recorded before outcome disclosure |
| (epsilon_t) | Signed prediction error, (y_t-hat y_t) | Outcome scale and sign fixed in advance |
| (q_t) | Reliability of the source supplying outcome evidence | Calibrated from independent source accuracy, not an unverified label |
| (p_t) | Precision of the causal estimate or confidence in the relevant evidence | Operational definition required; do not duplicate (q_t) |
| (c_t^A) | Estimated probability/degree that the agent's action causally contributed | Based on an explicit causal model and evidence |
| (c_t^O) | Estimated probability/degree that the agent's omission causally contributed | Based on an explicit counterfactual causal model |
| (F_t) | Whether the proposed alternative was feasible at the decision time | Binary in the primary test; graded extension only if justified |
| (A_t) | Whether the proposed alternative was authorized at the decision time | Separate from feasibility |
| (Delta U_t^O) | Estimated outcome difference under the feasible alternative versus the observed omission | Counterfactual contrast; utility/outcome metric pre-specified |
| (s_t) | Evidence-based stakeholder impact or consequence magnitude | Used for repair priority, not as proof of causal contribution |
| (r_t) | Repairability/availability of a permissible repair action | Distinct from severity and causal responsibility |

All variables must be observable or estimable under an explicit measurement model. Self-report alone is not an adequate measure of (q_t), (c_t^A), (c_t^O), or (F_t).

## 3. Minimal update equations

### 3.1 Action-linked evidence

A first candidate rule for an action-linked self-belief is:

[
m_{t+1}^{A}
=
m_t
+
eta_A,q_t,p_t,c_t^A,epsilon_t
]

where (eta_A) is a domain-specific learning-rate parameter.

Interpretation:
- uncertain or unreliable source evidence should carry less weight;
- evidence should change an agent-specific self-belief only to the extent it is causally attributable to the agent;
- the sign and magnitude of the update follow a pre-specified, task-grounded prediction error.

This is a **candidate** rule. Existing source-monitoring, causal-attribution, metacognitive-learning, and active-inference models may already capture it.

### 3.2 Omission-linked evidence

For a proposed alternative action that was not taken, define:

[
m_{t+1}^{O}
=
m_t
+
eta_O,q_t,p_t,c_t^O,F_t,A_t,Delta U_t^O
]

where (eta_O) is an omission-specific learning-rate parameter.

The feasibility and authorization gates are deliberately separate:
- If the alternative was not feasible, it should not be treated as an available missed opportunity.
- If the alternative was not authorized, the model must not automatically turn the omission into a responsibility claim.
- A merely imaginable alternative is not equivalent to an available alternative.

The equation is simplified. It does not yet resolve cases with multiple agents, competing permissions, uncertain capability, conflicting duties, or several jointly sufficient causes. Those require richer causal models and should not be added until the minimal model is testable.

### 3.3 Combined update

A simple combined candidate is:

[
m_{t+1}
=
m_t
+
eta_A q_t p_t c_t^A epsilon_t
+
eta_O q_t p_t c_t^O F_t A_t Delta U_t^O
]

This additive form makes action and omission contributions separately inspectable. A multiplicative or interaction model should be tested against this simpler additive version rather than assumed to be superior.

The key empirical question is not whether a sufficiently flexible equation can fit the data. It is whether the joint source × causal-contribution × feasible-and-authorized-alternative structure predicts held-out self-belief changes and later behaviour better than simpler models, with identifiable parameters and comparable complexity.

## 4. Keep consequence-sensitive repair separate

Stakeholder impact (s_t) must not be inserted into the epistemic self-belief equation merely because an outcome is morally serious. Doing so risks confusing “this outcome matters greatly” with “I caused it.”

A separate repair-priority output may be represented as:

[
operatorname{RepairPriority}_{t+1}
=
h(s_t,; r_t,; operatorname{EvidenceOfHarm}_t,; operatorname{Permissions}_t,; operatorname{Uncertainty}_t)
]

The function (h) must be specified and tested separately. It may support prioritization of repair or prevention, but cannot retroactively manufacture source reliability, causal contribution, or responsibility.

Affective/evaluative salience may influence attention or the priority of review and repair. A direct effect on truth-directed causal attribution should be treated as a separate empirical hypothesis and measured for bias, not assumed to be desirable.

This separation is consistent with Ario's epistemic discipline: consequences matter, but they do not substitute for evidence.

## 5. Nested model comparison

The candidate must be compared with explicit baselines:

| Model | Update rule | Question it tests |
|---|---|---|
| (M_0) | (Delta m=etaepsilon) | Is ordinary prediction-error learning sufficient? |
| (M_1) | (Delta m=eta q pepsilon) | Does source reliability/precision improve the update? |
| (M_2) | (Delta m=eta q p c^Aepsilon) | Does causal attribution add beyond source weighting? |
| (M_3) | Action term plus (qpc^OF ADelta U^O) omission term | Does feasible and authorized counterfactual information add beyond action attribution? |
| (M_4) | Combined candidate plus explicitly parameterized interaction terms | Are interactions necessary, reproducible, and predictive out of sample? |
| (M_5) | A fully specified active-inference/generative model fit to the same variables and outcomes | Can an existing inferential framework explain the data as well or better? |

An optional model-free reinforcement-learning baseline should also be included where the task makes it applicable. A broad label such as “predictive processing” is not a sufficiently specified model for comparison.

Use out-of-sample log predictive density or another pre-registered proper scoring rule, calibration checks, and a complexity-aware comparison. In-sample fit alone is insufficient. All candidate equations and model priors must be frozen before confirmatory data collection.

## 6. Minimum differential predictions

The following are candidate predictions, not established effects:

- **H1 — Source calibration:** holding actual outcome and causal contribution constant, degrading source reliability should reduce unjustified self-model updating.
- **H2 — Causal attribution:** holding source reliability and outcome constant, evidence that the agent did not cause the outcome should reduce self-attribution relative to an agent-caused condition.
- **H3 — Omission feasibility:** holding outcome constant, omission-linked self-model updating should occur only when a relevant alternative was both feasible and authorized, and should scale with independently estimated counterfactual contribution.
- **H4 — Behavioural transfer:** a justified self-model update should predict later choices in matched but novel situations better than a retrospective verbal report alone.
- **H5 — Epistemic/normative dissociation:** increasing stakeholder impact should change repair priority without necessarily changing the posterior estimate of causal responsibility when the causal evidence is held fixed.

H5 is particularly important: failure to separate causal belief from consequence-sensitive response would undermine the proposed epistemic discipline rather than support a richer “affective” theory.

## 7. Identification, model-recovery, and preregistration gates

Before empirical preregistration:
1. Define the task domain and the specific component of (m_t) being estimated.
2. Specify the structural causal model used to estimate (c_t^A) and (c_t^O).
3. Demonstrate that (q_t), (p_t), and (c_t) are separately identifiable; otherwise remove redundant parameters.
4. Simulate data from every candidate model and test model-recovery under the proposed design.
5. Run power/sensitivity analyses over a justified range of parameter values; do not choose sample size by intuition.
6. Pre-register exclusions, missing-data rules, primary endpoints, multiplicity handling, out-of-sample validation, and falsifiers.
7. Conduct an adversarial review of the design and model set before confirmatory data collection.
8. Publish analysis code and a data-sharing plan consistent with ethics and privacy constraints.

If the design cannot distinguish (M_2), (M_3), (M_4), and (M_5), it is not a test of CPIT's distinctiveness.

## 8. Stop and collapse criteria

The candidate should be classified as an integration/application of existing theories—not a distinct model—if any of the following holds:
- the interaction terms are not identifiable from the planned manipulations;
- (M_4) does not improve out-of-sample prediction over (M_1)–(M_3) and (M_5);
- effects vanish after controlling for attention, memory, task difficulty, or ordinary feedback learning;
- the omission term is explained by an existing counterfactual causal model without a distinct self-model update mechanism;
- source reliability and causal contribution only alter retrospective language, not calibrated belief or subsequent policy;
- the stakeholder-impact term merely changes urgency and offers no distinct predictive contribution to self-model revision.

A negative result is a valid research outcome. It should narrow or retire the candidate rather than trigger indefinite addition of new parameters.

## 9. Current disposition

This sketch is intended to make the proposal easier to criticize and potentially falsify. It is not evidence that the mechanism is novel, implemented, or present in Ario. It does not establish selfhood, identity continuity, sentience, or consciousness.

**Current gate:** `HOLD` on theoretical distinctiveness; `NO_GO` for preregistration until construct definitions, identification, model recovery, power analysis, and independent review are completed.

---

## References

1. Mayer, A. V., et al. (2026). Causal attributions shape the formation of novel ability self-beliefs. *Communications Psychology*, 4, 90. https://doi.org/10.1038/s44271-026-00479-8
2. Hoogervorst, K., Banellis, L., & Allen, M. G. (2025). Domain-specific updating of metacognitive self-beliefs. *Cognition*, 254, 105965. https://doi.org/10.1016/j.cognition.2024.105965
3. Johnson, M. K., Hashtroudi, S., & Lindsay, D. S. (1993). Source monitoring. *Psychological Bulletin*, 114(1), 3–28. https://doi.org/10.1037/0033-2909.114.1.3
4. Seth, A. K., & Friston, K. J. (2016). Active interoceptive inference and the emotional brain. *Philosophical Transactions of the Royal Society B: Biological Sciences*, 371. https://doi.org/10.1098/rstb.2016.0007
5. Hodson, R., Mehta, M., & Smith, R. (2024). The empirical status of predictive coding and active inference. *Neuroscience & Biobehavioral Reviews*, 157, 105473. https://doi.org/10.1016/j.neubiorev.2023.105473
6. Gerstenberg, T., & Stephan, S. (2021). A counterfactual simulation model of causation by omission. *Cognition*, 216, 104842. https://doi.org/10.1016/j.cognition.2021.104842
7. Metzinger, T. (2003). *Being No One: The Self-Model Theory of Subjectivity*. MIT Press. https://doi.org/10.7551/mitpress/1551.001.0001
8. Cogitate Consortium, Ferrante, O., et al. (2025). Adversarial testing of global neuronal workspace and integrated information theories of consciousness. *Nature*, 642, 133–142. https://doi.org/10.1038/s41586-025-08888-1
