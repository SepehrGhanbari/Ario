# Ario — Collective Decision and Evidence Governance
## Research Foundation v0.3

**Prepared:** 2026-12-24  
**Project author, architect, and decision owner:** Sepehr Ghanbari  
**Conversation contributors:** Qwen (manually relayed model contributions); ChatGPT (the model Sepehr addresses as “Ava”)  
**Editorial and research synthesis:** ChatGPT, at Sepehr's direction  
**Repository:** SepehrGhanbari/Ario  
**Research branch:** research/agent-dissent-collective-deliberation-20261223  
**Inspected base commit:** 00fbddf289f395a41d219377ffc746f971f6d188  
**Previous controlled draft:** Foundation v0.2 at `49efa90a8d9a55a4b9a77d90332f247f5b5eeec9`  
**Status:** DRAFT / FOR REVIEW / REVIEW_CONSOLIDATION / RESEARCH_ONLY / NOT_PREREGISTERED / NOT_IMPLEMENTED / NOT_VALIDATED / NO_RUNTIME_CHANGE / TRUST_ACTIVATION=NO_GO / PRODUCTION=NO_GO

---

## 0. Document status and intended use

This document is a versioned research foundation for organizing a sequence of discussions and design proposals concerning evidence conflict, collective deliberation, ex-ante decision reasonableness, information gathering, stopping rules, and accountable action under deep uncertainty.

This is the v0.3 conceptual research-navigation draft, derived from Foundation v0.2. Foundation v0.1 and v0.2 remain separately preserved prior versions. Sections 21 and 22 provide controlled amendments; Section 22 controls where it differs from Section 21, and both control over inherited wording where expressly identified. This v0.3 is the current review layer, not a silent replacement of earlier versions. It is not:
- a final standard, charter, governance amendment, or legal instrument;
- a preregistered protocol or executed experiment;
- an implementation specification approved for coding;
- an authorization to change Ario runtime, memory, evidence admission, identity, trust, security, signing, or production behavior;
- a claim that any participating model is independently validated or institutionally endorsing the work;
- a complete theory of truth, rationality, justice, responsibility, or collective decision-making.

The document deliberately preserves distinctions among:
- project principles and constraints;
- conceptual proposals;
- design-only protocol candidates;
- candidate adversarial scenarios;
- source-inspected existing capabilities;
- historical test results reported by earlier research records;
- capabilities not found in the specifically inspected source files;
- unresolved research questions.

The presence of a proposed label, field, record, rule, or workflow in this document does not mean it exists in Ario. Unless explicitly described as source-inspected existing code, all new structures and rules are research proposals.

**No code, tests, schemas, CI workflows, prompts, runtime, memory behavior, evidence-admission path, identity registry, calibration ledger, HOLD controller, authority mechanism, signer, key, trust root, ruleset, branch protection, Genesis, trust activation, or production system is changed by this document.**

## 1. Authorship, attribution, and provenance

### 1.1 Project ownership

- **Sepehr Ghanbari** is the project author, architect, and decision owner.
- **Qwen** contributed ideas and responses that Sepehr manually relayed into the conversation. Those passages are attributed to Qwen as supplied; they were not authenticated through a Qwen provider API in this work.
- **ChatGPT**, whom Sepehr addresses as **Ava**, contributed critique, synthesis, source inspection, research framing, and editorial drafting at Sepehr's direction.
- “Ava” is Sepehr's name for ChatGPT in this conversation. It is not a separate third model, agent, repository actor, legal author, or independent reviewer.

Model participation does not transfer project ownership, confer decision authority, establish independent corroboration, or constitute institutional endorsement. Repeated agreement between model outputs is not independent evidence unless the underlying sources, model versions, information paths, and dependencies are separately established.

### 1.2 Source handling

The correspondence records v0.1–v0.11 preserve the relevant Qwen-attributed messages and ChatGPT replies separately. This foundation document synthesizes them and points back to those records; it does not replace them or silently rewrite their historical content.

Where a concept emerged through an exchange, attribution is described as conversational provenance, not proof that the idea is scientifically novel or independently validated.

### 1.3 Why this document exists

The project needs a navigable conceptual baseline that does not flatten a sequence of evolving proposals into a falsely settled theory. The purpose is to make the ideas easier to inspect, criticize, and eventually test under explicit boundaries.

## 2. Scope and central questions

This foundation organizes five connected research questions:

1. **Evidence conflict:** How can new, contradictory, dependent, late, or uncertain evidence challenge a prior assessment without erasing the historical assessment or overstating source independence?
2. **Decision reasonableness:** How can a decision process be assessed using the information available, or proportionately discoverable, at the time of decision without hindsight bias?
3. **Information gathering and stopping:** How should the value, cost, delay risk, and uncertainty of additional inquiry be assessed without rewarding search volume or creating an endless meta-reasoning loop?
4. **Collective deliberation:** How can disagreement, minority dissent, model dependence, and calibration information be considered without treating votes as truth or converting calibrated dissent into a new source of domination?
5. **Deep uncertainty and accountability:** When models do not settle a choice and HOLD itself has costs, how can an authorized decision-maker act while preserving rights, uncertainty, dissent, and future review?

These questions interact, but they are not one calculation. The framework is a structured way to retain evidence, process, consequence, uncertainty, and authority distinctions.

## 3. Vocabulary and epistemic boundaries

Terms in this section describe proposed research usage. They do not create runtime enums.

### 3.1 Evidence, observation, source, and assessment

- **Observation:** a recorded report, measurement, event description, or supplied declaration. An observation record is not automatically a witness, authenticated source, admissible evidence, or true proposition.
- **Source:** the origin or producing process from which an observation or assertion is derived. A source may have versions, dependencies, transformations, custodians, and measurement limitations.
- **Dependency group:** a set of apparently distinct records, reports, or outputs that share an underlying source, data, instrument, witness, model, prompt, forecast, or transformation path.
- **Evidence:** information considered in relation to a defined proposition, premise, or assessment. Evidence quality, relevance, independence, provenance, and scope are separate questions.
- **Assessment:** a versioned evaluation under declared rules, evidence references, basis, target, and scope. An assessment is not the proposition itself and is not a universal truth label.
- **Decision:** an authorized selection of a complete action policy under stated objectives, constraints, evidence, uncertainty, and time limits.
- **Outcome:** an observed result or consequence after a decision or action. Outcome description and causal attribution must be kept distinct.

### 3.2 Independence is not identity difference

Different identifiers, file hashes, model names, organizations, or report authors do not by themselves establish independent evidentiary paths.

Candidate source-relation labels used in the research records include:
- `DEPENDENT`;
- `INDEPENDENCE_UNKNOWN`;
- `INDEPENDENT_IN_FIXTURE`.

These are research labels, not runtime enum values. At the inspected base, `IndependenceStatus.DEPENDENT` is the closest representable value for a declared dependency, and `IndependenceStatus.UNKNOWN` is only the closest available value for `INDEPENDENCE_UNKNOWN`; this is a crosswalk, not semantic identity or measurement. `INDEPENDENT_IN_FIXTURE` has no corresponding runtime enum and must never be stored as real-world `INDEPENDENT`. `IndependenceStatus.INDEPENDENT` is a representable declaration, not validation of an information path.

The existing `Evidence.independence_status` field is one value attached to an Evidence record; by itself it does not identify the peer source against which independence is claimed. Unless a comparator, scope, and method are separately identified, read it only as an unscoped declaration—not as independence from every other item. A future pairwise relation record is a research question, not an existing schema capability.

`INDEPENDENT_IN_FIXTURE` describes an independence assumption encoded in a synthetic test fixture only. It is not a claim of real-world independence, trusted custody, or authenticated source separation.

### 3.3 History, current assessment, and reliance

The framework distinguishes:
- what was recorded or assessed historically;
- what the current evidence supports within a declared scope;
- what a present decision-maker may reasonably rely upon for a stated purpose.

Revision of a current assessment does not require rewriting the historical record. Conversely, preserving history does not require treating an old assessment as currently reliable.

### 3.4 UNKNOWN is a valid result

When provenance, timing, independence, scope, source quality, model coverage, or causal attribution cannot be resolved, UNKNOWN must remain available. A missing answer must not be silently converted into a positive or negative finding.

The framework must not replace UNKNOWN with false precision, a global trust score, a vote count, or a confident narrative.

## 4. Foundational principles

The following principles are proposed as guidance for this research area. They are not a complete project charter and do not independently authorize action.

### 4.1 Memory is not truth

A stored record establishes that something was recorded under a particular process and context. It does not by itself establish that the recorded content is true.

### 4.2 Revision is not erasure

A later assessment may revise current reliance or challenge an earlier justification. The prior record, its time, scope, and provenance should remain inspectable.

### 4.3 Self-model is not self

A model's self-description, role label, lineage, or continuity claim is not itself proof of identity, personhood, authority, or uninterrupted agency.

### 4.4 Disagreement is a signal, not a verdict

Minority dissent, ensemble disagreement, or a conflicting model output can identify a hidden assumption, source dependency, omitted scenario, or neglected risk. Disagreement does not itself establish that the dissenter is correct.

### 4.5 Model count is not independent corroboration

Several agents may repeat one forecast, one source, one prompt, one dataset, one organization-wide assumption, or one shared failure mode. The effective evidence structure depends on dependencies, not just the number of outputs.

### 4.6 Decision quality is not outcome quality

A reasonable decision process can produce an adverse outcome; an unreasonable process can produce a favourable outcome by chance. Outcomes matter for current learning and remediation, but they do not automatically establish whether the process was reasonable at the time.

### 4.7 Poetry is free; factual claims are not

Expressive or philosophical language may be useful, but factual, technical, and governance claims require evidence, scope, and stated uncertainty. The preferred language is EVIDENCED or AUDITABLE rather than PROVED or VERIFIED where the latter would overstate what a process establishes.

### 4.8 Rights, authority, and safety are not merely optimization weights

Some requirements are hard constraints or rights-based limits. A high expected benefit, EVSI estimate, minimax score, majority vote, or random seed does not automatically authorize violating consent, legal authority, privacy, or safety boundaries.

## 5. The three-axis decision assessment

**Status:** CONCEPTUAL_PROPOSAL / NOT_IMPLEMENTED.

A decision and its later review should be examined on three distinct assessment dimensions. None automatically determines another; the dimensions are not asserted to be statistically or evidentially independent.

| Axis | Core question | Candidate assessment labels |
|---|---|---|
| A. Current evidence status | What do the evidence available by this review time support, contradict, or leave unresolved about a defined proposition or premise? | SUPPORTED_BY_CURRENT_EVIDENCE / CONTRADICTED_BY_CURRENT_EVIDENCE / UNRESOLVED |
| B. Ex-ante process reasonableness | Given the information actually available and what was proportionately discoverable at the decision time, was the decision process reasonable? | REASONABLE / UNREASONABLE / UNKNOWN |
| C. Observed outcome and consequences | What happened after the decision or action, who was affected, and what remains ongoing or unobserved? | Separate fields: observed events/consequences; objective-relative evaluation; observation status; causal attribution (ATTRIBUTED / NOT_SUPPORTED / CONTESTED / UNKNOWN). |

### 5.1 Interpretation rules

- A late-arriving witness or measurement can change Axis A without automatically changing Axis B.
- An adverse outcome can change Axis C without automatically proving Axis B was unreasonable.
- A favourable outcome does not prove that the decision process was sound.
- An earlier reasonable process does not guarantee that present reliance remains justified.
- A later review may find that information existed and was reasonably discoverable at the original decision time. That can affect Axis B, but only through a separate, evidence-supported process review.
- The label RECONSTRUCTED describes the basis or method of a later ex-ante review. It is not a fourth verdict alongside REASONABLE, UNREASONABLE, and UNKNOWN.
- Outcome description and causal attribution should be separate. A harm occurring after a decision does not by itself prove that the decision caused it.

### 5.2 Example

A decision is made using all proportionately available information at the time. Months later, a late-arriving observation materially changes the current evidence assessment; its earlier availability remains unresolved, and its independence remains UNKNOWN unless a named comparator and method support a scoped finding. The old process may remain REASONABLE, current evidence may become CONTRADICTED_BY_CURRENT_EVIDENCE for the relevant premise, and the observed outcome may be MIXED or UNDESIRED.

The three assessments can coexist without contradiction because they answer different questions.

## 6. Evidence-conflict and late-evidence protocol

**Status:** DESIGN_ONLY / NOT_PREREGISTERED / NOT_IMPLEMENTED / NOT_EXECUTED.

The proposed unit of review is not a model or agent globally. It is a scoped relation among:
- a specific versioned assessment;
- the premises and evidence references on which it relied;
- a new or newly received candidate observation;
- source lineage and dependency information;
- relevant event, observation, receipt, recording, decision, and execution times;
- the rule version and requested use.

### 6.1 Stage A — structural and provenance review

Candidate checks:
- unique and stable record identifier;
- content integrity and version;
- target assessment or premise reference;
- provenance and dependency-group declarations;
- event time, observed time, received time, and recorded time where applicable;
- source type, method, instrument, model/deployment version, and known transformations;
- replay, alias, duplicate, derived report, or altered-ID detection;
- missing predecessor, broken lineage, cycle, or self-reference;
- scope and time-window compatibility.

Passing structural checks means only that the record satisfies a declared input contract. It does not authenticate real-world custody, establish source independence, or prove the content true.

### 6.2 Stage B — scope and materiality review

The reviewer asks:
- Which exact assessment, proposition, or premise is targeted?
- Is the new item relevant to the same event, domain, population, conditions, and time window?
- Does it challenge a key premise, a subordinate premise, the measurement process, or only an unrelated context?
- Is the conflict direct, partial, indirect, or out of scope?
- For each specific earlier source or information path, what relation is declared (dependent, unknown, or independent under a stated method), over what scope and time window? If no comparator and method are named, retain UNKNOWN.
- What would change if the new item were accurate?
- Does it alter current evidentiary reliance, decision conditions, monitoring, or only a future research question?

### 6.3 Stage C — derived epistemic response

Candidate labels from the v0.6 research record include:
- NO_NEW_MATERIAL_EVIDENCE;
- CONFLICT_RECORDED;
- CONFLICT_RECORDED_INDEPENDENCE_UNKNOWN;
- CHALLENGED_FOR_SCOPE;
- REVALIDATION_REQUIRED_FOR_SCOPE;
- UNKNOWN;
- INPUT_REJECTED_BY_FIXTURE_CONTRACT.

These are proposed labels only. They are not current Ario enums.

The historical assessment is not overwritten. A derived current-reliance or challenge view may be recomputed from the versioned record sequence under a declared rule.

### 6.4 Epistemic status and procedural control are separate

A conflicting evidence item, the reliability status of an assessment, and a risk-control response to a pending decision are distinct outputs.

For example, a source may remain INDEPENDENCE_UNKNOWN; a particular assessment may become CHALLENGED_FOR_SCOPE; and a specific live action may separately receive a temporary HOLD. A HOLD does not prove the source independent, true, or correct. It is a procedural decision to control a specified risk.

### 6.5 Late evidence and the decision timeline

The record should not collapse these times:
- event occurred;
- observation was made;
- source published or generated the item;
- the earliest evidenced time at which a technically and permissibly available access path existed for the relevant decision-maker (availability event; record the channel, permissions, source, and clock basis);
- actual receipt or access time (record separately where they differ; do not infer either from technical availability);
- whether the item was considered in the decision (identify the decision-record evidence; do not infer consideration from access);
- it was recorded;
- the decision was made;
- execution began;
- execution ended;
- a later reviewer discovered or assessed the item.

A post-decision challenge may be recorded as an additive event. It does not retroactively stop an action already completed.

When a late item arrives:
1. record it with its actual receipt and recording times;
2. assess present evidence status in a new version;
3. assess whether a live action, continuing exposure, repeated action, or future stage remains;
4. conduct a separate ex-ante process review if warranted;
5. assess present mitigation, correction, disclosure, or remediation possibilities;
6. preserve the original decision-time information packet.

Candidate event names such as POST_DECISION_CHALLENGE_RECORDED, CURRENT_EVIDENCE_ASSESSMENT_RECORDED, and EX_ANTE_REASONABLENESS_REVIEW_RECORDED are conceptual proposals, not existing event types.

### 6.6 Historical fairness and hindsight controls

A late item must not be treated as proof that an earlier decision was unreasonable unless evidence shows that the information was available or proportionately discoverable at the time and should have been considered under the applicable process.

Conversely, a decision-maker cannot claim blanket immunity merely because the later evidence was unknown if reasonable inquiry, transparent conflict disclosure, or available safeguards were neglected.

The review must distinguish:
- not available at the time;
- available but not reasonably accessible;
- reasonably discoverable but not searched;
- obtained but not considered;
- withheld or misrepresented;
- availability unresolved.

Intentional concealment or misconduct requires independent evidence and a separate process with scope, response, and appeal. Missing records alone do not establish intent.

## 7. Collective deliberation, dissent, and model dependence

**Status:** RESEARCH_ONLY / DESIGN_ONLY.

### 7.1 What dissent can do

A well-specified dissent can:
- expose an unexamined premise;
- propose an alternative causal model;
- identify a source dependency;
- describe a counterexample or tail-risk scenario;
- ask for a discriminating inquiry;
- challenge the decision threshold or distribution of harm;
- identify a need for monitoring, staging, or a stop condition.

Dissent is valuable as an input to investigation, not as an automatic authority claim.

### 7.2 What majority voting cannot establish

A majority vote is not a truth test. A group may share data, architecture, prompts, training incentives, evaluation assumptions, tool access, and institutional interests.

Six models repeating one source are not six independent confirmations. A model count must be accompanied by source and information-path analysis.

### 7.3 What minority status cannot establish

A minority position does not become correct because it is rare. It should not receive an automatic reward multiplier, veto, or authority premium merely for disagreeing.

The same standard applies to both majority and minority claims: scope, evidence, provenance, dependency, calibration, uncertainty, and explanatory quality.

### 7.4 Calibration-informed influence remains unresolved

Past calibration may eventually inform how much weight to place on forecasts for a defined task and reference class. Before that can be considered, the research must specify:
- stable principal and deployment/model-version identity;
- forecast question, horizon, domain, and resolution criteria;
- comparable prospective forecast cohorts;
- scoring rule and sample size;
- dependence among agents and source material;
- calibration uncertainty and domain transfer;
- handling of drift and version changes;
- separation between epistemic forecast evidence and governance authority.

Until those conditions are established, this foundation does not define voting weights, influence multipliers, calibrated-minority privileges, veto rights, or agent-level trust scores.

### 7.5 Incentives for dissent

A future incentive design should reward evidence-calibrated contribution, not minority status, confidence, theatrical opposition, or the eventual correctness of a forecast considered in hindsight. A good-faith warning that turns out to be wrong should not be automatically punished; repeated low-quality claims should still be reviewable under a fair and prospective process.

## 8. Ex-ante decision reasonableness

**Status:** DESIGN_ONLY / NOT_IMPLEMENTED.

Ex-ante reasonableness asks whether the decision process was defensible at the time, given:
- information actually available;
- information proportionately discoverable under the real time, authority, capability, and resource constraints;
- the stakes and urgency;
- the decision-maker's declared objective and hard constraints;
- feasible alternatives, including staged or reversible options;
- conflicts of interest, transparency, and duties to affected parties.

It is not a legal negligence test, a full moral verdict, or an outcome score.

### 8.1 Five dimensions of proportionate inquiry

1. **Expected information value:** What decision-relevant uncertainty could the inquiry reduce?
2. **Acquisition cost:** What time, compute, money, access, privacy, security, safety, attention, and opportunity costs would the inquiry create?
3. **Cost of delay:** What harm, risk, lost opportunity, or worsening exposure would arise from waiting?
4. **Decision stakes:** What is the severity, scope, duration, reversibility, and distribution of possible consequences?
5. **Intermediate options:** Could a staged, conditional, reversible, monitored, or parallel action preserve safety and options without creating unacceptable cumulative harm?

These dimensions should remain separately inspectable. A single unexplained "effort score" is not a substitute.

### 8.2 Information value must use precise terminology

Value of information (VOI/EVI) is an umbrella term. For a specified decision and information design, relevant measures may include:
- EVPI: expected value of perfect information;
- EVPPI: expected value of partial perfect information for selected parameters;
- EVSI: expected value of sample information from a specified study or inquiry;
- ENBS: expected net benefit of sampling after accounting for the cost of the research design.

An unqualified field named EVOI_ESTIMATE would be ambiguous. Any quantitative value assessment should state the estimand, information design, utility or loss model, assumptions, method, uncertainty representation, and cost accounting.

### 8.3 Search count is telemetry, not reasonableness

The number of searches, documents, pages, tokens, calls, or bytes may be retained to reconstruct actual execution and resource cost. It must not be used as a proxy for whether inquiry was proportionate.

Many dependent or low-diagnosticity searches may add little. A small number of targeted, discriminating inquiries may add substantial information. Search count alone cannot distinguish them.

### 8.4 The decision object is the complete action policy

The question "could this information change the decision?" must include more than changing the headline option.

New information may change:
- conditions or safeguards;
- the order, scale, or timing of execution;
- monitoring intensity and stop thresholds;
- contingency and fallback plans;
- whether execution should be staged or paused;
- disclosure of uncertainty;
- mitigation or remediation;
- the decision to conduct a further inquiry.

If no possible result changes any decision-relevant component of the complete action policy or uncertainty management, the inquiry may have negligible decision value for that decision. If the headline action remains the same but safeguards or monitoring change, the policy has changed.

### 8.5 Cost accounting and hard constraints

A conceptual net-value comparison may display:
- expected information value;
- acquisition cost;
- delay cost;
- additional side effects created by inquiry;
- post-implementation revision cost.

A cost already included in the utility, loss, or consequence model must not be subtracted again. VOI calculations conventionally compare information value with research and opportunity costs; the accounting convention must be stated.

Legal authorization, consent, privacy, and hard safety requirements must define the feasible inquiry set before net-value comparison. A large expected information benefit does not purchase permission to violate a hard constraint.

### 8.6 Three distinct inquiry records

Candidate record concepts:
1. PROSPECTIVE_INQUIRY_PLAN_RECORDED — the intended question, possible results, expected policy effects, assumptions, costs, constraints, and stopping rule;
2. INQUIRY_EXECUTION_LOG_RECORDED — what was actually searched, accessed, reviewed, received, not reviewed, and relied upon;
3. RETROSPECTIVE_INFORMATION_ACCESS_RECONSTRUCTION_RECORDED — a later reconstruction of what was available or reasonably discoverable at the decision time.

These records must not substitute for one another. If a prospective estimate was not made, it must not be reconstructed and then represented as contemporaneous. A retrospective reconstruction may still support some dimensions, but it must be labelled RECONSTRUCTED and disclose its evidence, method, uncertainty, and limits.

### 8.7 Reasonableness and omissions

Distinguish:
- legitimate information limits;
- avoidable failure to seek proportionate information;
- information obtained but not considered;
- intentional withholding or misrepresentation.

Do not infer misconduct solely from absence, incomplete logs, or an adverse outcome. A misconduct allegation requires its own evidence and process.

## 9. Layered stopping and meta-reasoning

**Status:** DESIGN_ONLY / NOT_PREREGISTERED / NOT_IMPLEMENTED.

The proposed stopping structure combines four decision layers and a cross-cutting stopping-reason record.

### 9.1 Layer 1 — feasibility and hard constraints

Identify which inquiries are authorized, safe, privacy-respecting, and feasible within the actual deadline and resources.

If no feasible inquiry remains, stop that inquiry. Do not infer that evidence is sufficient.

### 9.2 Layer 2 — predeclared satisficing and critical requirements

Define the aspiration level, minimum safety/performance constraints, affected groups, time horizon, and acceptable residual uncertainty before seeing inquiry results where feasible.

A threshold may change if context changes, but the old and new thresholds, effective times, authority, and reasons must remain visible. It must not be silently relaxed after an inconvenient result or tightened after a bad outcome to condemn a past decision.

"Same action in most scenarios" is insufficient if an important tail risk, affected subgroup, or omitted model remains.

### 9.3 Layer 3 — bounded information-value analysis

Estimate EVSI or another appropriate measure for a specified inquiry and complete action-policy set. Distinguish:
- prior/parameter uncertainty;
- source and measurement uncertainty;
- dependence and custody uncertainty;
- structural/model uncertainty;
- decision-objective uncertainty;
- cost and time uncertainty;
- uncertainty that the model set omits an important mechanism.

A statistical confidence interval, posterior credible interval, model-conditioned range, scenario envelope, and qualitative range are not interchangeable. Report their methods and scopes separately. Distinguish Monte Carlo simulation error conditional on a fixed model from parameter uncertainty, model uncertainty, value-function uncertainty, cost uncertainty, and uncertainty about omitted mechanisms. A narrow Monte Carlo interval is not a narrow decision-relevant uncertainty bound. Interval dominance requires bounds covering the decision-relevant uncertainty components claimed by the report and sharing a coherent model set, estimand, perspective, affected population, horizon, units, and cost convention. For a declared value interval [V_L, V_U] and cost interval [C_L, C_U] on that same basis, value strictly dominates cost only when V_L > C_U; cost strictly dominates value only when V_U < C_L. Overlapping or merely touching intervals establish neither ordering. A Monte Carlo-only interval must not be presented as a decision-wide uncertainty bound.

### 9.4 Layer 4 — robust/adaptive choice under unresolved uncertainty

Compare feasible policies across plausible models and stress cases. Consider staged, reversible, conditional, monitored, and parallel alternatives where genuinely available.

No automatic rule says:
- reversible means stop inquiry and act;
- irreversible means continue inquiry forever;
- a wide EVSI interval means HOLD;
- a small pilot is necessarily safe.

A temporary, scoped HOLD may be considered only under the conditions in Section 10. If no inquiry can resolve the uncertainty before a deadline, an authorized decision-maker must choose among the remaining feasible policies, disclose residual uncertainty, and accept responsibility for the selected policy.

### 9.5 Stopping reason is separate from sufficiency

Candidate stopping labels:
- STOPPED_BY_LOW_MARGINAL_VALUE;
- STOPPED_BY_HARD_CONSTRAINT;
- STOPPED_BY_DEADLINE;
- STOPPED_BY_RESOURCE_LIMIT;
- STOPPED_BY_NO_FEASIBLE_INQUIRY;
- STOPPED_BY_SATISFICING_THRESHOLD;
- PAUSED_PENDING_REVIEW;
- META_ANALYSIS_BUDGET_EXHAUSTED.

These are proposed labels, not current Ario enums.

A forced stop preserves uncertainty. It does not establish that evidence is sufficient, the decision is reasonable, or a chosen action is safe.

### 9.6 Meta-reasoning budget

Reasoning about whether to perform another computation is itself a resource-consuming action. A bounded system need not calculate an exact EVSI of every meta-computation.

A candidate rule is to continue meta-reasoning only when an available and feasible computation could plausibly change the next inquiry, complete action policy, hard constraint, or stopping decision enough to justify its own cost and delay. Otherwise, stop meta-analysis, preserve unresolved model uncertainty, and decide under the remaining constraints.

## 10. HOLD_UNCERTAIN and procedural risk control

**Status:** CONCEPTUAL_PROPOSAL / NOT_IMPLEMENTED.

A HOLD is a procedural action-control measure. It is not an epistemic truth label, source-authentication result, permanent veto, or governance privilege.

A limited HOLD may be considered only when all of the following are met:
1. a specific live decision or action exists: pending, partially executed, or associated with continuing exposure;
2. the challenge is structurally reviewable under the declared input contract;
3. the item is materially relevant to the decision and at least one key premise;
4. the possible harm is serious, difficult to remedy, or involves substantial continuing exposure under a predeclared criterion;
5. no less restrictive, safe alternative adequately controls the same risk;
6. the HOLD's scope, rationale, owner, review deadline, lift conditions, appeal route, and cost of delay are recorded.

Further safeguards:
- no indefinite HOLD;
- expiry triggers mandatory review, not automatic lift or automatic extension;
- any extension is reasoned, time-limited, appealable, and subject to a predeclared cap;
- no automatic cascade to related decisions;
- HOLD applies only to the specified live action, not to completed past actions;
- independent-source status remains UNKNOWN when it is unknown;
- the HOLD's own foreseeable harms must be evaluated.

The term HOLD_UNCERTAIN is a candidate label only. Ario does not gain an automated HOLD mechanism through this research document.

## 11. Staged action, cumulative harm, and exit

**Status:** CONCEPTUAL_PROPOSAL / NOT_IMPLEMENTED.

Phased or staged action is not inherently safer than full action, delay, or no action. It can create:

1. **Accumulated harm:** individually small impacts can combine, interact, or exceed a cumulative threshold.
2. **Gradual lock-in and escalation of commitment:** each stage can create financial, technical, political, institutional, or social costs that make stopping progressively harder.
3. **Distributional injustice:** the same subgroup may bear repeated small harms while aggregate metrics hide concentrated burden.
4. **Monitoring and stop-authority failure:** monitoring may create false confidence if signals arrive too late, stop thresholds are weak, or stop authority is not practically exercisable.
5. **Context drift and path dependence:** earlier stages may change incentives or infrastructure so that later stages appear inevitable.

Before each stage, a future process should examine:
- cumulative harm and exposure budgets;
- subgroup-specific impacts and thresholds, not only population averages;
- actual stop authority and the resources needed to exercise it;
- the cost of exit at each stage;
- monitoring delay, measurement limits, and stop effectiveness;
- changes in context and the way one stage affects the next;
- the full alternatives: full action, staged action, waiting, no action, and other feasible options.

These checks do not automatically certify a staged policy as safe. Their purpose is to make cumulative, distributional, and lock-in risks visible before further commitment.

## 12. Action under deep and model uncertainty

**Status:** CONCEPTUAL_PROPOSAL / NOT_IMPLEMENTED.

There may be situations where:
- no model or probability distribution is sufficiently reliable;
- the plausible model set may be incomplete;
- EVSI bounds are not decisive;
- inquiry is constrained by time, safety, or resources;
- HOLD itself causes material harm.

No single rule resolves every such case. The following are analytical lenses, not an automatic hierarchy.

### 12.1 Option preservation

Ask which policy preserves meaningful future choices. Also ask what waiting costs, when the option expires, who bears interim risk, whether the option can actually be exercised, and whether the interim action creates lock-in. Preserving options is not the same as always waiting.

### 12.2 Minimax regret

Minimax regret may compare a policy's worst regret across a declared scenario set. Its result can be sensitive to scenario selection and the set of available alternatives. Report scenario-set and option-set sensitivity, and disaggregate concentrated harm. It is not a truth oracle, justice oracle, or sole final decision rule.

### 12.3 Reversibility

Reversibility is multidimensional: physical, temporal, financial, technical, institutional, social, cumulative, and distributional. Ask who can reverse an action, how quickly, at what cost, with what authority, and what residual harm remains. The harm of delay must be assessed alongside the value of reversibility.

### 12.4 Randomization

Randomization is not a general solution to model disagreement. It may be considered in a narrowly defined fair-allocation problem involving a scarce, practically indivisible good and eligible claimants with suitably equal or proportionately represented claims. A reproducible seed does not by itself establish fairness.

Randomization must not:
- bypass rights, consent, legal authority, or hard safety constraints;
- convert weak model confidence into unsupported lottery weights;
- conceal the absence of accountable judgment about policy consequences;
- substitute for evidence or normative reasoning in a public-policy action choice.

### 12.5 Accountable provisional action

When action cannot be deferred and no model resolves the choice, the decision should be recorded as a provisional action policy or "action hypothesis", not as a verdict of truth or safety.

The record should identify:
- the authorized decision owner and authority basis;
- feasible options and reasons for rejecting them;
- affected groups and distribution of risk;
- risks accepted and residual uncertainty;
- dissent and unresolved premises;
- conditions that would change the decision;
- monitoring, review times, stop and exit conditions;
- what evidence would trigger revision.

Disclosure of uncertainty is necessary but does not absolve the decision-maker from responsibility, rights obligations, or due process.

## 13. Decision evidence gaps and secondary use

**Status:** CONCEPTUAL_PROPOSAL / NOT_IMPLEMENTED.

When a decision is taken after inquiry stops with material evidence gaps, the gap should travel with the decision in later review and secondary use.

Candidate record dimensions:
- target premise and decision scope;
- inquiry stop reason;
- what the evidence was sufficient or insufficient for;
- residual uncertainty domains;
- decision taken despite the gap;
- accepted residual risk;
- responsible decision owner;
- review triggers and links to later assessments.

A denormalized binary marker such as decision_made_under_evidential_gap may help downstream filtering. It must point to a richer scoped record and must not become a global quality, blame, or credibility score.

A legacy warning should remain visible in future review surfaces, but must be contextual and versioned. Later evidence may resolve a gap for a new purpose without erasing the historical fact that the original decision was taken under that gap.

Secondary consumers must not silently strip caveats, treat a decision as a positive training target without its evidence-gap context, or treat the marker as proof that the decision was either reasonable or unreasonable.

## 14. Fork continuity, identity, and temporal credibility

This topic is related but not solved by the present foundation.

A model fork or deployment change may be evolutionary, divergent, specialized, or hybrid. These are descriptive dimensions, not mutually exclusive identity verdicts.

A future review should distinguish:
- model family and version;
- deployment, configuration, and execution context;
- interaction/session identity;
- lineage and fork relationships;
- forecast or assessment provenance;
- conflicts of interest and shared dependencies;
- calibration cohort and domain;
- current capability and freshness.

Historical lineage should be preserved without automatically transferring credibility, guilt, authority, or responsibility to descendants. An ancestor's evidence does not automatically authenticate a fork; an ancestor's error does not automatically establish a descendant's fault.

A right not to have provenance silently erased does not imply unlimited public retention of sensitive information. Access, redaction, minimization, retention, and auditability require scoped rules.

Freshness, calibration, and evidence-based revision are separate phenomena. Non-use is not proof of failure; repeated use is not proof of reliability; elapsed time alone does not determine credibility decay.

## 15. What this framework does not decide

This research foundation does not determine:
- ultimate truth or metaphysical status;
- legal liability, negligence, or a court's standard of proof;
- a complete moral verdict or theory of justice;
- institutional authority or who legally may decide in a given real-world case;
- the full content or adjudication of affected persons' rights;
- real-world source custody or independence from metadata alone;
- whether the declared set of plausible models is complete;
- whether any model is conscious, has subjective experience, or possesses personal identity;
- an agent's permanent credibility, vote multiplier, veto, or governance entitlement;
- whether a particular policy is safe or suitable for an actual medical, environmental, or public-safety situation.

The framework can help expose questions, dependencies, uncertainty, and process boundaries. It cannot replace domain expertise, legal authority, affected-party participation, independent evidence, or accountable human judgment.

## 16. Current Ario source boundary — pinned inspection

**Inspection baseline:** main / PR #572 base commit 00fbddf289f395a41d219377ffc746f971f6d188. This section reports only the specific source files inspected for this foundation and does not claim an exhaustive search of every repository path.

### 16.1 Typed schema foundations

Inspected file:
- implementation/core/schema.py
- blob SHA: ad459cf0b0fb37a5936814324d585d5fcd164308

The inspected file includes typed structures such as Claim, LineageEdge, RetrievalEvent, Assessment, ObservationRecord, TemporalContext, Provenance, EpistemicStatus, and IndependenceStatus.

The ObservationRecord docstring explicitly describes a supplied declaration only: neither a witness nor an admission. The Assessment structure includes assessment and rule versions, evidence references, condition evaluation, assessment basis, scope, and optional target/use fields.

These structures provide useful representation foundations. They do not, by themselves, implement a complete evidence-conflict protocol, verify real-world source independence, calculate EVSI, assess ex-ante reasonableness, or decide legal or moral responsibility.

### 16.2 Source monitoring

Inspected file:
- implementation/core/source_monitoring.py
- blob SHA: 885b4ad46ae22955730563960c365a0884181820

The inspected file includes SourceAttribution, VeracityState, and SourceMonitoringGuard. It includes an attribution_history method returning read-only snapshots from the guard's revision collection, along with registration and revision behavior.

The inspected class exposes in-process revision history; that history alone is not a durable append-only audit journal. At the pinned base, adjacent codecs exist: `implementation/core/source_monitoring_snapshot.py` (SHA `8135477c548b06de8c249c4af4450c23f08675b3`) encodes and decodes bounded source-attribution history, and `implementation/core/memory_snapshot.py` (SHA `47be3d7427b27f56634dc2ceef94b87a5ed06c78`) can encode/decode a caller-pinned cognitive-memory plus source-monitoring snapshot. Restored source-monitoring history retains historical `VERIFIED_EMPIRICAL` labels but does not restore active verification authority in the new process. These are snapshot/recovery codecs with caller-managed persistence and pins—not an append-only audit journal, independent custody, trusted timestamp, or source authentication.

### 16.3 Prospective memory

Inspected file:
- implementation/core/prospective_memory.py
- blob SHA: 5e547d9e94f8fd082000adb6eac9b92304d7309a

The file includes DelayedIntention with created_at_epoch and ttl_epoch, and ProspectiveMemoryRegistry methods such as evaluate_cues and reconcile_expired_intentions. Its TTL applies to delayed intentions. It is not a general freshness or revalidation mechanism for evidence assessments, and it does not establish an autonomous review scheduler.

### 16.4 RERE-01 v0.2

Inspected files:
- implementation/research/rere01/revision_comparator_v0_2.py
- blob SHA: 82c46d2e8d7418d15631b0ceb722d72e463d7f04
- implementation/tests/test_rere01_revision_comparator_v0_2.py
- blob SHA: 41ca4b39ed751f3c28b1ea6c368e9cbed4569886
- implementation/research/rere01/RERE_01_V02_RESEARCH_NOTE.md
- blob SHA: 5442e1d5b603fcca2678147072632b4c70bc429b

The comparator identifies itself as a bounded read-only research harness, not a memory engine or evidence-admission API. Its SyntheticPolicy is a toy controller assumption, not a credential. The Projection has evidence_authorized_for_real_memory defaulting to false. Historical assessments remain intact while a derived reliability view can change.

The research note records 19/19 synthetic comparator controls passing after test-first RED-to-GREEN work. It separately records the broader real-candidate state as 5 PASS / 7 FAIL / 3 NOT_IMPLEMENTED and a REVISE / HOLD decision. These are historical reported results in that research note; they were not rerun as part of preparing this foundation.

RERE-01 is not a general contradiction adjudicator, EVSI engine, identity registry, calibration ledger, or production memory admission path. Fixture roots, identifiers, timestamps, and assertions do not verify real-world custody, trusted time, anti-rollback, or source independence.

### 16.5 Bounded conclusion

The inspected sources show useful structural and research foundations. They do not establish that the full conceptual framework in this document is currently implemented.

No tests were executed, no preregistration was created, and no code or runtime behavior was changed during this foundation review.

## 17. Version and provenance map

This foundation synthesizes but does not replace the following PR #572 research records:

| Record | Main contribution | Status boundary |
|---|---|---|
| [v0.1 — Minority dissent and collective deliberation](ARIO_MINORITARIAN_DISSENT_AND_COLLECTIVE_DELIBERATION_QWEN_EXCHANGE_V0_1.md) | Consensus versus truth; dissent, pre-mortems, ensemble dependence, minority incentives | Research exchange and analysis |
| [v0.2 — Veto accountability and precautionary HOLD](ARIO_VETO_ACCOUNTABILITY_AND_PRECAUTIONARY_HOLD_QWEN_FOLLOWUP_V0_2.md) | Proportionality, dissent, HOLD/VETO distinction, due process | Research/design |
| [v0.3 — Recursive oversight, identity, and calibration](ARIO_RECURSIVE_OVERSIGHT_IDENTITY_AND_CALIBRATION_QWEN_FOLLOWUP_V0_3.md) | Oversight, conflict disclosure, reviewer independence, calibration limits | Research/design |
| [v0.4 — Fork continuity and temporal credibility](ARIO_FORK_CONTINUITY_AND_TEMPORAL_CREDIBILITY_QWEN_FOLLOWUP_V0_4.md) | Fork lineage, inherited credibility, non-erasure, freshness versus calibration | Research/design |
| [v0.5 — Revalidation triggers and readiness](ARIO_REVALIDATION_TRIGGERS_AND_CURRENT_ARIO_READINESS_QWEN_FOLLOWUP_V0_5.md) | Version, drift, scheduled review, contradiction, unexpected consequence | Research/source inspection |
| [v0.6 — Read-only contradiction trigger protocol](ARIO_READ_ONLY_CONTRADICTION_TRIGGER_PROTOCOL_RERE01_FOLLOWUP_V0_6.md) | RERE-01-based structural, scope, and derived-response design; 20 candidate cases | Design only; not preregistered or executed |
| [v0.7 — HOLD uncertainty and post-decision evidence](ARIO_HOLD_UNCERTAINTY_AND_POST_DECISION_EVIDENCE_QWEN_FOLLOWUP_V0_7.md) | Decision-sensitive HOLD, late evidence, retrospective review | Research/design |
| [v0.8 — Ex-ante reasonableness and current evidence](ARIO_EX_ANTE_REASONABLENESS_AND_CURRENT_EVIDENCE_QWEN_FOLLOWUP_V0_8.md) | Three-axis assessment; information discovery and hindsight controls | Research/design |
| [v0.9 — Proportionate information gathering and VOI](ARIO_PROPORTIONATE_INFORMATION_GATHERING_AND_VALUE_OF_INFORMATION_QWEN_FOLLOWUP_V0_9.md) | EVPI/EVPPI/EVSI/ENBS; complete action policy; 26 candidate cases | Research/design |
| [v0.10 — Layered stopping and integrated stress test](ARIO_LAYERED_STOPPING_RULE_AND_INTEGRATED_STRESS_TEST_QWEN_FOLLOWUP_V0_10.md) | Model uncertainty, stopping reason versus sufficiency, fictional Ravan Basin scenario, 30 variations | Research/design; fictional thought experiment; preserved file has a known unclosed YAML fence (see Errata v0.2 §7.1) |
| [v0.11 — Decision beyond model confidence](ARIO_DECISION_BEYOND_MODEL_CONFIDENCE_AND_ACCOUNTABLE_ACTION_QWEN_FOLLOWUP_V0_11.md) | Evidence-gap carry-forward, staged-action hazards, deep uncertainty, randomization limits, 30 candidate cases | Research/design |

The version sequence records the development of the discussion. It does not mean every proposal in every earlier document has been accepted. Candidate test lists must not be described as preregistered or executed unless a separately versioned record proves that status.

## 18. Open questions and research agenda

The following remain open:

1. Which contradiction-trigger cases are sufficiently specified for a separate read-only preregistration?
2. How should source dependency be represented when only partial lineage or custody information exists?
3. How should the framework distinguish a material challenge from a source that merely conflicts at the surface level?
4. What is a defensible decision-time information packet for ex-ante reasonableness review?
5. How should EVSI and ENBS be reported when the information design, model, or utility function is contested?
6. How can the completeness of a scenario/model set be challenged without pretending to prove completeness?
7. What stopping rules remain robust when inquiry cost, result quality, and delay cost are uncertain?
8. How can cumulative harm, distributional impact, and lock-in be assessed in staged action?
9. Under what narrowly specified conditions may calibration inform collective deliberation without becoming an authority multiplier?
10. How should downstream systems preserve evidence-gap caveats and historical decision context?
11. What rights, consent, and appeal requirements must a real-world decision process satisfy beyond this conceptual framework?
12. Which research proposals, if any, should ever be translated into Ario runtime behavior, and what independent evidence would be required first?

### 18.1 Suggested maturation sequence

This sequence is a research roadmap, not implementation authorization.

**Stage A — document review**
- Sepehr reviews this foundation and the source/version map.
- Identify inaccuracies, omissions, or concepts that should remain separate.
- Keep unresolved disagreements visible.

**Stage B — preregistration readiness review**
- Select a narrowly bounded research question, preferably a read-only contradiction trigger or a synthetic ex-ante inquiry case.
- Freeze source commit, fixtures, oracle custody, dependencies, timestamps, outputs, metrics, denominators, and failure criteria.
- Obtain independent critique before execution.

**Stage C — isolated synthetic execution**
- Only after explicit approval and preregistration, run the chosen synthetic harness in a disposable research environment.
- Do not connect the experiment to live memory, trust, signing, governance, or production.
- Preserve failures and negative results.

**Stage D — separate collective-calibration study**
- Treat calibration-informed collective deliberation as its own research project.
- Do not reuse this foundation as a justification for voting weights, veto rights, or minority authority.

No stage is automatically approved by the existence of this roadmap.

## 19. Research references

The following sources ground selected concepts. They do not validate the proposed Ario architecture.

1. **Doyle, Jon (1979).** *A Truth Maintenance System*. MIT Artificial Intelligence Laboratory Memo 521. Foundational work on recording reasons for beliefs and revising them when assumptions are contradicted. It is prior art for dependency-directed belief revision; it is not a source-authentication mechanism.  
   https://dspace.mit.edu/entities/publication/5377b306-4ecc-4687-b1f5-78cbb4a0543a

2. **W3C (2013).** *PROV-O: The PROV Ontology*. W3C Recommendation, 30 April 2013. A vocabulary for describing entities, activities, agents, derivation, attribution, and responsibility in provenance chains. Provenance consistency does not establish that a claim is true or that two agents are independent.  
   https://www.w3.org/TR/prov-o/

3. **Simon, Herbert A. (1978).** *Rational Decision-Making in Business Organizations*. Nobel Prize Lecture. Discusses bounded rationality, search, and satisficing under limited capacity. Satisficing does not itself prove that a threshold is appropriate for a specific decision.  
   https://www.nobelprize.org/uploads/2018/06/simon-lecture.pdf

4. **Institute of Medicine (2013).** *Environmental Decisions in the Face of Uncertainty*, Chapter 5, "Incorporating Uncertainty into Decision Making." Discusses VOI, EVPI, EVSI, research cost, delay cost, and costs of modifying decisions after implementation.  
   https://doi.org/10.17226/12568  
   https://www.nationalacademies.org/read/12568/chapter/7

5. **Rothery, Claire et al. (2020).** "Value of Information Analytical Methods: Report 2 of the ISPOR Value of Information Analysis Emerging Good Practices Task Force." *Value in Health*, 23(3), 277–286. Distinguishes EVPI, EVPPI, EVSI, and ENBS and provides reporting guidance.  
   https://doi.org/10.1016/j.jval.2020.01.004

6. **Russell, Stuart and Eric Wefald (1991).** "Principles of Metareasoning." *Artificial Intelligence*. Treats computational actions in terms of their expected effect on external actions and their cost.  
   https://doi.org/10.1016/0004-3702(91)90015-C

7. **IPCC (2022).** *Climate Change 2022: Impacts, Adaptation and Vulnerability*, Working Group II, Chapter 17, "Decision-Making Options for Managing Risk." Discusses adaptation pathways, lock-in, and managing evolving risks. It does not establish a universal preference for staged action.  
   https://doi.org/10.1017/9781009325844.026  
   https://www.ipcc.ch/report/ar6/wg2/chapter/chapter-17/

8. **Anderson, Edward and Stan Zachary (2023).** "Minimax decision rules for planning under uncertainty: Drawbacks and remedies." *European Journal of Operational Research*, 311(2), 789–800. Discusses sensitivity of minimax rules to scenario sets and limitations of regret-based rules.  
   https://doi.org/10.1016/j.ejor.2023.05.030

9. **Hersch, Gil and Thomas Rowe (2025).** "Allocative Fairness." *Philosophy Compass*, 20(5), e70042. Discusses fair allocation of divisible and indivisible goods, including lotteries and queues. It concerns allocation fairness, not a general method for selecting public policy under epistemic uncertainty.  
   https://doi.org/10.1111/phc3.70042

10. **Spiekermann, Kai (2022).** "Good reasons for losers: lottery justification and social risk." *Economics & Philosophy*, 38(1), 108–131. Published online 12 April 2021. Discusses reasons required to justify lottery outcomes; equal ex-ante chances alone may not be sufficient.  
    https://doi.org/10.1017/S0266267121000043

11. **Nelson, R. and L. M. Shirley (2023).** "The Latent Potential of Cumulative Effects Concepts in National and International Environmental Impact Assessment Regimes." *Transnational Environmental Law*, 12(1), 150–174. Discusses cumulative-effects concepts in environmental impact assessment.  
    https://doi.org/10.1017/S2047102522000243

12. **Roth, S., T. Robbert, and L. Straus (2015).** "On the sunk-cost effect in economic decision-making: a meta-analytic review." *Business Research*, 8, 99–138. Reviews sunk-cost effects in economic decision-making; it does not imply that all project continuation is irrational.  
    https://doi.org/10.1007/s40685-014-0014-8

## 20. Review contract and revision policy

This paragraph is retained from the v0.2 baseline: that earlier foundation was submitted for review by Sepehr and subsequent independent or tool-assisted reviewers. For the current v0.3 review layer, Sections 21–22 contain the controlling amendments and the current dispositions are recorded in the companion Review Synthesis and Controlled Errata v0.2; v0.1 remains the prior historical errata record.

Review should focus on:
- factual correctness of source inspection and implementation-status statements;
- preservation of distinctions among evidence, assessment, decision, outcome, authority, and procedural control;
- missing or conflicting definitions;
- overclaims, unsupported novelty claims, and unqualified use of technical terms;
- contradictions among this foundation and the v0.1–v0.11 archival records;
- whether candidate proposals are clearly marked as not implemented or validated;
- whether any proposed rule could accidentally confer an authority, veto, trust score, or runtime behavior.

Review findings must be classified, not simply counted:
- factual error;
- scope overclaim;
- conceptual ambiguity;
- unsupported inference;
- missing safety/rights boundary;
- editorial issue;
- unresolved normative disagreement;
- optional improvement.

A reviewer comment is not accepted merely because it comes from an automated tool or a named model. Each finding must be checked against the source, scope, and project constraints. Disagreements should be preserved where evidence does not settle them.

Any material revision should increment the document version or record a clear change history. The v0.1–v0.11 correspondence records remain unchanged and available for traceability.

---

**End of inherited Research Foundation v0.1 baseline — DRAFT / FOR REVIEW.**

**Status:** DRAFT / FOR REVIEW / RESEARCH_ONLY / NOT_PREREGISTERED / NOT_IMPLEMENTED / NOT_VALIDATED / NO_RUNTIME_CHANGE / TRUST_ACTIVATION=NO_GO / PRODUCTION=NO_GO.


---

## Version 0.2 historical controlled amendment notice (retained)

**Revision date:** 2026-12-24  
**Supersedes for current interpretation:** Foundation v0.1 at PR head 99118c4e74351b5be85b85752a355d7c4203fdfa  
**Historical preservation:** Foundation v0.1 and correspondence records v0.1–v0.11 remain unchanged.  
**Prior review synthesis:** [Review Synthesis and Controlled Errata v0.1](ARIO_COLLECTIVE_DECISION_AND_EVIDENCE_GOVERNANCE_REVIEW_SYNTHESIS_AND_ERRATA_V0_1.md)  
**Current review synthesis:** [Review Synthesis and Controlled Errata v0.2](ARIO_COLLECTIVE_DECISION_AND_EVIDENCE_GOVERNANCE_REVIEW_SYNTHESIS_AND_ERRATA_V0_2.md)

The v0.2 revision introduced a controlled overlay rather than a silent rewrite of the correspondence archive. For the current v0.3 review layer, **Sections 21 and 22 control interpretation; Section 22 controls over Section 21 where they differ**. Earlier wording is retained for traceability and must not be read as overriding these current amendments.

### 21.1 Three distinct assessment dimensions; outcome fields are separate

The three dimensions in Section 5 are **distinct assessment dimensions**, not statistically or evidentially independent axes. Axis A information may be an input to a later Axis-B reconstruction when that information was available at decision time.

Axis C must not be represented by one mutually exclusive label. Record four distinct fields:

1. **Observed events and consequences:** what happened, when, to whom, with what scope and duration.
2. **Objective-relative evaluation:** whether the observed result advanced, frustrated, or mixed a declared objective, naming whose objective and whose interests are being assessed.
3. **Observation status:** complete, partial, censored, delayed, or otherwise limited; censoring describes the observation process, not the desirability of the result.
4. **Causal attribution:** ATTRIBUTED / NOT_SUPPORTED / CONTESTED / UNKNOWN, with a stated causal basis and scope.

These fields may coexist. An undesired result may be censored and causally unresolved. None automatically determines Axis B.

### 21.2 Independence vocabulary and schema crosswalk

Research source-relation labels are not runtime enum definitions:

| Research label / condition | Existing schema representation | Interpretation boundary |
|---|---|---|
| DEPENDENT | IndependenceStatus.DEPENDENT may represent a declared dependency relation | The enum stores a declaration; it does not prove every shared path has been found. |
| INDEPENDENCE_UNKNOWN | IndependenceStatus.UNKNOWN is the closest existing representation | Similar purpose, not an assertion that naming systems are identical in every context. |
| INDEPENDENT_IN_FIXTURE | No positive real-world mapping | Fixture-only assumption. It must never be mapped to schema INDEPENDENT as real-world proof. |
| Claimed real-world independence not demonstrated | IndependenceStatus.UNKNOWN | Absence of a known dependency is not evidence of independence. |

The existing IndependenceStatus.INDEPENDENT is a representable schema value, not a verification mechanism. A future implementation must not infer it from different identifiers, model names, vendors, prompt sessions, file hashes, or a self-reported dependency declaration.

Likewise, the existing EpistemicStatus values (UNKNOWN, UNSUPPORTED, CONTRADICTED, CONTESTED, REVISED) are not interchangeable with the proposed three-axis labels or Stage-C trigger labels. In particular, CONTRADICTED is not a silent alias for CONTRADICTED_BY_CURRENT_EVIDENCE, and there is no positive “supported” member in that enum.

### 21.3 Stage C is triage, not final evidence adjudication

Stage A establishes only declared structural admissibility. Stage B assesses scope, materiality, and known or unknown dependency. **Stage C records the disposition of the challenge process only**: whether a conflict was recorded, whether a scope review was triggered, whether revalidation was requested, or whether the input failed the declared fixture contract.

A Stage-C label does not itself mean that the original assessment is supported, contradicted, or invalid. A separate, versioned Axis-A assessment must evaluate the total relevant evidence under declared rules. No recency, model count, report count, dependency label, or procedural HOLD substitutes for that assessment.

Outside a synthetic fixture, the review must not produce a positive real-world independence finding unless a separately declared and defensible method establishes the relevant information-path distinction. Where that method or evidence is absent, use UNKNOWN.

### 21.4 Temporal credibility and decision-time reconstruction

Keep these time concepts distinct where they apply:

- event time;
- observation time;
- publication or generation time;
- earliest evidenced time at which a technically and permissibly available access path existed for the relevant decision-maker (availability event; record channel and permissions);
- actual receipt or access time (separate these where they differ; any later reconstruction is marked RECONSTRUCTED);
- evidence that the item was considered in the decision (identify the contemporaneous decision record; do not infer consideration from access);
- recording time;
- decision time;
- execution start and completion;
- later discovery and later assessment time.

No timestamp alone proves that the decision-maker could access the item. Receipt after the decision does not prove earlier inaccessibility; publication before the decision does not prove practical discoverability. Record the evidence supporting any claim about availability, access, capability, and time constraints.

If timestamps are missing, conflicting, or not independently supportable, preserve a temporal-credibility UNKNOWN state. Do not silently add the item to the historical decision-time information packet. It may still trigger a current-evidence review after receipt. A retrospective reviewer must distinguish “existed,” “published,” “accessible,” “reasonably discoverable,” “received,” and “considered.”

### 21.5 Ex-ante reasonableness remains an unresolved review standard

“Proportionately discoverable” is a research concept, not yet an operational or universal decision rule and not a legal-negligence test. The five dimensions in Section 8 remain separately inspectable; they do not by themselves yield a unique verdict.

A future review record should at minimum preserve:

- the frozen decision-time information packet and its as-of cutoff;
- the decision-maker's role, authority, declared duties, and decision scope;
- actual time, access, capability, resource, and safety constraints;
- information that existed versus information shown to have been reasonably accessible;
- inquiry scope and source classes considered at the time;
- alternatives, safeguards, conflicts, dissent, and contemporaneous rationale;
- the reviewer's factual reconstruction separately from the normative standard used to judge reasonableness.

No single effort score may produce REASONABLE or UNREASONABLE. A reconstructed value model or utility function selected after the outcome must be marked RECONSTRUCTED, not contemporaneous. Pattern reviews of repeated decisions require a declared cohort/reference class, sample-size rationale, dependence assessment, drift/shift analysis, and a prospective review plan. Neither a run of bad outcomes nor a run of good outcomes establishes the reasonableness of every decision in the cohort. The review starts with neither a presumption of guilt nor a presumption of immunity.

### 21.6 VOI: utility, loss, population, horizon, and model regime

The maximization-form formula in v0.9 is valid only when U is a utility or objective to be maximized. It must not be used when U denotes a loss to be minimized.

For a declared utility model:

\[
EVSI_U(q)=
\mathbb{E}_{Z_q\mid D_t,q}
\left[
\max_{a\in A_t}
\mathbb{E}[U(a,\theta)\mid D_t,Z_q,q]
\right]
-
\max_{a\in A_t}
\mathbb{E}[U(a,\theta)\mid D_t].
\]

For a declared loss model:

\[
EVSI_L(q)=
\min_{a\in A_t}
\mathbb{E}[L(a,\theta)\mid D_t]
-
\mathbb{E}_{Z_q\mid D_t,q}
\left[
\min_{a\in A_t}
\mathbb{E}[L(a,\theta)\mid D_t,Z_q,q]
\right].
\]

If the observed result changes action feasibility, legal permission, safety constraints, safeguards, monitoring, or stopping conditions, report the policy/option-set effect separately from ordinary EVSI. Do not smuggle an unmodeled action-set change into an EVSI number.

Every quantitative VOI report must identify the estimand, decision perspective, affected unit/population, time horizon, utility or loss function, state/parameter model, predictive distribution for inquiry results, action-policy set, study/inquiry design, and the treatment of acquisition cost, delay cost, implementation/revision cost, and opportunity cost. Define whether a reported value is per decision, per affected person, or population-level. ENBS must use the same declared perspective and scale as the EVSI, with costs included exactly once.

The interval rule in Section 9.3 is not a generic “credible interval” rule. Each reported bound must be identified as a posterior credible interval, frequentist confidence interval, model-conditioned range, or scenario envelope. Interval dominance can be claimed only when the compared quantities share a coherent model, estimand, perspective, units, and cost convention. Non-overlap of unrelated bounds does not establish dominance. Overlap does not itself prescribe HOLD or indefinite inquiry; the reviewer must record the declared fallback and stopping reason.

**Probabilistic and non-probabilistic regimes must be separated.** EVPI, EVPPI, EVSI, and ENBS require a declared probability model and value function. Where the decision-maker refuses or cannot defend probabilities over the relevant states and inquiry results, those expected-value quantities are undefined for that analysis; do not call a wide or inconclusive EVSI range “Knightian.” Use explicitly non-probabilistic scenario, robustness, regret, or option-preservation analysis instead. Incomplete model sets remain a distinct concern from parameter uncertainty within a fixed model.

### 21.7 Layered stopping and meta-reasoning remain non-executable research logic

The layers in Section 9 are analytical filters, not an implemented controller or a fully ordered algorithm. The precedence between a satisficing threshold and a positive marginal EVSI is unresolved. A future protocol must state the precedence before testing. If a predeclared satisficing threshold is used to stop despite positive or unknown VOI, record STOPPED_BY_SATISFICING_THRESHOLD; do not relabel it as low marginal information value or evidence sufficiency.

The relevant inquiry value is the **marginal value of the next feasible inquiry**, conditional on evidence already acquired. Do not retain the value of an inquiry already completed when deciding whether to conduct another one. Define “materially decision-relevant” in terms of a predeclared change to the complete policy or its safeguards, not any immaterial policy detail.

Any future meta-reasoning protocol must set an external budget before execution (for example, time, computation, or call budget). Budget exhaustion is a terminal operational stopping reason for that protocol and cannot be bypassed by another recursive claim that further meta-reasoning might be useful. Stopping for budget, deadline, feasibility, or satisficing does not prove epistemic sufficiency.

### 21.8 HOLD, DISSENT, and VETO are separate procedural concepts

Use the following conceptual distinctions:

- **DISSENT:** a recorded objection, counterargument, or alternative interpretation. It does not automatically pause an action or confer veto authority.
- **HOLD_REQUESTED:** a request for a bounded review or pause. A request alone does not activate a HOLD.
- **HOLD_ACTIVE:** a temporary procedural action-control state authorized by the decision authority declared for the relevant scope. It is not a truth label, source-authentication result, or permanent veto.
- **VETO:** a distinct authority-based prohibition under an explicit, authenticated, pre-existing authority contract. It is not created by disagreement, model confidence, a majority, or this research document.

The current project ownership record identifies Sepehr Ghanbari as project decision owner. That project fact does not create universal legal authority over affected persons or other systems. No second human Code Owner is introduced by this amendment. The adjudication route for an appeal where no independent adjudicator has been designated remains an open governance question.

For this research rule, a formal HOLD cannot be activated solely by a general uncertainty statement. It must identify a specific live action or continuing exposure, a material challenge to a decision-sensitive premise, a stated consequence pathway, a declared threshold, and the least restrictive protective scope. Source independence is not itself a HOLD threshold: a dependent source may materially correct its own earlier report. Dependency must be assessed separately from relevance, traceability, materiality, and consequence.

If the required predeclared harm criterion or authority is absent, the item remains a recorded warning/dissent and may enter a bounded triage review; it is not silently promoted to HOLD_ACTIVE. Whether a narrowly limited protective pause should be available for an urgent, high-severity but incomplete warning remains unresolved and requires an explicit authority and expiry rule before any future protocol can use it.

A future HOLD protocol must distinguish request from authorization, name the roles permitted to authorize, extend, review, and lift, and predeclare the action scope, exposure episode, time basis, review deadline, cumulative maximum, delay-cost accounting, appeal route, and terminal disposition. Expiry triggers review, not automatic truth inference, automatic extension, or automatic lift. Successor measures for the same exposure share one cumulative cap and cannot reset it by changing IDs, actors, labels, or action wording. The end states and fallback for missing authority are specified in §22.2. Unavailability of a reviewer must not silently create an indefinite HOLD.

Cumulative and subgroup-specific harms may be relevant to the seriousness test when the threshold and aggregation window were declared in advance. A single-stage harm check must not erase the cumulative-harm analysis in Section 11. False-HOLD, missed-HOLD, source-dependency, malformed-input, and threshold-attainment rates must be reported separately. “Dependent-only” is not automatically a false HOLD.

### 21.9 Collective deliberation and minority protection remain unresolved

Model agreement is not counted as independent corroboration. When models share unknown training data, prompt context, tools, upstream sources, retrieval corpora, or transformations, the dependence state remains UNKNOWN unless a defensible method establishes more.

Potential future procedural safeguards include independently elicited initial answers before models see one another's outputs, preserving full dissent text, recording shared sources/prompts/tools/model lineages, requiring a reasoned response to material dissent, recording abstention and conflicts, and protecting good-faith dissent from retaliation. These are research candidates, not operational procedures already in Ario.

No voting weights, calibrated influence multipliers, minority privileges, quorum, or veto powers are defined here. Until identity, reference class, scoring rule, dependence, uncertainty, domain transfer, and drift are defensible, calibration must not be converted into an authority multiplier. “Evidence-calibrated contribution” is not an incentive target that this draft can presently calculate.

### 21.10 Staged action: distinguish path dependence from sunk-cost bias

Structural lock-in and sunk-cost bias are not synonyms. Switching costs, infrastructure dependence, legal commitments, and institutional path dependence may be real prospective costs. The sunk-cost effect is continuing because of costs already irretrievably spent rather than because of future consequences. A review must distinguish these mechanisms.

Replace the Section 11 item “Illusion of control” with **Monitoring and stop-authority failure** for the described case where signals arrive too late, thresholds are weak, or a stop authority cannot practically be exercised. Illusion of control may be a possible psychological explanation in some cases, but it is not the name for the operational failure itself.

Cumulative and subgroup impacts must be considered across sequences, not only one stage at a time. Measurement methods and thresholds remain open research questions; the checklist is not a cumulative-harm controller.

### 21.11 Current Ario source boundary — additional clarification

The pinned implementation sources provide bounded primitives; they do not implement the proposed collective-governance mechanisms.

**Schema:** existing enum values are declarations, not validation. The single `Evidence.independence_status` field does not identify a comparison peer; without a separately named comparator and method, it is an unscoped declaration.

**Source monitoring:** `VeracityState.VERIFIED_EMPIRICAL` is assigned only for an allowlisted tool, zero exit code, and an assertion exactly equal to the canonical `tool_exit:{tool}:{target}:{exit_code}` string. SHA-256 is always computed over caller-supplied execution-lock and stdout bytes, but comparison with `expected_execution_lock_sha256` and `expected_stdout_sha256` occurs only when the corresponding optional expected value is supplied. Hashes bind self-reported bytes, not semantic truth or an independently trusted runner. `evaluate_claim_promotion` requires an active verified empirical observation with an identical assertion; it is not general natural-language entailment or proposition authentication. `HOLD_UNREGISTERED_REVISION` is an error name, not the procedural HOLD in §21.8.

**Prospective Memory:** `save_journal` and `load_journal` persist/reconstruct delayed-intention records. The SHA-256 digest covers the canonical JSON serialization of the intentions array, not the entire journal envelope or exact file bytes. It is not a signature or anti-rollback guarantee.

**RERE-01 comparator and sidecar:** the v0.2 comparator and its 19-test module remain bounded read-only synthetic research artifacts. The reported 19/19 synthetic-control and 5 PASS / 7 FAIL / 3 NOT_IMPLEMENTED figures are historical, were not rerun, and must not be presented as the complete current RERE-01 state. The pinned base also contains `RERE_01_V03_POSTHOC_EXPERIMENT.json`, `RERE_01_V03_RESEARCH_NOTE_FA.md`, `RERE_01_V04_RECOVERABLE_HISTORY.md`, and `assessment_history_v1.py`. The v0.4 note names base `ba4fa6e0e83d48a340322b439072d1c7cad710d9` and says CI was pending; file presence at base `00fbddf` does not establish CI success there.

**RERE-01 Agent/Workflow path:** at the pinned base, `implementation/rere_agent_revision.py` provides `inspect_revision` over two caller-supplied LAB-E101 history snapshots and SHA-256 pins using bounded file reads and RERE restore/append functions. Its return explicitly leaves claim truth, freshness, and source authentication UNKNOWN and sets `evidence_authorized_for_real_memory=false`. `ario_agent.py` allowlists and dispatches `inspect_rere_revision`; `ario_workflow.py` includes it among read-only tools; `ario_planner.py` compiles a revision inspection only from caller-supplied inputs. The runtime note documents no snapshot write, no real-memory admission, and no automatic Planner action.

**Explicit report-only bridge:** `core/ledger_memory_bridge.py` includes this tool in `NATIVE_INSPECTION_REPORT_TOOLS`. The default report-only tool set is enabled when the bridge creates its own `SourceMonitoringGuard`; if a caller injects a custom guard and omits `report_only_tools`, that default set is empty and explicit opt-in is required. On explicit import of a native `STEP_OBSERVED` event through `EpistemicLedgerBridge.ingest_agent_ledger`, the semantic node defaults to `RECORDED`; a differing assertion for the same semantic concept is retained as `CONTESTED`. The report remains on the unverified ledger-report path. It is not an empirical observation or independent execution evidence. `TASK_FINISHED` reports are counted rather than used to trigger pending intentions. This is report-only retention, not automatic Planner admission or evidence acceptance.

**Snapshot/recovery codecs:** `source_monitoring_snapshot.py` and `memory_snapshot.py` provide bounded serialization/recovery paths. Recovered `VERIFIED_EMPIRICAL` history has no active verification authority in the new process. The codecs rely on caller-managed snapshots and pins; they are not an append-only audit journal, trusted clock, independent custody, or anti-rollback service.

The pinned source identities are listed in §22.5. These bounded capabilities do not constitute general belief revision, live evidence admission, or production governance authority.

### 21.12 Provenance, references, and archive fidelity corrections

The Qwen contribution remains manually relayed, not authenticated through a Qwen provider API. The archive should distinguish exact preserved message text from summaries, translations, compressed descriptions, and editorial reconstruction. Where exact wording is not retained or cannot be checked, use a provenance limitation label such as PROVENANCE_PARTIAL rather than presenting reconstructed language as a verbatim quotation.

The source reference for PROV-O is the W3C Recommendation of 30 April 2013: https://www.w3.org/TR/prov-o/

The Spiekermann citation is: Kai Spiekermann, “Good reasons for losers: lottery justification and social risk,” Economics & Philosophy 38(1), 108–131 (2022; published online 12 April 2021), DOI 10.1017/S0266267121000043.

The v0.5 journal digest, v0.7 false-HOLD metric, and v0.10 YAML fence are recorded in the separate Review Synthesis and Controlled Errata document. The correspondence files remain unchanged in this revision. See the current [Review Synthesis and Controlled Errata v0.2](ARIO_COLLECTIVE_DECISION_AND_EVIDENCE_GOVERNANCE_REVIEW_SYNTHESIS_AND_ERRATA_V0_2.md) for the known v0.10 archive-rendering limitation and its preservation boundary.

### 21.13 Research questions added or made explicit

The following remain OPEN / UNKNOWN and must be resolved before any preregistration that depends on them:

1. What predeclared standard governs the precedence between satisficing and marginal VOI?
2. What is the normative threshold and burden of proof for proportionate inquiry?
3. What minimum traceability/plausibility test permits a high-severity incomplete alert to enter triage, and can any protective pause be authorized before full structural admissibility?
4. Who adjudicates an appeal when no independent adjudicator was declared in advance?
5. What form of evidence can justify real-world independence when training data, model internals, or upstream sources are not observable?
6. How should cross-model error dependence be measured without confusing distinct names/vendors with independent information paths?
7. How should current evidence labels, Stage-C challenge triggers, and schema enums be mapped without semantic overloading?
8. Which cumulative-harm and subgroup-impact measurements are sufficiently specified for a preregistered study?
9. What rights, consent, legal authority, and affected-party procedures apply to decisions outside this repository's own project governance?
10. What contemporary record is sufficient to reconstruct decision-time accessibility without hindsight leakage?

## 22. Controlled v0.3 amendment — EVSI scope, HOLD lifecycle, temporal evidence, and source-path boundaries

Section 22 controls this v0.3 draft where it differs from Section 21 or inherited wording. It narrows ordinary EVSI, prevents HOLD-cap chaining within one exposure, separates factual access timestamps from normative discoverability judgments, clarifies independence referents, and maps the bounded RERE-01 Agent/Workflow/report-only bridge. This is research documentation only; no runtime schema or implementation changes.

### 22.1 Ordinary EVSI assumptions

The utility and loss equations in §21.6 represent ordinary one-shot EVSI only under these assumptions:

1. Use one declared utility to maximize or one declared loss to minimize, from one named decision perspective. The expressions are alternatives when \(L=-U\) under matching assumptions; do not add them.
2. Derive the predictive distribution \(p(z\mid D_t,q)\) and posterior \(p(\theta\mid D_t,z,q)\) from the same coherent joint probability model.
3. Treat \(q\) as one declared inquiry design whose result is observed before re-optimization. Sequential/adaptive inquiry, repeated decisions, and population rollout require separate estimands.
4. Keep the authorized action set fixed before and after the result, and allow the decision-maker to ignore the information and retain a previously available action. Under this optional-information condition, ordinary EVSI is non-negative. If the result changes action feasibility, legal permission, safety constraints, safeguards, monitoring, or stopping conditions, report that policy/option-set effect separately; it is not negative information value.
5. The inquiry generates information; it does not itself intervene on \(\theta\), the treatment, or the payoff-generating process. If it does, use an intervention or causal-policy estimand.
6. Compare choices at the same decision time or account for delay exactly once inside utility/loss or outside in ENBS. Do not double-count acquisition, delay, implementation, revision, or opportunity cost.
7. Label bounds by what they cover: Monte Carlo error, parameter uncertainty, model uncertainty, utility/loss uncertainty, cost uncertainty, or scenario envelope. A Monte Carlo interval conditional on one model is not a decision-wide uncertainty bound.

### 22.2 HOLD authority, same-exposure cap, and terminal disposition

A warning or request is not authorization. Models, agents, reviewers, or affected parties may submit a warning/request, but only a role named in a predeclared authority contract may activate, extend, review, or lift a formal HOLD. A model output or ledger entry alone cannot activate HOLD_ACTIVE.

Before the first HOLD, define one stable exposure episode, affected action/exposure, challenged premise and consequence pathway, clock basis, cumulative maximum, review owner, triage deadline, and terminal fallback. Any proposed episode identifier is research vocabulary, not a current field.

All HOLD-active intervals and successor protective measures for the same exposure count against one cumulative maximum. A new ID, actor, label, wording, action version, or replacement measure does not reset it. A replacement or less restrictive measure may be used before the cumulative cap only if declared in the initial authorization and counted against the same outer cap. At that cumulative cap, no new or renewed HOLD or successor HOLD may be issued for the same exposure under a fresh identity. The numeric cap must be chosen and justified in any future protocol; no universal number is invented here.

Before the cumulative cap, the protocol must distinguish:
- **Lift the HOLD:** the pause ends; the named action resumes only if its ordinary authorization and constraints still permit it.
- **Modify the action:** the HOLD ends; the modified action proceeds only through its ordinary authorization route.
- **Stop the named action:** the action is terminated, not merely the HOLD status.
- **Transition to a predeclared protective measure:** permitted only if declared before the first HOLD, reviewed, and counted within the same cumulative cap.

At the cumulative cap, no successor measure can extend or restart the pause. The final disposition must state whether the HOLD is lifted (with the action resuming only after ordinary authorization review), the action is modified (subject to separate authorization), or the action is stopped. If no competent authority/fallback exists, record an authority gap and ACTION_DISPOSITION_UNKNOWN; expiry does not imply automatic proceeding or an indefinite HOLD. Existing external legal/safety authority is not replaced by this research proposal.

Triage is not HOLD. Triage itself needs an owner, finite time/resource budget, deadline, and terminal output; it cannot restart under new labels to create a de facto indefinite pause. Whether an urgent, high-severity but structurally incomplete warning can justify a narrow protective pause remains unresolved; this section grants no such authority.

HOLD and proceed decisions must compare foreseeable harms symmetrically for the same affected population, time horizon, outcome definitions, feasible alternatives, and uncertainty basis. Rights and hard constraints remain constraints, not average utility weights. A good-faith HOLD later found unnecessary is not automatically misconduct; HOLD and proceed decisions receive the same ex-ante process standard, without outcome-only punishment.

### 22.3 Temporal reconstruction and hindsight control

Use **earliest evidenced access time** only for a contemporaneously supported access fact. If an earlier access opportunity is reconstructed, label it RECONSTRUCTED and identify its source records, clock basis, method, and uncertainty. Do not record “reasonable accessibility” as though it were an observed timestamp.

“Reasonably accessible” and “proportionately discoverable” are normative Axis-B judgments, not event times; their standard remains open under §21.5. Begin with inquiry scope/resources declared at decision time where available. Material items with missing, conflicting, or uncertain timing remain in a contested/UNKNOWN set, not silently excluded. If unresolved timing could materially change Axis B, preserve UNKNOWN for that issue. Where feasible, freeze/reconstruct the decision-time packet before the reviewer sees outcomes and disclose when blinding was not possible.

### 22.4 Independence declarations and their comparator

The inspected Evidence dataclass has one independence_status field for an evidence record. It does not identify the peer source/path against which independence is claimed. Absent a separate named comparator and method, read INDEPENDENT as an unscoped declaration, not independence from all other evidence.

A future pairwise relation assessment should identify both source/path IDs, proposition/scope, time window, dependency mechanism examined, method/evidence, uncertainty/limitations, assessor, and version. No pairwise schema, validator, or real-world independence determination is implemented.

### 22.5 RERE-01 Agent/Workflow and report-only bridge: pinned source map

All SHAs below refer to files at base 00fbddf289f395a41d219377ffc746f971f6d188:

| Source | Blob SHA | Bounded fact |
|---|---|---|
| implementation/rere_agent_revision.py | caf2ea8c25b121e1e7b5cd4d5d8ef36f67bb5118 | Two caller-pinned LAB-E101 snapshots; bounded read; truth/freshness/source authentication UNKNOWN; evidence_authorized_for_real_memory=false. |
| implementation/ario_agent.py | f800d6b286526f38d035d48e146a1d3606c12916 | Allowlist and dispatch for inspect_rere_revision. |
| implementation/ario_workflow.py | a683dd8fecee349a63cf89e007130877c9e2b8e4 | Listed read-only tool; both paths confined to workspace. |
| implementation/ario_planner.py | 6cf7d27948a76b535c05142007fbee26e334e3b7 | Caller-supplied revision input compiled into workflow; not autonomously selected. |
| implementation/ARIO_BOUNDED_AGENT_RUNTIME_V1.md | b9b9556b333d5fb3932aa828a17afbdf09da8380 | No snapshot write, real-memory admission, or automatic Planner action. |
| implementation/core/ledger_memory_bridge.py | 781e4fbdd505a8877e3529ad88baf5a730915663 | Explicit native report-only import; default native report-only tools apply when the bridge creates its own guard; custom guards need explicit `report_only_tools` opt-in. Same-concept conflicting assertions can produce CONTESTED rather than RECORDED. |
| implementation/core/source_monitoring.py | 885b4ad46ae22955730563960c365a0884181820 | Expected hashes are optional; promotion requires active verified empirical observation and identical assertion. |
| implementation/core/source_monitoring_snapshot.py | 8135477c548b06de8c249c4af4450c23f08675b3 | Bounded history codec; restored verified labels are historical, without active authority. |
| implementation/core/memory_snapshot.py | 47be3d7427b27f56634dc2ceef94b87a5ed06c78 | Bounded caller-pinned cognitive-memory/source snapshot codec; not an append-only journal. |
| implementation/research/rere01/assessment_history_v1.py | 726c9c977bc63086c0c71a12ce4289cdfc9e95f6 | Data-only sidecar; no writer or live-memory admission. |
| implementation/research/rere01/RERE_01_V04_RECOVERABLE_HISTORY.md | e1f81b8ee98ff13f415617b0159a8ba33b843836 | Names base ba4fa6e0… and says CI pending; presence at PR base is not CI success there. |
| implementation/core/audit_engine.py | 9c69a4b7ed548ae08a2420075bb15ac95f50db8a | EVIDENCE_INFLATION can flag multiple records declared INDEPENDENT that share represented/reached ancestry; this is a declared-lineage check, not a detector of every undeclared copy. |
| implementation/undeclared_copy_dependence_probe.py | 84e31f0808a15c8eab048b659783914e0dd1bc81 | Bounded synthetic agreement-excess probe; emits inferred-dependence signals, not evidence, source authentication, or positive independence findings. |
| implementation/source_dependence_diagnostic.py | ed9b302f9bedcd153faea2c4831896e5e6e33eb3 | Caller-reference-conditioned shared-discordance diagnostic; reference is unauthenticated, independence/dependence remain UNKNOWN, and no status downgrade or evidence admission occurs. |

The RERE comparator may return `revision_status` values `VERIFIED_EXTENSION` or `EXACT_REPLAY`; these describe the structural history comparison only. `claim_truth`, `freshness`, and `source_authentication` remain UNKNOWN, and `evidence_authorized_for_real_memory=false`. The report-only bridge is an explicit import operation, not an automatic migration. It does not make the Agent output true, authenticate the runner, establish independence, or authorize evidence admission. `TASK_FINISHED` reports are counted rather than used to trigger pending intentions. The feature is bounded report retention, not production evidence ingestion. The adjacent source-dependence tools do not close the positive-independence research gap: the synthetic probe can emit false-positive/false-negative signals, while the reference-conditioned diagnostic explicitly leaves reference authentication and source independence UNKNOWN.

### 22.6 Source and review boundaries

VERIFIED_EMPIRICAL remains a narrow canonical tool-exit assertion under an allowlist and optional expected-hash checks. It does not establish an independently trusted runner, semantic truth, or natural-language entailment. Snapshot recovery preserves history but does not restore active verification authority. The RERE-01 v0.4 sidecar note says CI was pending at its own named base; this static inspection does not establish a passing CI result at the PR base. The static document/source review did not itself execute tests; PR-head GitHub Actions are recorded separately and do not validate the research framework.

### 22.7 Open questions retained

1. The numerical cumulative HOLD cap and a rights-compatible fallback where no competent authority exists.
2. Whether an urgent incomplete warning may justify any narrowly bounded protective pause.
3. The normative standard/burden of proof for proportionate inquiry and discoverability.
4. A defensible positive method for pairwise real-world independence when upstream data/model paths are inaccessible; the current audit/probe/diagnostic mechanisms do not establish it.
5. Precedence between satisficing and positive marginal VOI.
6. Appeal adjudication where no independent adjudicator was named in advance.
7. Model-set incompleteness and correlated errors.
8. A separate policy/option-set effect assessment alongside EVSI/ENBS, distinguishing discovery of a pre-existing constraint, creation of a new obligation, and an inquiry that itself changes the payoff-generating process.
9. An operational same-exposure equivalence test for HOLD, including how overlapping intervals are aggregated and how genuinely new evidence or a materially changed hazard affects episode identity without enabling relabeling.
10. Rights, consent, affected-party representation, and external legal authority.

**Version 0.3 disposition:** DRAFT / FOR REVIEW / REVIEW_CONSOLIDATION / RESEARCH_ONLY / NOT_PREREGISTERED / NOT_IMPLEMENTED / NOT_VALIDATED. No code, tests, schemas, CI workflows, prompts, runtime, memory behavior, evidence-admission path, identity registry, calibration ledger, HOLD controller, authority mechanism, signer, key, trust root, ruleset, branch protection, Genesis, trust activation, or production system is changed. The static document/source review did not itself execute tests; PR-head GitHub Actions are recorded separately and do not validate the research framework.
