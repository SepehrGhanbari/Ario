"""Transport integration tests: native inputs, fixed Qwen replies, no live inference."""
import copy
import hashlib
import json

import pytest

import ario_planner
from ario_agent import AgentRequestError
from ario_workflow import run_workflow
from core.planner_experience import Experience
from research import ario_qwen_context_budget as budget
from research import ario_qwen_dialogue as dialogue
from research import ario_qwen_planner_adapter as adapter
from research import ario_mci_causal_bridge as causal
from research import ario_mci_critique as critique
from research import ario_p0_native_review_slice as p0
from research import ario_mci_archive_v01 as archive
from test_ario_mci_causal_bridge import setup as causal_setup, stub as causal_stub
from test_ario_mci_critique import fixture as critique_fixture
from test_planner_deliberation import payload
from test_planner_result_revision import prepare_both, responses, ALT, ALT_BASIS


GOAL = "Review workflow"
URL = "http://127.0.0.1:18080/v1/chat/completions"


def alternate(intent="CONTINUE"):
    data = payload("ORDINARY", intent, basis=None)
    if intent == "CONTINUE":
        data["recommendation"] = ALT
        data["deliberation"]["decision_context"]["evidence_refs"] = [ALT_BASIS]
    return data


def fake_qwen(monkeypatch, data, finish="stop"):
    captured = []
    def preflight(messages, model_url, **kwargs):
        captured.append(("preflight", messages, kwargs["response_format"]))
        return {"status": "WITHIN_BUDGET", "prompt_tokens": 10}
    def infer(messages, model_url, *, system_prompt, response_format):
        captured.append(("inference", [{"role": "system", "content": system_prompt}, *messages], response_format))
        return json.dumps(data), finish
    monkeypatch.setattr(budget, "preflight_prompt_tokens", preflight)
    monkeypatch.setattr(dialogue, "PINNED_MODEL_INFER", infer)
    monkeypatch.setattr(dialogue, "infer", lambda *a, **k: pytest.fail("dialogue router recursed"))
    return captured


def test_causal_native_rebind_and_qwen_exact_prompt(tmp_path, monkeypatch):
    originals, snapshot, ref, _ = causal_setup(tmp_path)
    value = causal.consult(originals, snapshot, ref, engine=causal_stub)
    workspace = tmp_path / "work"
    workspace.mkdir()
    ledger = prepare_both(workspace)
    calls = fake_qwen(monkeypatch, alternate())
    transport = adapter.NativeAdvisoryTransport(URL, cognitive_dialogue_memory="prior dialogue")
    choice = {}
    workflow = causal.plan_with_consultation(originals, snapshot, value, GOAL, workspace,
                                             choice_report=choice, **transport.options())
    assert len(calls) == 2 and calls[0][1:] == calls[1][1:]
    sent = json.loads(calls[1][1][1]["content"])
    assert sent["causal_consultation"] == causal.planner_view(value)
    assert sent["cognitive_dialogue_memory"] == "prior dialogue"
    assert "entries" not in sent["workspace_observation"]
    assert {r["path"] for r in sent["workspace_observation"]["planning_context"]} == set(ALT[k] for k in ("implementation_path", "test_path"))
    assert choice["causal_context_status"] == "INCLUDED_IN_REQUEST_NOT_PROVEN_USED"
    assert choice["response_digest_scope"] == "ADAPTED_NATIVE_RESPONSE_ENVELOPE"
    assert choice["model_transport_receipt"]["record"] == transport.manifest
    assert choice["model_transport_receipt"]["status"] == "HOST_ADAPTER_REPORTED_NOT_PROVEN_MODEL_USE"
    assert set(ario_planner._source_review_paths(workflow)) == set(ALT[k] for k in ("implementation_path", "test_path"))
    assert not ledger.exists()
    assert transport.manifest["action_authorization"] == "NONE"


def test_combined_native_memory_p0_causal_and_critique(tmp_path, monkeypatch):
    workspace = tmp_path / "work"
    workspace.mkdir()
    ledger = prepare_both(workspace)
    directory = workspace / "experience"
    responses(monkeypatch, alternate())
    choice = {}
    workflow = ario_planner.request_plan(GOAL, workspace, deliberate=True, choice_report=choice)
    e = Experience(directory, workspace, ledger, GOAL)
    try:
        decision = e.begin(workflow, choice, list(ario_planner._source_review_paths(workflow)))
        with e.execution_budget(decision):
            outcome = run_workflow(workflow, workspace, ledger)
        e.finish(decision, outcome, {})
    finally:
        e.close()
    original = ledger.read_bytes()
    originals, snap, ref, _ = causal_setup(tmp_path)
    causal_value = causal.rebind_consultation(originals, snap,
        causal.consult(originals, snap, ref, engine=causal_stub))
    critique_root = tmp_path / "critique"
    critique_root.mkdir()
    c_store = archive.Archive(critique_root.resolve(), "critique")
    opinion = critique_fixture(workspace, "A repeated source report is not independent evidence.")
    c_snap = critique.retain(c_store, c_store.open_snapshot(None), opinion)
    c_value = critique.context(c_store, c_snap, opinion["payload"]["subject"], workspace)
    e = Experience(directory, workspace, ledger, GOAL)
    try:
        review = p0.build_review(e)
        calls = fake_qwen(monkeypatch, alternate("STOP"))
        transport = adapter.NativeAdvisoryTransport(URL)
        choice = {}
        with pytest.raises(ario_planner.PlannerChoiceEnded) as stopped:
            p0.request_with_review(e, GOAL, workspace, choice_report=choice,
                                   causal_consultation=causal_value, critique_context=c_value,
                                   **transport.options())
        assert stopped.value.report["state"] == "STOPPED_BY_AGENT_OUTPUT"
        sent = json.loads(calls[1][1][1]["content"])
        assert sent["p0_native_review"] == review["record"]
        assert sent["retained_experience"] == e.context
        assert sent["retained_gate_preview"] == e.gate_preview()
        assert sent["causal_consultation"] == causal.planner_view(causal_value)
        assert sent["critique_context"] == critique.view(c_value)
        assert ledger.read_bytes() == original
        assert transport.manifest["advisories"].keys() >= {
            "p0_native_review", "retained_experience", "retained_gate_preview", "causal_consultation", "critique_context"}
        # Mutated binding cannot reach even preflight.
        bad = copy.deepcopy(review)
        bad["record"]["authority"] = "EXECUTE"
        calls.clear()
        with pytest.raises(ValueError):
            ario_planner.request_plan(GOAL, workspace, deliberate=True, retained_experience=e.context,
                                      p0_native_review=bad, **adapter.NativeAdvisoryTransport(URL).options())
        assert not calls
    finally:
        e.close()


@pytest.mark.parametrize("finish", ["length", "unknown"])
def test_incomplete_qwen_response_does_not_make_workflow(tmp_path, monkeypatch, finish):
    ledger = prepare_both(tmp_path)
    calls = fake_qwen(monkeypatch, alternate(), finish)
    with pytest.raises(ario_planner.PlannerChoiceEnded):
        ario_planner.request_plan(GOAL, tmp_path, deliberate=True,
                                  **adapter.NativeAdvisoryTransport(URL).options())
    assert len(calls) == 2
    assert not ledger.exists()


def test_outside_pair_and_preflight_hold(tmp_path, monkeypatch):
    ledger = prepare_both(tmp_path)
    calls = fake_qwen(monkeypatch, payload("ORDINARY", basis=None))
    with pytest.raises(ario_planner.PlannerChoiceEnded):
        ario_planner.request_plan(GOAL, tmp_path, deliberate=True,
                                  **adapter.NativeAdvisoryTransport(URL).options())
    assert len(calls) == 2 and not ledger.exists()
    def hold(*args, **kwargs):
        raise budget.PlannerContextPreflightError("HOLD_TEST")
    monkeypatch.setattr(budget, "preflight_prompt_tokens", hold)
    monkeypatch.setattr(dialogue, "PINNED_MODEL_INFER", lambda *args, **kwargs: pytest.fail("model called"))
    trans = adapter.NativeAdvisoryTransport(URL)
    with pytest.raises(adapter.QwenPlannerError, match="PREFLIGHT"):
        ario_planner.request_plan(GOAL, tmp_path, deliberate=True, **trans.options())
    assert trans.manifest["status"] == "PREFLIGHT_HOLD"
    assert not ledger.exists()


def test_permission_and_transport_selection_are_not_model_inputs(tmp_path):
    prepare_both(tmp_path)
    with pytest.raises(adapter.QwenPlannerError):
        adapter.NativeAdvisoryTransport("https://example.com/v1/chat/completions")
    with pytest.raises(AgentRequestError):
        ario_planner.request_plan(GOAL, tmp_path, _model_transport=lambda body: b"")
    with pytest.raises(AgentRequestError):
        ario_planner.request_plan(GOAL, tmp_path, deliberate=True,
                                  _model_transport=lambda body: b"", _source_review_pairs=(("evil", "test"),))


def test_rere_exact_archive_rebind_reaches_native_cycle_without_execution(tmp_path, monkeypatch):
    from research import ario_mci_cycle as cycle
    from core.memory_consolidation import ledger_line_digests
    from core.planner_experience import canonical, digest
    workspace = tmp_path / "work"
    workspace.mkdir()
    ledger = prepare_both(workspace)
    directory = workspace / "experience"
    responses(monkeypatch, alternate())
    choice = {}
    workflow = ario_planner.request_plan(GOAL, workspace, deliberate=True, choice_report=choice)
    exp = Experience(directory, workspace, ledger, GOAL)
    try:
        decision = exp.begin(workflow, choice, list(ario_planner._source_review_paths(workflow)))
        with exp.execution_budget(decision):
            outcome = run_workflow(workflow, workspace, ledger)
        exp.finish(decision, outcome, {})
        scope = exp.scope
    finally:
        exp.close()
    old_ledger = ledger.read_bytes()
    # Synthetic source-bound archived audit fixture. The existing cycle's
    # byte-level rebinder, not the transport, decides whether to admit it.
    answer = "Earlier reasoning remains unresolved."
    first = {"candidate_sha256": "1"*64, "source_context_sha256": "2"*64,
             "report": {"verdict": "UNKNOWN", "reason": "Insufficient source coverage."}}
    receipt = {"first": first, "context_selection": {"selected_answer_ids": ["answer"]},
               "source_bound_review_status": "MODEL_REPORTED_UNVERIFIED"}
    audit = {"receipt": receipt}
    review = {"request_id": "goal", "audit": audit, "audit_sha256": digest(canonical(audit)),
              "answer_ref": {"record_id": "answer"}}
    def row(ident, prefix, value):
        content = prefix + canonical(value).decode("utf-8")
        return {"record_id": ident, "content": content, "content_sha256": digest(content.encode())}
    rows = [row("goal", "ARIO_GOAL_LINEAGE_V1:", {"goal_id": "goal", "user_request": GOAL}),
            {"record_id": "answer", "ario": answer},
            row("review", "ARIO_REASONING_AUDIT_V1:", review)]
    lines = [canonical(r) + b"\n" for r in rows]
    raw = b"".join(lines)
    path = tmp_path / "rere-archive.jsonl"
    path.write_bytes(raw)
    reference = {"status": "UNKNOWN", "reported_verdict": "UNKNOWN",
                 "review_scope": "SOURCE_BOUND_COMPARISON", "coverage": {"defect_established": "UNKNOWN"},
                 "source_target_answer_ids": ["answer"], "review_id": "review",
                 "review_sha256": ledger_line_digests(lines[-1])[0],
                 "receipt_sha256": digest(canonical(receipt)), "reviewed_answer_id": "answer",
                 "reviewed_draft_sha256": first["candidate_sha256"],
                 "source_context_sha256": first["source_context_sha256"]}
    packet = {"planner_scope": scope, "goal_sha256": digest(GOAL.encode()), "authority": "NONE",
              "claim_truth": "UNKNOWN", "model_use": "UNKNOWN", "coverage": "BOUNDED_SAME_GOAL",
              "archive_sha256": digest(raw), "active_goal_id": "goal",
              "items": [{"reference": reference, "historical_answers_not_proof": [
                  {"record_id": "answer", "answer_sha256": digest(answer.encode()),
                   "excerpt": answer, "total_chars": len(answer)}],
                  "reported_reason_not_proof": first["report"]["reason"]}]}
    bundle = {"packet": packet, "archive_path": str(path)}
    calls = fake_qwen(monkeypatch, alternate("STOP"))
    transport = adapter.NativeAdvisoryTransport(URL)
    result = cycle.run_step(goal=GOAL, workspace=workspace, ledger=ledger, experience_dir=directory,
                            rere_review_bundle=bundle, **transport.options())
    assert result["status"] == "STOPPED_BY_AGENT_OUTPUT"
    assert result["execution_started"] is False
    assert json.loads(calls[1][1][1]["content"])["retained_unresolved_review_advice"] == packet
    assert result["choice"]["rere_review_binding"]["status"] == "EXACT_ARCHIVE_REBOUND"
    assert path.read_bytes() == raw and ledger.read_bytes() == old_ledger
    # Wrong archive hash removes the nomination, not a fabricated substitute.
    path.write_bytes(raw + b"\n")
    calls.clear()
    result = cycle.run_step(goal=GOAL, workspace=workspace, ledger=ledger, experience_dir=directory,
                            rere_review_bundle=bundle, **adapter.NativeAdvisoryTransport(URL).options())
    assert result["choice"]["rere_review_binding"]["status"] == "NOT_ADMITTED"
    assert "retained_unresolved_review_advice" not in json.loads(calls[1][1][1]["content"])
    assert ledger.read_bytes() == old_ledger


def test_observation_change_after_transport_is_rejected(tmp_path, monkeypatch):
    ledger = prepare_both(tmp_path)
    fake_qwen(monkeypatch, alternate())
    original_infer = dialogue.PINNED_MODEL_INFER
    def mutate(*args, **kwargs):
        answer = original_infer(*args, **kwargs)
        (tmp_path / ALT["implementation_path"]).write_text("# source changed after inference\n")
        return answer
    monkeypatch.setattr(dialogue, "PINNED_MODEL_INFER", mutate)
    with pytest.raises(AgentRequestError, match="observation changed"):
        ario_planner.request_plan(GOAL, tmp_path, deliberate=True,
                                  **adapter.NativeAdvisoryTransport(URL).options())
    assert not ledger.exists()


def test_withheld_inventory_commitments_are_host_only(tmp_path, monkeypatch):
    ledger = prepare_both(tmp_path)
    calls = fake_qwen(monkeypatch, alternate())
    bodies = []
    transport = adapter.NativeAdvisoryTransport(URL)
    options = transport.options()

    def capture(body):
        bodies.append(body)
        return transport(body)

    options["_model_transport"] = capture
    choice = {}
    ario_planner.request_plan(GOAL, tmp_path, deliberate=True, choice_report=choice, **options)
    assert len(bodies) == 1 and len(calls) == 2
    request = json.loads(bodies[0])
    payload = json.loads(request["messages"][1]["content"])
    observation = payload["workspace_observation"]
    canonical = lambda obj: json.dumps(obj, ensure_ascii=False, sort_keys=True,
                                        separators=(",", ":")).encode("utf-8")
    sha = lambda obj: hashlib.sha256(canonical(obj)).hexdigest()
    baseline = choice["model_transport_receipt"]["record"]
    withheld = baseline["withheld_inventory"]
    assert withheld == {
        "entries": {"status": "RECORDED_NOT_SENT", "sha256": sha(observation["entries"])},
        "git_status": {"status": "RECORDED_NOT_SENT", "sha256": sha(observation["git_status"])},
    }
    assert baseline["native_request_sha256"] == hashlib.sha256(bodies[0]).hexdigest()
    sent = json.loads(calls[1][1][1]["content"])
    assert "withheld_inventory" not in sent
    assert "entries" not in sent["workspace_observation"]
    assert "git_status" not in sent["workspace_observation"]
    assert sent["inventory_delivery"]["entry_count"] == len(observation["entries"])
    # Change one omitted value at a time in the captured native request.
    # It must affect only the host commitment, not the model-facing bytes.
    for field in ("entries", "git_status"):
        mutated = copy.deepcopy(request)
        new_payload = copy.deepcopy(payload)
        if field == "entries":
            entries = new_payload["workspace_observation"]["entries"]
            assert entries
            entries[0] = {"synthetic_changed_inventory": True}
        else:
            new_payload["workspace_observation"][field] = {"synthetic_changed_git_status": True}
        mutated["messages"][1]["content"] = json.dumps(new_payload, ensure_ascii=False)
        new_transport = adapter.NativeAdvisoryTransport(URL)
        new_transport(canonical(mutated))
        record = new_transport.manifest
        assert record["withheld_inventory"][field]["sha256"] == sha(new_payload["workspace_observation"][field])
        assert record["withheld_inventory"][field] != withheld[field]
        other = "git_status" if field == "entries" else "entries"
        assert record["withheld_inventory"][other] == withheld[other]
        assert record["native_request_sha256"] != baseline["native_request_sha256"]
        assert record["model_request_messages_sha256"] == baseline["model_request_messages_sha256"]
        assert record["response_format_sha256"] == baseline["response_format_sha256"]
    for present in (False, True):
        optional = copy.deepcopy(payload)
        if present:
            optional["workspace_observation"]["git_status"] = None
        else:
            del optional["workspace_observation"]["git_status"]
        mutated = copy.deepcopy(request)
        mutated["messages"][1]["content"] = json.dumps(optional, ensure_ascii=False)
        new_transport = adapter.NativeAdvisoryTransport(URL)
        new_transport(canonical(mutated))
        record = new_transport.manifest
        assert record["withheld_inventory"]["git_status"] == (
            {"status": "RECORDED_NOT_SENT", "sha256": sha(None)}
            if present else {"status": "NOT_PRESENT"}
        )
        assert record["model_request_messages_sha256"] == baseline["model_request_messages_sha256"]
    assert not ledger.exists()


@pytest.mark.parametrize("kind", [
    "outer_duplicate", "inner_duplicate", "nested_duplicate", "nan", "infinity",
    "overflow_float", "deep_containers", "oversize_integer",
])
def test_native_transport_invalid_serialized_input_refused_before_preflight(tmp_path, monkeypatch, kind):
    ledger = prepare_both(tmp_path)
    calls = fake_qwen(monkeypatch, alternate())
    bodies = []
    transport = adapter.NativeAdvisoryTransport(URL)
    options = transport.options()

    def capture(body):
        bodies.append(body)
        return transport(body)

    options["_model_transport"] = capture
    ario_planner.request_plan(GOAL, tmp_path, deliberate=True, **options)
    assert len(bodies) == 1 and len(calls) == 2
    raw = bodies[0].decode("utf-8")
    request = json.loads(raw)
    user = request["messages"][1]["content"]
    if kind == "outer_duplicate":
        assert raw.startswith("{")
        invalid = ('{"model":"wrong-first-value",' + raw[1:]).encode("utf-8")
    else:
        assert user.startswith("{")
        if kind == "inner_duplicate":
            assert "goal" in json.loads(user)
            user = '{"goal":"wrong-first-value",' + user[1:]
        else:
            probe = {
                "nested_duplicate": '{"a":1,"a":2}',
                "nan": "NaN",
                "infinity": "Infinity",
                "overflow_float": "1e999",
                "deep_containers": "[" * 65 + "0" + "]" * 65,
                "oversize_integer": "1" * 4097,
            }[kind]
            user = user[:-1] + ',"synthetic_parser_probe":' + probe + "}"
        request["messages"][1]["content"] = user
        invalid = json.dumps(request, ensure_ascii=False).encode("utf-8")
    calls.clear()
    fresh = adapter.NativeAdvisoryTransport(URL)
    with pytest.raises(adapter.QwenPlannerError, match="HOLD_NATIVE_ADVICE_REQUEST_INVALID"):
        fresh(invalid)
    assert calls == []
    assert fresh.manifest["status"] == "NOT_SENT"
    assert not ledger.exists()


def _captured_native_body(tmp_path, monkeypatch):
    ledger = prepare_both(tmp_path)
    calls = fake_qwen(monkeypatch, alternate())
    bodies = []
    transport = adapter.NativeAdvisoryTransport(URL)
    options = transport.options()

    def capture(body):
        bodies.append(body)
        return transport(body)

    options["_model_transport"] = capture
    ario_planner.request_plan(GOAL, tmp_path, deliberate=True, **options)
    assert len(bodies) == 1 and len(calls) == 2 and not ledger.exists()
    calls.clear()
    return bodies[0], transport.manifest, calls, ledger


@pytest.mark.parametrize("field", ["implementation_path", "test_path"])
def test_disjoint_native_schema_scope_refuses_before_preflight(tmp_path, monkeypatch, field):
    raw, baseline, calls, ledger = _captured_native_body(tmp_path, monkeypatch)
    request = json.loads(raw)
    props = [choice["properties"]["recommendation"]["properties"]
             for choice in request["format"]["anyOf"]
             if choice["properties"]["recommendation"].get("type") == "object"]
    assert props
    for p in props:
        p[field]["enum"] = ["unsupported/path.py"]
    fresh = adapter.NativeAdvisoryTransport(URL)
    with pytest.raises(adapter.QwenPlannerError, match="HOLD_NATIVE_ADVICE_SOURCE_SCOPE"):
        fresh(json.dumps(request, ensure_ascii=False).encode("utf-8"))
    assert calls == [] and not ledger.exists()
    assert fresh.manifest["status"] == "NOT_SENT"

    # A nonempty intersection must not become a HOLD or broaden source scope.
    for p in props:
        p[field]["enum"].append(ALT[field])
    allowed = adapter.NativeAdvisoryTransport(URL)
    allowed(json.dumps(request, ensure_ascii=False).encode("utf-8"))
    assert len(calls) == 2
    assert allowed.manifest["model_request_messages_sha256"] == baseline["model_request_messages_sha256"]
    assert allowed.manifest["response_format_sha256"] == baseline["response_format_sha256"]
    assert not ledger.exists()


@pytest.mark.parametrize("phase", ["preflight", "provider"])
def test_native_transport_consumed_on_attempt_without_automatic_retry(tmp_path, monkeypatch, phase):
    raw, _, calls, ledger = _captured_native_body(tmp_path, monkeypatch)
    attempts = []

    def hold(*args, **kwargs):
        attempts.append("preflight")
        raise budget.PlannerContextPreflightError("HOLD_TEST")

    def fail(*args, **kwargs):
        attempts.append("provider")
        raise OSError("synthetic transport loss")

    if phase == "preflight":
        monkeypatch.setattr(budget, "preflight_prompt_tokens", hold)
        monkeypatch.setattr(dialogue, "PINNED_MODEL_INFER", lambda *a, **k: pytest.fail("unexpected provider"))
        code, status = "HOLD_NATIVE_ADVICE_PREFLIGHT", "PREFLIGHT_HOLD"
    else:
        monkeypatch.setattr(dialogue, "PINNED_MODEL_INFER", fail)
        code, status = "HOLD_NATIVE_ADVICE_INFERENCE", "INFERENCE_FAILED"
    transport = adapter.NativeAdvisoryTransport(URL)
    with pytest.raises(adapter.QwenPlannerError, match=code):
        transport(raw)
    assert attempts == [phase]
    assert transport.manifest["status"] == status
    receipt = copy.deepcopy(transport.manifest)
    with pytest.raises(adapter.QwenPlannerError, match="HOLD_NATIVE_ADVICE_ALREADY_CALLED"):
        transport(raw)
    assert attempts == [phase] and transport.manifest == receipt and not ledger.exists()
