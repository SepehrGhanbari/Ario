# Ario Qwen Dialogue v0.1

**Status:** RESEARCH_ONLY · ISSUE-BOUND · NO_REPOSITORY_WRITE · NO_PRODUCTION_AUTHORITY

## Purpose

Provide a direct, turn-based conversation with the same pinned local model used by the Ario semantic-critique workflow:

- Model: `Qwen/Qwen2.5-14B-Instruct-GGUF`
- Quantization: `Q4_K_M`
- Hugging Face revision: `b466e1f8c07172155743e8e1307507d8a4f91fbd`
- Runtime: `llama.cpp b12644`
- Inference endpoint: loopback only, `127.0.0.1:18080`

This is the actual 14B-parameter Qwen 2.5 model loaded from three GGUF shards. It is not a hosted substitute, an API alias, or the smaller 1.5B local Ario model. The three model shards and runtime archive are downloaded from pinned revisions and checked against recorded SHA-256 values on every run.

## How to talk to Qwen

After the workflow is merged into the default branch and enabled, open [Issue #574](https://github.com/SepehrGhanbari/Ario/issues/574) and add a comment in this form:

```text
/qwen Your message to Qwen goes here.
```

Wait for Qwen's reply before sending the next message. The workflow runs on `issue_comment` events, is scoped to Issue #574, and accepts invocations only from the `SepehrGhanbari` account. Replies appear as comments in the same issue.

### Ario runtime commands

- `/qwen /plan <goal>` asks Qwen to produce a Planner report. Ario validates it and returns a deterministic read-only proposal; it does not execute the proposal.
- `/qwen /execute <goal>` is a separate, explicit owner request. Ario validates the Qwen Planner report, then runs only the bounded read-only source-review workflow and fixed Planner/Agent/Workflow regression tests through Ario's existing Workflow and Agent runtime. The actual JSONL execution ledger is retained as a run artifact, and the same Qwen 14B process reviews the returned observations.
- A Planner STOP, missing/invalid evidence, failed validation, or failed earlier workflow stage prevents later stages from running. Model-generated write actions are not accepted.

The `/execute` route is not general shell access and does not authorize repository edits, repairs, commits, PR changes, merges, trust activation, signing, secrets access or production operations. It activates only the bounded read-only review and its fixed tests. It is a real Planner → Workflow → Agent integration slice, not a claim that every conceptual or experimental Ario subsystem is active.

## Conversation continuity

The workflow does not keep a model process alive between turns. Each invocation starts a fresh local Qwen server and reconstructs the conversation from the latest bounded issue comments. It includes up to 24 user/assistant messages and caps the combined history at 28,000 characters. Only owner comments beginning with `/qwen` and assistant comments carrying the dialogue marker are included. Unrelated comments are ignored.

Each answer records the model ID, quantization, pinned model revision, runtime, workflow run ID, source commit, and whether generation stopped normally or reached its output-token limit. A reply-to-comment marker prevents duplicate answers if a job is retried.

## Security and authority boundaries

- The workflow has `contents: read` and `issues: write` permissions only.
- It does not receive repository secrets, PR write permissions, merge permissions, or trust/production credentials.
- The checkout disables persisted Git credentials.
- The Qwen server listens on loopback; the model process receives dialogue text, not the GitHub token.
- The Python adapter only reads comments from Issue #574 and posts one reply to that issue.
- The model has no tools or repository access and must not claim to have inspected or changed the repository.
- No model response is an approval, code change, merge decision, security certification, or independent human review.

## Resource and operational limits

- GitHub-hosted CPU runner; GPU layers are disabled.
- The 14B Q4_K_M weights are downloaded on each invocation; no model cache is assumed.
- Runner availability, download throughput, memory, and inference time can affect completion. A failed or timed-out run is not a model answer.
- Input, conversation history, and output are bounded in code.
- Send one message at a time because GitHub Actions concurrency serializes the issue's runs.

## Validation

The adapter has unit tests for owner/event authorization, history reconstruction and bounds, idempotency, response sanitation, local inference request shape, and publication scope. Unit tests do not prove a live 14B model run. The first real reply after merge is the operational smoke test and must be inspected for model-load logs, shard SHA-256 passes, and the recorded run metadata.
