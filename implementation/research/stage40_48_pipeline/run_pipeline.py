"""Clean-checkout runner for the pinned synthetic Stage 40–48 probe chain.

The original stage scripts are preserved byte-for-byte. Historical import aliases
and predecessor JSON inputs are assembled in a temporary execution workspace.
Only standard-library Python is used; no model, network, or Ario runtime is invoked.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
MANIFEST_PATH = ROOT / "manifest.json"
RUN_SCHEMA = "ario.stage40-48.run-manifest.v1"


class PipelineError(RuntimeError):
    pass


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _git_blob_sha1(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def _write_json(path: Path, value: Any) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes(data)
    os.replace(temp, path)
    return _sha256(data)


def _write_pretty_json(path: Path, value: Any) -> None:
    data = (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes(data)
    os.replace(temp, path)


def _child_environment() -> dict[str, str]:
    """Return the pinned child-process environment for historical stage scripts."""
    env = os.environ.copy()
    env.update({
        "PYTHONHASHSEED": "0",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONIOENCODING": "utf-8",
        # Stage 42 intentionally performs initialization inside an assert.
        # Do not let a caller's PYTHONOPTIMIZE remove that historical side effect.
        "PYTHONOPTIMIZE": "0",
    })
    return env


def _claim_output_directory(target: Path) -> Path:
    """Atomically claim an output directory before the first artifact is written.

    O_EXCL makes the claim operation exclusive across concurrent processes on
    the local filesystem. The claim marker is retained for the lifetime of the
    output directory, including after success or a handled failure. Each run
    therefore requires a fresh output path. A crash-stale marker is never
    automatically broken; inspect the retained artifacts before recovery.
    """
    claim_path = target / ".ario-stage40-48.claim"
    payload = (
        f"pid={os.getpid()}\n"
        f"created_at_utc={datetime.now(timezone.utc).isoformat()}\n"
    )
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    try:
        descriptor = os.open(claim_path, flags, 0o600)
    except FileExistsError as exc:
        raise PipelineError(f"output directory is already claimed: {target}") from exc

    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        try:
            claim_path.unlink()
        except FileNotFoundError:
            pass
        raise
    return claim_path


def load_manifest() -> dict[str, Any]:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    if manifest.get("schema") != "ario.stage40-48.pipeline-manifest.v1":
        raise PipelineError("unsupported pipeline manifest schema")
    expected = list(range(40, 49))
    if manifest.get("required_order") != expected:
        raise PipelineError("required stage order must be exactly 40 through 48")
    stages = manifest.get("stages")
    if not isinstance(stages, list) or [item.get("stage") for item in stages] != expected:
        raise PipelineError("manifest must include all nine stages in order")
    for key in ("module_aliases", "generated_inputs"):
        if not isinstance(manifest.get(key), dict):
            raise PipelineError(f"manifest {key} must be an object")
    return manifest


def verify_sources(manifest: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    manifest = manifest or load_manifest()
    verified = []
    for item in manifest["stages"]:
        path = ROOT / item["snapshot"]
        if not path.is_file():
            raise PipelineError(f"missing pinned source snapshot: {item['snapshot']}")
        data = path.read_bytes()
        actual = _git_blob_sha1(data)
        expected = item["git_blob_sha1"]
        if actual != expected:
            raise PipelineError(
                f"source blob mismatch for Stage {item['stage']}: expected {expected}, got {actual}"
            )
        verified.append({
            "stage": item["stage"],
            "snapshot": item["snapshot"],
            "source_path": item["source_path"],
            "git_blob_sha1": actual,
            "bytes": len(data),
            "status": "SOURCE_PIN_MATCH",
        })
    return verified


def _prepare_workspace(workspace: Path, manifest: dict[str, Any]) -> None:
    prior = workspace / "prior"
    prior.mkdir(parents=True, exist_ok=True)

    for item in manifest["stages"]:
        source = ROOT / item["snapshot"]
        shutil.copyfile(source, workspace / item["script"])

    for alias, source_rel in manifest["module_aliases"].items():
        source = ROOT / source_rel
        if not source.is_file():
            raise PipelineError(f"missing dependency alias source: {source_rel}")
        shutil.copyfile(source, prior / alias)


def _stage_summary(payload: dict[str, Any]) -> dict[str, Any]:
    summary: dict[str, Any] = {}
    for key in (
        "checks", "worlds", "policy_runs", "observation_units",
        "runs", "units", "budget_per_run", "prior_points",
        "novel_points", "roster",
    ):
        value = payload.get(key)
        if type(value) is int:
            summary[key] = value
    return summary


def _run_once(
    replay_dir: Path,
    manifest: dict[str, Any],
    timeout_seconds: int,
    max_output_bytes: int,
) -> dict[str, Any]:
    replay_dir.mkdir(parents=True, exist_ok=False)
    stages = []
    predecessor_payloads: dict[int, dict[str, Any]] = {}

    with tempfile.TemporaryDirectory(prefix="ario-stage40-48-") as raw_workspace:
        workspace = Path(raw_workspace)
        _prepare_workspace(workspace, manifest)

        env = _child_environment()

        for item in manifest["stages"]:
            number = item["stage"]
            generated_input = manifest["generated_inputs"].get(str(number))
            input_record = None

            if generated_input:
                predecessor = generated_input["from_stage"]
                if predecessor not in predecessor_payloads:
                    raise PipelineError(
                        f"Stage {number} requires Stage {predecessor}, which has not completed"
                    )
                input_path = workspace / generated_input["path"]
                input_sha = _write_json(input_path, predecessor_payloads[predecessor])
                input_record = {
                    "path": generated_input["path"],
                    "from_stage": predecessor,
                    "sha256": input_sha,
                    "status": "GENERATED_FROM_COMPLETED_PREDECESSOR",
                }

            stdout_path = replay_dir / f"stage{number}.json"
            stderr_path = replay_dir / f"stage{number}.stderr.txt"
            command = [sys.executable, "-B", item["script"]]

            try:
                with stdout_path.open("wb") as stdout_file, stderr_path.open("wb") as stderr_file:
                    completed = subprocess.run(
                        command,
                        cwd=workspace,
                        env=env,
                        stdout=stdout_file,
                        stderr=stderr_file,
                        timeout=timeout_seconds,
                        check=False,
                    )
            except subprocess.TimeoutExpired as exc:
                record = {
                    "stage": number,
                    "status": "TIMEOUT",
                    "timeout_seconds": timeout_seconds,
                    "stdout_bytes": stdout_path.stat().st_size if stdout_path.exists() else 0,
                    "stderr_path": stderr_path.name,
                }
                _write_pretty_json(replay_dir / "failure.json", record)
                raise PipelineError(f"Stage {number} exceeded {timeout_seconds}s") from exc

            size = stdout_path.stat().st_size if stdout_path.exists() else 0
            stderr_size = stderr_path.stat().st_size if stderr_path.exists() else 0
            if completed.returncode != 0:
                record = {
                    "stage": number,
                    "status": "PROCESS_FAILURE",
                    "returncode": completed.returncode,
                    "stdout_bytes": size,
                    "stderr_bytes": stderr_size,
                    "stdout_path": stdout_path.name,
                    "stderr_path": stderr_path.name,
                    "input": input_record,
                }
                _write_pretty_json(replay_dir / "failure.json", record)
                raise PipelineError(
                    f"Stage {number} exited with code {completed.returncode}; see {stderr_path}"
                )
            if size <= 0 or size > max_output_bytes:
                record = {
                    "stage": number,
                    "status": "OUTPUT_SIZE_FAILURE",
                    "stdout_bytes": size,
                    "maximum_bytes": max_output_bytes,
                    "stdout_path": stdout_path.name,
                    "stderr_path": stderr_path.name,
                }
                _write_pretty_json(replay_dir / "failure.json", record)
                raise PipelineError(f"Stage {number} output size {size} is outside the allowed range")

            raw = stdout_path.read_bytes()
            try:
                payload = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                record = {
                    "stage": number,
                    "status": "INVALID_JSON_OUTPUT",
                    "stdout_bytes": size,
                    "stdout_sha256": _sha256(raw),
                    "stdout_path": stdout_path.name,
                    "stderr_path": stderr_path.name,
                }
                _write_pretty_json(replay_dir / "failure.json", record)
                raise PipelineError(f"Stage {number} did not emit one valid UTF-8 JSON document") from exc

            if not isinstance(payload, dict):
                raise PipelineError(f"Stage {number} output must be a JSON object")
            if payload.get("action_authorized") is not False:
                raise PipelineError(f"Stage {number} did not explicitly report action_authorized=false")
            if type(payload.get("checks")) is not int or payload["checks"] < 0:
                raise PipelineError(f"Stage {number} did not report a non-negative integer checks count")

            output_sha = _sha256(raw)
            record = {
                "stage": number,
                "script": item["script"],
                "status": "COMPLETED",
                "returncode": completed.returncode,
                "checks": payload["checks"],
                "summary": _stage_summary(payload),
                "stdout_bytes": size,
                "stdout_sha256": output_sha,
                "stderr_bytes": stderr_size,
                "stdout_path": stdout_path.name,
                "stderr_path": stderr_path.name,
                "input": input_record,
                "action_authorized": False,
            }
            stages.append(record)
            predecessor_payloads[number] = payload

        if [entry["stage"] for entry in stages] != list(range(40, 49)):
            raise PipelineError("pipeline did not complete the full Stage 40–48 sequence")

    status = {
        "status": "COMPLETED",
        "stages": stages,
        "stage_count": len(stages),
        "action_authorized": False,
    }
    _write_pretty_json(replay_dir / "status.json", status)
    return status


def run_pipeline(
    output_dir: str | Path,
    replays: int = 2,
    timeout_seconds: int = 300,
    max_output_mib: int = 128,
) -> dict[str, Any]:
    if type(replays) is not int or replays < 2:
        raise ValueError("replays must be an integer >= 2 for a reproducibility claim")
    if type(timeout_seconds) is not int or timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be a positive integer")
    if type(max_output_mib) is not int or max_output_mib <= 0:
        raise ValueError("max_output_mib must be a positive integer")

    manifest = load_manifest()
    source_verification = verify_sources(manifest)
    target = Path(output_dir).expanduser().resolve()
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise PipelineError(f"output directory must be new or empty: {target}")
    target.mkdir(parents=True, exist_ok=True)
    # Claim ownership before writing RUNNING or any replay artifact. If two
    # callers passed the emptiness check concurrently, only one O_EXCL claim
    # can succeed; the rejected caller writes nothing.
    _claim_output_directory(target)

    run_record: dict[str, Any] = {
        "schema": RUN_SCHEMA,
        "status": "RUNNING",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "repository": manifest["upstream"]["repository"],
        "upstream_pr": manifest["upstream"]["pr"],
        "upstream_source_commit": manifest["upstream"]["commit"],
        "clean_branch_parent_main": manifest["upstream"]["observed_current_main"],
        "python": sys.version,
        "platform": platform.platform(),
        "determinism_environment": {
            "PYTHONHASHSEED": "0",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONIOENCODING": "utf-8",
            "PYTHONOPTIMIZE": "0",
        },
        "source_verification": source_verification,
        "replays_required": replays,
        "timeout_seconds_per_stage": timeout_seconds,
        "max_output_bytes_per_stage": max_output_mib * 1024 * 1024,
        "replays": [],
        "comparisons": [],
        "action_authorized": False,
        "scope": "synthetic offline probes only; no model, network, planner, or runtime calls",
        "interpretation_ceiling": "pipeline replayability only; not a Functional E result or a claim about emergence/consciousness",
    }
    _write_pretty_json(target / "run_manifest.json", run_record)

    for index in range(1, replays + 1):
        replay_name = f"replay_{index:02d}"
        try:
            result = _run_once(
                target / replay_name,
                manifest,
                timeout_seconds,
                max_output_mib * 1024 * 1024,
            )
        except PipelineError as exc:
            failure = {
                "replay": index,
                "status": "FAILED",
                "reason": str(exc),
            }
            run_record["replays"].append(failure)
            run_record["status"] = "FAILED"
            _write_pretty_json(target / "run_manifest.json", run_record)
            return run_record
        run_record["replays"].append({
            "replay": index,
            "status": result["status"],
            "stage_count": result["stage_count"],
            "stages": result["stages"],
        })
        _write_pretty_json(target / "run_manifest.json", run_record)

    baseline = {
        entry["stage"]: entry["stdout_sha256"]
        for entry in run_record["replays"][0]["stages"]
    }
    comparisons = []
    for replay in run_record["replays"][1:]:
        current = {entry["stage"]: entry["stdout_sha256"] for entry in replay["stages"]}
        for number in manifest["required_order"]:
            comparisons.append({
                "stage": number,
                "replay": replay["replay"],
                "baseline_sha256": baseline[number],
                "replay_sha256": current[number],
                "byte_identical": baseline[number] == current[number],
            })

    run_record["comparisons"] = comparisons
    all_stages_completed = all(item["status"] == "COMPLETED" for item in run_record["replays"])
    all_identical = all(item["byte_identical"] for item in comparisons)
    run_record["status"] = "REPLAY_PASS" if all_stages_completed and all_identical else "REPLAY_MISMATCH"
    run_record["stage_count"] = len(manifest["required_order"])
    run_record["all_stages_completed"] = all_stages_completed
    run_record["all_replays_byte_identical"] = all_identical
    _write_pretty_json(target / "run_manifest.json", run_record)
    return run_record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Replay pinned synthetic Ario Stage 40–48 probes in a clean temporary workspace.")
    parser.add_argument("--output", required=True, help="new or empty output directory; existing files are never overwritten")
    parser.add_argument("--replays", type=int, default=2, help="identical full-chain replays required (minimum 2)")
    parser.add_argument("--timeout-seconds", type=int, default=300, help="per-stage timeout")
    parser.add_argument("--max-output-mib", type=int, default=128, help="maximum stdout size per stage")
    args = parser.parse_args(argv)
    try:
        result = run_pipeline(
            args.output,
            replays=args.replays,
            timeout_seconds=args.timeout_seconds,
            max_output_mib=args.max_output_mib,
        )
    except (PipelineError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "FAILED_BEFORE_EXECUTION", "reason": str(exc)}, sort_keys=True))
        return 2
    print(json.dumps({
        "status": result["status"],
        "output": str(Path(args.output).expanduser().resolve()),
        "stage_count": result.get("stage_count"),
        "replays": len(result.get("replays", [])),
        "byte_identical": result.get("all_replays_byte_identical"),
        "action_authorized": False,
    }, sort_keys=True))
    return 0 if result["status"] == "REPLAY_PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
