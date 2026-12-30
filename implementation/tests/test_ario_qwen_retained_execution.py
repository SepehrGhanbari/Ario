import io
import json
import zipfile

import pytest

from core.ledger_memory_bridge import EpistemicLedgerBridge
from core.memory_snapshot import encode_cognitive_memory_snapshot
from research import ario_qwen_retained_execution as retained
from research import ario_qwen_dialogue as dialogue
from research import ario_qwen_cognitive_memory as memory
from research import ario_qwen_context_budget as budget


def archive(ledger, snapshot):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("ario-agent-execution-123.jsonl", ledger)
        z.writestr("ario-agent-execution-123.cognitive-memory.json", snapshot)
    return out.getvalue()


def fixture(tmp_path, exit_code=0):
    events = [
        {"event": "TASK_STARTED", "task_id": "t", "goal": "check"},
        {"event": "STEP_OBSERVED", "task_id": "t", "step_id": "s", "tool": "run_tests",
         "status": "COMPLETED", "result": {"exit_code": exit_code, "stdout": "example test"}},
        {"event": "TASK_FINISHED", "task_id": "t", "status": "COMPLETED"},
    ]
    raw = ("\n".join(json.dumps(e) for e in events) + "\n").encode()
    p = tmp_path / "ledger.jsonl"
    p.write_bytes(raw)
    bridge = EpistemicLedgerBridge()
    bridge.ingest_agent_ledger(p)
    snap = encode_cognitive_memory_snapshot(bridge.engine, bridge.guard)
    ref = {"run_id": "123", "source_commit": "a"*40, "reply_comment_id": 11,
           "owner_comment_id": 10, "ledger_sha256": retained.digest(raw),
           "snapshot_sha256": retained.digest(snap)}
    return ref, raw, snap


def test_restored_snapshot_and_raw_replay_inform_next_packet(tmp_path):
    ref, raw, snap = fixture(tmp_path)
    projection = retained.restore_projection(ref, archive(raw, snap))
    assert projection["status"] == "RESTORED_LEDGER_BOUND_REPORTS"
    assert projection["reports"][0]["exit_code"] == 0
    assert projection["action_authorization"] == "NONE"
    assert projection["model_use"] == "UNKNOWN"
    payload, manifest = budget.build_planner_payload(
        "Check", {"planning_context": [{"path": "source.py", "content": "x", "truncated": False, "source_sha256": None}], "entries": []},
        basis_examples=[], cognitive_dialogue_memory="memory", allowed_pairs=[],
        maximum_steps=8, execute_requested=False, retained_execution=projection)
    assert payload["retained_execution"] == projection
    assert manifest["retained_execution"]["status"] == "INCLUDED_IN_REQUEST_NOT_PROVEN_USED"
    assert payload["limits"]["execution_authority"] == "NONE"


def test_changed_bytes_or_independently_valid_wrong_snapshot_fail(tmp_path):
    ref, raw, snap = fixture(tmp_path)
    with pytest.raises(ValueError, match="DIGEST_MISMATCH"):
        retained.restore_projection(ref, archive(raw + b" ", snap))
    _, _, wrong = fixture(tmp_path, 1)
    with pytest.raises(ValueError, match="REPLAY_MISMATCH"):
        retained.restore_projection({**ref, "snapshot_sha256": retained.digest(wrong)}, archive(raw, wrong))


def _row(i, body, login):
    return {"id": i, "body": body, "user": {"login": login},
            "created_at": f"2026-12-30T10:00:{i:02d}Z"}


def test_nomination_bound_to_prior_execute_and_checkpoint(tmp_path):
    ref, _, _ = fixture(tmp_path)
    first = _row(10, "/qwen /execute check", dialogue.OWNER_LOGIN)
    checkpoint, _ = memory.dialogue_ledger_checkpoint([first], first, 10)
    response = f"""## Ario Agent / Workflow execution receipt
- Runtime status: COMPLETED
- Ledger SHA-256: {ref['ledger_sha256']}
- Cognitive snapshot SHA-256: {ref['snapshot_sha256']}
## Qwen post-execution review
Historical review."""
    bot = _row(11, dialogue.render_comment(response, 10, "123", "a"*40, "stop",
                  memory_checkpoint_sha256=checkpoint), dialogue.BOT_LOGIN)
    current = _row(12, "/qwen /plan next", dialogue.OWNER_LOGIN)
    assert retained.nominate([first, bot], current, 12) == ref
    # Tampering and uncheckpointed reply cannot become retained execution.
    tampered = {**bot, "body": bot["body"].replace("Historical review", "Changed review")}
    assert retained.load_prior([first, tampered], current, 12, "dummy")["status"] == "PRIOR_EXECUTION_UNAVAILABLE_OR_INVALID"
    fake = {**bot, "user": {"login": "not-the-bot"}}
    assert retained.nominate([first, fake], current, 12) is None


def test_wrong_run_scope_does_not_download(monkeypatch, tmp_path):
    ref, _, _ = fixture(tmp_path)
    monkeypatch.setattr(dialogue, "_api_request", lambda *args: {"id": 123, "head_sha": "b"*40})
    monkeypatch.setattr(retained, "_download", lambda *args: pytest.fail("download attempted"))
    with pytest.raises(ValueError, match="SCOPE_MISMATCH"):
        retained.fetch_archive(ref, "dummy")


def test_unavailable_archive_explicit(monkeypatch):
    monkeypatch.setattr(retained, "nominate", lambda *args: {"run_id": "123"})
    def unavailable(*args):
        raise ValueError("missing")
    monkeypatch.setattr(retained, "fetch_archive", unavailable)
    assert retained.load_prior([], {}, 1, "dummy") == {
        "status": "PRIOR_EXECUTION_UNAVAILABLE_OR_INVALID", "action_authorization": "NONE"}


def test_exact_run_artifact_digest_and_scope(monkeypatch, tmp_path):
    ref, raw, snap = fixture(tmp_path)
    zipped = archive(raw, snap)
    listing = {"total_count": 1, "artifacts": [
        {"id": 83, "name": "ario-qwen-execution-diagnostics-123", "expired": False,
         "size_in_bytes": len(zipped), "digest": "sha256:" + retained.digest(zipped)}]}
    run = {"id": 123, "head_sha": "a"*40, "event": "issue_comment", "conclusion": "success",
           "path": ".github/workflows/ario-qwen-dialogue.yml",
           "actor": {"login": dialogue.OWNER_LOGIN}}
    monkeypatch.setattr(dialogue, "_api_request", lambda path, token: listing if "artifacts?" in path else run)
    monkeypatch.setattr(retained, "_download", lambda artifact_id, token: zipped)
    assert retained.fetch_archive(ref, "dummy") == zipped
    listing["artifacts"][0]["digest"] = "sha256:" + "b"*64
    with pytest.raises(ValueError, match="ARCHIVE_DIGEST_MISMATCH"):
        retained.fetch_archive(ref, "dummy")


def test_live_adapter_preflights_the_retained_projection(monkeypatch, tmp_path):
    from research import ario_qwen_repository_dialogue as repository
    ref, raw, snap = fixture(tmp_path)
    projection = retained.restore_projection(ref, archive(raw, snap))
    monkeypatch.setattr(dialogue, "CURRENT_RETAINED_EXECUTION", projection)
    calls = []
    def preflight(messages, *args, **kwargs):
        calls.append(messages)
        raise budget.PlannerContextPreflightError("HOLD_TEST_PREVIEW")
    monkeypatch.setattr(budget, "preflight_prompt_tokens", preflight)
    monkeypatch.setattr(repository, "ORIGINAL_INFER", lambda *args, **kwargs: pytest.fail("model invoked"))
    reply, _ = repository.infer_with_repository([{"role": "user", "content": "/plan check current source"}])
    assert "HOLD_TEST_PREVIEW" in reply
    assert json.loads(calls[0][1]["content"])["retained_execution"] == projection
    assert json.loads(calls[0][1]["content"])["limits"]["execution_authority"] == "NONE"
