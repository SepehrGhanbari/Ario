from __future__ import annotations

import json
from pathlib import Path

import pytest

from research import ario_qwen_context_budget as budget


def observation():
    return {
        "entries": [
            {"path": "implementation", "kind": "directory"},
            {"path": "implementation/ario_planner.py", "kind": "file"},
        ],
        "entries_truncated": True,
        "git_status": {"ok": True, "stdout": "main", "stderr": ""},
        "planning_context": [
            {
                "path": "implementation/ario_planner.py",
                "content": "def build_observation(workspace):\n    return {}\n",
                "truncated": True,
                "source_sha256": None,
            },
            {
                "path": "implementation/tests/test_planner_runtime.py",
                "content": "def test_plan():\n    assert True\n",
                "truncated": False,
                "source_sha256": "a" * 64,
            },
        ],
    }


def build():
    return budget.build_planner_payload(
        "Inspect the bounded Planner.",
        observation(),
        basis_examples=[{"path": "implementation/ario_planner.py", "quote": "def build_observation"}],
        cognitive_dialogue_memory=(
            "record_id=1 epistemic_status=EXTERNAL_TESTIMONY; "
            "record_id=2 epistemic_status=INTERNAL_HYPOTHESIS"
        ),
        allowed_pairs=((
            "implementation/ario_planner.py",
            "implementation/tests/test_planner_runtime.py",
        ),),
        maximum_steps=4,
        execute_requested=False,
    )


def test_compact_payload_sends_each_excerpt_once_and_omits_inventory():
    payload, manifest = build()

    assert "workspace_observation" not in payload
    assert "entries" not in payload
    assert "entries_truncated" not in payload
    assert "git_status" not in payload
    assert len(payload["planning_context"]) == 2
    assert payload["planning_context"] == observation()["planning_context"]
    assert payload["planning_context"][0]["truncated"] is True
    assert payload["planning_context"][0]["source_sha256"] is None
    assert payload["planning_context"][1]["source_sha256"] == "a" * 64
    assert payload["cognitive_dialogue_memory"] == (
        "record_id=1 epistemic_status=EXTERNAL_TESTIMONY; "
        "record_id=2 epistemic_status=INTERNAL_HYPOTHESIS"
    )

    assert manifest["inventory"] == {
        "status": "RECORDED_NOT_SENT",
        "entry_count": 2,
        "entries_truncated": True,
    }
    first, second = manifest["planning_context"]
    assert first["status"] == second["status"] == "SENT_ONCE"
    assert first["source_sha256"] is None
    assert first["context_sha256"] == __import__("hashlib").sha256(
        payload["planning_context"][0]["content"].encode("utf-8")
    ).hexdigest()
    assert second["source_sha256"] == "a" * 64
    assert second["context_sha256"] != second["source_sha256"]
    assert manifest["cognitive_dialogue_memory"]["status"] == "SENT_UNCHANGED"
    assert len(budget.planner_messages(payload)) == 1


def test_missing_truncation_metadata_fails_closed():
    broken = observation()
    del broken["planning_context"][0]["truncated"]
    with pytest.raises(budget.PlannerContextPreflightError) as exc:
        budget.build_planner_payload(
            "goal",
            broken,
            basis_examples=[],
            cognitive_dialogue_memory="",
            allowed_pairs=(),
            maximum_steps=1,
            execute_requested=False,
        )
    assert exc.value.code == "HOLD_PLANNER_CONTEXT_PROVENANCE_INVALID"


def test_duplicate_excerpt_path_fails_closed():
    broken = observation()
    broken["planning_context"].append(dict(broken["planning_context"][0]))
    with pytest.raises(budget.PlannerContextPreflightError) as exc:
        budget.build_planner_payload(
            "goal",
            broken,
            basis_examples=[],
            cognitive_dialogue_memory="",
            allowed_pairs=(),
            maximum_steps=1,
            execute_requested=False,
        )
    assert exc.value.code == "HOLD_PLANNER_CONTEXT_PROVENANCE_INVALID"


def test_schema_is_transported_as_json_schema_response_format():
    schema = {
        "anyOf": [
            {
                "type": "object",
                "properties": {"intent": {"type": "string", "enum": ["STOP"]}},
                "required": ["intent"],
                "additionalProperties": False,
            }
        ]
    }
    response_format = budget.planner_response_format(schema)
    assert response_format == {
        "type": "json_schema",
        "json_schema": {
            "name": "ario_planner_choice",
            "strict": True,
            "schema": schema,
        },
    }


def test_context_manifest_is_written_atomically_to_runner_temp(tmp_path):
    _, manifest = build()
    path = budget.write_context_manifest(
        manifest, run_id="52605678893", runner_temp=tmp_path
    )
    assert path == tmp_path / "ario-planner-context-52605678893.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["inventory"]["status"] == "RECORDED_NOT_SENT"
    assert not (tmp_path / "ario-planner-context-52605678893.json.tmp").exists()


class FakeResponse:
    def __init__(self, payload):
        self.raw = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit):
        return self.raw[:limit]


class FakeOpener:
    def __init__(self, token_count, server_token_count=None):
        self.token_count = token_count
        self.server_token_count = token_count if server_token_count is None else server_token_count
        self.calls = []

    def open(self, request, timeout=0):
        body = json.loads(request.data.decode("utf-8"))
        self.calls.append((request.full_url, body, timeout))
        if request.full_url.endswith("/apply-template"):
            assert body["messages"] == [{"role": "user", "content": "Hello"}]
            assert body["max_tokens"] == 2_800
            return FakeResponse({"prompt": "<|im_start|>user\\nHello<|im_end|>\\n<|im_start|>assistant"})
        if request.full_url.endswith("/tokenize"):
            assert body == {
                "content": "<|im_start|>user\\nHello<|im_end|>\\n<|im_start|>assistant",
                "add_special": True,
                "parse_special": True,
            }
            return FakeResponse({"tokens": list(range(self.token_count))})
        if request.full_url.endswith("/v1/chat/completions/input_tokens"):
            assert body["messages"] == [{"role": "user", "content": "Hello"}]
            assert body["max_tokens"] == 2_800
            return FakeResponse({"input_tokens": self.server_token_count})
        raise AssertionError("unexpected endpoint: " + request.full_url)


def test_exact_llama_template_token_count_passes_at_8976(monkeypatch):
    fake = FakeOpener(8_976)
    monkeypatch.setattr("urllib.request.build_opener", lambda *args, **kwargs: fake)
    result = budget.preflight_prompt_tokens(
        [{"role": "user", "content": "Hello"}],
        "http://127.0.0.1:18080/v1/chat/completions",
        context_window=12_288,
        max_output_tokens=2_800,
        reserve_tokens=512,
    )
    assert result["status"] == "WITHIN_BUDGET"
    assert result["prompt_tokens"] == 8_976
    assert result["total_reserved_tokens"] == 12_288
    assert result["remaining_tokens"] == 0
    assert [call[0].rsplit("/", 1)[-1] for call in fake.calls] == [
        "apply-template",
        "tokenize",
        "input_tokens",
    ]
    assert result["tokenizer_tokens"] == result["server_input_tokens"] == 8_976


def test_exact_llama_template_token_count_holds_at_8977_before_completion(monkeypatch):
    fake = FakeOpener(8_977)
    monkeypatch.setattr("urllib.request.build_opener", lambda *args, **kwargs: fake)
    with pytest.raises(budget.PlannerContextPreflightError) as exc:
        budget.preflight_prompt_tokens(
            [{"role": "user", "content": "Hello"}],
            "http://127.0.0.1:18080/v1/chat/completions",
            context_window=12_288,
            max_output_tokens=2_800,
            reserve_tokens=512,
        )
    assert exc.value.code == "HOLD_PLANNER_CONTEXT_BUDGET"
    assert exc.value.diagnostic["prompt_tokens"] == 8_977
    assert exc.value.diagnostic["total_reserved_tokens"] == 12_289
    assert len(fake.calls) == 3
    assert all(not call[0].endswith("/v1/chat/completions") for call in fake.calls)



def test_chat_token_count_mismatch_holds_before_inference(monkeypatch):
    fake = FakeOpener(8_976, server_token_count=8_977)
    monkeypatch.setattr("urllib.request.build_opener", lambda *args, **kwargs: fake)
    with pytest.raises(budget.PlannerContextPreflightError) as exc:
        budget.preflight_prompt_tokens(
            [{"role": "user", "content": "Hello"}],
            "http://127.0.0.1:18080/v1/chat/completions",
            context_window=12_288,
            max_output_tokens=2_800,
            reserve_tokens=512,
        )
    assert exc.value.code == "HOLD_PLANNER_TOKEN_COUNT_MISMATCH"
    assert exc.value.diagnostic == {
        "tokenize_tokens": 8_976,
        "chat_completions_input_tokens": 8_977,
    }

def test_tokenizer_failure_holds_without_fallback(monkeypatch):
    class FailingOpener:
        def __init__(self):
            self.calls = 0

        def open(self, request, timeout=0):
            self.calls += 1
            if request.full_url.endswith("/apply-template"):
                return FakeResponse({"prompt": "rendered"})
            raise RuntimeError("tokenizer unavailable")

    fake = FailingOpener()
    monkeypatch.setattr("urllib.request.build_opener", lambda *args, **kwargs: fake)
    with pytest.raises(budget.PlannerContextPreflightError) as exc:
        budget.preflight_prompt_tokens(
            [{"role": "user", "content": "Hello"}],
            "http://127.0.0.1:18080/v1/chat/completions",
        )
    assert exc.value.code == "HOLD_PLANNER_TOKEN_PREFLIGHT_UNAVAILABLE"
    assert fake.calls == 2
