"""Finite synthetic end-to-end cycle; real native executor, explicit fixture data.

The Planner transport is mocked; the dedicated cross-PR job also runs the
actual pinned public SCM engine. No real experiments, private archive, or
causal claim about Planner behavior.
"""
import json
import os
from pathlib import Path

import pytest

import ario_planner as planner
from research import ario_mci_archive_v01 as archive
from research import ario_mci_causal_bridge as causal
from research import ario_mci_cycle as cycle
from test_ario_mci_causal_bridge import setup, append_measure, stub
from test_planner_deliberation import payload
from test_planner_result_revision import prepare_both, responses, changed_source_once, corrected


def records(directory):
    return {p.stem.split(".")[0]: json.loads(p.read_bytes())["payload"]
            for p in directory.glob("*.experience.json")}


def retained_report(store, snapshot, value):
    newer = causal.retain_consultation(store, snapshot, value)
    cursor = archive.Cursor(newer.source_id, newer.head, len(snapshot.segments))
    return newer, store.scan_original(newer, cursor)["records"][0][0]


def environment(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    ledger = prepare_both(workspace)
    directory = workspace / "experience"
    return workspace, ledger, directory, dict(goal="Review the planner", workspace=workspace,
                                              ledger=ledger, experience_dir=directory)


@pytest.mark.parametrize("engine_kind", ["stub", "pinned"])
def test_cycle_failed_review_fresh_inference_and_linked_revision(tmp_path, monkeypatch, engine_kind):
    engine = stub
    if engine_kind == "pinned":
        checkout = os.environ.get("ARIO_MCI_SCM_CHECKOUT")
        if not checkout:
            pytest.skip("pinned checkout supplied by cross-PR CI")
        engine = causal.PinnedPublicEngine(checkout)
    store, original, case_ref, case = setup(tmp_path)
    report_dir = tmp_path / "reports"
    report_dir.mkdir()
    reports = archive.Archive(report_dir.resolve(), "consultation-reports")
    rs = reports.open_snapshot(None)
    first_advice = causal.consult(store, original, case_ref, engine=engine)
    rs, first_ref = retained_report(reports, rs, first_advice)
    workspace, ledger, directory, args = environment(tmp_path)
    source = workspace / payload("ORDINARY", basis=None)["recommendation"]["implementation_path"]
    source_before = source.read_bytes()
    calls = changed_source_once(monkeypatch, workspace)
    transport = responses(monkeypatch, payload("ORDINARY", basis=None))
    first = cycle.run_step(**args, original=store, original_snapshot=original,
                           reports=reports, report_snapshot=rs, report_ref=first_ref)
    assert first["status"] == "STOPPED" and first["decision"] and first["outcome"]
    assert first["execution_started"] and len(calls) == 1
    initial_rows = records(directory)
    initial_bytes = ledger.read_bytes()
    assert initial_rows[first["decision"]]["choice"]["deliberation"]["decision_context"]["native_action_scope"] == "BOUNDED_READ_ONLY_SOURCE_REVIEW"
    assert initial_rows[first["decision"]]["choice"]["deliberation"]["decision_context"]["native_action_authority"] == "EXISTING_NATIVE_EXECUTOR_GATES"
    assert initial_rows[first["outcome"]]["decision"] == first["decision"]
    assert initial_rows[first["decision"]]["choice"]["research_cycle"]["consultation_ref"]["source_ref"]["record_sha256"] == first_ref.record_sha256
    sent = json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
    assert sent["causal_consultation"]["status"] == "QUERY"
    assert first["choice"]["advisory_request_sha256"] == archive.sha(transport.call_args.args[0].data)
    assert first["choice"]["advisory_transport_status"] == "RESPONSE_BYTES_RECEIVED"
    assert "p0_native_review" not in sent
    assert all(row["blocking_count"] == 0 for row in sent["retained_gate_preview"])
    assert first["choice"]["retained_gate_preview"] == sent["retained_gate_preview"]
    assert transport.call_count == 1

    # Same original source conditions: the existing failure gate still applies.
    source.write_bytes(source_before)
    transport = responses(monkeypatch, payload("ORDINARY", basis=None))
    blocked = cycle.run_step(**args)
    assert blocked["status"] == "RETAINED_FAILURE_SAME_CONDITIONS"
    assert not blocked["execution_started"] and blocked["choice_record"]
    assert ledger.read_bytes() == initial_bytes and len(calls) == 1
    assert first["outcome"] in records(directory)[blocked["choice_record"]]["blocked_by"]
    blocked_sent = json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
    row = next(r for r in blocked_sent["retained_gate_preview"]
               if r["paths"] == sorted(planner._source_review_paths(calls[0])))
    assert row["blocking_count"] == 1
    assert row["example_record_sha256"] == first["outcome"]
    assert row["blocking_reports_omitted_from_context"] == 0
    assert blocked["choice"]["retained_gate_preview"] == blocked_sent["retained_gate_preview"]
    assert transport.call_count == 1

    # Explicit new synthetic measurements are separate from workflow observations.
    newer, r0 = append_measure(store, original, case, "x0", "1/4")
    newer, r1 = append_measure(store, newer, case, "x1", "3/4")
    fresh = causal.consult(store, newer, case_ref, (r0, r1), engine=engine)
    assert causal.planner_view(fresh)["bounds"] == ["1/2", "1/2"]
    rs2, final_ref = retained_report(reports, rs, fresh)
    transport = responses(monkeypatch, corrected())
    revised = cycle.run_step(**args, original=store, original_snapshot=newer,
                             reports=reports, report_snapshot=rs2, report_ref=final_ref,
                             prior_outcome=first["outcome"], revise=True)
    assert revised["status"] == "COMPLETED" and revised["decision"] and revised["outcome"]
    assert len(calls) == 2 and transport.call_count == 1
    assert not planner._source_review_paths(calls[0]).intersection(planner._source_review_paths(calls[1]))
    sent = json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
    assert sent["p0_native_review"]["advice"][0]["outcome_id"] == first["outcome"]
    assert sent["causal_consultation"]["preference_within_declared_fixture"] == "ACT"
    assert sent["causal_consultation"]["action_authorized"] is False
    assert sent["execution_feedback"]["failure_kind"] == "READ_BOUNDARY_CHANGED"
    assert revised["choice"]["advisory_request_sha256"] == archive.sha(transport.call_args.args[0].data)
    all_rows = records(directory)
    assert all_rows[revised["decision"]]["prior"] == first["outcome"]
    assert all_rows[revised["outcome"]]["decision"] == revised["decision"]
    assert all_rows[revised["decision"]]["choice"]["p0_native_review"]["record"]["advice"][0]["outcome_id"] == first["outcome"]
    assert all_rows[revised["outcome"]]["claim_truth"] == "UNKNOWN"
    assert all(all_rows[k] == v for k,v in initial_rows.items())
    assert ledger.read_bytes().startswith(initial_bytes)
    assert reports.read_original(rs,first_ref) == archive.canonical(first_advice)+b"\n"
    with pytest.raises(ValueError,match="revision already recorded"):
        cycle.run_step(**args,prior_outcome=first["outcome"],revise=True)
    assert len(calls) == 2

    # A later invocation sees the completed revision, and can freely STOP.
    transport = responses(monkeypatch,payload("ORDINARY","STOP",None))
    last = cycle.run_step(**args,prior_outcome=revised["outcome"])
    assert last["choice_record"] and not last["execution_started"]
    sent = json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
    assert sent["p0_native_review"]["advice"][0]["outcome_id"] == revised["outcome"]
    assert transport.call_count == 1 and len(calls) == 2


def test_cycle_rejects_stale_or_missing_nominated_report_before_model(tmp_path,monkeypatch):
    store,s,ref,case = setup(tmp_path)
    root = tmp_path/"reports"
    root.mkdir()
    reports = archive.Archive(root.resolve(),"reports")
    rs, report_ref = retained_report(reports,reports.open_snapshot(None),
                                    causal.consult(store,s,ref,engine=stub))
    newer,_ = append_measure(store,s,case,"x0","1/4")
    _,ledger,_,args = environment(tmp_path)
    transport = responses(monkeypatch,payload("ORDINARY",basis=None))
    with pytest.raises(ValueError,match="stale consultation"):
        cycle.run_step(**args,original=store,original_snapshot=newer,
                       reports=reports,report_snapshot=rs,report_ref=report_ref)
    with pytest.raises(ValueError,match="incomplete consultation"):
        cycle.run_step(**args,original=store)
    with pytest.raises(ValueError,match="prior outcome not bound"):
        cycle.run_step(**args,prior_outcome="0"*64)
    assert transport.call_count == 0 and not ledger.exists()


def test_cycle_interrupted_execution_keeps_decision_no_fabricated_outcome(tmp_path,monkeypatch):
    _,ledger,directory,args = environment(tmp_path)
    transport = responses(monkeypatch,payload("ORDINARY",basis=None))
    def interrupted(*args):
        raise OSError("synthetic executor interruption")
    monkeypatch.setattr(planner,"run_workflow",interrupted)
    result = cycle.run_step(**args)
    assert result["status"] == "EXECUTION_OR_RETENTION_UNRESOLVED"
    assert result["decision"] and result["outcome"] is None
    assert transport.call_count == 1
    assert {r["kind"] for r in records(directory).values()} == {"DECISION"}
    assert not ledger.exists()
    with pytest.raises(ValueError,match="prior outcome not bound"):
        cycle.run_step(**args,prior_outcome=result["decision"],revise=True)


def test_cycle_preview_exposes_validated_failure_outside_selected_focus(tmp_path, monkeypatch):
    from core.planner_experience import Experience
    workspace, ledger, directory, args = environment(tmp_path)
    data = payload("ORDINARY", basis=None)
    source = workspace / data["recommendation"]["implementation_path"]
    original = source.read_bytes()
    calls = changed_source_once(monkeypatch, workspace)
    responses(monkeypatch, data)
    first = cycle.run_step(**args)
    assert first["status"] == "STOPPED" and first["outcome"]
    source.write_bytes(original)
    before = ledger.read_bytes()
    old = {p.name: p.read_bytes() for p in directory.glob("*.experience.json")}

    # Exercise the cycle's integration with a bounded focus that omits a
    # real, validated blocker. The core >4-report regression separately
    # tests counts and omissions; here only the focus selection is simulated.
    recall = Experience._recall
    def omit_selected_focus(self):
        reports = recall(self)
        self.context = []
        return reports
    monkeypatch.setattr(Experience, "_recall", omit_selected_focus)
    transport = responses(monkeypatch, data)
    blocked = cycle.run_step(**args)
    sent = json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
    assert sent["retained_experience"] == []
    assert "p0_native_review" not in sent
    row = next(r for r in sent["retained_gate_preview"] if r["blocking_count"])
    assert row["outcome_scope"] == "SESSION_START_VALIDATED_OUTCOMES"
    assert row["blocking_count"] == row["blocking_reports_omitted_from_context"] == 1
    assert row["example_record_sha256"] == first["outcome"]
    assert blocked["choice"]["retained_gate_preview"] == sent["retained_gate_preview"]
    assert blocked["status"] == "RETAINED_FAILURE_SAME_CONDITIONS"
    assert not blocked["execution_started"]
    assert records(directory)[blocked["choice_record"]]["blocked_by"] == [first["outcome"]]
    assert ledger.read_bytes() == before and len(calls) == 1

    responses(monkeypatch, payload("ORDINARY", "STOP", None))
    stopped = cycle.run_step(**args)
    assert stopped["status"] == "STOPPED_BY_AGENT_OUTPUT"
    assert not stopped["execution_started"] and ledger.read_bytes() == before

    source.write_bytes(original + b"# different stable fixture\n")
    responses(monkeypatch, data)
    changed = cycle.run_step(**args)
    assert changed["status"] == "COMPLETED" and changed["execution_started"]
    assert all(r["blocking_count"] == 0 for r in changed["choice"]["retained_gate_preview"])
    assert ledger.read_bytes().startswith(before) and len(calls) == 2
    assert all((directory / name).read_bytes() == raw for name, raw in old.items())
