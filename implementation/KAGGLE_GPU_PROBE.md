# Ario Kaggle GPU Probe

**Status:** RESEARCH_ONLY · PROBE_ONLY · NO_MODEL_DOWNLOAD · NO_PRODUCTION · NO_GITHUB_ISSUE_WRITE

## Purpose

This is a small, private Kaggle Kernel used only to test the remote execution path:

`GitHub Actions (CPU orchestration) → Kaggle Kernel (GPU probe) → Kaggle output API → GitHub Actions`

The probe does **not** download or load Qwen, llama.cpp, CUDA libraries, or any model weights. It only reports whether `nvidia-smi` can see an NVIDIA GPU and records its name, total VRAM, driver version, basic runtime details, and RAM. The kernel has internet access disabled.

The GitHub-hosted runner is only the controller. The GPU workload runs in Kaggle, not on the owner's PC and not on a GitHub-hosted GPU runner.

## One-time account setup

1. Sign in to Kaggle and open [Kaggle API settings](https://www.kaggle.com/settings/api).
2. Generate an API token. Do not paste the token into a chat, issue, source file, or commit.
3. In the Ario repository, open **Settings → Secrets and variables → Actions → New repository secret**.
4. Create the secret named exactly `KAGGLE_API_TOKEN` and paste the token value there.

The official Kaggle CLI supports `KAGGLE_API_TOKEN` as a non-interactive authentication source. The workflow passes it only to the Kaggle CLI steps; the probe process never receives it.

## Run after this workflow is merged into the default branch

1. Open **Actions → Ario Kaggle GPU Probe (no model) → Run workflow**.
2. For `kaggle_kernel_id`, enter `YOUR_KAGGLE_USERNAME/ario-gpu-probe-smoke`. Use your Kaggle username, not your GitHub username.
3. Start the workflow and inspect its summary and logs.

The workflow creates or updates a **private** Kaggle Kernel with the dedicated slug `ario-gpu-probe-smoke`. Do not use that slug if it already belongs to a different kernel you need to preserve.

## Expected outcomes

- `GPU_VISIBLE`: Kaggle completed the kernel and the output artifact confirms one or more NVIDIA devices.
- `HOLD_NO_GPU`: Kaggle ran the code but `nvidia-smi` did not report a usable NVIDIA GPU. This is not a successful GPU handshake.
- A push, status, timeout, or output-download error: the GitHub↔Kaggle orchestration path remains unverified.

GPU availability and quota are account- and capacity-dependent. This workflow makes no billing change and does not guarantee that Kaggle will assign a GPU.

## Safety boundaries

- The Kaggle Kernel is private.
- GPU is requested; internet access is disabled.
- No model or large file is downloaded.
- No GitHub token is sent to Kaggle.
- No GitHub issue or PR comment is created.
- No repository files are modified by the Kaggle process.
- No merge, production, identity, trust, or consciousness claim follows from a successful probe.
