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


---

## 15. Offline contract addendum — four bounded components

**Status:** `CONTRACT_DESIGN_ONLY / SYNTHETIC_TEST_SPEC_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED`  
**Applies to:** the optional Adaption research-review path only.  
**Authority:** no provider request, Planner action, workflow execution, memory write, trust change, or production behavior is authorized.

This addendum refines the existing roadmap. It does not relax the design-only boundary in Issue #559. The existing Qwen context-budget, manifest, transport, Planner-validation, and execution-ledger code remains prior art; none of those modules is to be copied wholesale or given new authority.

### 15.1 Shared data types

All four components exchange immutable, versioned records. Use canonical UTF-8 JSON with sorted keys and compact separators for hashes. Hashes identify bytes; they do not prove truth or completeness.

**ReviewRequest v0.1**
- `review_id`: locally generated UUID, unique for the lifetime of the ledger.
- `work_item_id`: stable research issue/experiment identifier.
- `provider`, `model_id`: explicit provider and exact requested hosted model ID.
- `packet_path`, `packet_sha256`, `packet_bytes`, `packet_version`: sanitized outbound packet identity.
- `request_body_sha256`, `request_bytes`: exact serialized request body identity and byte length; authorization headers and API key are never included.
- `schema_version`, `adapter_version`, `pricing_snapshot_id`.
- `max_output_tokens`, `timeout_seconds`, `created_at_utc`.
- `idempotency_key`: exactly the local `review_id`; this prevents local duplicate scheduling only. It MUST NOT be described as provider-side idempotency unless the provider documents and confirms that behavior.

**Usage v0.1**
- `input_tokens`, `output_tokens`, `cached_input_tokens`, `other_billable_units`: non-negative integers or null.
- `source`: `PROVIDER_REPORTED`, `LOCAL_ESTIMATE`, or `UNKNOWN`.
- `raw_usage_sha256`: digest of the provider usage object when present.
- Missing, contradictory, or unrecognized usage is UNKNOWN, never silently zero.

**ReviewReceipt v0.1**
- Immutable identity: `review_id`, `work_item_id`, `provider`, `model_id`, `packet_sha256`, `request_body_sha256`, `schema_version`, `adapter_version`.
- Attempt facts: `send_intent_at`, `response_received_at`, `provider_request_id`, `http_status`, `finish_reason`.
- Response facts: `raw_response_path`, `raw_response_bytes`, `raw_response_sha256`, or an explicit response-unavailable reason.
- Usage and price facts: complete `Usage`, `pricing_snapshot_id`, `estimated_max_cost`, `provider_reported_cost`, `reconciled_cost`, `credit_unit`, and `cost_status`.
- State transitions are appended as events; prior events are never overwritten. The current state is a projection of the event sequence.
- No secret, authorization header, API key, or private packet text is permitted in a receipt or public CI log.

### 15.2 Component A — `reviewer_provider.py`

**Responsibility:** provider-neutral transport boundary; no budget decisions, evidence publishing, parsing into project truth, or authority to call Ario Planner/Agent.

Proposed interface:

```python
class ReviewerProvider(Protocol):
    def prepare(self, request: ReviewRequest) -> PreparedProviderRequest: ...
    def send_once(self, prepared: PreparedProviderRequest) -> ProviderExchange: ...
    def classify_transport(self, exchange: ProviderExchange) -> TransportOutcome: ...
```

Contract:
- `prepare` is pure with respect to the network. It validates model ID, packet hash, schema, request size, output ceiling, and canonical request bytes.
- `send_once` performs at most one network transmission for a given `review_id`. It never retries internally, including on 429, 5xx, timeout, connection reset, or malformed response.
- The transport must persist a durable `SEND_INTENT` event before opening the socket. If the process crashes after this event, recovery treats the request as potentially sent.
- A timeout/connection loss after send intent is `SENT_COMPLETION_UNKNOWN`, unless transport evidence proves the request was never transmitted.
- Preserve bounded raw response bytes before decoding or schema validation. A received but malformed response is still a received and potentially billable response.
- Expose provider request IDs and provider usage exactly as returned, with bounded/sanitized error diagnostics.
- The provider adapter must not decide to retry or repair a response. Retry-after is evidence for a human decision, not an automatic retry instruction in v0.1.

### 15.3 Component B — `adaption_provider.py`

**Responsibility:** the Adaption-specific implementation of `ReviewerProvider`; no generic policy or evidence-ledger ownership.

Contract:
- Pin the exact requested model ID and the provider API operation/version when exposed. If deployment revision is not exposed, record `MODEL_REVISION_UNKNOWN`.
- Build the Adaption request only from the already-reviewed sanitized packet. Do not read private archives, chat history, credentials, or arbitrary workspace files.
- Keep the API key in the process environment or approved secret store. Never serialize it into request receipts, exceptions, debug logs, artifacts, or test fixtures.
- Translate provider response metadata into the shared `ProviderExchange` without dropping raw fields needed for audit.
- Preserve HTTP status, provider request ID, Retry-After, usage, finish reason, and raw response bytes where returned.
- A 429, 5xx, timeout, connection reset, or parse failure is returned to the orchestrator as a classified outcome; this adapter MUST NOT loop, sleep-and-retry, or make a second call.
- Synthetic tests inject a fake transport. Tests must not instantiate a live SDK client or resolve a real API key.

### 15.4 Component C — `review_budget.py`

**Responsibility:** atomic local reservation and reconciliation of a hard credit ceiling. It does not make provider calls.

Proposed interface:

```python
class ReviewBudget(Protocol):
    def preflight(self, request: ReviewRequest, price: PriceSnapshot) -> CostQuote: ...
    def reserve(self, review_id: str, quote: CostQuote) -> BudgetReservation: ...
    def reconcile(self, review_id: str, usage: Usage, price: PriceSnapshot) -> Reconciliation: ...
    def hold_unknown(self, review_id: str, reason: str) -> None: ...
```

Contract:
- A quote is computed from the exact serialized request, a declared input-token estimation method, the maximum output-token ceiling, the pinned price snapshot, and the credit denomination. Do not reuse the local llama.cpp tokenizer count as if it were an Adaption billing count.
- If input-token cost cannot be bounded, the price snapshot is stale/missing, cached-input treatment is ambiguous, or credit denomination/balance is unknown, return `BUDGET_HOLD`; do not reserve-and-send.
- Reserve the full conservative maximum before the network send. Reservation must be atomic and keyed uniquely by `review_id`.
- A second reservation for the same `review_id` is rejected as a duplicate; it must never result in another send.
- A confirmed provider usage report is reconciled against the exact price snapshot. Preserve estimate, reported usage, calculated amount, and discrepancy.
- Missing or contradictory usage/cost is `COST_UNKNOWN`. Do not treat it as zero, do not release the reserved amount, and block subsequent calls until reconciled or explicitly abandoned by the owner.
- If provider-side charges may have occurred without a response, keep the maximum reservation held. A client timeout is not evidence of zero cost.
- No automatic top-up, purchase, or budget expansion. The existing proposed 100-credit experiment ceiling remains a proposal, not permission to spend.

### 15.5 Component D — `review_evidence.py`

**Responsibility:** append-only local evidence capture plus optional remote publication/readback verification. It does not make provider calls or interpret the review verdict.

Proposed interface:

```python
class ReviewEvidence(Protocol):
    def append_event(self, review_id: str, event: ReceiptEvent) -> ReviewReceipt: ...
    def persist_raw_response(self, review_id: str, raw: bytes) -> ArtifactReceipt: ...
    def publish(self, receipt: ReviewReceipt) -> PublicationReceipt: ...
    def verify_remote(self, receipt: ReviewReceipt) -> VerificationResult: ...
```

Contract:
- Write a durable local event before send; write raw response bytes to a temporary file, flush/fsync, atomically rename, and fsync the containing directory before parsing or advancing state.
- Store response bytes separately from the normalized parsed response. A parser/schema failure must not discard the original bytes.
- Append-only means no in-place mutation of prior events. Corrections are new events linked to the prior event digest.
- If raw response persistence fails after bytes were received, record `RESPONSE_RECEIVED_UNPERSISTED` if the process can still write a diagnostic; stop immediately, preserve the in-memory bytes only as long as possible, retain the budget reservation, and never resend. If the process dies before persistence, recovery classifies the request as completion unknown.
- Publication is a separate step. A failed upload is `PUBLISH_FAILED`; local evidence remains authoritative for local recovery but is not claimed to be remotely durable.
- Remote verification downloads/reads back the exact object and recomputes SHA-256 and byte length. An upload acknowledgment alone is not verification.
- Do not publish API keys, auth headers, private packet contents, or unredacted provider error bodies.

### 15.6 Orchestration and state machine

The four components are coordinated by a thin caller; no fifth general-purpose framework is proposed.

Allowed transitions:

```
PREPARED_NOT_SENT
  -> BUDGET_RESERVED
  -> SEND_INTENT_DURABLE
  -> SENT_COMPLETION_UNKNOWN | RESPONSE_RECEIVED
  -> RESPONSE_PERSISTED
  -> RESPONSE_VALID | RESPONSE_INVALID
  -> COST_RECONCILED | COST_UNKNOWN
  -> EVIDENCE_PUBLISHED
  -> EVIDENCE_VERIFIED
```

Additional terminal/hold states:
- `CANCELLED_BEFORE_SEND`: only before durable send intent.
- `BUDGET_HOLD`, `PRIVACY_HOLD`, `PROVIDER_DISABLED`: no send occurred.
- `SENT_COMPLETION_UNKNOWN`: send may have occurred; no automatic retry.
- `RESPONSE_RECEIVED_UNPERSISTED`: bytes arrived but durable local write failed; no retry.
- `COST_UNKNOWN`: possible charge cannot yet be reconciled; block later requests.
- `PUBLISH_FAILED`: do not claim remote durability; do not repeat inference.
- `EVIDENCE_VERIFIED`: only after remote readback and matching digest/length.

The system provides **at-most-one local send attempt per review ID**, not exactly-once provider execution. Exactly-once behavior cannot be claimed without provider-supported idempotency and a documented reconciliation API. A crash after `SEND_INTENT_DURABLE` is conservatively unknown even if it may have occurred just before the socket write; this sacrifices availability to prevent duplicate charges.

### 15.7 Required synthetic fault-injection tests

All tests use fake provider transport, fake clock, temporary filesystem, deterministic UUIDs, fixed price snapshots, and synthetic packet/response bytes. Network sockets are prohibited. Assert zero live SDK construction, zero DNS/network activity, and zero model generations.

| ID | Injected condition | Required state/result | Critical assertion |
|---|---|---|---|
| SYN-01 | Normal valid response and complete usage | `EVIDENCE_VERIFIED` after publication/readback | Exact raw bytes, request hash, response hash and cost reconciled |
| SYN-02 | Timeout before any send intent/socket call | `PREPARED_NOT_SENT` or `CANCELLED_BEFORE_SEND` | No send, reservation released only if proven unsent |
| SYN-03 | Timeout after durable send intent | `SENT_COMPLETION_UNKNOWN` | Exactly one send attempt; no resend after restart |
| SYN-04 | Connection reset after request body transmission | `SENT_COMPLETION_UNKNOWN` | Reservation remains held; retry is rejected |
| SYN-05 | Provider completed/charged but client receives no response | `COST_UNKNOWN` plus completion unknown | No assumption of zero cost; later calls blocked |
| SYN-06 | Response bytes received, raw file write fails | `RESPONSE_RECEIVED_UNPERSISTED` | No parse, no resend, reservation retained |
| SYN-07 | Crash after raw response temp write but before atomic rename | Recovery uses only valid committed artifact or marks unknown | Partial temp file is never accepted as a receipt |
| SYN-08 | Crash after atomic rename but before state event append | Recovery verifies artifact hash and appends a recovery event | No second provider send |
| SYN-09 | Invalid JSON/schema response | `RESPONSE_INVALID` | Original raw bytes retained; no repair call |
| SYN-10 | Duplicate invocation with same review ID | Duplicate rejected | Provider send count remains one |
| SYN-11 | Two concurrent reservations near budget ceiling | One atomic reservation succeeds or both safely fail | Aggregate reservations never exceed cap |
| SYN-12 | Missing/contradictory usage | `COST_UNKNOWN` | Not coerced to zero; reservation remains held |
| SYN-13 | Provider usage exceeds estimate | Reconciliation discrepancy and budget hold | Stop subsequent calls; record actual calculated cost |
| SYN-14 | Stale/missing price snapshot or unknown credit unit | `BUDGET_HOLD` | No send intent and no socket call |
| SYN-15 | HTTP 429 with Retry-After | Provider-limited hold | Exactly one attempt; no sleep/retry |
| SYN-16 | HTTP 5xx | Provider failure/unknown according to send evidence | No retry; preserve bounded diagnostics |
| SYN-17 | Response digest altered after local persistence | Verification failure | No `EVIDENCE_VERIFIED` transition |
| SYN-18 | Remote upload succeeds but readback differs | `PUBLISH_FAILED` or verification hold | Upload acknowledgment is insufficient |
| SYN-19 | Secret sentinel in packet or provider error | `PRIVACY_HOLD` or sanitized diagnostic | Sentinel absent from request logs and receipts |
| SYN-20 | Attempt to mutate Planner, memory, workflow or action authorization | Rejected | All authority fields remain unchanged |
| SYN-21 | Restart after every state transition | Deterministic recovery | No state regression and no duplicate send |
| SYN-22 | Cost charged but provider request ID unavailable | `COST_UNKNOWN` | Budget remains held pending owner reconciliation |

### 15.8 Acceptance gates for the offline implementation phase

A future implementation proposal may be considered only after the design-only boundary in Issue #559 is explicitly revised. The synthetic suite must then demonstrate:

1. All 22 scenarios pass deterministically using only fakes and temporary storage.
2. Zero live network calls, DNS lookups, SDK generation calls, or provider generations.
3. No duplicate send after any crash/restart point.
4. Unknown completion and unknown cost always fail closed.
5. Raw response bytes are durable before parsing and preserved on invalid schema.
6. Budget reservation is atomic under concurrent requests and never exceeds the configured cap.
7. Secret sentinel scan passes across logs, receipts, and artifacts.
8. No Planner, Agent, Workflow, memory, trust, signer, or production state is modified.
9. Existing Qwen context-budget and manifest tests remain unchanged and passing when later run in an authorized test environment.
10. The final report distinguishes test coverage from real provider behavior; synthetic success does not establish Adaption billing, idempotency, retention, or delivery semantics.

**Current result:** contracts and fault-injection cases specified only. No source code or tests have been added or run. No provider request has been made. The next decision is whether Issue #559's design-only boundary should be explicitly revised to permit a separate offline-only implementation PR; live inference remains a separate authorization gate.
