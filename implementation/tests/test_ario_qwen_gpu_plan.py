"""GPU planning and b12644 offload evidence for the pinned Qwen dialogue.

Fixtures use the printf shapes in llama.cpp b12644 (load_tensors and
llama_kv_cache), not a paraphrased success sentence.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from research import ario_qwen_dialogue as dialogue
from research.ario_qwen_gpu_plan import (
    CUDA_128_MIN_LINUX_DRIVER,
    MODEL_SHARDS,
    RUNTIME_ASSETS,
    GpuDevice,
    GpuPlan,
    confirm_offload,
    decide_preflight,
    driver_supports_cuda_128,
    format_b12644_kv_buffer,
    format_b12644_model_buffer,
    format_b12644_offload_line,
    missing_cuda_libraries,
    parse_driver_version,
    parse_memavailable_mib,
    parse_nvidia_query,
    plan_gpu,
    render_execution_hold,
    server_args,
    verify_sha256,
)


def _device(memory: int, driver: str = "570.86.15", name: str = "NVIDIA GeForce GTX 1650", index: int = 0) -> GpuDevice:
    return GpuDevice(index, name, memory, driver)


def _ready_log(plan: GpuPlan) -> str:
    return "\n".join([
        "ggml_cuda_init: found 1 CUDA devices (Total VRAM: %d MiB):" % plan.vram_mib,
        format_b12644_offload_line(plan.n_gpu_layers),
        format_b12644_model_buffer("CUDA0", plan.expected_weight_mib),
        format_b12644_model_buffer("CUDA_Host", 64),
        format_b12644_kv_buffer("CUDA0", plan.expected_kv_mib),
        format_b12644_kv_buffer("CPU", plan.expected_kv_mib),
    ])


def test_pinned_digests_are_the_upstream_release_and_lfs_records():
    runtime = {item["name"]: item["sha256"] for item in RUNTIME_ASSETS}
    shards = {item["name"]: item["sha256"] for item in MODEL_SHARDS}
    # Observed from the GitHub Release API asset digest field for tag b12644.
    assert runtime["llama-b12644-bin-ubuntu-cuda-12.8-x64.tar.gz"] == (
        "4c568a29e243757e27d64ab021490a32362975544f81e5950d3cc1ee3797dd34"
    )
    assert runtime["cudart-llama-b12644-bin-ubuntu-cuda-12.8-x64.tar.gz"] == (
        "41fd62b03509633c3b4b249fc3b1fabd7356832b99bd4774eeae83e9f589c8a2"
    )
    # Observed Hugging Face LFS oids at revision b466e1f8c07172155743e8e1307507d8a4f91fbd.
    assert shards["qwen2.5-14b-instruct-q4_k_m-00001-of-00003.gguf"] == (
        "a09ea5e7b1eafb1b30b241726c3cc3c905c96f14ad41e246ffa5f44e53904f68"
    )
    assert shards["qwen2.5-14b-instruct-q4_k_m-00002-of-00003.gguf"] == (
        "21b9457d079680d284e90ef69607c4b2d8ef64a09d4729cb7b5e1357bdba41ae"
    )
    assert shards["qwen2.5-14b-instruct-q4_k_m-00003-of-00003.gguf"] == (
        "c8d37006760a387a35216e070e6664d7da927f10be8eb870fef2e3d4833d9976"
    )
    assert CUDA_128_MIN_LINUX_DRIVER == (570, 26)


def test_sha256_verifier_rejects_a_mutated_byte(tmp_path: Path):
    target = tmp_path / "runtime.tar.gz"
    target.write_bytes(b"cuda-runtime")
    digest = __import__("hashlib").sha256(b"cuda-runtime").hexdigest()
    verify_sha256(target, digest)
    target.write_bytes(b"cuda-runtime-mutated")
    with pytest.raises(RuntimeError, match="SHA-256 mismatch"):
        verify_sha256(target, digest)
    assert not target.exists()


def test_unconfigured_runner_holds_without_download_instruction_being_a_start():
    ready, code, body = decide_preflight("", None, None)
    assert ready is False
    assert code == "HOLD_QWEN_GPU_RUNNER_NOT_CONFIGURED"
    assert "No model download and no inference were started" in body
    assert "14000" not in body
    assert "--n-gpu-layers 99" not in body
    workflow = Path(__file__).resolve().parents[2].joinpath(".github/workflows/ario-qwen-dialogue.yml").read_text(encoding="utf-8")
    preflight, dialogue = workflow.split("dialogue:", 1)
    assert "download-pinned" not in preflight
    assert "qwen2.5-14b-instruct" not in preflight
    assert "needs.gpu-preflight.outputs.ready == 'true'" in workflow


def test_visible_runner_without_a_gpu_device_holds():
    plan = plan_gpu([], host_available_mib=16000, threads=4)
    assert plan.status == "hold"
    assert plan.code == "HOLD_QWEN_GPU_NOT_VISIBLE"
    assert plan.n_gpu_layers == 0
    with pytest.raises(ValueError):
        server_args(plan)


def test_old_cuda_driver_holds_even_when_vram_would_fit():
    assert driver_supports_cuda_128(parse_driver_version("570.26"))
    assert driver_supports_cuda_128(parse_driver_version("570.124.06"))
    assert not driver_supports_cuda_128(parse_driver_version("570.25.99"))
    assert not driver_supports_cuda_128(parse_driver_version("550.54.14"))
    plan = plan_gpu([_device(24576, driver="550.54.14", name="NVIDIA RTX 4090")], 32000, 8)
    assert plan.code == "HOLD_QWEN_CUDA_DRIVER_TOO_OLD"
    assert plan.n_gpu_layers == 0


def test_four_gigabyte_card_gets_partial_offload_instead_of_a_14gb_rejection():
    plan = plan_gpu([_device(4096)], host_available_mib=20000, threads=4)
    assert plan.status == "ready"
    assert plan.code == ""
    assert plan.vram_mib == 4096
    assert 2 <= plan.n_gpu_layers < 49
    assert plan.repeating_layers >= 1
    assert plan.context_tokens == 12288
    assert plan.cache_type == "f16"
    args = server_args(plan)
    assert args[args.index("--n-gpu-layers") + 1] == str(plan.n_gpu_layers)
    assert "0" != args[args.index("--n-gpu-layers") + 1]
    assert "99" != args[args.index("--n-gpu-layers") + 1]


def test_sixteen_gigabyte_card_can_offload_every_repeating_layer():
    plan = plan_gpu(
        [_device(16384, name="Tesla T4")],
        host_available_mib=24000,
        threads=4,
    )
    assert plan.status == "ready"
    assert plan.repeating_layers == 48
    assert plan.n_gpu_layers == 49
    assert plan.context_tokens == 12288
    assert plan.cache_type == "f16"


def test_vram_below_one_layer_is_a_predictable_hold():
    plan = plan_gpu([_device(1024, name="tiny")], host_available_mib=32000, threads=2)
    assert plan.status == "hold"
    assert plan.code == "HOLD_QWEN_GPU_VRAM_INSUFFICIENT"
    assert plan.n_gpu_layers == 0


def test_host_ram_hold_when_cpu_remainder_does_not_fit():
    plan = plan_gpu([_device(4096)], host_available_mib=2048, threads=4)
    assert plan.code == "HOLD_QWEN_HOST_RAM_INSUFFICIENT"
    assert "Inference was not started" in plan.detail


def test_largest_gpu_is_selected_when_more_than_one_is_visible():
    plan = plan_gpu(
        [
            _device(4096, name="NVIDIA GeForce GTX 1650", index=0),
            _device(16384, name="Tesla T4", index=1),
        ],
        host_available_mib=24000,
        threads=8,
    )
    assert plan.gpu_index == 1
    assert plan.n_gpu_layers == 49


def test_cuda_runtime_load_failure_is_explicit():
    code, details = missing_cuda_libraries(
        "\tlibcudart.so.12 => not found\n\tlibcublas.so.12 => not found\n"
    )
    assert code == "HOLD_QWEN_CUDA_RUNTIME_NOT_LOADABLE"
    assert details
    code, details = missing_cuda_libraries(
        "\tlibcudart.so.12 => /opt/cuda/libcudart.so.12\n\tlibcuda.so.1 => not found\n"
    )
    assert code == "HOLD_QWEN_CUDA_DRIVER_LIBRARY_MISSING"
    code, details = missing_cuda_libraries("")
    assert code == "HOLD_QWEN_CUDA_RUNTIME_NOT_LOADABLE"
    code, _details = missing_cuda_libraries(
        "\tlibcudart.so.12 => /opt/cuda/libcudart.so.12 (0x0)\n\tlibcuda.so.1 => /usr/lib/libcuda.so.1\n"
    )
    assert code == ""


def test_b12644_offload_log_confirms_only_real_cuda_buffers():
    plan = plan_gpu([_device(16384, name="Tesla T4")], 24000, 4)
    evidence = confirm_offload(_ready_log(plan), plan)
    assert evidence.ok
    assert evidence.offloaded_layers == 49
    assert evidence.cuda_weight_mib == pytest.approx(plan.expected_weight_mib)


def test_missing_or_paraphrased_offload_line_does_not_start():
    plan = plan_gpu([_device(16384, name="Tesla T4")], 24000, 4)
    for text in (
        "GPU offload successful\n",
        format_b12644_offload_line(0) + "\n" + format_b12644_model_buffer("CUDA0", 9000),
        format_b12644_offload_line(plan.n_gpu_layers) + "\n" + format_b12644_model_buffer("CUDA_Host", 9000),
        format_b12644_offload_line(plan.n_gpu_layers) + "\n"
        + format_b12644_model_buffer("CPU", plan.expected_weight_mib) + "\n"
        + format_b12644_kv_buffer("CPU", plan.expected_kv_mib),
        "failed to initialize CUDA: no device\n" + _ready_log(plan),
    ):
        evidence = confirm_offload(text, plan)
        assert evidence.ok is False
        assert evidence.code in {
            "HOLD_QWEN_GPU_OFFLOAD_NOT_CONFIRMED",
            "HOLD_QWEN_CUDA_RUNTIME_NOT_LOADABLE",
        }


def test_runner_api_offline_and_hidden_states_do_not_queue():
    ready, code, body = decide_preflight("ario-qwen-gpu", 200, {"runners": []})
    assert ready is False
    assert code == "HOLD_QWEN_GPU_RUNNER_OFFLINE"
    assert "No model download" in body
    ready, code, _body = decide_preflight(
        "ario-qwen-gpu",
        200,
        {"runners": [{"name": "box", "status": "offline", "labels": [{"name": "ario-qwen-gpu"}]}]},
    )
    assert ready is False
    assert code == "HOLD_QWEN_GPU_RUNNER_OFFLINE"
    ready, code, _body = decide_preflight("ario-qwen-gpu", 403, None)
    assert ready is True
    assert code == ""
    ready, code, _body = decide_preflight(
        "ario-qwen-gpu",
        200,
        {"total_count": 150, "runners": [{"name": "other", "status": "online", "labels": [{"name": "Linux"}]}]},
    )
    assert ready is False
    assert code == "HOLD_QWEN_GPU_RUNNER_VISIBILITY_DENIED"
    ready, code, body = decide_preflight(
        "ario-qwen-gpu",
        200,
        {"runners": [{"name": "box", "status": "online", "labels": [{"name": "ario-qwen-gpu"}, {"name": "Linux"}]}]},
    )
    assert ready is True
    assert code == ""
    assert body == ""


def test_execution_hold_is_not_dialogue_memory_and_blocks_a_duplicate_answer():
    body = render_execution_hold(123, "99", "abc", "HOLD_QWEN_GPU_OFFLOAD_NOT_CONFIRMED", "no CUDA buffer")
    assert body.startswith(dialogue.HOLD_MARKER)
    assert dialogue.DIALOGUE_MARKER not in body
    comments = [{
        "id": 200,
        "user": {"login": dialogue.BOT_LOGIN},
        "body": body,
    }]
    trigger = {
        "id": 123,
        "user": {"login": dialogue.OWNER_LOGIN},
        "body": "/qwen Continue.",
    }
    history = dialogue.build_history(comments + [trigger], trigger, 123)
    assert history == [{"role": "user", "content": "Continue."}]
    assert dialogue.already_replied(comments, 123) is True


def test_completion_gate_still_rejects_timeout_and_truncated_output():
    assert "HOLD_QWEN_OUTPUT_TOKEN_LIMIT_REACHED" in dialogue.validate_generated_completion(
        "A finished sentence.", "length",
    )
    assert "HOLD_QWEN_OUTPUT_TERMINAL_CLOSURE_MISSING" in dialogue.validate_generated_completion(
        "This answer stops in the middle", "stop",
    )


def test_query_parser_rejects_a_broken_smi_row_and_reads_memavailable():
    devices = parse_nvidia_query("0, 4096, 570.86.15\n", "NVIDIA GeForce GTX 1650\n")
    assert devices[0].memory_mib == 4096
    with pytest.raises(ValueError, match="HOLD_QWEN_GPU_QUERY_UNREADABLE"):
        parse_nvidia_query("0, N/A, 570.86\n", "broken\n")
    assert parse_memavailable_mib("MemAvailable:    2048000 kB\n") == 2000


def test_workflow_uses_the_planner_and_strips_tokens_from_the_model_process():
    workflow = Path(__file__).resolve().parents[2].joinpath(".github/workflows/ario-qwen-dialogue.yml").read_text(encoding="utf-8")
    assert "research.ario_qwen_gpu_plan" in workflow
    assert "--n-gpu-layers 0" not in workflow
    assert "--n-gpu-layers 99" not in workflow
    assert "gpu_memory_mib < 14000" not in workflow
    assert "llama-b12644-bin-ubuntu-x64.tar.gz" not in workflow
    assert "unset GITHUB_TOKEN GH_TOKEN GITHUB_EVENT_PATH" in workflow
    assert "confirm-offload" in workflow
    assert workflow.index("confirm-offload") < workflow.index("ario_qwen_repository_dialogue")
    preflight = workflow.split("dialogue:", 1)[0]
    assert "administration:" not in preflight
    assert "administration:" not in workflow.split("dialogue:", 1)[1]
