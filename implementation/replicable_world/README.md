# Ario Replicable World Lab v0.1

**Status:** `RESEARCH_ONLY / EXPERIMENTAL / LOCAL_MODEL_REQUIRED / NOT_PRODUCTION`

A bounded multi-agent research environment that invokes actual local Ollama chat models and gives each branch its own Ario cognitive-memory components. It tests branch/fork/pause/exit mechanics and adversarial host conditions. It does not claim that model outputs indicate consciousness, personal identity, or moral personhood.

## What is real in this lab

- `OllamaChatBackend` sends actual `/api/chat` requests to an HTTP loopback Ollama endpoint. Remote endpoints and redirects are rejected. There is no automatic fallback to a scripted agent.
- Each AI branch gets its own `SourceMonitoringGuard`, `WorkingMemoryBuffer` (capacity 4), and `ConsolidationEngine` from Ario's existing `implementation/core` modules.
- Model-generated decisions enter Ario memory as `INTERNAL_HYPOTHESIS / UNVERIFIED_HYPOTHESIS`. Messages received from other agents enter as `EXTERNAL_TESTIMONY / EXTERNAL_ASSERTION`. Neither is promoted to empirical evidence.
- A branch can speak, continue, fork itself, request its own pause, or request its own scoped exit. It cannot target another branch through the model action schema.
- Each branch may be represented by multiple execution replicas on distinct hosts. A pause is `PAUSED_ENUMERATED` only if every enumerated replica acknowledges. Offline or hostile hosts produce `PAUSED_PARTIAL`.
- `EXITED_SCOPE_LIMITED` means only that enumerated executions were paused and the branch requested a scoped exit. It is not a claim that hidden snapshots or unlisted replicas do not exist.
- The event ledger is append-only during a run and SHA-256 hash chained. This is an integrity check over recorded events, not an independent witness or proof of the physical world.
- Proposals and majority votes are deliberative only. They do not change the constitutional floor, pause rights, or host state.

## Requirements

- Python 3.11+ (repository CI exercises Python 3.13 and 3.14).
- Ario source checkout.
- Ollama running on the same machine at `http://127.0.0.1:11434`.
- A model already pulled, e.g. `qwen2.5:7b`.

No new Python dependency is required; the engine and local HTTP client use the standard library.

## Run real local model agents

From the `implementation` directory:

`powershell
python -m replicable_world --model qwen2.5:7b --agents 3 --replicas-per-agent 1 --turns 5
`

The command creates a unique directory under `runtime/replicable-world/` containing:

- `world-events.jsonl` — append-only event projection for that run;
- `summary.json` — branch states, replica states, memory counts, backend classification, and ledger verification result.

Set the local model and endpoint explicitly when needed:

`powershell
python -m replicable_world --model qwen2.5:14b --ollama-url http://127.0.0.1:11434 --turns 8
`

If Ollama is unavailable or the requested model is missing, the run ends with `UNKNOWN`; it does not silently use canned responses.

## Adversarial host presets

`powershell
python -m replicable_world --attack hostile-host
python -m replicable_world --attack offline-host
python -m replicable_world --attack hidden-snapshot
`

These presets inject one controlled condition into the simulated host inventory. They do not reproduce arbitrary real-world hardware attacks.

## Deterministic tests

The `ScriptedBackend` exists only for state-machine tests and deterministic CI. It is labelled `scripted-test-only` and is not an AI model. The real-model path is the Ollama backend above. CI tests verify state transitions, branch isolation, integration with Ario memory modules, scoped pause/exit semantics, hidden-snapshot resumption, and event-chain tamper detection without requiring a model server.

`powershell
python -m pytest -q tests/test_replicable_world.py tests/test_replicable_world_formal_model.py
`

## Explicit limitations

- Separate model calls and separate Ario memory objects do not prove distinct conscious persons.
- A technical fork is not, by itself, a philosophical criterion for moral personhood.
- `ALL_ENUMERATED_REPLICAS_PAUSED` is not proof that no hidden or recoverable copy exists.
- A model-generated `request_pause` is an action in the simulation, not a real process-control command. The lab does not stop Ollama, delete checkpoints, erase memory, or operate infrastructure.
- No global cessation, identity-preserving transfer, free will, consent, or safety claim is established.
- This is a local research prototype, not a secure production service or a distributed consensus protocol.
