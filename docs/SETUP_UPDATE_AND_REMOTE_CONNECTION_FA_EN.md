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

### Network layout

```text
Remote client: Ario Planner -> 127.0.0.1:11435
                         | SSH local port forward over private VPN
Windows model host: SSH :22 (VPN-restricted) -> Ollama 127.0.0.1:11434
```

Ollama stays bound to loopback on the model host. The tunnel makes the remote model appear at the client's own loopback address, which satisfies Ario's loopback-only Planner URL validation.

### Windows model host

1. Install and start Ollama; verify the model locally.
2. Keep Ollama on its default loopback binding. Do not set `OLLAMA_HOST` to `0.0.0.0:11434`.
3. Connect the host to the same private VPN as the client. Keep its VPN address private.
4. In an elevated PowerShell window, install and start OpenSSH Server if it is not already installed:

```powershell
Get-WindowsCapability -Online | Where-Object Name -like 'OpenSSH.Server*'
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0
Start-Service sshd
Set-Service -Name sshd -StartupType Automatic
Get-Service sshd
```

5. Restrict the OpenSSH firewall rule to the VPN peer. In an elevated PowerShell window, inspect the rule first, then replace the placeholder with the exact remote VPN address (or the smallest required CIDR):

```powershell
Get-NetFirewallRule -Name OpenSSH-Server-In-TCP
Set-NetFirewallRule -Name OpenSSH-Server-In-TCP -RemoteAddress "<VPN_PEER_IP_OR_CIDR>"
```

Do not expose SSH or Ollama to arbitrary public networks and do not create public router port-forwards.
6. Verify the host-key fingerprint through a trusted channel. On the host, for example:

```powershell
ssh-keygen -lf "$env:ProgramData\ssh\ssh_host_ed25519_key.pub"
```

Compare that fingerprint with the one displayed on the client at first connection. Do not accept an unexpected or unverified host key.

See Microsoft's [OpenSSH for Windows 10/11 installation instructions](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh_install_firstuse).

### SSH key setup and remote client

Create a dedicated client key on the remote computer. The private key stays on that client; only the `.pub` line is copied to the Windows host. First make sure the per-user SSH folder exists:

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.ssh" | Out-Null
ssh-keygen -t ed25519 -a 64 -f "$env:USERPROFILE\.ssh\ario_ed25519"
Get-Content "$env:USERPROFILE\.ssh\ario_ed25519.pub"
```

Use a passphrase for the private key. Transfer the single public-key line to the host through a trusted channel. Never upload or send `ario_ed25519` (the private key).

On the Windows host, open PowerShell as the target account and paste the public-key line into `$publicKey`. For a **standard, non-administrator account**, use:

```powershell
$publicKey = "ssh-ed25519 AAAA... replace-with-the-complete-public-key-line ..."
$sshDir = Join-Path $env:USERPROFILE ".ssh"
New-Item -ItemType Directory -Force -Path $sshDir | Out-Null
Add-Content -Path (Join-Path $sshDir "authorized_keys") -Value $publicKey
```

If the Windows login belongs to the local **Administrators** group, Windows OpenSSH uses `%ProgramData%\ssh\administrators_authorized_keys` instead. Run this in an elevated PowerShell window:

```powershell
$publicKey = "ssh-ed25519 AAAA... replace-with-the-complete-public-key-line ..."
$keyFile = Join-Path $env:ProgramData "ssh\administrators_authorized_keys"
Add-Content -Path $keyFile -Value $publicKey
icacls.exe "$keyFile" /inheritance:r /grant "Administrators:F" /grant "SYSTEM:F"
```

The administrator key file must be accessible only to the built-in Administrators group and SYSTEM. See Microsoft's [Windows OpenSSH key-based authentication guide](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh_keymanagement) for both account types and permission details.

On the remote client, connect using the dedicated key and verify the host fingerprint before proceeding:

```powershell
ssh -i "$env:USERPROFILE\.ssh\ario_ed25519" <windows-user>@<HOST_VPN_IP>
```

After verifying the host, type `exit`. Then, in a dedicated terminal, start the local forward and leave it running:

```powershell
ssh -i "$env:USERPROFILE\.ssh\ario_ed25519" -N -L 11435:127.0.0.1:11434 <windows-user>@<HOST_VPN_IP>
```

In a second terminal, check the local port:

```powershell
Test-NetConnection 127.0.0.1 -Port 11435
```

Repeat the Section 3 Ollama smoke test using `http://127.0.0.1:11435/api/chat`, then run the local Ario Planner with:

```text
--ollama-url "http://127.0.0.1:11435"
```

Use the exact model tag installed on the host. If port 11435 is busy, choose a different local port consistently in the tunnel, smoke test, and Planner command.

### Connection boundary

The SSH tunnel forwards only Ollama's model API. It does not create an Ario REST/MCP server, share the remote host's repository workspace, transfer its ledger or private archive, or synchronize memory. The Planner and its ledger remain on the client. Alternatively, SSH into the model host and run Ario there; no tunnel is needed when Planner and Ollama are on the same machine. Never replace this pattern by exposing Ollama's unauthenticated HTTP port publicly.

## 6. Troubleshooting

| Symptom | Check |
|---|---|
| `ollama` not recognized | Restart the terminal; confirm Ollama is installed and running. |
| `/api/chat` refused | Start Ollama; check port 11434 locally or 11435 through the tunnel. |
| Model not found | Run `ollama list`; use the exact tag or pull it on the host. |
| Planner rejects remote IP | Expected; use the SSH forward and a loopback URL. |
| SSH login fails | Check VPN, host address, account, `sshd`, firewall scope, and host-key verification. |
| Tunnel works but API fails | Verify host Ollama is listening at `127.0.0.1:11434` and that the port mapping is not reversed. |
| Updater refuses to run | It requires clean `main`; preserve local edits/untracked files and retry. It never resets or deletes local files. |
| Fast-forward fails | Local and remote histories diverged; inspect and preserve local work rather than force-resetting. |
| Planner returns `UNKNOWN` | Check the API smoke test, model tag, Python interpreter, workspace path, and structured error. |

## 7. Bug-report evidence

Include OS/version, `python --version`, `git --version`, `ollama --version`, model tag, full `git rev-parse HEAD`, exact command with private paths redacted, Planner status/error and (when applicable) memory-bridge summary. Never send API keys, SSH private keys, passwords, VPN credentials, private conversation archives, or unredacted ledgers.

## 8. خلاصهٔ فارسی

**نصب:** Git، Python 3.13 و Ollama را نصب کنید؛ مخزن را clone کنید؛ محیط مجازی بسازید؛ مدل را با `ollama pull qwen2.5:7b` بگیرید؛ API محلی را تست کنید؛ سپس Planner را ابتدا بدون `--execute` اجرا کنید. راهنمای دقیق ویندوز در [Windows Local Qwen Setup](./WINDOWS_LOCAL_QWEN_SETUP_2026-12-26.md) است.

**به‌روزرسانی:** در ویندوز از ریشهٔ مخزن دستور ` .\UPDATE_ARIO.cmd` را اجرا کنید. در Linux/macOS، در شاخهٔ پاک `main` از `git fetch --prune origin` و `git pull --ff-only origin main` استفاده کنید. ابزار به‌روزرسانی فقط کد و مستندات Git را جلو می‌برد؛ Python، Ollama و وزن مدل را عوض نمی‌کند. تغییرات محلی را پاک نمی‌کند و در صورت وجود آن‌ها متوقف می‌شود.

**اتصال امن به مدلِ رایانهٔ دیگر:** Ollama را روی `127.0.0.1:11434` نگه دارید. روی کلاینت، پس از اتصال VPN و SSH، تونل زیر را اجرا کنید:

```powershell
ssh -N -L 11435:127.0.0.1:11434 <windows-user>@<HOST_VPN_IP>
```

در Planner از `http://127.0.0.1:11435` استفاده کنید. این کار فقط اتصال به API مدل را تونل می‌کند؛ سرویس Ario یا حافظهٔ مشترک ایجاد نمی‌کند.

---

## Official references

- [Ollama quickstart](https://docs.ollama.com/quickstart)
- [Ollama network configuration FAQ](https://docs.ollama.com/faq)
- [Microsoft OpenSSH on Windows](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh_install_firstuse)
- [Microsoft Windows OpenSSH key-based authentication](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh_keymanagement)
- [Detailed Windows local Qwen walkthrough](./WINDOWS_LOCAL_QWEN_SETUP_2026-12-26.md)
- [Ario local Ollama Planner contract](../implementation/ARIO_LOCAL_OLLAMA_PLANNER_V1.md)
