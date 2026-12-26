from __future__ import annotations

import json
from pathlib import Path

import pytest

from research.stage40_48_pipeline.run_pipeline import (
    PipelineError,
    _child_environment,
    _claim_output_directory,
    load_manifest,
    run_pipeline,
    verify_sources,
)


def test_manifest_pins_all_nine_historical_stages() -> None:
    manifest = load_manifest()
    assert manifest["required_order"] == list(range(40, 49))
    verified = verify_sources(manifest)
    assert [item["stage"] for item in verified] == list(range(40, 49))
    assert all(item["status"] == "SOURCE_PIN_MATCH" for item in verified)


def test_import_aliases_and_generated_predecessors_are_explicit() -> None:
    manifest = load_manifest()
    assert manifest["module_aliases"] == {
        "question_probe.py": "source/stage42_question_probe.py",
        "grammar_probe.py": "source/stage43_grammar_probe.py",
        "diagnosis_probe.py": "source/stage44_diagnosis_probe.py",
        "scope_probe.py": "source/stage45_scope_probe.py",
        "world_probe.py": "source/stage46_world_probe.py",
        "invariant_probe.py": "source/stage47_invariant_probe.py",
    }
    assert manifest["generated_inputs"] == {
        "47": {"path": "prior/stage46_results.json", "from_stage": 46},
        "48": {"path": "prior/results.json", "from_stage": 47},
    }


def test_full_stage_40_48_chain_replays_byte_identically(tmp_path: Path) -> None:
    output = tmp_path / "stage40-48-output"
    result = run_pipeline(output, replays=2, timeout_seconds=300, max_output_mib=128)

    assert result["status"] == "REPLAY_PASS"
    assert result["action_authorized"] is False
    assert result["stage_count"] == 9
    assert result["all_stages_completed"] is True
    assert result["all_replays_byte_identical"] is True
    assert len(result["replays"]) == 2

    first = {item["stage"]: item["stdout_sha256"] for item in result["replays"][0]["stages"]}
    second = {item["stage"]: item["stdout_sha256"] for item in result["replays"][1]["stages"]}
    assert first == second
    assert set(first) == set(range(40, 49))

    # Predecessor artifacts must be generated from the immediately preceding outputs.
    stage47 = result["replays"][0]["stages"][7]
    stage48 = result["replays"][0]["stages"][8]
    assert stage47["input"]["from_stage"] == 46
    assert stage47["input"]["path"] == "prior/stage46_results.json"
    assert stage48["input"]["from_stage"] == 47
    assert stage48["input"]["path"] == "prior/results.json"

    saved = json.loads((output / "run_manifest.json").read_text(encoding="utf-8"))
    assert saved["status"] == "REPLAY_PASS"

    # Successful output remains single-use: the persistent claim marker and
    # non-empty directory prevent a delayed contender from rewriting the run.
    claim_marker = output / ".ario-stage40-48.claim"
    assert claim_marker.is_file()
    manifest_before = (output / "run_manifest.json").read_bytes()
    with pytest.raises(PipelineError, match="output directory must be new or empty"):
        run_pipeline(output, replays=2, timeout_seconds=300, max_output_mib=128)
    assert (output / "run_manifest.json").read_bytes() == manifest_before



def test_child_environment_disables_inherited_python_optimization(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PYTHONOPTIMIZE", "1")

    child_env = _child_environment()

    assert child_env["PYTHONOPTIMIZE"] == "0"
    assert child_env["PYTHONHASHSEED"] == "0"
    assert child_env["PYTHONDONTWRITEBYTECODE"] == "1"


def test_output_directory_claim_is_exclusive_and_rejection_is_non_mutating(tmp_path: Path) -> None:
    output = tmp_path / "claimed-output"
    output.mkdir()

    claim = _claim_output_directory(output)
    before = {path.name: path.read_bytes() for path in output.iterdir()}

    with pytest.raises(PipelineError, match="already claimed"):
        _claim_output_directory(output)

    after = {path.name: path.read_bytes() for path in output.iterdir()}
    assert after == before
    # The marker deliberately persists after the first claimant completes.
    # It prevents a caller that passed the initial empty-dir check earlier
    # from acquiring the directory after the first run releases a transient lock.
