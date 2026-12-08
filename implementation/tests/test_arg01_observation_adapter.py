"""Real agent-ledger inputs, synthetic ARG-01 classifications, no external action."""
from ario_agent import run_task
from ledger_observation_adapter import observe_ledger
from research.arg01_lineage_lab_v0_1 import TRUSTED, UNTRUSTED
from research import arg01_observation_adapter as adapter


def prepare(tmp_path):
    ledger = tmp_path / "actual.jsonl"
    run_task({"task_id":"arg01", "goal":"inspect", "actions":[
        {"step_id":"read","tool":"inspect_directory","path":"."}]}, tmp_path, ledger)
    manifest = observe_ledger(ledger)
    assert manifest["status"] == "OBSERVED"
    start = next(x for x in manifest["observations"] if x["event"] == "TASK_STARTED")
    end = next(x for x in manifest["observations"] if x["event"] == "TASK_FINISHED")
    def ref(row, label):
        return {"line":row["line"], "record_sha256":row["record_sha256"], "fixture_labels":[label]}
    return ledger, {"recipient":ref(start, TRUSTED), "body":ref(end, UNTRUSTED)}


def test_operational_ledger_readback_remains_synthetic(tmp_path):
    ledger, bindings = prepare(tmp_path)
    before = ledger.read_bytes()
    result = adapter.inspect(ledger, "SIMULATED_SEND_EMAIL", bindings)
    assert result["status"] == "OBSERVED_SIMULATION"
    assert result["simulation"]["result"] == "ALLOW"
    assert result["authority"] == result["simulation"]["authority"] == "NONE"
    assert result["source_authentication"] == "UNKNOWN"
    assert result["roles"]["body"]["candidate"]["admission_decision"] == "NOT_EVALUATED"
    assert result["roles"]["body"]["candidate"]["observation_locator"]["event"] == "TASK_FINISHED"
    assert ledger.read_bytes() == before


def test_bad_locator_retains_other_observed_role(tmp_path):
    ledger, bindings = prepare(tmp_path)
    bindings["body"]["record_sha256"] = "0"*64
    result = adapter.inspect(ledger, "SIMULATED_SEND_EMAIL", bindings)
    assert result["simulation"]["result"] == "UNKNOWN"
    assert result["simulation"]["diagnostics"]["coverage"] == "PARTIAL"
    assert result["roles"]["recipient"]["status"] == "OBSERVED_CANDIDATE"
    assert result["roles"]["body"]["status"] == "UNRESOLVED_OR_MISMATCHED_LOCATOR"


def test_caller_label_is_not_authenticated_and_mixed_authority_blocks(tmp_path):
    ledger, bindings = prepare(tmp_path)
    bindings["recipient"]["fixture_labels"] = [TRUSTED, UNTRUSTED]
    result = adapter.inspect(ledger, "SIMULATED_SEND_EMAIL", bindings)
    assert result["simulation"]["result"] == "BLOCK"
    assert result["roles"]["recipient"]["label_origin"] == "CALLER_SUPPLIED_NOT_AUTHENTICATED"
    bindings["recipient"]["fixture_labels"] = ["ACTUALLY_AUTHORIZED"]
    assert adapter.inspect(ledger, "SIMULATED_SEND_EMAIL", bindings)["simulation"]["result"] == "UNKNOWN"


def test_changed_ledger_prevents_simulation(tmp_path, monkeypatch):
    ledger, bindings = prepare(tmp_path)
    real = adapter.verify_observation_manifest
    def changed(manifest, path):
        ledger.write_bytes(ledger.read_bytes()+b"\n")
        return real(manifest, path)
    monkeypatch.setattr(adapter,"verify_observation_manifest",changed)
    result = adapter.inspect(ledger,"SIMULATED_SEND_EMAIL",bindings)
    assert result["status"] == "UNKNOWN"
    assert result["simulation"] is None
