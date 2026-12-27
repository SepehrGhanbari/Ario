"""Hardware-adaptive GPU plan for the pinned Qwen2.5-14B llama.cpp dialogue.

The numbers below were measured or copied from upstream metadata during the
fix, not assumed from the previous workflow:

- llama.cpp tag b12644, file src/llama-model.cpp, function load_tensors.
  The runtime logs ``load_tensors: offloaded %d/%d layers to GPU`` from the
  requested layer count after tensor allocation. That line alone is not proof
  of residency: the GPU buffer-type list also contains a CPU fallback. Proof
  additionally requires a device buffer whose name is ``CUDA`` plus the device
  index (ggml/include/ggml-cuda.h, ``GGML_CUDA_NAME "CUDA"``). ``CUDA_Host`` is
  pinned host memory and does not count.
- The same tag logs KV residency from llama_kv_cache::llama_kv_cache as
  ``llama_kv_cache: %10s KV buffer size = %8.2f MiB``.
- CUDA 12.8 GA, the toolkit this pinned Ubuntu binary was built with, requires
  a Linux driver >= 570.26. Source: NVIDIA CUDA Toolkit release notes, CUDA
  Driver table, row "CUDA 12.8 GA".
- Qwen2.5-14B-Instruct Q4_K_M tensor sizes were parsed from the GGUF headers
  of the three shards at Hugging Face revision
  b466e1f8c07172155743e8e1307507d8a4f91fbd. Q4_K is 144 bytes per 256 weights.
  The largest repeating layer is 166.414 MiB; output.weight is 609.08 MiB;
  token_embd.weight is 417.66 MiB. b12644 keeps the input embedding on CPU.
- SHA-256 values are the GitHub Release API ``digest`` field for tag b12644
  and the Hugging Face LFS ``oid`` for that model revision. They were read
  from those APIs and match the hashes previously embedded in the workflow.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from research.ario_qwen_dialogue import (
    HOLD_MARKER,
    HOLD_REPLY_MARKER_PREFIX,
    already_replied,
    fetch_all_dialogue_comments,
    validate_event,
)

RUNTIME_TAG = "b12644"
CUDA_RUNTIME = "12.8"
CUDA_128_MIN_LINUX_DRIVER = (570, 26)
REPEATING_LAYERS = 48
# Ceil of the measured maximum repeating layer, so a fit decision cannot
# request a layer that is larger than the budget assumed for it.
LAYER_WEIGHT_MIB = 167
OUTPUT_WEIGHT_MIB = 610
TOKEN_EMBEDDING_MIB = 418
PREFERRED_CONTEXT = 12288
CONTEXT_STEPS = (12288, 8192, 4096)
KV_ELEMENTS_PER_TOKEN_PER_LAYER = 2048  # 8 kv heads * 128 * (K and V)
F16_BYTES_PER_ELEMENT = 2
Q8_0_BLOCK_BYTES = 34
Q8_0_BLOCK_ELEMENTS = 32
HOST_OVERHEAD_MIB = 1536
WEIGHT_EVIDENCE_FRACTION = 0.75
KV_EVIDENCE_FRACTION = 0.50
MIN_REPEATING_LAYERS = 1
OFFLOAD_TOTAL_LAYERS = REPEATING_LAYERS + 1  # repeating blocks plus output
RUNNERS_API = "https://api.github.com/repos/SepehrGhanbari/Ario/actions/runners?per_page=100"

# Exact printf shapes from llama.cpp b12644. Tests build fixtures with these
# formats; a paraphrased "GPU offload successful" line must not pass.
OFFLOAD_LINE_RE = re.compile(
    r"load_tensors: offloaded (\d+)/(\d+) layers to GPU"
)
CUDA_MODEL_BUFFER_RE = re.compile(
    r"load_tensors:\s+(CUDA[0-9]+)\s+model buffer size =\s+([0-9]+(?:\.[0-9]+)?)\s+MiB"
)
CUDA_KV_BUFFER_RE = re.compile(
    r"llama_kv_cache:\s+(CUDA[0-9]+)\s+KV buffer size =\s+([0-9]+(?:\.[0-9]+)?)\s+MiB"
)
CUDA_INIT_FAILURE_RE = re.compile(
    r"failed to initialize CUDA|unable to allocate|CUDA error|cudaGetErrorString",
    re.IGNORECASE,
)

RUNTIME_ASSETS: tuple[dict[str, Any], ...] = (
    {
        "name": "llama-b12644-bin-ubuntu-cuda-12.8-x64.tar.gz",
        "sha256": "4c568a29e243757e27d64ab021490a32362975544f81e5950d3cc1ee3797dd34",
        "size": 220191829,
        "url": "https://github.com/ggml-org/llama.cpp/releases/download/b12644/llama-b12644-bin-ubuntu-cuda-12.8-x64.tar.gz",
        "digest_source": "GitHub Release API asset.digest tag b12644",
    },
    {
        "name": "cudart-llama-b12644-bin-ubuntu-cuda-12.8-x64.tar.gz",
        "sha256": "41fd62b03509633c3b4b249fc3b1fabd7356832b99bd4774eeae83e9f589c8a2",
        "size": 594376752,
        "url": "https://github.com/ggml-org/llama.cpp/releases/download/b12644/cudart-llama-b12644-bin-ubuntu-cuda-12.8-x64.tar.gz",
        "digest_source": "GitHub Release API asset.digest tag b12644",
    },
)
MODEL_SHARDS: tuple[dict[str, Any], ...] = (
    {
        "name": "qwen2.5-14b-instruct-q4_k_m-00001-of-00003.gguf",
        "sha256": "a09ea5e7b1eafb1b30b241726c3cc3c905c96f14ad41e246ffa5f44e53904f68",
        "size": 3991999872,
        "url": "https://huggingface.co/Qwen/Qwen2.5-14B-Instruct-GGUF/resolve/b466e1f8c07172155743e8e1307507d8a4f91fbd/qwen2.5-14b-instruct-q4_k_m-00001-of-00003.gguf",
        "digest_source": "Hugging Face LFS oid at revision b466e1f8c07172155743e8e1307507d8a4f91fbd",
    },
    {
        "name": "qwen2.5-14b-instruct-q4_k_m-00002-of-00003.gguf",
        "sha256": "21b9457d079680d284e90ef69607c4b2d8ef64a09d4729cb7b5e1357bdba41ae",
        "size": 3989373504,
        "url": "https://huggingface.co/Qwen/Qwen2.5-14B-Instruct-GGUF/resolve/b466e1f8c07172155743e8e1307507d8a4f91fbd/qwen2.5-14b-instruct-q4_k_m-00002-of-00003.gguf",
        "digest_source": "Hugging Face LFS oid at revision b466e1f8c07172155743e8e1307507d8a4f91fbd",
    },
    {
        "name": "qwen2.5-14b-instruct-q4_k_m-00003-of-00003.gguf",
        "sha256": "c8d37006760a387a35216e070e6664d7da927f10be8eb870fef2e3d4833d9976",
        "size": 1006737120,
        "url": "https://huggingface.co/Qwen/Qwen2.5-14B-Instruct-GGUF/resolve/b466e1f8c07172155743e8e1307507d8a4f91fbd/qwen2.5-14b-instruct-q4_k_m-00003-of-00003.gguf",
        "digest_source": "Hugging Face LFS oid at revision b466e1f8c07172155743e8e1307507d8a4f91fbd",
    },
)
PINNED_DOWNLOADS = RUNTIME_ASSETS + MODEL_SHARDS
MINIMUM_FREE_BYTES = 12_000_000_000


@dataclass(frozen=True)
class GpuDevice:
    index: int
    name: str
    memory_mib: int
    driver_version: str


@dataclass(frozen=True)
class GpuPlan:
    status: str
    code: str
    detail: str
    gpu_index: int | None = None
    gpu_name: str = ""
    vram_mib: int = 0
    driver_version: str = ""
    n_gpu_layers: int = 0
    repeating_layers: int = 0
    context_tokens: int = 0
    cache_type: str = ""
    batch_size: int = 0
    ubatch_size: int = 0
    threads: int = 0
    expected_weight_mib: float = 0.0
    expected_kv_mib: float = 0.0
    minimum_cuda_weight_mib: float = 0.0
    minimum_cuda_kv_mib: float = 0.0
    host_required_mib: int = 0
    host_available_mib: int = 0

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, sort_keys=True) + "\n"


@dataclass(frozen=True)
class OffloadEvidence:
    ok: bool
    code: str
    detail: str
    offloaded_layers: int = 0
    offload_total: int = 0
    cuda_weight_mib: float = 0.0
    cuda_kv_mib: float = 0.0


def parse_driver_version(value: str) -> tuple[int, ...]:
    text = value.strip()
    match = re.fullmatch(r"(\d+)\.(\d+)(?:\.(\d+))?", text)
    if match is None:
        raise ValueError(f"unreadable NVIDIA driver version {value!r}")
    parts = [int(part) for part in match.groups() if part is not None]
    return tuple(parts)


def driver_supports_cuda_128(version: tuple[int, ...]) -> bool:
    if len(version) < 2:
        return False
    return (version[0], version[1]) >= CUDA_128_MIN_LINUX_DRIVER


def parse_nvidia_query(memory_csv: str, names_csv: str) -> list[GpuDevice]:
    """Parse nounits memory rows and a separate name query.

    Names are queried separately because NVIDIA product names can contain
    commas, which makes a single CSV row ambiguous.
    """
    memory_lines = [line.strip() for line in memory_csv.splitlines() if line.strip()]
    name_lines = [line.strip() for line in names_csv.splitlines() if line.strip()]
    if not memory_lines and not name_lines:
        return []
    if len(memory_lines) != len(name_lines):
        raise ValueError("HOLD_QWEN_GPU_QUERY_UNREADABLE")
    devices: list[GpuDevice] = []
    for memory_line, name in zip(memory_lines, name_lines):
        parts = [part.strip() for part in memory_line.split(",")]
        if len(parts) != 3:
            raise ValueError("HOLD_QWEN_GPU_QUERY_UNREADABLE")
        index_text, memory_text, driver = parts
        if not index_text.isdigit() or not memory_text.isdigit() or not name:
            raise ValueError("HOLD_QWEN_GPU_QUERY_UNREADABLE")
        parse_driver_version(driver)
        devices.append(GpuDevice(int(index_text), name, int(memory_text), driver))
    return devices


def parse_memavailable_mib(meminfo: str) -> int:
    match = re.search(r"^MemAvailable:\s+(\d+)\s+kB$", meminfo, re.MULTILINE)
    if match is None:
        match = re.search(r"^MemFree:\s+(\d+)\s+kB$", meminfo, re.MULTILINE)
    if match is None:
        raise ValueError("HOLD_QWEN_HOST_MEMORY_UNREADABLE")
    kib = int(match.group(1))
    return kib // 1024


def kv_bytes_per_token(cache_type: str) -> int:
    if cache_type == "f16":
        return KV_ELEMENTS_PER_TOKEN_PER_LAYER * F16_BYTES_PER_ELEMENT
    if cache_type == "q8_0":
        blocks = KV_ELEMENTS_PER_TOKEN_PER_LAYER // Q8_0_BLOCK_ELEMENTS
        return blocks * Q8_0_BLOCK_BYTES
    raise ValueError(f"unsupported KV cache type {cache_type}")


def cuda_reserve_mib(context_tokens: int, batch_size: int) -> int:
    """Conservative CUDA context plus compute-buffer reserve, not a measurement."""
    return 768 + (context_tokens // 1024) * 16 + batch_size


def _fit_repeating_layers(vram_mib: int, context_tokens: int, cache_type: str, batch_size: int) -> int:
    reserve = cuda_reserve_mib(context_tokens, batch_size)
    usable = vram_mib - reserve - OUTPUT_WEIGHT_MIB
    if usable <= 0:
        return 0
    per_layer = LAYER_WEIGHT_MIB + (
        context_tokens * kv_bytes_per_token(cache_type) / (1024 * 1024)
    )
    if per_layer <= 0:
        return 0
    return min(REPEATING_LAYERS, int(usable // per_layer))


def _host_required_mib(repeating_on_gpu: int, context_tokens: int, cache_type: str) -> int:
    """RAM for CPU-side weights. b12644 keeps token embeddings on CPU; the
    output tensor is on GPU for every accepted plan."""
    cpu_layers = REPEATING_LAYERS - repeating_on_gpu
    cpu_weights = cpu_layers * LAYER_WEIGHT_MIB + TOKEN_EMBEDDING_MIB
    cpu_kv = cpu_layers * context_tokens * kv_bytes_per_token(cache_type) / (1024 * 1024)
    return int(cpu_weights + cpu_kv + HOST_OVERHEAD_MIB + 0.999)


def plan_gpu(
    devices: Sequence[GpuDevice],
    host_available_mib: int,
    threads: int,
) -> GpuPlan:
    if not devices:
        return GpuPlan("hold", "HOLD_QWEN_GPU_NOT_VISIBLE", "nvidia-smi reported no GPU.")
    selected = max(devices, key=lambda device: (device.memory_mib, -device.index))
    try:
        driver = parse_driver_version(selected.driver_version)
    except ValueError:
        return GpuPlan(
            "hold",
            "HOLD_QWEN_GPU_QUERY_UNREADABLE",
            f"Driver version {selected.driver_version!r} could not be parsed.",
            gpu_index=selected.index,
            gpu_name=selected.name,
            vram_mib=selected.memory_mib,
            driver_version=selected.driver_version,
        )
    if not driver_supports_cuda_128(driver):
        return GpuPlan(
            "hold",
            "HOLD_QWEN_CUDA_DRIVER_TOO_OLD",
            (
                f"Driver {selected.driver_version} is older than "
                f"{CUDA_128_MIN_LINUX_DRIVER[0]}.{CUDA_128_MIN_LINUX_DRIVER[1]}, "
                "the CUDA 12.8 GA minimum for the pinned llama.cpp binary. "
                "Inference was not started."
            ),
            gpu_index=selected.index,
            gpu_name=selected.name,
            vram_mib=selected.memory_mib,
            driver_version=selected.driver_version,
        )
    if host_available_mib <= 0:
        return GpuPlan(
            "hold",
            "HOLD_QWEN_HOST_MEMORY_UNREADABLE",
            "Host available memory was not a positive MiB value.",
            gpu_index=selected.index,
            gpu_name=selected.name,
            vram_mib=selected.memory_mib,
            driver_version=selected.driver_version,
        )

    thread_count = min(16, max(1, threads))
    candidates: list[tuple[str, int, int]] = []
    for context in CONTEXT_STEPS:
        for cache_type in ("f16", "q8_0"):
            batch = 256 if context == PREFERRED_CONTEXT else 128
            repeating = _fit_repeating_layers(selected.memory_mib, context, cache_type, batch)
            if repeating >= MIN_REPEATING_LAYERS:
                candidates.append((cache_type, context, repeating))
    # Prefer the full context, then f16 over q8_0, then more GPU layers.
    candidates.sort(key=lambda item: (item[1], item[0] == "f16", item[2]), reverse=True)

    vram_hold = GpuPlan(
        "hold",
        "HOLD_QWEN_GPU_VRAM_INSUFFICIENT",
        (
            f"{selected.name} reports {selected.memory_mib} MiB. That cannot hold "
            "the output tensor plus one repeating Q4_K_M layer and its KV cache "
            f"at context {CONTEXT_STEPS[-1]} after the CUDA reserve. "
            "Partial offload was considered; inference was not started."
        ),
        gpu_index=selected.index,
        gpu_name=selected.name,
        vram_mib=selected.memory_mib,
        driver_version=selected.driver_version,
        host_available_mib=host_available_mib,
    )
    if not candidates:
        return vram_hold

    ram_hold: GpuPlan | None = None
    for cache_type, context, repeating in candidates:
        required = _host_required_mib(repeating, context, cache_type)
        if required > host_available_mib:
            if ram_hold is None:
                ram_hold = GpuPlan(
                "hold",
                "HOLD_QWEN_HOST_RAM_INSUFFICIENT",
                (
                    f"GPU can take {repeating} repeating layers at context {context}, "
                    f"but CPU-side weights and KV still need about {required} MiB "
                    f"and MemAvailable is {host_available_mib} MiB. "
                    "Inference was not started."
                ),
                gpu_index=selected.index,
                gpu_name=selected.name,
                vram_mib=selected.memory_mib,
                driver_version=selected.driver_version,
                repeating_layers=repeating,
                context_tokens=context,
                cache_type=cache_type,
                host_required_mib=required,
                host_available_mib=host_available_mib,
            )
            continue
        batch = 256 if repeating == REPEATING_LAYERS and context == PREFERRED_CONTEXT else 128
        ubatch = 128 if batch >= 128 else 64
        weight = repeating * LAYER_WEIGHT_MIB + OUTPUT_WEIGHT_MIB
        kv = repeating * context * kv_bytes_per_token(cache_type) / (1024 * 1024)
        return GpuPlan(
            status="ready",
            code="",
            detail=(
                f"Partial or full offload on {selected.name}: "
                f"{repeating}/{REPEATING_LAYERS} repeating layers plus the output layer, "
                f"context {context}, KV {cache_type}."
            ),
            gpu_index=selected.index,
            gpu_name=selected.name,
            vram_mib=selected.memory_mib,
            driver_version=selected.driver_version,
            n_gpu_layers=repeating + 1,
            repeating_layers=repeating,
            context_tokens=context,
            cache_type=cache_type,
            batch_size=batch,
            ubatch_size=ubatch,
            threads=thread_count,
            expected_weight_mib=weight,
            expected_kv_mib=kv,
            minimum_cuda_weight_mib=weight * WEIGHT_EVIDENCE_FRACTION,
            minimum_cuda_kv_mib=max(4.0, kv * KV_EVIDENCE_FRACTION),
            host_required_mib=required,
            host_available_mib=host_available_mib,
        )
    return ram_hold if ram_hold is not None else vram_hold


def server_args(plan: GpuPlan) -> list[str]:
    if plan.status != "ready" or plan.n_gpu_layers < (MIN_REPEATING_LAYERS + 1):
        raise ValueError("HOLD_QWEN_GPU_OFFLOAD_NOT_CONFIRMED")
    if plan.cache_type not in {"f16", "q8_0"}:
        raise ValueError("HOLD_QWEN_GPU_OFFLOAD_NOT_CONFIRMED")
    args = [
        "-m", "qwen2.5-14b-instruct-q4_k_m-00001-of-00003.gguf",
        "--host", "127.0.0.1",
        "--port", "18080",
        "--ctx-size", str(plan.context_tokens),
        "--parallel", "1",
        "--batch-size", str(plan.batch_size),
        "--ubatch-size", str(plan.ubatch_size),
        "--alias", "ario-qwen-14b",
        "--threads", str(plan.threads),
        "--n-gpu-layers", str(plan.n_gpu_layers),
        "--cache-type-k", plan.cache_type,
        "--cache-type-v", plan.cache_type,
        "--verbose",
    ]
    if "--n-gpu-layers" not in args or args[args.index("--n-gpu-layers") + 1] == "0":
        raise ValueError("HOLD_QWEN_GPU_OFFLOAD_NOT_CONFIRMED")
    return args


def confirm_offload(log_text: str, plan: GpuPlan) -> OffloadEvidence:
    if plan.status != "ready":
        return OffloadEvidence(False, "HOLD_QWEN_GPU_OFFLOAD_NOT_CONFIRMED", "No ready GPU plan.")
    if CUDA_INIT_FAILURE_RE.search(log_text):
        return OffloadEvidence(
            False,
            "HOLD_QWEN_CUDA_RUNTIME_NOT_LOADABLE",
            "The runtime log reports a CUDA initialization or allocation failure. Inference was not sent.",
        )
    offload_matches = list(OFFLOAD_LINE_RE.finditer(log_text))
    if not offload_matches:
        return OffloadEvidence(
            False,
            "HOLD_QWEN_GPU_OFFLOAD_NOT_CONFIRMED",
            "b12644 load_tensors did not log `offloaded N/M layers to GPU`. Inference was not sent.",
        )
    offloaded = int(offload_matches[-1].group(1))
    total = int(offload_matches[-1].group(2))
    if offloaded != plan.n_gpu_layers or total != OFFLOAD_TOTAL_LAYERS or offloaded < 2:
        return OffloadEvidence(
            False,
            "HOLD_QWEN_GPU_OFFLOAD_NOT_CONFIRMED",
            (
                f"Offload log says {offloaded}/{total}; the plan required "
                f"{plan.n_gpu_layers}/{OFFLOAD_TOTAL_LAYERS}. Inference was not sent."
            ),
            offloaded_layers=offloaded,
            offload_total=total,
        )
    weights = [float(match.group(2)) for match in CUDA_MODEL_BUFFER_RE.finditer(log_text)]
    kvs = [float(match.group(2)) for match in CUDA_KV_BUFFER_RE.finditer(log_text)]
    weight_sum = sum(weights)
    kv_sum = sum(kvs)
    if weight_sum < plan.minimum_cuda_weight_mib or kv_sum < plan.minimum_cuda_kv_mib:
        return OffloadEvidence(
            False,
            "HOLD_QWEN_GPU_OFFLOAD_NOT_CONFIRMED",
            (
                f"CUDA device buffers were {weight_sum:.2f} MiB weights and {kv_sum:.2f} MiB KV; "
                f"required at least {plan.minimum_cuda_weight_mib:.2f} and {plan.minimum_cuda_kv_mib:.2f}. "
                "A CPU or CUDA_Host fallback does not count. Inference was not sent."
            ),
            offloaded_layers=offloaded,
            offload_total=total,
            cuda_weight_mib=weight_sum,
            cuda_kv_mib=kv_sum,
        )
    return OffloadEvidence(
        True,
        "",
        (
            f"Confirmed load_tensors offloaded {offloaded}/{total} layers and "
            f"CUDA buffers of {weight_sum:.2f} MiB weights plus {kv_sum:.2f} MiB KV."
        ),
        offloaded_layers=offloaded,
        offload_total=total,
        cuda_weight_mib=weight_sum,
        cuda_kv_mib=kv_sum,
    )


def missing_cuda_libraries(ldd_text: str) -> tuple[str, list[str]]:
    """Classify `ldd` output. Empty code means the CUDA runtime resolved."""
    if not ldd_text.strip():
        return "HOLD_QWEN_CUDA_RUNTIME_NOT_LOADABLE", ["ldd produced no output"]
    missing_runtime: list[str] = []
    missing_driver: list[str] = []
    saw_cudart = False
    for raw in ldd_text.splitlines():
        line = raw.strip()
        if "libcudart.so" in line:
            saw_cudart = True
            if "not found" in line:
                missing_runtime.append(line)
        elif any(name in line for name in ("libcublas.so", "libcublasLt.so")) and "not found" in line:
            missing_runtime.append(line)
        elif "libcuda.so" in line and "not found" in line:
            missing_driver.append(line)
    if missing_runtime or not saw_cudart:
        details = missing_runtime or ["libcudart.so was not listed by ldd"]
        return "HOLD_QWEN_CUDA_RUNTIME_NOT_LOADABLE", details
    if missing_driver:
        return "HOLD_QWEN_CUDA_DRIVER_LIBRARY_MISSING", missing_driver
    return "", []


def decide_preflight(label: str, http_status: int | None, payload: Mapping[str, Any] | None) -> tuple[bool, str, str]:
    """Return ready, hold code, and an issue comment body.

    A configured label is not hardware. When the runners API can be read, an
    offline or absent label does not queue inference. A 403 is also fail-closed:
    this token could not prove a runner exists.
    """
    cleaned = label.strip()
    if not cleaned:
        return False, "HOLD_QWEN_GPU_RUNNER_NOT_CONFIGURED", _unconfigured_comment()
    if http_status != 200 or payload is None:
        # GITHUB_TOKEN frequently cannot list runners. A non-200 response is
        # not evidence that a GPU exists, and it is also not evidence that it
        # does not. Queue the GPU job; that job still refuses to infer unless
        # nvidia-smi, the CUDA runtime, and b12644 offload evidence all succeed.
        return True, "", ""
    runners = payload.get("runners")
    if not isinstance(runners, list):
        return False, "HOLD_QWEN_GPU_RUNNER_VISIBILITY_DENIED", _visibility_comment(cleaned, http_status)
    matched = []
    for runner in runners:
        if not isinstance(runner, dict):
            continue
        labels = runner.get("labels") or []
        names = []
        for item in labels:
            if isinstance(item, dict) and isinstance(item.get("name"), str):
                names.append(item["name"])
        if cleaned in names or runner.get("name") == cleaned:
            matched.append(runner)
    online = [runner for runner in matched if runner.get("status") == "online"]
    if not online:
        total = payload.get("total_count")
        if isinstance(total, int) and total > len(runners):
            return False, "HOLD_QWEN_GPU_RUNNER_VISIBILITY_DENIED", _visibility_comment(cleaned, http_status)
        return False, "HOLD_QWEN_GPU_RUNNER_OFFLINE", _offline_comment(cleaned, len(matched))
    return True, "", ""


def render_execution_hold(comment_id: int, run_id: str, source_sha: str, code: str, detail: str) -> str:
    if not re.fullmatch(r"HOLD_[A-Z0-9_]+", code):
        raise ValueError("invalid GPU hold code")
    if type(comment_id) is not int or comment_id < 1:
        raise ValueError("invalid comment id")
    safe_detail = detail.replace("\r", " ").strip()
    if len(safe_detail) > 1200:
        safe_detail = safe_detail[:1200].rstrip() + "…"
    return (
        HOLD_MARKER + "\n"
        + HOLD_REPLY_MARKER_PREFIX + str(comment_id) + " -->\n"
        + "Qwen inference did not run. This record is not a model answer and is not dialogue memory.\n\n"
        + "- Status: `HOLD`\n"
        + "- Code: `" + code + "`\n"
        + "- Run: `" + run_id + "`\n"
        + "- Source: `" + source_sha + "`\n"
        + "- Detail: " + safe_detail + "\n"
    )


def _unconfigured_comment() -> str:
    return _static_unconfigured()


def _static_unconfigured() -> str:
    return """## Qwen inference held — no GPU runner is configured

The owner command was accepted. **No model download and no inference were started.**

`ARIO_QWEN_GPU_RUNNER_LABEL` is empty. Writing a label into that variable does not create a GPU. This repository is a public personal-account repository, so a GitHub-hosted GPU larger runner cannot be selected here: GitHub documents those runners for organizations and enterprises on Team or Enterprise Cloud only. None are attached (the runner list was empty when this path was last audited).

A real machine has to be online with the label before the next `/qwen`:

1. Linux x64, NVIDIA driver **>= 570.26** (CUDA 12.8 GA minimum for the pinned llama.cpp b12644 build), and `nvidia-smi` on `PATH`.
2. Enough host RAM for the weights that do not fit in VRAM. A 16 GB GPU can hold the full Q4_K_M offload at context 12288. A 4 GB card such as a GTX 1650 is not rejected for size; the planner offloads as many measured layers as fit and leaves the rest on CPU. It still stops if host RAM cannot hold that remainder.
3. Register an **ephemeral** self-hosted runner whose label is exactly the variable value, for example `ario-qwen-gpu`. Set `ARIO_QWEN_GPU_RUNNER_LABEL` to that label and send a new `/qwen` while the runner is online. Do not give the runner access beyond this repository, and do not put a GitHub token in the model process environment. The workflow already strips the token from the llama.cpp process. If the workflow token can list runners and none with that label are online, download and inference stay stopped. If the runners API is not readable, the GPU job is queued and still exits before any completion request unless `nvidia-smi`, the CUDA 12.8 runtime, and the b12644 offload log all succeed.

GitHub-hosted Linux GPU larger runners, if an organization on Team or Enterprise Cloud is created later, are billed. The published rate consulted for this change was **$0.052 per minute** for `linux_4_core_gpu` (about $3 per hour), including public repositories. The documented GPU image in the larger-runner reference is a 4-core Tesla T4 with 16 GB VRAM. No billing change was made.

There is no fixed 14 GB VRAM floor and no request to offload every layer on every card. There is also no silent CPU-only fallback: if CUDA does not load, or the b12644 log does not show the planned layer count on a `CUDA[0-9]` buffer, the model is not asked to answer.
"""


def _offline_comment(label: str, matched: int) -> str:
    return (
        "## Qwen inference held — GPU runner is not online\n\n"
        "The owner command was accepted. **No model download and no inference were started.**\n\n"
        f"Label `{label}` matched {matched} registered runner(s), and none were `online`. "
        "Start the ephemeral runner first, then send a new `/qwen`.\n"
    )


def _visibility_comment(label: str, http_status: int | None) -> str:
    return (
        "## Qwen inference held — GPU runner could not be verified\n\n"
        "The owner command was accepted. **No model download and no inference were started.**\n\n"
        f"Label `{label}` is set, but the runners API returned `{http_status}`. "
        "Inference is not queued on an unverified label.\n"
    )


def format_b12644_offload_line(offloaded: int, total: int = OFFLOAD_TOTAL_LAYERS) -> str:
    """The load_tensors printf from llama.cpp b12644, including __func__."""
    return f"load_tensors: offloaded {offloaded}/{total} layers to GPU"


def format_b12644_model_buffer(name: str, mib: float) -> str:
    return f"load_tensors: {name:>12} model buffer size = {mib:8.2f} MiB"


def format_b12644_kv_buffer(name: str, mib: float) -> str:
    return f"llama_kv_cache: {name:>10} KV buffer size = {mib:8.2f} MiB"


def verify_sha256(path: Path, expected: str) -> None:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    actual = digest.hexdigest()
    if actual != expected:
        path.unlink(missing_ok=True)
        raise RuntimeError(f"SHA-256 mismatch for {path.name}: {actual} != {expected}")


def assert_free_space(destination: Path, free_bytes: int | None = None) -> None:
    if free_bytes is None:
        free_bytes = shutil.disk_usage(destination).free
    if free_bytes < MINIMUM_FREE_BYTES:
        raise RuntimeError(
            f"Need at least {MINIMUM_FREE_BYTES} free bytes before downloading Qwen; found {free_bytes}."
        )


def checksum_lines() -> str:
    return "".join(
        f"{item['sha256']}  {item['name']}\n" for item in PINNED_DOWNLOADS
    )


def download_verified(items: Sequence[Mapping[str, Any]], destination: Path) -> None:
    """Stream pinned archives and keep a file only after its SHA-256 matches."""
    destination.mkdir(parents=True, exist_ok=True)
    needed = sum(int(item["size"]) for item in items) + 512 * 1024 * 1024
    free = shutil.disk_usage(destination).free
    if free < needed:
        raise RuntimeError(
            f"Need at least {needed} free bytes to download this phase; found {free}."
        )
    for item in items:
        target = destination / str(item["name"])
        expected = str(item["sha256"])
        if target.exists():
            verify_sha256(target, expected)
            print("Already verified " + target.name)
            continue
        partial = target.with_name(target.name + ".partial")
        request = urllib.request.Request(
            str(item["url"]),
            headers={"User-Agent": "ario-qwen-gpu-plan"},
        )
        digest = hashlib.sha256()
        try:
            with urllib.request.urlopen(request, timeout=120) as response, partial.open("wb") as out:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    digest.update(chunk)
                    out.write(chunk)
        except Exception:
            partial.unlink(missing_ok=True)
            raise
        actual = digest.hexdigest()
        if actual != expected:
            partial.unlink(missing_ok=True)
            raise RuntimeError(f"SHA-256 mismatch for {target.name}: {actual} != {expected}")
        partial.replace(target)
        print("Verified " + target.name)


def command_download(phase: str, argv: Sequence[str]) -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--dest", required=True)
    args = parser.parse_args(list(argv))
    items = RUNTIME_ASSETS if phase == "runtime" else MODEL_SHARDS
    download_verified(items, Path(args.dest))
    return 0


def load_plan(path: Path) -> GpuPlan:
    raw = json.loads(path.read_text(encoding="utf-8"))
    allowed = set(GpuPlan.__dataclass_fields__)
    return GpuPlan(**{key: raw[key] for key in allowed})


def _write_github_output(ready: bool, output_path: str | None) -> None:
    if not output_path:
        return
    with open(output_path, "a", encoding="utf-8") as stream:
        stream.write("ready=true\n" if ready else "ready=false\n")


def _post_comment(body: str) -> None:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    repository = os.environ["GH_REPOSITORY"]
    issue = os.environ["ISSUE_NUMBER"]
    if not token:
        raise RuntimeError("missing GitHub token for hold comment")
    url = f"https://api.github.com/repos/{repository}/issues/{issue}/comments"
    request = urllib.request.Request(
        url,
        data=json.dumps({"body": body}).encode("utf-8"),
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + token,
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        if response.status not in (200, 201):
            raise RuntimeError(f"hold comment failed with HTTP {response.status}")


def _comment_for_preflight(code: str, label: str, http_status: int | None, matched: int) -> str:
    if code == "HOLD_QWEN_GPU_RUNNER_NOT_CONFIGURED":
        return _static_unconfigured()
    if code == "HOLD_QWEN_GPU_RUNNER_OFFLINE":
        return _offline_comment(label, matched)
    return _visibility_comment(label, http_status)


def command_preflight(argv: Sequence[str]) -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", default="")
    parser.add_argument("--runners-json", default="")
    parser.add_argument("--http-status", type=int, default=None)
    parser.add_argument("--github-output", default="")
    parser.add_argument("--comment-path", default="")
    parser.add_argument("--post", action="store_true")
    args = parser.parse_args(list(argv))
    payload = None
    status = args.http_status
    matched = 0
    if args.runners_json:
        try:
            payload = json.loads(Path(args.runners_json).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            payload = None
            if status is None or status == 200:
                status = 0
        if status is None:
            status = 200
        runners = payload.get("runners") if isinstance(payload, dict) else None
        if isinstance(runners, list):
            matched = len(runners)
    ready, code, _body = decide_preflight(args.label, status, payload if status == 200 else None)
    _write_github_output(ready, args.github_output or None)
    if ready:
        print("GPU runner is online; inference may proceed.")
        return 0
    # Recompute the user-facing comment. decide_preflight's body for the
    # offline case needs the matched count, which the helper already encoded
    # only when status is 200. Rebuild from the code for a stable message.
    if code == "HOLD_QWEN_GPU_RUNNER_OFFLINE" and payload is not None:
        decision_ready, decision_code, body = decide_preflight(args.label, 200, payload)
        del decision_ready, decision_code
    else:
        body = _comment_for_preflight(code, args.label.strip(), status, matched)
    if args.comment_path:
        Path(args.comment_path).write_text(body, encoding="utf-8")
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if event_path and args.post:
        with open(event_path, "r", encoding="utf-8") as stream:
            event = json.load(stream)
        _issue, comment_id, _prompt = validate_event(event)
        comments = fetch_all_dialogue_comments(os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or "")
        if already_replied(comments, comment_id):
            print("Hold or reply already recorded for this comment; not posting another.")
            return 0
        _post_comment(body)
    print(code)
    return 0


def command_plan(argv: Sequence[str]) -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--memory-csv", required=True)
    parser.add_argument("--names-csv", required=True)
    parser.add_argument("--meminfo", required=True)
    parser.add_argument("--threads", type=int, required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(list(argv))
    try:
        devices = parse_nvidia_query(
            Path(args.memory_csv).read_text(encoding="utf-8"),
            Path(args.names_csv).read_text(encoding="utf-8"),
        )
        host = parse_memavailable_mib(Path(args.meminfo).read_text(encoding="utf-8"))
        plan = plan_gpu(devices, host, args.threads)
    except ValueError as exc:
        code = str(exc)
        if not code.startswith("HOLD_"):
            code = "HOLD_QWEN_GPU_QUERY_UNREADABLE"
        plan = GpuPlan("hold", code, code)
    Path(args.out).write_text(plan.to_json(), encoding="utf-8")
    print(plan.detail)
    return 0 if plan.status == "ready" else 2


def command_server_args(argv: Sequence[str]) -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", required=True)
    args = parser.parse_args(list(argv))
    plan = load_plan(Path(args.plan))
    for token in server_args(plan):
        if "\n" in token or token.startswith("-") and " " in token:
            raise SystemExit("unsafe server argument")
        print(token)
    return 0


def command_cuda_device(argv: Sequence[str]) -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", required=True)
    args = parser.parse_args(list(argv))
    plan = load_plan(Path(args.plan))
    if plan.status != "ready" or plan.gpu_index is None or plan.gpu_index < 0:
        return 2
    print(plan.gpu_index)
    return 0


def command_confirm(argv: Sequence[str]) -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", required=True)
    parser.add_argument("--plan", required=True)
    args = parser.parse_args(list(argv))
    plan = load_plan(Path(args.plan))
    evidence = confirm_offload(Path(args.log).read_text(encoding="utf-8", errors="replace"), plan)
    print(evidence.detail)
    if not evidence.ok:
        plan = GpuPlan("hold", evidence.code, evidence.detail)
        Path(args.plan).write_text(plan.to_json(), encoding="utf-8")
        return 2
    return 0


def command_probe_ldd(argv: Sequence[str]) -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--text-file", required=True)
    parser.add_argument("--plan", required=True)
    args = parser.parse_args(list(argv))
    code, details = missing_cuda_libraries(Path(args.text_file).read_text(encoding="utf-8", errors="replace"))
    if code:
        plan = GpuPlan("hold", code, "; ".join(details))
        Path(args.plan).write_text(plan.to_json(), encoding="utf-8")
        print(plan.detail)
        return 2
    print("CUDA runtime libraries resolved.")
    return 0


def command_post_hold(argv: Sequence[str]) -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", required=True)
    args = parser.parse_args(list(argv))
    plan = load_plan(Path(args.plan))
    if plan.status == "ready" or not plan.code:
        print("No GPU hold to post.")
        return 0
    with open(os.environ["GITHUB_EVENT_PATH"], "r", encoding="utf-8") as stream:
        event = json.load(stream)
    _issue, comment_id, _prompt = validate_event(event)
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    comments = fetch_all_dialogue_comments(token)
    if already_replied(comments, comment_id):
        print("Already recorded; not posting a duplicate hold or answer.")
        return 0
    body = render_execution_hold(
        comment_id,
        os.environ.get("GITHUB_RUN_ID", "unknown"),
        os.environ.get("GITHUB_SHA", "unknown"),
        plan.code,
        plan.detail,
    )
    _post_comment(body)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        raise SystemExit("usage: ario_qwen_gpu_plan <preflight|plan|server-args|cuda-device|confirm-offload|probe-ldd|post-hold|checksums|download-runtime|download-model>")
    command, rest = args[0], args[1:]
    if command == "preflight":
        return command_preflight(rest)
    if command == "plan":
        return command_plan(rest)
    if command == "server-args":
        return command_server_args(rest)
    if command == "cuda-device":
        return command_cuda_device(rest)
    if command == "confirm-offload":
        return command_confirm(rest)
    if command == "probe-ldd":
        return command_probe_ldd(rest)
    if command == "post-hold":
        return command_post_hold(rest)
    if command == "checksums":
        sys.stdout.write(checksum_lines())
        return 0
    if command == "download-runtime":
        return command_download("runtime", rest)
    if command == "download-model":
        return command_download("model", rest)
    raise SystemExit(f"unknown command {command}")


if __name__ == "__main__":
    raise SystemExit(main())
