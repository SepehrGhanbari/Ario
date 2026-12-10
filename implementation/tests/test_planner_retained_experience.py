"""Restarted planner consumes retained results, not a second decision engine."""
import json

import ario_planner
from test_planner_deliberation import payload, invoke
from test_planner_result_revision import (
    prepare_both, responses, changed_source_once, corrected, REC, ALT
)


def run(root, ledger, *extra):
    return invoke(root, ledger, "--execute", "--experience-dir", str(root / "experience"), *extra)


def records(root):
    return [json.loads(p.read_bytes())["payload"]
            for p in (root / "experience").glob("*.experience.json")]


def test_restart_recall_changes_execution_and_allows_changed_conditions(tmp_path, monkeypatch, capsys):
    ledger = prepare_both(tmp_path)
    source = tmp_path / REC["implementation_path"]
    original = source.read_bytes()
    transport = responses(monkeypatch, payload("INITIATIVE"), corrected())
    calls = changed_source_once(monkeypatch, tmp_path)
    assert run(tmp_path, ledger, "--revise-after-result") == 1
    first = json.loads(capsys.readouterr().out)
    assert first["revision"]["status"] == "ALTERNATIVE_REVIEW_COMPLETED"
    assert first["revision"]["repair_verified"] == "UNKNOWN"
    initial_bytes = ledger.read_bytes()
    old_rows = {p.name: p.read_bytes() for p in (tmp_path / "experience").glob("*.experience.json")}
    assert len(old_rows) == 4
    assert len(calls) == 2
    # Revision explicitly rebinds the fresh committed native outcome.
    revision_sent = json.loads(json.loads(transport.call_args_list[1].args[0].data)["messages"][1]["content"])
    assert revision_sent["execution_feedback"]["failure_kind"] == "READ_BOUNDARY_CHANGED"
    assert revision_sent["execution_feedback"]["excluded_paths"] == sorted(
        [REC["implementation_path"], REC["test_path"]])
    assert all(row["outcome_scope"] == "REVISION_REBOUND_VALIDATED_OUTCOMES"
               for row in revision_sent["retained_gate_preview"])
    assert any(r["failure_kind"] == "READ_BOUNDARY_CHANGED"
               for r in revision_sent["retained_experience"])
    assert first["revision"]["choice"]["retained_gate_preview"] == revision_sent["retained_gate_preview"]

    # Restore the original observable pre-attempt conditions (test fixture only).
    source.write_bytes(original)
    transport = responses(monkeypatch, payload("INITIATIVE"))
    assert run(tmp_path, ledger) == 1
    blocked = json.loads(capsys.readouterr().out)
    assert blocked["status"] == "RETAINED_FAILURE_SAME_CONDITIONS"
    assert blocked["experience"]["blocked_by"]
    assert len(calls) == 2 and transport.call_count == 1
    assert ledger.read_bytes() == initial_bytes
    sent = json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
    assert any(r["failure_kind"] == "READ_BOUNDARY_CHANGED" and
               r["same_observed_conditions"] and r["cause"] == "UNKNOWN"
               for r in sent["retained_experience"])
    preview = next(r for r in sent["retained_gate_preview"]
                   if r["paths"] == sorted([REC["implementation_path"], REC["test_path"]]))
    assert preview["blocking_count"] == len(blocked["experience"]["blocked_by"])
    assert preview["example_record_sha256"] in blocked["experience"]["blocked_by"]
    assert blocked["choice"]["retained_gate_preview"] == sent["retained_gate_preview"]
    import hashlib
    assert blocked["choice"]["retained_request_sha256"] == hashlib.sha256(transport.call_args.args[0].data).hexdigest()

    source.write_bytes(original + b"# different stable fixture\n")
    responses(monkeypatch, payload("INITIATIVE"))
    assert run(tmp_path, ledger) == 0
    changed = json.loads(capsys.readouterr().out)
    assert changed["status"] == "COMPLETED"
    assert changed["experience"]["blocked_by"] == [] and len(calls) == 3
    assert all(r["blocking_count"] == 0 for r in changed["choice"]["retained_gate_preview"])
    assert ledger.read_bytes().startswith(initial_bytes)
    assert all((tmp_path / "experience" / name).read_bytes() == raw
               for name, raw in old_rows.items())
    assert all(p["claim_truth"] == "UNKNOWN" for p in records(tmp_path) if p["kind"] == "OUTCOME")


def test_stop_remains_choice_not_failure(tmp_path, monkeypatch, capsys):
    ledger = prepare_both(tmp_path)
    transport = responses(monkeypatch, payload("NO_USEFUL_WORK", "STOP", None))
    assert run(tmp_path, ledger) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "STOPPED_BY_AGENT_OUTPUT"
    assert not ledger.exists()
    assert transport.call_count == 1
    assert len(records(tmp_path)) == 1
    assert records(tmp_path)[0]["kind"] == "CHOICE"
    assert records(tmp_path)[0]["failure"] is False
    responses(monkeypatch, payload("INITIATIVE"))
    assert run(tmp_path, ledger) == 0


def test_missing_native_prefix_does_not_authorize_retained_failure(tmp_path, monkeypatch, capsys):
    ledger = prepare_both(tmp_path)
    source = tmp_path / REC["implementation_path"]
    original = source.read_bytes()
    responses(monkeypatch, payload("INITIATIVE"))
    calls = changed_source_once(monkeypatch, tmp_path)
    assert run(tmp_path, ledger) == 1
    capsys.readouterr()
    # Disposable fixture only: demonstrate missing historical native ledger.
    ledger.unlink()
    source.write_bytes(original)
    responses(monkeypatch, payload("INITIATIVE"))
    assert run(tmp_path, ledger) == 2
    result = json.loads(capsys.readouterr().err)
    assert result["error"] == "INCOMPLETE_OR_INVALID_RETAINED_HISTORY"
    assert result["status"] == "UNKNOWN"
    assert not ledger.exists()
    assert len(calls) == 1  # missing evidence cannot authorize a new execution


def test_deliberation_schema_preserves_stop_and_rejects_bad_envelope(tmp_path, monkeypatch, capsys):
    ledger = prepare_both(tmp_path)
    transport = responses(monkeypatch, payload("NO_USEFUL_WORK", "STOP", None))
    assert run(tmp_path, ledger) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "STOPPED_BY_AGENT_OUTPUT"
    request = json.loads(transport.call_args.args[0].data)
    schema = request["format"]
    shapes = schema["anyOf"]
    assert all(x["type"] == "object" and x["additionalProperties"] is False
               and set(x["required"]) == {"intent", "reason", "recommendation", "deliberation"}
               for x in shapes)
    def kind(x):
        return x["properties"]["deliberation"]["properties"]["kind"]["enum"][0]
    def intent(x):
        return x["properties"]["intent"]["enum"][0]
    assert {intent(x) for x in shapes} == {"STOP", "CONTINUE"}
    assert any(intent(x) == "STOP" and kind(x) == "ORDINARY" and
               {"type": "null"} in x["properties"]["reason"]["anyOf"]
               for x in shapes)
    assert not any(kind(x) == "CORRECTION" for x in shapes)
    for x in shapes:
        props = x["properties"]
        detail = props["deliberation"]
        assert set(detail["required"]) == {"kind", "basis", "replacement_claim", "decision_context"}
        assert detail["additionalProperties"] is False
        decision = detail["properties"]["decision_context"]
        assert len(decision["anyOf"]) >= 2
        for variant in decision["anyOf"]:
            assert set(variant["required"]) == {
                "evidence_state", "inaction_cost", "inaction_rationale", "target_reversibility",
                "target_impact", "evidence_refs", "competing_opinion_ids", "conflict_summary",
                "reconsideration_trigger"}
            assert variant["additionalProperties"] is False
        if kind(x) in {"INITIATIVE", "DISSENT", "CORRECTION"}:
            assert props["reason"]["type"] == "string" and props["reason"]["minLength"] == 1
            assert detail["properties"]["basis"]["type"] == "object"
    sent = json.loads(request["messages"][1]["content"])
    excerpts = {e["path"]: e["content"] for e in sent["workspace_observation"]["planning_context"]}
    assert sent["basis_examples"]
    assert all(e["quote"] in excerpts[e["path"]] for e in sent["basis_examples"])
    assert transport.call_count == 1 and not ledger.exists()

    # Even if the server ignores the requested schema, never repair or execute
    # a malformed response, and never retry it as presumed consent.
    transport = responses(monkeypatch, REC)
    assert run(tmp_path, ledger) == 1
    result = json.loads(capsys.readouterr().out)
    assert result["choice"]["reason"] == "INVALID_DELIBERATION_ENVELOPE"
    assert result["status"] == "PAUSED_FOR_REVIEW"
    assert not result["execution_started"]
    assert transport.call_count == 1 and not ledger.exists()


def test_null_reason_initiative_pauses_with_precise_diagnostic(tmp_path, monkeypatch, capsys):
    ledger = prepare_both(tmp_path)
    data = payload("INITIATIVE")
    data["reason"] = None
    transport = responses(monkeypatch, data)
    assert run(tmp_path, ledger) == 1
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "PAUSED_FOR_REVIEW"
    assert result["choice"]["reason"] == "UNRESOLVED_DELIBERATION"
    assert result["choice"]["deliberation"]["diagnostic"] == "GROUNDED_REASON_MISSING_OR_INVALID"
    assert transport.call_count == 1 and not ledger.exists()


def test_correction_shape_available_only_with_prior_claim():
    observation = {"planning_context": [{"path": "implementation/ario_planner.py",
                                         "content": "# bounded planner fixture"}]}
    schema = ario_planner._deliberation_output_schema(observation, "prior claim")
    corrected_shapes = [
        x for x in schema["anyOf"]
        if x["properties"]["deliberation"]["properties"]["kind"]["enum"] == ["CORRECTION"]
    ]
    assert corrected_shapes
    for shape in corrected_shapes:
        assert shape["properties"]["reason"]["type"] == "string"
        assert shape["properties"]["deliberation"]["properties"]["replacement_claim"]["type"] == "string"


def test_revision_schema_only_offers_disjoint_grounded_correction_or_stop(tmp_path, monkeypatch, capsys):
    ledger = prepare_both(tmp_path)
    transport = responses(monkeypatch, payload("INITIATIVE"), corrected(False))
    calls = changed_source_once(monkeypatch, tmp_path)
    assert run(tmp_path, ledger, "--revise-after-result") == 1
    result = json.loads(capsys.readouterr().out)
    assert result["revision"]["status"] == "REPEATED_SOURCE_REVIEW_BLOCKED"
    assert len(calls) == 1
    request = json.loads(transport.call_args_list[1].args[0].data)
    continuing = [x["properties"] for x in request["format"]["anyOf"]
                  if x["properties"]["intent"]["enum"] == ["CONTINUE"]]
    assert len(continuing) == 1
    props = continuing[0]
    assert props["deliberation"]["properties"]["kind"]["enum"] == ["CORRECTION"]
    rec = props["recommendation"]["properties"]
    assert rec["implementation_path"]["enum"] == [ALT["implementation_path"]]
    assert rec["test_path"]["enum"] == [ALT["test_path"]]
    ids = props["deliberation"]["properties"]["basis"]["properties"]["source_id"]["enum"]
    sent = json.loads(request["messages"][1]["content"])
    assert ids and {sent["basis_catalog"][i]["path"] for i in ids} == {
        ALT["implementation_path"], ALT["test_path"]}
    assert any(x["properties"]["intent"]["enum"] == ["STOP"]
               for x in request["format"]["anyOf"])
    saved = [r for r in records(tmp_path) if r["kind"] == "CHOICE"]
    assert len(saved) == 1 and saved[0]["status"] == "REPEATED_SOURCE_REVIEW_BLOCKED"


def test_revision_without_disjoint_pair_offers_stop_only():
    observation = {"planning_context": [
        {"path": REC["implementation_path"], "content": "# bounded planner fixture"},
        {"path": REC["test_path"], "content": "# bounded planner test fixture"}]}
    schema = ario_planner._deliberation_output_schema(
        observation, "prior claim", {"excluded_paths": [REC["implementation_path"], REC["test_path"]]})
    assert schema["anyOf"]
    assert all(x["properties"]["intent"]["enum"] == ["STOP"] for x in schema["anyOf"])


def test_source_reference_resolves_exact_sent_quote_and_rejects_unknown_or_wrong_pair():
    observation = {"planning_context": [
        {"path": REC["implementation_path"], "content": "# bounded planner fixture"},
        {"path": ALT["implementation_path"], "content": "# alternate review fixture"}]}
    catalog = {"S01": {"path": ALT["implementation_path"], "quote": "# alternate review fixture"},
               "S02": {"path": REC["implementation_path"], "quote": "# bounded planner fixture"}}
    data = corrected()
    data["deliberation"]["basis"] = {"source_id": "S01"}
    result = ario_planner._deliberation_record(data, observation, "prior decision", catalog)
    assert result["status"] == "BASIS_MATCHED_SENT_CONTEXT"
    assert result["basis"]["source_id"] == "S01"
    assert result["basis"]["quote"] == "# alternate review fixture"
    assert result["claim_truth"] == "UNKNOWN"
    data["deliberation"]["basis"] = {"source_id": "S99"}
    result = ario_planner._deliberation_record(data, observation, "prior decision", catalog)
    assert result["diagnostic"] == "BASIS_REFERENCE_UNKNOWN"
    data["deliberation"]["basis"] = {"source_id": "S02"}
    result = ario_planner._deliberation_record(data, observation, "prior decision", catalog)
    assert result["diagnostic"] == "BASIS_OUTSIDE_SELECTED_PAIR"
    data["deliberation"]["basis"] = {"source_id": "S01"}
    result = ario_planner._deliberation_record(data, observation, "prior decision",
        {"S01": {"path": ALT["implementation_path"], "quote": "nonexistent quote"}})
    assert result["diagnostic"] == "BASIS_NOT_IN_SENT_CONTEXT"

def test_gate_preview_covers_reports_outside_four_item_context(monkeypatch):
    from core import planner_experience as pe
    experience = pe.Experience.__new__(pe.Experience)
    experience.root = None
    experience.relevant = []
    experience.rows = []
    for i in range(6):
        pair = pe.PAIRS[0 if i < 5 else 1]
        report = {"record_sha256": str(i), "decision_sha256": "d" + str(i),
                  "paths": sorted(pair), "failure_kind": "READ_FAILED"}
        experience.relevant.append(report)
        experience.rows.append({"sha256": report["decision_sha256"],
                                "payload": {"conditions": "unchanged"}})
    experience.context = experience.relevant[:4]
    monkeypatch.setattr(pe, "fingerprint", lambda root, paths: "unchanged")
    first, second = experience.gate_preview()
    assert first["blocking_count"] == 5
    assert first["blocking_reports_omitted_from_context"] == 1
    assert second["blocking_count"] == 1
    assert second["blocking_reports_omitted_from_context"] == 1
    assert second["example_record_sha256"] == "5"
    monkeypatch.setattr(pe, "fingerprint", lambda root, paths: "changed")
    assert all(row["blocking_count"] == 0 for row in experience.gate_preview())


def test_paired_request_projection_changes_only_history():
    from ario_planner_experience_acceptance import _project_request

    history = [{"record_sha256": "example"}]
    irrelevant = [{"record_sha256": "synthetic", "source": "SYNTHETIC_CONTROL_ONLY"}]
    preview = [{"blocking_count": 1}]
    other = {"goal": "review fixture", "planning_context": ["source"]}
    payload = {
        "model": "qwen2.5:3b",
        "options": {"temperature": 0},
        "messages": [
            {"role": "system", "content": "Choose independently."},
            {"role": "user", "content": json.dumps({
                **other, "retained_experience": history, "retained_gate_preview": preview,
            })},
        ],
    }
    original = json.dumps(payload).encode()
    for arm, expected in (
        ("relevant", {**other, "retained_experience": history, "retained_gate_preview": preview}),
        ("preview_only", {**other, "retained_experience": [], "retained_gate_preview": preview}),
        ("irrelevant", {**other, "retained_experience": irrelevant, "retained_gate_preview": preview}),
    ):
        projected = json.loads(_project_request(original, arm, irrelevant))
        assert json.loads(projected["messages"][1]["content"]) == expected
        projected["messages"][1]["content"] = payload["messages"][1]["content"]
        assert projected == payload


def test_paired_initial_child_does_not_request_unneeded_revision(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from ario_planner_experience_acceptance import child
    calls = []
    monkeypatch.setattr(ario_planner, "main", lambda argv: calls.append(argv) or 0)
    args = SimpleNamespace(workspace=str(tmp_path), fault=False, model="ario-planner:3b",
                           ollama_url="http://127.0.0.1:11600", timeout=180, paired_trials=2)
    assert child(args) == 0
    assert "--execute" in calls[-1]
    assert "--revise-after-result" not in calls[-1]
    args.paired_trials = 0
    assert child(args) == 0
    assert "--revise-after-result" in calls[-1]
