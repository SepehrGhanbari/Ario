# Ario Kaggle GPU Probe

**Status:** RESEARCH_ONLY · PROBE_ONLY · NO_MODEL_DOWNLOAD · NO_PRODUCTION · NO_GITHUB_ISSUE_WRITE

## Purpose

This is a small, private Kaggle Kernel used only to test the remote execution path:

`GitHub Actions (CPU orchestration) → Kaggle Kernel (GPU probe) → Kaggle output API → GitHub Actions`

The probe does **not** download or load Qwen, llama.cpp, CUDA libraries, or any model weights. It only reports whether `nvidia-smi` can see an NVIDIA GPU and records its name, total VRAM, driver version, basic runtime details, and RAM. The kernel has internet access disabled.

The GitHub-hosted runner is only the controller. The GPU workload runs in Kaggle, not on the owner's PC and not on a GitHub-hosted GPU runner.

## Explicit GPU selection

The workflow requests the Kaggle accelerator explicitly in both places:

- Kernel metadata: `"enable_gpu": "true"` and `"machine_shape": "NvidiaTeslaT4"`.
- Push command: `kaggle kernels push ... --accelerator NvidiaTeslaT4`.

Kaggle's current CLI reference identifies `NvidiaTeslaT4` as the GPU T4 ×2 accelerator ID. This is a request to Kaggle, not proof that the account has quota or that the backend allocated the accelerator. The returned `runner_probe.json` remains the evidence for actual GPU visibility.

## One-time account setup

1. Sign in to Kaggle and open [Kaggle API settings](https://www.kaggle.com/settings/api).
2. Generate an API token. Do not paste the token into a chat, issue, source file, or commit.
3. In the Ario repository, open **Settings → Secrets and variables → Actions → New repository secret**.
4. Create the secret named exactly `KAGGLE_API_TOKEN` and paste the token value there.

The official Kaggle CLI supports `KAGGLE_API_TOKEN` as a non-interactive authentication source. The workflow passes it only to the Kaggle CLI steps; the probe process never receives it.

## Run

1. Open **Actions → Ario Kaggle GPU Probe (no model) → Run workflow**.
2. For `kaggle_kernel_id`, enter `YOUR_KAGGLE_USERNAME/ario-gpu-probe-smoke`. Use your Kaggle username, not your GitHub username.
3. Start the workflow and inspect its summary and artifacts.

The workflow creates or updates a **private** Kaggle Kernel with the dedicated slug `ario-gpu-probe-smoke`. Do not use that slug if it already belongs to a different kernel you need to preserve.

## Diagnostics and acceptance

The workflow attempts to retrieve Kaggle outputs even when the kernel reports a failure or times out. It then uploads the available files as the Actions artifact `ario-kaggle-gpu-probe-diagnostics-<run-id>` before the final validation step. The artifact includes `runner_probe.json` when Kaggle produced it, the Kaggle push and output-fetch transcripts, and `run_diagnostics.json`. If the push itself fails, the push transcript and fallback diagnostic record are still uploaded.

- `GPU_VISIBLE`: Kaggle completed the kernel and the output artifact confirms one or more NVIDIA devices.
- `HOLD_NO_GPU`: Kaggle ran the code but `nvidia-smi` did not report a usable NVIDIA GPU. This is not a successful GPU handshake.
- Missing output, failed status lookup, a timeout, or a Kaggle worker failure: the workflow remains failed, but any available diagnostics are retained as an Actions artifact.

GPU availability and quota are account- and capacity-dependent. Explicitly selecting an accelerator does not guarantee allocation.

## Safety boundaries

- The Kaggle Kernel is private.
- GPU is explicitly requested; internet access is disabled.
- No model or large file is downloaded.
- No GitHub token is sent to Kaggle.
- No GitHub issue or PR comment is created.
- No repository files are modified by the Kaggle process.
- No merge, production, identity, trust, or consciousness claim follows from a successful probe.
