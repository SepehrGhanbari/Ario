# Qwen Context Budget and Provenance-Preserving Request Design v0.1

**Status:** `RESEARCH_ONLY / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_VALIDATED / NOT_EXECUTED`  
**Baseline:** `19f09eddc4db2e5192921b6fe9fb15684e8693d2`  
**Incident:** [GitHub Actions Run 52605678893](https://github.com/SepehrGhanbari/Ario/actions/runs/52605678893)  
**Companion:** [Qwen Context Budget — Independent Acceptance Test Matrix v0.1](./ARIO_QWEN_CONTEXT_BUDGET_TEST_MATRIX_V0_1.md)

## 1. Purpose

Define a bounded, auditable request path for the existing Qwen 14B → Ario Planner integration. The immediate objective is to prevent a request that cannot fit from reaching chat inference, while reducing duplicated and non-decisional prompt content without weakening Ario's native validation or evidence provenance.

This document is a design contract only. It does not change the live Qwen workflow, model context setting, Planner, Agent, Workflow, prompt assembly, or validator.

## 2. Incident record: observed facts

On baseline commit `19f09eddc4db2e5192921b6fe9fb15684e8693d2`, Run 52605678893:

- The pinned CPU-only Qwen 2.5 14B Q4_K_M model and llama.cpp b12644 runtime downloaded and passed their SHA-256 checks.
- The local inference server became healthy.
- The chat request was rejected with HTTP 400 before a model response was generated.
- The server reported: `request (24432 tokens) exceeds the available context size (12288 tokens)`.
- The diagnostic reported `n_prompt_tokens=24432`, `n_ctx=12288`, `max_tokens=2800`, two chat messages, `prompt_chars=86298`, and `system_prompt_chars=22093`.
- No Planner response was produced. Planner validation, Agent execution, Workflow execution, execution ledger creation, and post-execution Qwen review did not occur.

Therefore this failure is a request-context overflow, not a Planner rejection and not an Agent/Workflow failure.

### 2.1 Source-structure findings

Inspection of the pinned source shows:

- `ario_qwen_repository_dialogue.py` builds a payload containing both `workspace_observation` and a separate `planning_context` copied from `workspace_observation["planning_context"]`.
- `workspace_observation` includes an inventory (`entries`), an `entries_truncated` flag, the planning excerpts, and Git status.
- `ario_qwen_planner_adapter.py::planner_system_prompt` serializes the complete Planner deliberation JSON Schema into the system prompt.
- `ario_planner.py` bounds the source-review context to at most four files, with per-file and total character limits, and records truncation/provenance fields.
- The native Planner reconstructs the current observation and validates the model report against current source excerpts. The model does not author the workflow or action identifiers.

The exact per-section character breakdown in the independent review is a reported measurement and is not treated as independently reproduced by this specification. The accepted baseline for future reproduction is the server's own token count and the pinned source revision.

## 3. Design goals and invariants

The proposed request builder and preflight must preserve all of the following:

1. **Token count is measured, not estimated.** Character-to-token ratios are not acceptance criteria.
2. **No silent truncation.** A request is either within budget or held before chat inference.
3. **Evidence is sent at most once.** The same `planning_context` must not appear both nested in a complete observation and as a separate top-level field.
4. **Inventory is not evidence.** The full repository path inventory is not sent to the Planner model merely to choose from the explicitly approved source-review pair.
5. **Provenance is not repaired by inference.** Preserve source `truncated`, `source_sha256`, and exact excerpt content as observed. Never invent a whole-source hash when the source hash is absent.
6. **Source and excerpt identity remain distinct.** A locally computed hash of transmitted excerpt content is labelled `context_sha256`; it must not be substituted for `source_sha256`.
7. **Memory is not truth.** Preserve the current epistemic labels and retrieval caveats. Do not upgrade remembered or retrieved content to verified evidence.
8. **The native Ario validator remains authoritative.** Grammar-constrained output is not proof that all JSON Schema constraints were enforced.
9. **Execution boundaries remain unchanged.** Qwen proposes a bounded choice only. Ario validates it and constructs the workflow. `/execute` remains owner-explicit and cannot be inferred from model output.
10. **CPU-only remains the execution target.** No GPU runner, GPU layer, or remote inference service is introduced by this design.

## 4. Proposed compact request envelope

The Planner request should be assembled from a deliberate allowlist rather than serializing the complete observation.

### 4.1 Model-visible user payload

The proposed shape is:

```json
{
  "goal": "<bounded owner goal>",
  "planning_context": [
    {
      "path": "<exact repository-relative path>",
      "content": "<exact bounded excerpt>",
      "truncated": true,
      "source_sha256": null
    }
  ],
  "basis_examples": [],
  "cognitive_dialogue_memory": "<existing bounded memory context with labels>",
  "limits": {
    "approved_source_review_pairs": [
      ["<approved implementation path>", "<approved test path>"]
    ],
    "maximum_steps": 0,
    "permitted_model_proposal_action": "read_text",
    "owner_execution_request": "NOT_REQUESTED or EXPLICIT_READ_ONLY_EXECUTION",
    "execution_authority": "<existing bounded Ario authority statement>"
  }
}
```

The example is structural, not a literal runtime fixture. Actual values must come from the current observation and existing allowlists.

### 4.2 Fields excluded from the model-visible payload

Do not include:

- the full `workspace_observation` object;
- the repository `entries` path inventory;
- duplicate copies of `planning_context`;
- duplicate copies of the schema in the system prompt.

The full observation must still be available to Ario's local validation and audit code. Exclusion from the model request is not deletion from source state.

### 4.3 Out-of-band audit manifest

Record a separate manifest in the run ledger (not in the model prompt) with at least:

- baseline commit / checked-out Git SHA;
- inventory entry count and `entries_truncated`;
- inventory digest over a deterministic canonical serialization, if a digest is implemented;
- explicit inventory status `RECORDED_NOT_SENT`;
- number and ordered paths of transmitted planning excerpts;
- for each excerpt: transmitted character/byte count, `truncated`, original `source_sha256` (including null), and a distinct `context_sha256` over the exact transmitted UTF-8 content;
- number of occurrences of `planning_context` in the model-visible payload (must be exactly one);
- context size, output-token limit, reserve, and measured prompt token count;
- tokenizer/template endpoint identity and pinned llama.cpp runtime identity.

A manifest is an audit record. It does not turn untransmitted inventory entries or partial excerpts into model evidence.

## 5. Schema separation using llama.cpp

### 5.1 Proposed request field

The full native Planner schema should be supplied through llama.cpp's `response_format`, not serialized into the system prompt. The pinned b12644 server documentation describes JSON-schema response formats, including the direct form:

```json
{
  "type": "json_schema",
  "schema": { "...": "the existing Ario Planner schema" }
}
```

The exact schema object must be the same object produced for the current observation and approved source paths. Do not hand-write a second, divergent schema.

Pinned upstream references:

- [llama.cpp b12644 server API documentation](https://github.com/ggml-org/llama.cpp/blob/b12644/tools/server/README.md)
- [llama.cpp b12644 response_format handling](https://github.com/ggml-org/llama.cpp/blob/b12644/tools/server/server-common.cpp)
- [llama.cpp b12644 JSON Schema to grammar conversion](https://github.com/ggml-org/llama.cpp/blob/b12644/common/json-schema-to-grammar.cpp)

### 5.2 Important limitation

The server converts supported schema structure into a grammar. Do not assume this enforces every JSON Schema annotation used by Ario (including every length/count constraint) unless the exact pinned build is tested.

Accordingly:

- grammar is a generation constraint and malformed-output reduction mechanism;
- the complete native Ario Planner validation remains mandatory after generation;
- exact quote checks, current-path membership, pair membership, deliberation invariants, bounds, and fail-closed behavior remain Ario responsibilities;
- if the pinned build rejects the full schema or cannot represent a required structural branch, HOLD; do not fall back to copying the large schema into the prompt.

The grammar compatibility smoke test must use the exact generated schema from the pinned Ario commit, not a simplified demonstration schema.

## 6. Exact token preflight

### 6.1 Endpoints

For llama.cpp b12644, the documented server endpoints include:

- `POST /apply-template`: apply the model's chat template to the exact messages and return the final prompt string;
- `POST /tokenize`: tokenize a supplied string and return token IDs.

The preflight must use the same system message, user message, role ordering, template, and special-token handling as the subsequent `/v1/chat/completions` request.

The intended sequence is:

1. Build the compact candidate messages and `response_format`.
2. Call `/apply-template` with those exact messages.
3. Call `/tokenize` on the returned template prompt using explicit special-token settings appropriate to the returned prompt.
4. Count the returned token IDs.
5. Compare that count against the budget.
6. Only if it passes, send the chat-completion request using the same messages and `response_format`.

The preflight endpoints are HTTP requests, but the model-generation endpoint must not be called when preflight fails.

### 6.2 Budget equation

Initial CPU-only baseline parameters:

- context size (C = 12{,}288);
- maximum generated tokens (G = 2{,}800);
- safety reserve (R = 512).

The initial acceptance ceiling is:

`N_prompt <= C - G - R = 12,288 - 2,800 - 512 = 8,976 tokens`

The reserve is an explicit design margin, not a measured property of the runner. The test suite must verify whether this margin is appropriate. The invariant is:

`N_prompt + G + R <= C`

If this does not hold, return `HOLD_PLANNER_CONTEXT_BUDGET` before chat inference. Do not clip an excerpt, shorten memory, change context size, or retry automatically.

If `/apply-template` or `/tokenize` fails, returns malformed data, or cannot be tied to the pinned server, return `HOLD_PLANNER_TOKEN_PREFLIGHT_UNAVAILABLE`. Do not substitute a character ratio or approximate tokenizer.

### 6.3 Count consistency

The preflight token count must be recorded and compared with the inference server's eventual `n_prompt_tokens` when available. A mismatch beyond the agreed, tested allowance invalidates the preflight method and must HOLD subsequent requests until explained.

## 7. Memory and evidence handling

- Keep memory fields and their existing epistemic labels unchanged in the initial compact package.
- Keep the existing bounded memory limit; do not expand it to solve this incident.
- Do not summarize memory or source excerpts in this change.
- Evidence references and basis quotes must remain exact substrings of the corresponding transmitted excerpt.
- A truncated excerpt remains truncated after packaging.
- Preserve a null `source_sha256` as null.
- Compute `context_sha256` only over the exact transmitted excerpt bytes and label it distinctly.
- If evidence needed for a valid choice is missing, truncated beyond usefulness, or cannot be traced, Ario must HOLD rather than infer a quote or complete source.

## 8. Failure states

The implementation must use explicit fail-closed states:

| Condition | Required result |
|---|---|
| Measured prompt + output + reserve exceeds context | `HOLD_PLANNER_CONTEXT_BUDGET` |
| Template/tokenizer endpoint unavailable or malformed | `HOLD_PLANNER_TOKEN_PREFLIGHT_UNAVAILABLE` |
| Pinned JSON grammar cannot compile the exact schema | `HOLD_PLANNER_SCHEMA_GRAMMAR_UNSUPPORTED` |
| Chat endpoint still reports context overflow | `HOLD_PLANNER_CONTEXT_OVERFLOW_AFTER_PREFLIGHT` with preserved diagnostic |
| Ario's native Planner validation rejects the response | Existing Planner HOLD state; no workflow |
| A required source/excerpt reference is absent or mismatched | Existing provenance/evidence HOLD state; no workflow |

None of these states is a model-generated answer. None authorizes Agent or Workflow execution.

## 9. Context-size escalation policy

Do not change `--ctx-size 12288` as part of the first correction.

A larger context (for example 32,768) can be considered only after:

1. compact request assembly is independently tested;
2. exact token preflight shows the compact request cannot fit the established budget without evidence loss;
3. the actual runner's available RAM and peak RSS are measured while loading the pinned model and KV cache at the proposed context size;
4. server health and a bounded inference trial succeed on the same CPU-only runner;
5. latency and timeout behavior are measured and recorded.

No estimate based only on nominal KV-cache arithmetic is an execution result.

## 10. Implementation sequence and gates

1. Add the compact request builder behind a non-active boundary and unit-test its shape/provenance behavior.
2. Add exact template/tokenizer preflight and fail-closed budget result.
3. Add the pinned b12644 grammar smoke test with the exact Ario schema.
4. Run the full existing Planner adapter, dialogue, Agent, Workflow, cognitive-memory, and ledger regression suites.
5. Verify that over-budget requests never call chat inference and never create a Planner response.
6. Only then integrate the compact path into the Qwen runtime.
7. Run one CPU-only live `/plan` first. Verify the native Planner result before attempting the distinct owner-explicit `/execute` route.
8. Only after a valid Planner result may the existing bounded Agent/Workflow path be exercised.

No step may silently activate a previously disconnected subsystem.

## 11. Out of scope

- Increasing context size as an immediate fix.
- GPU or remote inference.
- Automatic source summarization or compression.
- Replacing Ario's native schema/validator.
- Rewriting cognitive memory or epistemic labels.
- Changing Agent/Workflow authority, action allowlists, or owner-explicit execution.
- Claiming that this design proves full Ario integration or any phenomenal/conscious state.

## 12. Current status

This specification is a proposal for review. No production code was changed by this document. No compact request has been tokenized on the pinned server. No schema grammar smoke test has been run. No RSS or throughput measurement at a larger context is available.

`DESIGN_ONLY / NOT_IMPLEMENTED / NOT_VALIDATED / NOT_EXECUTED`.
