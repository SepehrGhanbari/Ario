from research import ario_open_inquiry_guidance as guidance
from research import ario_qwen_dialogue
from research import ario_qwen_repository_dialogue
from research import ario_semantic_critique


def test_guidance_allows_positive_negative_and_open_conclusions():
    text = " ".join(guidance.OPEN_INQUIRY_GUIDANCE.split())
    assert "affirmative, negative, or agnostic conclusion" in text
    assert "positive or negative hypotheses" in text
    assert "When the argument and evidence support an affirmative conclusion" in text
    assert "When they support a negative conclusion" in text
    assert "Do not force UNKNOWN into a negative conclusion" in text


def test_guidance_rejects_routine_disclaimer_insertion_not_specific_evidence_limits():
    text = " ".join(guidance.OPEN_INQUIRY_GUIDANCE.split())
    assert "Do not append formulaic disclaimers" in text
    assert "when it materially affects the specific claim" in text
    assert "state precisely what the limitation does and does not affect" in text


def test_guidance_is_idempotent_and_type_checked():
    base = "Research system prompt."
    once = guidance.with_open_inquiry_guidance(base)
    twice = guidance.with_open_inquiry_guidance(once)
    assert once == twice
    assert once.count(guidance.OPEN_INQUIRY_GUIDANCE_MARKER) == 1
    try:
        guidance.with_open_inquiry_guidance(None)
    except TypeError as exc:
        assert "system_prompt must be a string" in str(exc)
    else:
        raise AssertionError("non-string system prompts must be rejected")


def test_primary_research_prompts_include_shared_guidance():
    prompts = (
        ario_qwen_dialogue.SYSTEM_PROMPT,
        ario_qwen_repository_dialogue.REPOSITORY_SYSTEM_PROMPT,
        ario_semantic_critique.SYSTEM,
    )
    for prompt in prompts:
        assert guidance.OPEN_INQUIRY_GUIDANCE_MARKER in prompt
        assert "affirmative, negative, or agnostic conclusion" in prompt
    assert "Do not claim that this dialogue establishes consciousness" not in ario_qwen_dialogue.SYSTEM_PROMPT


def test_fixed_fast_memory_ablation_prompts_are_not_mutated():
    assert guidance.OPEN_INQUIRY_GUIDANCE_MARKER not in ario_qwen_repository_dialogue.FAST_MEMORY_ISSUE_ONLY_SYSTEM_PROMPT
    assert guidance.OPEN_INQUIRY_GUIDANCE_MARKER not in ario_qwen_repository_dialogue.FAST_MEMORY_ABLATION_SYSTEM_PROMPT


def test_semantic_critique_finishes_with_json_contract():
    prompt = ario_semantic_critique.SYSTEM
    marker = guidance.OPEN_INQUIRY_GUIDANCE_MARKER
    assert prompt.count(marker) == 1
    assert prompt.rstrip().endswith("Output JSON only.")
    final_rules = prompt.split(marker, 1)[1]
    assert "existing argument, counterargument and proposal string fields" in final_rules
    assert "No extra fields or prose outside the JSON object" in final_rules


def test_semantic_critique_native_request_and_response_contract(monkeypatch):
    import io
    from email.message import Message
    import json
    import pytest

    critique = ario_semantic_critique
    context = {"lines": [{"line": 1, "text": "A first-person report is evidence to examine."}]}
    opinion = {
        "decision": "CRITIQUE", "kind": "PHILOSOPHICAL", "line": 1,
        "argument": "An affirmative conclusion can be argued from convergent evidence.",
        "counterargument": "The evidence may also admit a competing interpretation.",
        "proposal": "Compare the implications of both hypotheses with new observations.",
        "related": 0, "relation": "No candidate was supplied.", "related_quote": "",
    }
    replies = [json.dumps(opinion), '{"decision":"NO_FINDING"}',
               json.dumps(opinion) + "\nAdditional prose.",
               json.dumps(dict(opinion, conclusion="extra field")),
               json.dumps(dict(opinion, line=2))]
    requests = []

    class FixedResponse:
        def open(self, request, timeout):
            requests.append(json.loads(request.data))
            response = io.BytesIO(json.dumps({
                "choices": [{"message": {"content": replies.pop(0)}}],
            }).encode())
            response.headers = Message()
            return response

    monkeypatch.setattr(critique.urllib.request, "build_opener",
                        lambda *args: FixedResponse())
    assert critique.infer(context, []) == opinion
    assert critique.infer(context, []) == {"decision": "NO_FINDING"}
    for _ in range(3):
        with pytest.raises(ValueError):
            critique.infer(context, [])
    assert len(requests) == 5
    for request in requests:
        assert request["messages"][0]["content"] == critique.SYSTEM
        assert json.loads(request["messages"][1]["content"])["source"] == context
        assert request["response_format"] == {"type": "json_object"}
