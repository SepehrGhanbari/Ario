# v0.30 — collective discovery of unlisted needs and capabilities

Research-only continuation of Issue #208. It preserves and follows v0.29's bounded discovery of omitted measurable trace variables. This stage addresses a different question: how parties can jointly uncover missing needs, assumptions, and capabilities during a negotiation.

It reuses the v0.23 bounded-question agenda pattern, v0.25 hypothetical capability-contract discipline, and v0.28 finite third-option negotiation. The v0.30 negotiation engine adds explicit alternative satisfaction paths, conditional capability prerequisites, and capability costs; the discovery layer adds neutral questions and evidence-linked revisions.

## Discovery loop

1. Build a digest-protected agenda from explicit model gaps: possible incompleteness of the need list, alternative means for non-boundary position components, finite option-domain coverage, missing side effects/prerequisites, and stakeholder coverage.
2. Ask neutral open questions. "None", "no alternative known", "unsure", and "other" remain valid responses. The generator never labels an unverified assumption as a fact or claims to know a participant's hidden mental state.
3. Preserve each answer and source reference. Free text alone is not converted into a need. Only a respondent's explicit structured new need, need revision, capability proposal, or stakeholder disclosure changes the model.
4. Capability proposals add a new value or a new finite feature with a shared inactive default, declared prerequisites, a cost, and party-specific routes to the respondent's own needs. Alternative routes are OR paths; conditions inside each route are ANDed. Costs and conditional prerequisites enter the exhaustive solver.
5. Re-run the same bounded negotiation engine, compare the former future under the expanded model, and preserve a before/after history. The solver can compose capability proposals from different parties into a combination no one proposed as a complete package.

## Synthetic demonstration

Two parties answer separately. A proposes a controlled secure channel; B identifies an extended-access need and proposes an extended time-window capability. The solver composes both new features. Under the declared constraints, the joint future uses privacy=1, access=2, secure_channel=1, extended_window=1, with effective cost 2 and 1000/1000 declared need satisfaction. The former v0.28 future no longer meets both parties' revised thresholds. No real negotiation or agreement occurred.

## Semantics and limits

- Questions are prompts, not proof that an assumption is false. Party assessments remain party-reported and unverified.
- Free text is retained verbatim; no NLP inference is performed by this deterministic module. A language model may draft a structured interpretation separately, but the affected party must explicitly confirm it before it enters the model.
- Capability descriptions, prerequisites, cost, and need routes are party-declared hypothetical contracts, not verified physical or commercial capabilities. A selected configuration is a simulation, not actual consent or an authorized action.
- Search is exhaustive only within the finite declared domains (maximum 8 dimensions, 5 values per dimension, 4,096 configurations), represented parties, explicit needs, and supplied constraints. No agreement in that space does not prove impossibility in reality.
- The module does not contact participants, execute tools, change Planner/live memory, alter signer/trust/main paths, or authorize action. All earlier negative findings and v0.29 remain preserved.
