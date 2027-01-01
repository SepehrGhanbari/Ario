# Ario Independent Model Roadmap v0.1
## Adaption as a temporary, replaceable independent research reviewer

**Date:** 2027-01-01  
**Status:** `RESEARCH_ONLY / DESIGN_ONLY / DOCUMENTATION_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED`  
**Repository baseline:** `main` at `3e5bcfe336256f23b794527cb3f8b2946284ab5e` (latest commit observed during preparation; re-pin before any later work).  
**Coordination:** GitHub Issue #559.  
**Scope:** one documentation artifact only. No source, tests, workflows, runtime, schemas, configuration, credentials, trust, production, or main-branch changes.

---

## 1. Purpose and decision

Ario may use the user's newly created Adaption account as a **temporary external reviewer** for bounded research reviews. It is not a Planner, Agent, Workflow, memory writer, authority source, or required runtime dependency.

The available promotional/free credits are finite and may not be renewable or purchasable later. Therefore the design optimizes for preservation of a small number of high-value independent critiques, not throughput.

**Decision:** treat Adaption as an optional, replaceable, outbound-only review endpoint. If credits expire, are exhausted, the provider is unavailable, or terms become unsuitable, Ario continues without it. No core behavior may depend on this service.

### Explicit non-goals

- No routing of production Planner or execution requests to Adaption.
- No automatic, scheduled, background, or retrying model calls.
- No training, fine-tuning, dataset adaptation, AutoScientist jobs, or weight downloads.
- No ingestion of private conversations, private archives, secrets, credentials, personal data, or unpublished material without a separately approved data review.
- No trust activation, memory mutation, evidence admission, signing, or execution authority.
- No real inference call is authorized by this document.

## 2. Independence dimensions

Independence is not a single property. This reviewer arrangement can provide only limited **provider/family diversity** and a separate critique channel; it does not establish human peer review, statistical independence, absence of shared training data, or unbiased behavior.

| Dimension | Intended status | Boundary |
|---|---|---|
| Operational independence | Not provided by Adaption | The service is hosted and network-dependent. |
| Provider replaceability | Designed | Adapter is optional; no provider-specific state is authoritative. |
| Model-family diversity | Partial | Qwen and DeepSeek are different model families, but provider hosting and undisclosed shared dependencies remain possible. |
| Evaluation independence | Partial | Separate model calls can challenge an author-side result; prompts, evidence selection, and scoring remain project-controlled unless separately blinded. |
| Artifact control | Not provided | No hosted weights are controlled by Ario. |
| Modification rights | Not provided | No fine-tuning or model modification is in scope. |
| Epistemic independence | To be tested | Disagreement is evidence for review, not proof of correctness or independence. |
| Governance independence | Not provided | A hosted provider may change availability, models, terms, or policies. |

Multiple AI reviewers are not multiple independent human reviewers. Record model/provider identity and shared-context limitations.

## 3. Observed Adaption account and API facts

The following are observations from the user's account/session on 2027-01-01, not a guarantee of future availability:

- The user created and locally stored an Adaption API key. The key itself must never be copied into this repository, chat, logs, or evidence bundle.
- The user successfully ran the SDK model-list operation `client.models.list(type="hosted")`; it returned these IDs:
  - `gemma-4-26b-a4b-it`
  - `gemma-4-31b-it`
  - `glm-5.3-flash`
  - `glm-5.2`
  - `qwen3.5-397b`
  - `qwen4-35b-a3b`
  - `nemotron-SEA-LION-v4.8-120b-a12b`
  - `qwen-SEA-LION-v5-397b-a17b-plus`
  - `deepseek-v4.1-flash-1017`
- The model-list operation enumerates hosted model IDs available to that key. It does **not** prove successful generation, exact deployment revision, latency, or continuing availability.
- The documentation page observed during preparation lists the following hosted pricing, in credits per 1 million tokens:

| Model ID | Input credits / 1M | Output credits / 1M | Context |
|---|---:|---:|---:|
| `qwen4-35b-a3b` | 0.06 | 0.36 | 1,048,576 |
| `qwen3.5-397b` | 0.55 | 3.50 | 131,072 |
| `deepseek-v4.1-flash-1017` | 0.30 | 1.20 | 1,048,576 |
| `glm-5.3-flash` | 0.15 | 0.50 | 1,048,576 |
| `gemma-4-31b-it` | 0.09 | 0.34 | 256,000 |
| `gemma-4-26b-a4b-it` | 0.077 | 0.26 | 256,000 |
| `glm-5.2` | 1.40 | 4.40 | 786,432 |
| `nemotron-SEA-LION-v4.8-120b-a12b` | 0.08 | 0.45 | 262,144 |
| `qwen-SEA-LION-v5-397b-a17b-plus` | 0.55 | 3.50 | 262,144 |

Prices and limits are provider-hosted deployment values and may change. Cached-input pricing is not included in this simplified table. The docs list Free limits of 25 requests/minute and 250,000 tokens/minute; these are rate limits, **not** a spending budget or a promise of free inference. Confirm actual account balance, credit denomination, grant expiry, and current model prices in the authenticated dashboard before any generation request.

Primary provider references:
- Models and hosted pricing/limits: https://docs.adaptionlabs.ai/inference-stacks/models/
- Inference quickstart: https://docs.adaptionlabs.ai/inference-stacks/quickstart/
- Generate a response: https://docs.adaptionlabs.ai/inference-stacks/generate-a-model-response/
- Python API model listing: https://docs.adaptionlabs.ai/api/python/resources/models/methods/list

## 4. Proposed reviewer roles

Start with at most two model roles, sequentially and independently:

1. **Primary reviewer:** `qwen4-35b-a3b` (low listed token price; 1M context).
2. **Challenge reviewer:** `deepseek-v4.1-flash-1017` (different model family; 1M context).

Do not automatically call both. For each research question, choose one reviewer first. A second call is justified only when the first review exposes a material disputed point, a high-impact uncertainty, or a specific falsifiable challenge worth spending credits on.

Do not assume that a larger parameter count or a different brand establishes better quality. Model suitability must be assessed empirically on a fixed, disclosed evaluation set. Do not select a model solely because it agrees with Ario or the project owner.

## 5. Review protocol

Each review must use a version-pinned, sanitized evidence packet and a fixed task contract. The reviewer should be asked to:

1. Restate the research claim and distinguish it from background assumptions.
2. Identify the strongest supporting evidence and strongest counterevidence in the supplied packet.
3. Search for logical gaps, confounds, alternative explanations, measurement errors, and unsupported causal claims.
4. Identify what would falsify the claim or materially change its interpretation.
5. Separate source facts, reviewer inferences, and unknowns.
6. State limitations caused by missing source material, context truncation, model capability, or provider constraints.
7. Return a bounded verdict: `SUPPORTS_WITH_LIMITATIONS`, `REVISION_REQUIRED`, `NOT_SUPPORTED_BY_PACKET`, or `INCONCLUSIVE`.

The model must not be asked to disclose hidden chain-of-thought. Request concise, inspectable reasons, cited evidence identifiers, counterexamples, and actionable tests instead.

### Blindness and order effects

- Preserve the original author-side result before requesting review.
- Do not show the first model's verdict to the second model.
- Where feasible, randomize or counterbalance model order across comparable cases.
- Keep prompt wording, packet bytes, decoding parameters, and output schema fixed within a comparison.
- A single pair of outputs is a case study, not a statistically reliable model ranking.
- Do not claim independence if both models receive the same potentially biased packet or prompt.

## 6. Evidence and provenance contract

For every attempted review, retain a local append-only receipt with:

- unique review ID and research/work-item ID;
- packet filename, version, byte length, and SHA-256;
- exact model ID and provider endpoint/version information when exposed;
- exact request bytes or a canonical request representation, excluding API key and authorization headers;
- request timestamp and timeout configuration;
- raw response bytes, or an explicit response-unavailable record;
- provider response/request ID where available;
- usage fields returned by the provider: input, output, cached tokens and other billable units;
- price snapshot and calculation inputs;
- calculated cost, currency/credit unit, and uncertainty if the provider omits usage;
- HTTP status, error body (sanitized), retry-after, and completion state;
- adapter/version hash and review-schema version;
- SHA-256 of request and response artifacts.

Never log the API key, authorization header, account identifiers not needed for audit, or private packet content in public CI logs. A digest establishes byte identity, not truth, completeness, or semantic validity.

### Completion states

Use explicit states:
- `PREPARED_NOT_SENT`
- `SENT_COMPLETION_CONFIRMED`
- `SENT_COMPLETION_UNKNOWN`
- `RESPONSE_RECEIVED`
- `RESPONSE_INVALID`
- `PUBLISH_FAILED`
- `EVIDENCE_VERIFIED`
- `CANCELLED_BEFORE_SEND`

If a request times out after transmission or the response is lost, mark completion unknown. **Never automatically resend** an unknown request: it may have completed and incurred a charge. A human may inspect provider request history or decide to abandon it; do not infer non-execution from a client timeout.

## 7. Credit protection

The user reported a finite promotional/free balance and considers future purchase or renewal unlikely. Treat credits as a scarce, non-renewable research resource.

Proposed initial policy (not yet enforced in code):
- Maximum initial experiment budget: **100 credits total**, subject to verification of actual balance and credit denomination.
- Keep at least 900 credits untouched where the account actually has 1,000 credits; do not assume the dashboard balance remains unchanged.
- No per-call request unless a preflight estimate is computed from the exact packet and a conservative output-token ceiling.
- Reserve a cost ceiling before transmission; stop if price, usage, or balance is unknown.
- No background calls, speculative calls, automatic retries, parallel fan-out, or model tournament.
- Stop at the budget ceiling; no automatic top-up, subscription, or purchase.
- Reconcile provider-reported usage against local estimates after every completed request.
- If actual usage/cost cannot be retrieved, record it as unknown and pause further calls until reconciled.

A 100-credit ceiling is a proposed allocation cap, not permission to spend 100 credits immediately. The first actual generation request requires a separate explicit authorization after dry-run tests and account-balance verification.

## 8. Privacy and data minimization

Default outbound packet policy is public or explicitly cleared synthetic research material only.

Before transmission:
- remove credentials, API keys, signing material, private URLs/tokens, email addresses, account identifiers, and unnecessary personal data;
- exclude private chat archives and personal narratives;
- exclude unpublished third-party material unless rights and authorization are documented;
- keep a local original and a sanitized outbound copy;
- record redaction rules and packet hash;
- inspect the exact final packet before sending.

Provider retention, training use, subprocessors, region, deletion, and contractual terms were not verified in this work. Until verified, do not send confidential or sensitive project material.

## 9. Failure and fallback behavior

- Missing API key: `DISABLED`; no prompt to paste key into source.
- Provider/network unavailable: `UNAVAILABLE`; preserve local work and continue without reviewer.
- Rate limit (429): honor `Retry-After`; no automatic retry in v0.1.
- Timeout after send: `SENT_COMPLETION_UNKNOWN`; do not resend.
- Invalid schema or malformed response: retain raw response and mark `RESPONSE_INVALID`; no automatic repair call.
- Cost/balance uncertainty: `BUDGET_HOLD`.
- Packet privacy failure: `PRIVACY_HOLD`.
- Evidence publisher failure: retain local receipt and mark `PUBLISH_FAILED`; do not claim durable remote evidence.
- Service termination or exhausted credits: reviewer is retired without affecting Ario's core.

## 10. Repository prior-art and maturity map

This map is intentionally conservative. The repository instructions and selected coordination records were inspected; a complete source-tree audit was **not** performed for this focused addendum. Do not promote the following records into claims of current implementation.

| Area | Evidence inspected | Maturity conclusion |
|---|---|---|
| Repository governance | `AGENTS.md` on `main` | Standing engineering authorization and preservation/safety constraints documented; not evidence of this adapter being implemented. |
| Model independence | Issue #559 | Roadmap is explicitly design-only; its non-authorization boundary remains binding for this workstream. |
| Model/runtime diagnostics | Issue #559 references #540, #81, #82; prior model/runtime work is described in coordination history | Existing work must be inspected before implementation; no claim that it already satisfies this reviewer contract. |
| Adaption account | User-run `client.models.list(type="hosted")` returned nine model IDs on 2027-01-01 | Account-level model enumeration observed; no generation request executed; no inference capability or billable behavior verified. |
| Evidence ledger integration | Not inspected at source level in this task | `UNKNOWN / NOT_VERIFIED`. |

### Required prior-art boundaries

- #540: do not create a duplicate cognitive-memory or deliberation engine. This reviewer is an external critique endpoint only.
- #81: preserve evidence provenance and admission boundaries. A reviewer response is an attributed assessment, not admitted evidence or truth.
- #82: preserve safety authority and actuator separation. A reviewer has no authority to trigger actions.
- #559: this document remains design-only; implementation, inference, training, production, and merge are not authorized by the issue.

## 11. Smallest safe offline experiment

No provider generation call is part of this experiment.

Create synthetic fixtures for:
1. valid response with usage;
2. malformed structured response;
3. timeout before send;
4. timeout after send with unknown completion;
5. duplicate invocation attempt;
6. HTTP 429 with Retry-After;
7. provider 5xx;
8. response received but local evidence write fails;
9. evidence digest mismatch;
10. missing or contradictory usage/cost fields;
11. budget cap exceeded;
12. sanitized packet rejected for containing a secret sentinel.

Proposed acceptance criteria:
- zero network calls and zero model generations;
- all synthetic states are deterministic;
- unknown completion never triggers automatic resend;
- no secret sentinel appears in request logs or receipts;
- budget and privacy holds occur before send;
- raw response is preserved even when schema validation fails;
- hash mismatch is detected;
- no reviewer output can mutate memory, Planner state, workflow state, or action authority.

These are proposed tests only; none were run as part of this documentation task.

## 12. Decision gates

| Gate | Required evidence | Current status |
|---|---|---|
| G0 — Account enumeration | Authenticated model list | Observed on user's machine |
| G1 — Provider terms/privacy | Retention, training, region, deletion and terms review | `UNKNOWN / HOLD` |
| G2 — Cost controls | Verified balance, price snapshot, preflight calculation and stop behavior | `NOT_IMPLEMENTED` |
| G3 — Offline adapter contract | Synthetic tests for states, receipts, hashes, privacy and no-resend | `NOT_IMPLEMENTED / NOT_TESTED` |
| G4 — Packet approval | Exact sanitized packet reviewed and hashed | `NOT_PREPARED` |
| G5 — First live review | Explicit per-request authorization and evidence capture | `NOT_AUTHORIZED / NOT_EXECUTED` |
| G6 — Continued use | Quality, cost, privacy and reproducibility review | `NOT_ASSESSED` |

No gate is passed by this document alone.

## 13. Risks, falsifiers, and unresolved questions

- **Shared bias:** two model families may share training data, evaluation conventions, or provider infrastructure. Different labels do not prove independent cognition.
- **Prompt/packet bias:** a reviewer can only challenge what it receives. Missing or selectively framed evidence can dominate the result.
- **Provider change:** model IDs may be aliases whose backing revisions change. Pin deployment revision if the provider exposes it; otherwise mark revision unknown.
- **Cost uncertainty:** listed rates can change and account credits may have special terms. Recheck before any call.
- **Privacy uncertainty:** provider data handling is not yet established. Keep confidential data excluded.
- **Review hallucination:** citations and confident language can be fabricated. Verify every cited source independently.
- **False consensus:** agreement between two models is not proof; preserve disagreement and null findings.
- **Selection effects:** only sending difficult or favorable cases can bias the observed review record. Maintain a declared case-selection policy.
- **Credit scarcity:** even a technically successful reviewer may be strategically unusable if the budget is exhausted.

Falsifiers include: no reproducible benefit over local review; high false-positive critique rate; unstable results under semantically equivalent prompt formatting; irreconcilable cost accounting; privacy terms incompatible with research use; or provider revision opacity that prevents meaningful reproducibility.

## 14. Current disposition

`DESIGN_ONLY / DOCUMENTATION_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / NO_INFERENCE_AUTHORIZATION / NO_PLANNER_INTEGRATION / NO_MEMORY_MUTATION / NO_TRUST_ACTIVATION / NO_PRODUCTION`

The user selected the temporary independent-reviewer role because promotional credits are finite and likely non-renewable. This is a project constraint, not a claim about Adaption's future commercial policy.

**Next permissible work:** source-level read-only audit of existing model adapters and evidence ledger components, followed by a separately scoped offline implementation proposal only if compatible with #559's design-only boundary is explicitly revised through project coordination. Until then, do not add code or make provider generation calls.
