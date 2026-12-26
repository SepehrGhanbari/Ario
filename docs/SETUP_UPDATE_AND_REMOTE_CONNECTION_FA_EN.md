# Ario — Setup, Secure Connection, and Updates

**Audience:** first-time users, external reviewers, and collaborating agents  
**Status:** public local research workflow · not a production deployment  
**Repository:** https://github.com/SepehrGhanbari/Ario

This guide covers first-time installation, the currently supported local Qwen/Ollama Planner path, safe updates, and remote use of a model host through an authenticated SSH tunnel.

> **Scope boundary:** the public workflow is a local command-line research tool. It is not a hosted Ario service, general-purpose remote agent API, or turnkey interactive chatbot with persistent conversational memory.

## 1. What is available now?

| Capability | Status |
|---|---|
| Local Ario Planner using Ollama `/api/chat` | Available |
| Plan-only source-review workflow | Available; default mode |
| Explicit fixed, read-only two-stage review | Available after inspecting the plan and invoking `--execute` separately |
| JSONL execution ledger and bounded cognitive-memory bridge report | Available |
| Safe one-command update of a clean `main` checkout | Included in this repository |
| Remote Ollama access through SSH forwarding | Supported network pattern; VPN/SSH setup is operator-managed |
| Ario-hosted REST API, MCP server, shared remote memory | Not included |
| Self-contained interactive chat with persistent conversational memory | Not yet a turnkey public package |

The Planner intentionally accepts only loopback Ollama URLs (`127.0.0.1`, `localhost`, or `::1`). A remote host IP is not accepted directly. Use Section 5 for a secure tunnel.

## 2. First-time installation

### Windows

Follow the detailed [Windows Local Qwen Setup](./WINDOWS_LOCAL_QWEN_SETUP_2026-12-26.md). It covers Git, Python 3.13, Ollama, model download, API smoke test, plan-only execution, optional read-only execution, and the memory-bridge report.

Short outline (PowerShell):

```powershell
New-Item -ItemType Directory -Force "$HOME\src" | Out-Null
Set-Location "$HOME\src"
git clone https://github.com/SepehrGhanbari/Ario.git
Set-Location ".\Ario"
git switch main
git pull --ff-only origin main
py -3.13 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python --version
ollama --version
ollama list
```

Example model download (use the exact tag you intend to run):

```powershell
ollama pull qwen2.5:7b
```

### Linux and macOS

Install Git, Python 3.13, and Ollama using the [Ollama quickstart](https://docs.ollama.com/quickstart), [Python downloads](https://www.python.org/downloads/), and [Git downloads](https://git-scm.com/downloads). Then:

```bash
mkdir -p "$HOME/src"
cd "$HOME/src"
git clone https://github.com/SepehrGhanbari/Ario.git
cd Ario
git switch main
git pull --ff-only origin main
python3.13 -m venv .venv
. .venv/bin/activate
python --version
ollama --version
ollama list
```

Install a model if needed, e.g. `ollama pull qwen2.5:7b`. The Planner uses Python's standard library; a separate Ollama Python SDK is not required. Optional test dependencies are in `implementation/requirements-research.txt` and are not required for an ordinary Planner run.

## 3. First-run smoke test

Before starting Ario, verify Ollama locally at `http://127.0.0.1:11434`.

Windows PowerShell:

```powershell
$payload = @{
    model = "qwen2.5:7b"
    messages = @(@{ role = "user"; content = "Reply with exactly: LOCAL_QWEN_OK" })
    stream = $false
} | ConvertTo-Json -Depth 8
$result = Invoke-RestMethod -Method Post `
    -Uri "http://127.0.0.1:11434/api/chat" `
    -ContentType "application/json" -Body $payload
$result.message.content
```

Linux/macOS:

```bash
curl http://127.0.0.1:11434/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen2.5:7b","messages":[{"role":"user","content":"Reply with exactly: LOCAL_QWEN_OK"}],"stream":false}'
```

Expected: a response containing `LOCAL_QWEN_OK`. Fix Ollama or the model installation first if this test fails.

Run the Planner from the repository root in plan-only mode (omit `--execute`):

```text
python implementation/ario_planner.py --goal "Inspect the Ario implementation and propose one bounded, read-only source review." --workspace "<absolute checkout path>" --ledger "<private path outside checkout>/agent-events.jsonl" --model "qwen2.5:7b" --ollama-url "http://127.0.0.1:11434" --timeout 600
```

A valid plan-only result has `status: PLAN_READY` and `execution_requested: false`. Inspect the plan before any separate invocation using `--execute`. Execution does not replay or cryptographically pin the earlier displayed plan. The current workflow is a fixed, read-only review of an eligible implementation/test pair; it is not a general-purpose command runner and does not modify the repository. `COMPLETED` records successful bounded reads, not that the engineering question was answered.

## 4. Update Ario safely

### Windows — one-click updater

Once these files are present in your checkout, run from the repository root:

```powershell
.\UPDATE_ARIO.cmd
```

You may also double-click `UPDATE_ARIO.cmd` in File Explorer. It invokes `scripts/update_ario.ps1`.

The updater requires: (1) the current branch is `main`; (2) the working tree is clean, including untracked files; (3) Git can fetch `origin`; and (4) `origin/main` can be applied as a fast-forward. If any check fails, it stops without resetting or deleting local work. Preserve local changes before retrying. Never use `git reset --hard` as an update shortcut.

### Linux and macOS

From the repository root:

```bash
git status --short
git branch --show-current
git fetch --prune origin
git switch main
git pull --ff-only origin main
git rev-parse HEAD
```

Do not continue with unpreserved local changes. `--ff-only` refuses a merge commit when local and remote histories have diverged.

### What the updater does not update

It updates Git-tracked source and documentation from the configured `origin/main`. It does not update Python, Ollama, model weights, or optional test dependencies. It does not rewrite local ledgers or archives. Keep those outside the checkout; the example Windows ledger path is under `%LOCALAPPDATA%\Ario\...`. The repository ignores common virtual-environment folders such as `.venv/`.

If optional research dependencies change, install them deliberately from the active virtual environment:

```powershell
python -m pip install -r .\implementation\requirements-research.txt
```

```bash
python -m pip install -r implementation/requirements-research.txt
```

Verify the source revision after updating with `git rev-parse HEAD`; include the full SHA in bug reports. For a fork, `origin/main` is the fork's main branch. To track upstream, add the upstream remote once (`git remote add upstream https://github.com/SepehrGhanbari/Ario.git`) and, on a clean `main`, use `git fetch upstream` followed by `git pull --ff-only upstream main`.

## 5. Securely connect to Ollama on another machine

This is for a collaborator or agent using an Ollama model hosted on another computer. The tunnel forwards only Ollama's API. Ario's Planner still runs on the client and talks to its own loopback URL; this does **not** create an Ario API server.

