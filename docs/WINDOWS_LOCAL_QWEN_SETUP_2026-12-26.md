# Windows Local Qwen Setup — Ario Research Path

**Guide date:** 2026-12-26  
**Status:** `LOCAL_RESEARCH_PATH` · `PLAN_ONLY_BY_DEFAULT` · `NOT_PRODUCTION`

This guide gives a reproducible Windows path for using a locally installed Qwen model through Ollama with Ario's public local Planner and its bounded execution-memory bridge. For cross-platform installation, safe updates, and secure SSH/VPN connection to a remote Ollama host, also see the [Setup, Update & Remote Connection guide](./SETUP_UPDATE_AND_REMOTE_CONNECTION_FA_EN.md).

It is important to distinguish three different capabilities:

1. **Local Ollama + Ario Planner:** available on the public `main` branch. Qwen proposes a bounded source-review plan; Ario validates and constructs the workflow. The default is plan-only.
2. **Local execution ledger + memory bridge:** available on the public `main` branch. After an explicitly executed Planner workflow, Ario can read the resulting JSONL execution ledger and produce a bounded cognitive-memory audit report.
3. **Interactive local chat with persistent conversational memory:** not yet a self-contained public Windows deployment. The experimental local adapter still requires a compatible original chat-controller file and its conversation archive; these are not included in the public package. This guide does not represent that adapter as turnkey.

The Qwen dialogue on [GitHub Issue #574](https://github.com/SepehrGhanbari/Ario/issues/574) is a separate GitHub Actions workflow using a pinned Qwen 14B model on a GitHub-hosted CPU runner. It is not the local Windows + Qwen 7B path below.

---

## 1. Requirements

- Windows 10 version 22H2 or newer.
- Git for Windows.
- Python 3.13.
- Ollama for Windows.
- A Qwen model already installed in Ollama. The examples below use `qwen2.5:7b`.

The Ollama library lists the `qwen2.5:7b` model download at approximately 4.7 GB. Actual memory use and inference speed depend on the machine, context length, and runtime configuration. If 7B inference is unstable or too slow, use a smaller locally available model and change the model tag consistently in the commands.

Official downloads and references:

- [Ollama for Windows](https://ollama.com/download/windows)
- [Ollama Windows documentation](https://github.com/ollama/ollama/blob/main/docs/windows.mdx)
- [Qwen2.5 7B on Ollama](https://ollama.com/library/qwen2.5:7b)
- [Python for Windows](https://www.python.org/downloads/windows/)
- [Git for Windows](https://git-scm.com/download/win)

## 2. Install and verify Ollama

1. Install Ollama using the official Windows installer.
2. Open the Ollama desktop application. On Windows, Ollama normally runs in the background and exposes its local API at `http://localhost:11434`.
3. Open a new PowerShell window and check the CLI:

```powershell
ollama --version
ollama list
```

If your Qwen model is not listed, download it:

```powershell
ollama pull qwen2.5:7b
```

Use the exact model tag shown by `ollama list` in the steps below. A model with a different name or quantization may need a different tag.

Test interactive inference:

```powershell
ollama run qwen2.5:7b
```

Enter a short prompt. Exit the model session with `/bye`.

### Verify the local API

Ario's Planner communicates with Ollama through its local chat API. Verify that API independently:

```powershell
$payload = @{
    model = "qwen2.5:7b"
    messages = @(
        @{
            role = "user"
            content = "Reply with exactly: LOCAL_QWEN_OK"
        }
    )
    stream = $false
} | ConvertTo-Json -Depth 8

$result = Invoke-RestMethod `
    -Method Post `
    -Uri "http://127.0.0.1:11434/api/chat" `
    -ContentType "application/json" `
    -Body $payload

$result.message.content
```

Expected: a response containing `LOCAL_QWEN_OK`.

If the connection is refused, first open or restart the Ollama application, then check the local port:

```powershell
Test-NetConnection 127.0.0.1 -Port 11434
```

Keep Ollama bound to loopback for this local test. Do not expose its API to the public Internet or an untrusted network.

## 3. Clone Ario and prepare Python

Open PowerShell:

```powershell
New-Item -ItemType Directory -Force "$HOME\src" | Out-Null
Set-Location "$HOME\src"

git clone https://github.com/SepehrGhanbari/Ario.git
Set-Location ".\Ario"

git switch main
git pull --ff-only
git rev-parse HEAD
```

Keep the printed commit SHA with your test notes. It identifies the exact repository snapshot you tested.

Create and activate a Python 3.13 virtual environment:

```powershell
py -3.13 --version
py -3.13 -m venv .venv

Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1

python --version
```

The local Planner uses Python's standard library and the Ario implementation modules. A separate Ollama Python SDK is not required. The optional research/test dependencies are listed in `implementation/requirements-research.txt`; install them only if you plan to run those regression tests:

```powershell
python -m pip install -r .\implementation\requirements-research.txt
```

## 4. Run the local Ario Planner — plan-only first

Create a private directory for the local execution ledger. Keep this outside the Git checkout:

```powershell
$runDir = Join-Path $env:LOCALAPPDATA "Ario\PingLocalQwen"
New-Item -ItemType Directory -Force $runDir | Out-Null
$ledger = Join-Path $runDir "agent-events.jsonl"
```

Run the Planner without `--execute`:

```powershell
python .\implementation\ario_planner.py `
    --goal "Inspect the Ario implementation and propose one bounded, read-only source review." `
    --workspace "$((Get-Location).Path)" `
    --ledger "$ledger" `
    --model "qwen2.5:7b" `
    --ollama-url "http://127.0.0.1:11434" `
    --timeout 600
```

Replace `qwen2.5:7b` with the exact model tag reported by `ollama list`, if different.

### What a plan-only run should do

- A valid recommendation returns JSON with `status: PLAN_READY`.
- `execution_requested` is `false`.
- Ario validates the recommendation and constructs the bounded workflow locally.
- The current engineering-recommendation route is deliberately narrow: it selects an approved implementation/test source pair and proposes a read-only source review. Qwen does not author arbitrary tools, shell commands, workflow stages, or write actions.
- Planning does not execute the review and does not establish that the goal was achieved. Inspect the returned workflow as a proposal.

If the result is `UNKNOWN`, inspect the error, verify the Ollama API test in Section 2, check the exact local model tag, and confirm that PowerShell is running from the repository root with the virtual environment active.

## 5. Optional: execute the bounded read-only review

Only after inspecting the plan-only JSON and confirming that the workflow contains the expected bounded `read_text` source-review actions, you can run the same command with `--execute` added:

```powershell
python .\implementation\ario_planner.py `
    --goal "Inspect the Ario implementation and propose one bounded, read-only source review." `
    --workspace "$((Get-Location).Path)" `
    --ledger "$ledger" `
    --model "qwen2.5:7b" `
    --ollama-url "http://127.0.0.1:11434" `
    --timeout 600 `
    --execute
```

The current Planner contract constrains this recommendation to a fixed two-stage read-only source-review workflow over an approved implementation/test pair:

- Stage 1 reads every bounded chunk of the implementation file (at most `MAX_STEPS = 8` actions in that task).
- Stage 2 reads every bounded chunk of the paired test file (also at most eight actions), and runs only when Stage 1 is `COMPLETED`.
- The derived maximum is therefore sixteen reads (`2 * MAX_STEPS`), not a raised generic agent limit.
- A pair is offered to the model only when both files currently fit in 1–8 reads each; ineligible pairs are excluded before choice generation.
- Plan-only mode creates no execution ledger and does not call the executor.
- `--execute` currently makes a new planning invocation; a previously displayed plan-only result is not automatically pinned to a later execution.
- Workflow status `COMPLETED` means the recorded reads finished successfully. It is not semantic acceptance and does not mean the engineering question was answered.

It is not a general-purpose command runner and this workflow does not modify the repository.

The execution ledger is appended at the local path in `$ledger`. Do not commit or publish this directory; it may contain local paths and observations.

## 6. Inspect the execution ledger with Ario's memory bridge

After an explicit Planner execution has created the JSONL ledger, run:

```powershell
python .\implementation\ario_memory_cli.py `
    --ledger "$ledger" `
    --bridge-agent-ledger `
    --format markdown
```

The report includes the ledger hash, number of events read, observed steps, consolidated nodes, contested nodes, and reported task finishes marked as unverified.

**Scope clarification:** this exercises Ario's cognitive-memory bridge over a bounded agent-execution ledger. It does not turn the Planner into an interactive, persistent conversational-memory service. The original JSONL file remains the local historical record; the bridge's in-memory view is constructed for this audit operation.

If you only ran plan-only mode, there may be no execution events to inspect yet. That is expected.

## 7. Important boundary: the local memory-chat adapter is not yet turnkey

The public `main` branch contains `implementation/local_live_memory/ario_live_v09_1.py`, an experimental adapter around an existing Ario chat controller. It is not a complete standalone local chat package:

- By default, it looks for `ario_original.py` beside the adapter, or for a compatible lineage controller if its optional dependency is present.
- It can accept a controller path through `--original`.
- The compatible original controller and its existing conversation archive are not included in the public `implementation/local_live_memory/` package on `main`.
- `--install-core` downloads only the pinned public memory-core modules; it does not supply the missing chat controller or a private conversation archive.

For this reason, cloning the public repository and running `ario_live_v09_1.py` alone is **not** a supported end-to-end local memory-chat installation. Do not treat the presence of the adapter file as evidence that the complete conversation loop is packaged.

Likewise, [Issue #574](https://github.com/SepehrGhanbari/Ario/issues/574) is a separate hosted Qwen 14B workflow, not a local Qwen 7B Windows runtime.

A complete local memory-chat release still needs a separately reviewed and reproducible package containing the compatible controller, its dependencies, explicit archive/schema requirements, a safe sample archive, checksums, Windows startup instructions, and regression/smoke tests. Until that package exists, use the public Planner + execution-ledger memory-bridge path above for local testing.

## 8. What to send back as test evidence

For a useful first review, send:

- Windows version (the `winver` result).
- `python --version`, `ollama --version`, and the exact model tag from `ollama list`.
- Ario commit SHA from `git rev-parse HEAD`.
- Planner status and the returned workflow shape (redact local usernames and private paths).
- If you chose to execute it: the execution status and memory-bridge counts.

Do not send API keys, VPN credentials, private conversation archives, model files, or unredacted sensitive ledger contents.

## 9. Troubleshooting

| Symptom | Check |
|---|---|
| `ollama` is not recognized | Restart PowerShell after installing Ollama; verify that the Ollama application and CLI are installed. |
| Connection refused at port 11434 | Start or restart the Ollama app, then run `Test-NetConnection 127.0.0.1 -Port 11434`. |
| Model not found | Run `ollama list`; pull the model or pass the exact tag shown there with `--model`. |
| Inference is slow or times out | Increase `--timeout` (up to 1800 seconds) or test a smaller local model. |
| PowerShell blocks virtual-environment activation | Run the process-scoped execution-policy command in Section 3, then activate the environment again. |
| `PLAN_READY` appears but there is no execution result | Expected without `--execute`; plan-only is the default. |
| Memory bridge reports a missing or empty ledger | First complete an explicit Planner execution using the same `--ledger` path. Plan-only mode does not create execution history. |

## References

- [Ario local Ollama Planner specification](../implementation/ARIO_LOCAL_OLLAMA_PLANNER_V1.md)
- [Ario implementation overview](../implementation/README.md)
- [Ario local Qwen dialogue (GitHub Actions / Issue #574)](../implementation/ARIO_QWEN_DIALOGUE_V0_1.md)
- [Ario experimental local memory adapter](../implementation/local_live_memory/ario_live_v09_1.py)
- [Ollama Windows documentation](https://github.com/ollama/ollama/blob/main/docs/windows.mdx)
- [Ollama Qwen2.5 7B model page](https://ollama.com/library/qwen2.5:7b)
