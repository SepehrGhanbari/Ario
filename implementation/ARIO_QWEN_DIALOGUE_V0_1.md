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

- Inference runs only on a verified NVIDIA GPU runner. CPU-only execution and a silent CUDA-to-CPU fallback are disabled.
- Layer count, context length, and KV cache type are chosen from the measured GPU memory and host RAM. A 16 GB GPU can hold the full Q4_K_M offload at context 12288. Smaller GPUs, including a 4 GB card, use partial offload when at least the output tensor and one repeating layer fit. They are not rejected by a fixed 14 GB floor.
- The pinned runtime is llama.cpp b12644 built for CUDA 12.8. The Linux driver must be at least 570.26. SHA-256 checks use the GitHub Release digest and the Hugging Face LFS oids recorded in `ario_qwen_gpu_plan.py`.
- The model process does not receive the GitHub token. A b12644 log must show the planned `load_tensors: offloaded N/49 layers to GPU` line plus non-host `CUDA[0-9]` weight and KV buffers before any completion request is sent.
- The 14B Q4_K_M weights are downloaded on each invocation; no model cache is assumed.
- Runner availability, download throughput, memory, and inference time can affect completion. A failed or timed-out run is not a model answer.
- Input, conversation history, and output are bounded in code. Incomplete or token-capped output is an audit HOLD, not dialogue memory.
- Send one message at a time because GitHub Actions concurrency serializes the issue's runs. A new `/qwen` is required after a HOLD; the held comment is not replayed as a model answer.
- GitHub-hosted GPU larger runners are not available on this personal-account repository. They require an organization on Team or Enterprise Cloud and are billed (published Linux GPU rate consulted for this change: $0.052 per minute). No billing change is made by this workflow.

## Validation

The adapter has unit tests for owner/event authorization, history reconstruction and bounds, idempotency, response sanitation, local inference request shape, and publication scope. Unit tests do not prove a live 14B model run. The first real reply after merge is the operational smoke test and must be inspected for model-load logs, shard SHA-256 passes, and the recorded run metadata.
