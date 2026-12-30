# Qwen Context Budget — Independent Acceptance Test Matrix v0.1

**Status:** `TEST_SPECIFICATION_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED`  
**Baseline:** `19f09eddc4db2e5192921b6fe9fb15684e8693d2`  
**Incident:** [Run 52605678893](https://github.com/SepehrGhanbari/Ario/actions/runs/52605678893)  
**Design:** [Qwen Context Budget and Provenance-Preserving Request Design v0.1](./ARIO_QWEN_CONTEXT_BUDGET_SPEC_V0_1.md)

This file defines independent acceptance tests for the proposed compact Planner request path. It is not a test implementation, and the cases below have not been run. The first implementation PR must turn these cases into executable tests and attach pinned-runtime evidence for the server-level cases.

## A. Test environment and fixed baseline

- Repository baseline: `19f09eddc4db2e5192921b6fe9fb15684e8693d2`.
- Model: `Qwen/Qwen2.5-14B-Instruct-GGUF`, Q4_K_M, pinned revision `b466e1f8c07172155743e8e1307507d8a4f91fbd`.
- Runtime: llama.cpp b12644, checksum-pinned.
- Execution: CPU-only; `--n-gpu-layers 0`; current context `12288`.
- Output ceiling: `2800` tokens.
- Initial reserve: `512` tokens (proposed margin; must be assessed).
- Initial prompt budget: `8976` tokens.

Use the actual model's server template and tokenizer. Do not use a generic tokenizer, character/token ratio, or an alternate llama.cpp build as the acceptance authority.

## B. Independent test cases

| ID | Test | Procedure / injected condition | Required assertion |
|---|---|---|---|
| QB-001 | Reproduce incident baseline | Rebuild the original messages and system prompt at the pinned commit; call `/apply-template`, then `/tokenize`. | The count is consistent with the server-reported `24432` prompt tokens from Run 52605678893. Any mismatch is investigated and recorded; no inference is required for this test. |
| QB-002 | No duplicated planning context | Build the proposed compact user payload from an observation with four excerpts. | The model-visible payload contains one `planning_context` field exactly once and has no nested `workspace_observation` copy. |
| QB-003 | Inventory excluded from model input | Use an observation with 250 inventory entries and `entries_truncated=true`. | No inventory `entries` array or list of 250 paths appears in model-visible messages. The out-of-band manifest records count, truncation flag, deterministic digest if implemented, and `RECORDED_NOT_SENT`. |
| QB-004 | Inventory exclusion is not erasure | Build the audit manifest while omitting inventory entries from the model payload. | Source observation remains available to Ario. Manifest states `RECORDED_NOT_SENT`; no audit code claims the omitted paths were inspected by Qwen. |
| QB-005 | Excerpt byte/content preservation | Use fixture excerpts with ASCII, multibyte UTF-8, CRLF/LF, and trailing whitespace. | Transmitted content is byte-for-byte/character-for-character identical to the selected excerpt; serialization round-trip does not alter quote substrings. |
| QB-006 | Truncation flag preservation | Supply excerpts with `truncated=true` and `truncated=false`. | The exact boolean is retained. No downstream layer silently resets it. |
| QB-007 | Source hash remains distinct | Supply one excerpt with `source_sha256=null` and another with an existing source hash. | Null remains null; the existing value is unchanged. A computed excerpt hash is stored only as `context_sha256`, never as `source_sha256`. |
| QB-008 | Context hash binds exact transmitted excerpt | Change one byte/character in the transmitted excerpt fixture. | `context_sha256` changes; unchanged excerpts retain their hashes. Hash input encoding and canonicalization are explicit. |
| QB-009 | Schema is not embedded in system prompt | Build the candidate request and capture system/user messages. | The serialized full Planner schema is absent from prompt messages. No second simplified schema is introduced in prompt text. |
| QB-010 | Same schema is supplied out of band | Compare the schema generated from the current Planner observation with the request's `response_format.schema`. | They are structurally identical to the schema object used by Ario's existing validator for that observation. |
| QB-011 | Exact pinned grammar compatibility | Start llama.cpp b12644 CPU server; send the exact generated Ario schema via the documented `response_format` form. | The pinned server accepts/compiles the schema. Unsupported branches/keywords produce `HOLD_PLANNER_SCHEMA_GRAMMAR_UNSUPPORTED`; no fallback embeds the schema in the prompt. |
| QB-012 | Grammar is not the native validator | Submit syntactically valid JSON that violates a native Planner constraint not enforced by the server grammar (e.g. a length/count constraint, if the pinned grammar does not enforce it). | Ario's native Planner validator rejects it; no plan or workflow is produced. |
| QB-013 | Exact chat-template token count | Apply the pinned model's chat template to the exact candidate messages, then tokenize the returned prompt using the pinned server. | The recorded token count is from returned token IDs, with explicit special-token handling. No character-ratio estimate is used. |
| QB-014 | Budget arithmetic at boundary | Test measured counts at 8976, 8977, and values around the configured threshold. | 8976 passes the initial budget rule; 8977 fails. The rule is computed as `prompt_tokens + 2800 + 512 <= 12288`. |
| QB-015 | Over-budget request fails before inference | Supply a candidate count above the budget. Instrument the HTTP client. | Return `HOLD_PLANNER_CONTEXT_BUDGET`; `/v1/chat/completions` is never called; no response text, Planner report, execution ledger, or workflow is fabricated. |
| QB-016 | Tokenizer unavailable | Make `/apply-template` time out, return non-2xx, or return malformed JSON. Repeat for `/tokenize`. | Return `HOLD_PLANNER_TOKEN_PREFLIGHT_UNAVAILABLE`; no chat-completion request is sent. |
| QB-017 | Template/tokenizer mismatch | Mutate role order or system/user content between preflight and inference. | The implementation detects the request identity mismatch and HOLDs; the inferred request cannot differ from the preflighted request. |
| QB-018 | Preflight count matches server count | On a bounded request that reaches inference, compare preflight count with the server diagnostic `n_prompt_tokens`. | Counts match or fall within a narrowly specified, justified allowance. Any unexplained discrepancy disables the path and HOLDs. |
| QB-019 | Context overflow after successful preflight | Force or simulate a server-side `exceed_context_size_error` after preflight. | Return `HOLD_PLANNER_CONTEXT_OVERFLOW_AFTER_PREFLIGHT`; preserve HTTP status/body and all diagnostic counts; do not auto-increase context or retry. |
| QB-020 | No silent evidence clipping | Add an excerpt that exceeds its existing limit or is shortened during packaging. | Reject/HOLD unless the exact existing truncation metadata accurately describes the excerpt. Never clip after hashing without recomputing `context_sha256`. |
| QB-021 | Exact quote provenance | Have the model report a quote that is absent from the transmitted excerpt, even if it appears in a file elsewhere in the repository. | Existing validator rejects the evidence reference; no evidence is recovered from the unsent inventory. |
| QB-022 | Approved pair remains bounded | Add an unapproved path to inventory and/or model output. | Inventory presence alone cannot make it eligible. Only the existing approved pair and current exact excerpt constraints can pass. |
| QB-023 | Memory epistemic labels preserved | Use a memory fixture containing `EXTERNAL_TESTIMONY`, `INTERNAL_HYPOTHESIS`, and the retrieval-not-corroboration caveat. | The package preserves exact labels/caveats. No code upgrades memory to verified evidence. |
| QB-024 | Memory not silently dropped | Use a non-empty memory fixture. | Memory is included unchanged under the initial design. If future policy excludes or bounds it further, the omission and reason must be explicitly recorded and separately approved. |
| QB-025 | Existing /plan boundary | Submit a valid Planner choice through `/plan`. | Planner validation can produce plan-only status, but Agent/Workflow execution remains NOT STARTED. |
| QB-026 | Existing /execute authority boundary | Submit a valid choice through `/execute` with owner command validated. | Only the existing Ario validator can create and authorize the bounded read-only workflow; the model cannot author tools, steps, IDs, or writes. |
| QB-027 | No downstream work after HOLD | Force failures at budget, grammar, inference, JSON decode, provenance, and Planner validation stages. | Agent, Workflow, regression suite, and post-execution Qwen review do not start after any pre-execution HOLD. |
| QB-028 | Runtime setting unchanged in first correction | Inspect workflow/model server command after compact request integration. | `--ctx-size 12288`, `--n-gpu-layers 0`, and CPU-only execution remain unchanged. |
| QB-029 | 32K escalation evidence gate | In a separate, explicitly authorized experiment, try the larger context only after compact-path tests. Measure actual runner memory, peak RSS, model load, KV allocation, health, latency, and bounded inference. | No 32K setting is adopted without measured memory headroom and successful CPU-only evidence. Nominal KV arithmetic alone is not a PASS. |
| QB-030 | Full regression | Run Planner adapter/dialogue, Agent, Workflow, cognitive memory, ledger bridge, memory consolidation, and working-memory regressions. | All required tests pass; any skipped/advisory suites are labelled separately and not represented as executed. |

## C. Required red/green proof

The implementation PR must demonstrate the following regression sequence:

1. **Baseline red:** QB-001 and QB-002 must expose the original over-budget/duplicated request on the baseline fixture.
2. **Compact package green:** QB-002 through QB-010 pass without changing the source excerpts or their epistemic metadata.
3. **Preflight green:** QB-013 through QB-019 pass against the exact pinned b12644 server.
4. **Fail-closed green:** QB-015 through QB-022 and QB-027 prove no unsafe fallback, invented quote, model response, or downstream execution occurs.
5. **Boundary green:** QB-023 through QB-030 preserve memory labels, ownership, CPU-only scope, and regression coverage.

If any test can only be executed against the real llama.cpp process, it must be reported as a runtime integration test, not replaced with a mock-only test.

## D. Evidence that must accompany a PASS

A passing implementation PR must attach:

- commit SHA and exact Qwen/llama.cpp pins;
- original and compact `/apply-template` token counts;
- `/tokenize` count and explicit special-token parameters;
- the measured budget arithmetic;
- a red/green test summary;
- exact schema grammar compatibility result;
- request manifest showing one copy of planning context and inventory `RECORDED_NOT_SENT`;
- native Planner validation result;
- proof that Agent/Workflow did not run on any HOLD path;
- CPU-only runner, RAM, peak RSS, and elapsed-time measurements for any context-size experiment.

Do not report token/sec for a run that never generated a token.

## E. Current result

No test in this matrix has been executed by this document. No code path has been changed. The matrix is an acceptance contract for a later implementation change.

`TEST_SPECIFICATION_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED`.
