# Stage 40–48 clean-checkout reproducibility pipeline

**Status:** RESEARCH ONLY / SYNTHETIC OFFLINE / NO RUNTIME INTEGRATION.

## Why this package exists

PR #513 preserved nine Stage 40–48 probe scripts at source commit `0832f14c1a9628cdb28fb996812b4a5d94c4a773`. At that historical head, Stages 40–42 were independently runnable; Stages 43–48 were not replayable from a clean checkout because the scripts imported shortened module names from a missing `prior/` directory. Stages 47 and 48 also expected predecessor JSON files that were not committed at those paths.

This package takes a different route from extending the divergent PR #513 branch:

- The new branch is based on current `main` observed at `00fbddf289f395a41d219377ffc746f971f6d188`.
- The nine upstream scripts are copied byte-for-byte into `source/`; their original Git blob SHA-1 values and source paths are frozen in `manifest.json`.
- The upstream scripts are not edited. The runner creates their historical import aliases in an isolated temporary `prior/` directory.
- Stage 47 receives `prior/stage46_results.json`, generated from the completed Stage 46 JSON result.
- Stage 48 receives `prior/results.json`, generated from the completed Stage 47 JSON result.
- Every stage is executed in order, every output must be valid UTF-8 JSON, each result must explicitly report `action_authorized: false`, and each stage's checks count must be a non-negative integer.
- Two full executions are required. Their raw stdout JSON files are compared byte-for-byte per stage. A mismatch is not a pass.

## Run from a clean checkout

Python standard library only; no model download, internet access, API call, Planner, Ollama, or Ario runtime is used.

```bash
python -B implementation/research/stage40_48_pipeline/run_pipeline.py \
  --output /tmp/ario-stage40-48-results \
  --replays 2
```

The output path must be new or empty. Existing non-empty directories are refused; outputs are not overwritten. The runner retains an `.ario-stage40-48.claim` ownership marker in the output directory after success or failure, so every run must use a fresh path and a delayed concurrent caller cannot overwrite the finished manifest.

Expected terminal summary on a successful replay:

```json
{
  "action_authorized": false,
  "byte_identical": true,
  "replays": 2,
  "stage_count": 9,
  "status": "REPLAY_PASS"
}
```

This is an expected shape, not a claim that the pipeline has already passed. The authoritative result is `run_manifest.json` in the actual output directory. Each replay retains its nine raw JSON outputs, stderr files, and status record. On failure, partial artifacts and the failure reason remain available.

## Tests

From the repository root, enter the same `implementation/` working directory used by CI:

```bash
cd implementation
python -B -m pytest -p no:cacheprovider -q tests/test_stage40_48_pipeline.py
```

The existing `Implementation Regression` workflow already runs `pytest -q tests` from `implementation/` on Linux Python 3.13, Windows Python 3.13, and a Python 3.14 differential job. The new focused test therefore runs inside existing read-only CI; this package does not introduce a model-inference workflow or broaden workflow permissions.

## Scope and interpretation ceiling

The stages are synthetic probes and their output is evidence only about the behavior of these scripts under the recorded environment. A byte-identical replay means the same pinned probe chain emitted identical bytes twice in that environment. It is not an independent scientific replication, proof of the simulated worlds, evidence for Functional E, evidence of learning, live Planner integration, emergence, sentience, or phenomenal consciousness.

The runner never promotes a stage subset to a full-chain pass, never silently retries failed output, and never changes a failed/unknown result into a theoretical null or success.
