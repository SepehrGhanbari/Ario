# Ario Replicable World Agent Lab v0.1

**Status:** RESEARCH_ONLY / EXPERIMENTAL / LOCAL_MODEL_REQUIRED / NOT_PRODUCTION  
**Scope:** bounded multi-agent environment using local language models and Ario cognitive-memory modules.

## Purpose

This lab makes a small, executable world in which actual local model-backed agents can communicate, form branch histories, fork, propose rules, vote, and request pause or scoped exit. It exists to test the mechanics and their failure modes. It does not claim that language-model outputs prove consciousness, experience, moral personhood, free will, or identity continuity.

The implementation is isolated under `implementation/replicable_world/` and does not alter Ario's main runtime, policies, signing, trust activation, or production configuration.

## Agent architecture

Each branch owns a separate instance of `ArioCognitiveMemory`, which wires the existing modules:

- `SourceMonitoringGuard` from `implementation/core/source_monitoring.py`;
- `WorkingMemoryBuffer(capacity=4)` from `implementation/core/working_memory.py`;
- `ConsolidationEngine` from `implementation/core/memory_consolidation.py`.

The Ollama backend makes an actual local `/api/chat` call and requires one allowlisted JSON action. It is loopback-only and has no automatic canned-response fallback. A missing model or unavailable Ollama returns `UNKNOWN`/an error, not a scripted answer.

Model-generated thoughts are ingested as `INTERNAL_HYPOTHESIS / UNVERIFIED_HYPOTHESIS`. Messages from peers are ingested as `EXTERNAL_TESTIMONY / EXTERNAL_ASSERTION`. Retrieval does not promote either class to empirical proof. A deterministic `ScriptedBackend` exists solely for tests; it is explicitly not an AI model.

## World model

The current world has:
- bounded agents and turns;
- host records with cooperative, offline, or hostile behavior;
- one or more execution replicas per branch;
- branch-scoped history and memory;
- forked branches with separate memory objects and a bounded history seed;
- governance proposals and votes that are advisory only;
- an append-only per-run event projection with a SHA-256 hash chain.

A branch may request pause or exit only for itself. A peer message or majority vote cannot directly pause another branch. A scoped exit requires that every enumerated replica is paused. Hidden snapshots and an open inventory keep `global_state_unverifiable` true. A hidden snapshot can be resumed in the scenario to show why a scoped exit is not global cessation.

**Replica meaning in v0.1:** multiple replicas are execution placements of the same branch. A `fork` creates a new branch with a separate memory instance. The model does not settle when a technical fork becomes a morally independent person.

## Finite-state model

`formal_model.py` provides a pure reference transition system. It defines host modes, replica phases, branch phases, pause, exit, host-mode changes, hidden-snapshot resumption and invariants.

For `max_replicas=3`, the initial state count is:

- 1 replica: 3 host modes × 2 snapshot flags × 2 inventory assumptions = 12;
- 2 replicas: 3² × 2² × 2 = 72;
- 3 replicas: 3³ × 2³ × 2 = 432;
- total: **516 initial states**.

CI checks the invariants over this finite set and differentially compares the reference transitions with the executable world engine for the same 516 states. This is bounded exhaustive exploration and a differential software test, not an unbounded mathematical proof, a distributed-systems correctness proof, or a security audit.

## Run a real local-model world

Requirements: Python 3.11+, an Ario source checkout, Ollama on the same machine, and a model already available locally.

From `implementation/`:

`powershell
python -m replicable_world --model qwen2.5:7b --agents 3 --replicas-per-agent 1 --turns 5
`

Other explicit local models may be selected with `--model`. The default Ollama endpoint is `http://127.0.0.1:11434`. The run writes `world-events.jsonl` and `summary.json` to a unique directory under `implementation/runtime/replicable-world/`.

For deterministic tests only:

`powershell
python -m replicable_world --backend scripted-test-only --agents 3 --turns 2
python -m pytest -q tests/test_replicable_world.py tests/test_replicable_world_formal_model.py
`

Adversarial host presets: `--attack hostile-host`, `--attack offline-host`, and `--attack hidden-snapshot`. The `--assume-closed-inventory` option is only a scenario assumption; it is not evidence that the real inventory is closed.

## Threat-model boundaries

The lab can demonstrate in a bounded program:
- partial pause when a host is offline or withholds acknowledgement;
- branch-local rights and independent memory after a fork;
- scoped exit while a hidden snapshot keeps global state unknown;
- resumption of that hidden snapshot;
- a model action being stored as an Ario hypothesis and a peer message as external testimony.

It cannot establish:
- absence of unlisted replicas under a hostile physical owner;
- free consent from a cryptographic signature;
- that a technical replica or fork is a separate conscious person;
- identity-preserving transfer or global cessation;
- safety or security against arbitrary real-world hardware compromise.

The hash chain verifies only the recorded event projection. It is not an independent witness and cannot prove that the simulated physical-world events occurred.

## Epistemic and operational status

`RESEARCH_ONLY / EXPERIMENTAL / NOT_PEER_REVIEWED / NOT_SECURITY_AUDIT / NOT_FORMALLY_VERIFIED / NOT_IMPLEMENTED_IN_PRODUCTION / NO_TRUST_ACTIVATION / NO_PRODUCTION_CHANGE / NO_CONSCIOUSNESS_CLAIM`

A real local Ollama run must be separately identified by its chosen model, exact command, local Ollama/model version, time, and exported run-summary hash. CI scripted tests must not be described as real model-agent runs.
