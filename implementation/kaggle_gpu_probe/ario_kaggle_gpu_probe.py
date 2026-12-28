#!/usr/bin/env python3
"""Research-only Kaggle GPU handshake. No model weights, network calls, or secrets."""

from __future__ import annotations

import csv
import io
import json
import os
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def read_host_memory() -> dict[str, int | None]:
    values: dict[str, int | None] = {"total_mib": None, "available_mib": None}
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            key, raw = line.split(":", 1)
            if key in {"MemTotal", "MemAvailable"}:
                match = re.search(r"\d+", raw)
                if match:
                    target = "total_mib" if key == "MemTotal" else "available_mib"
                    values[target] = int(match.group()) // 1024
    except (OSError, ValueError):
        pass
    return values


def inspect_nvidia() -> tuple[list[dict[str, str | int]], str | None]:
    command = [
        "nvidia-smi",
        "--query-gpu=name,memory.total,driver_version",
        "--format=csv,noheader",
    ]
    try:
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return [], f"{type(exc).__name__}: {exc}"

    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "nvidia-smi returned non-zero").strip()
        return [], detail[:1000]

    devices: list[dict[str, str | int]] = []
    for row in csv.reader(io.StringIO(result.stdout)):
        if len(row) < 3:
            continue
        name, memory_text, driver = (part.strip() for part in row[:3])
        memory_match = re.search(r"(\d+)", memory_text)
        devices.append(
            {
                "name": name,
                "memory_total_mib": int(memory_match.group(1)) if memory_match else -1,
                "driver_version": driver,
            }
        )
    return devices, None


def main() -> int:
    gpus, gpu_error = inspect_nvidia()
    result = {
        "schema_version": "ario.kaggle_gpu_probe.v1",
        "probe_status": "GPU_VISIBLE" if gpus else "HOLD_NO_GPU",
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "python": sys.version.split()[0],
        "cpu_count": os.cpu_count(),
        "ram": read_host_memory(),
        "gpus": gpus,
        "gpu_probe_error": gpu_error,
        "scope": {
            "model_download": False,
            "internet_enabled": False,
            "github_token_available_to_kernel": False,
            "github_issue_write": False,
        },
    }

    output_dir = Path("/kaggle/working")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "runner_probe.json"
    output_file.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    print(f"Probe artifact written: {output_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
