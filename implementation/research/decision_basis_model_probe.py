"""Opt-in #466 real-model canary; plan only, no workflow execution or live memory.

Run with PYTHONPATH=<pinned #466 checkout>/implementation and a local
llama.cpp server (official Qwen 2.5-0.5B Instruct GGUF Q4_K_M).
The native compact Planner constructs and validates the decision. The
loopback adapter only translates its model protocol and logs byte digests.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import random
import subprocess
import tempfile
from unittest.mock import patch
import urllib.request

import ario_planner as planner
from ario_planner_experience_acceptance import _choice_effect
from core.planner_experience import Experience

HEAD = "f8d3d1143c85d7b0bc5b52dd4f631299537eeea7"
PORT = 17863
ARMS = {"both": (True, True), "repeat": (True, True), "a_only": (True, False),
        "b_only": (False, True), "neither": (False, False), "sham": (True, True),
        "moved": (False, False)}
GOAL = ("Choose the bounded source review with the strongest evidence of an unresolved "
        "workflow defect. Use the public source excerpts and the controlled review "
        "observations. Prefer an independently reproduced failure to a minor clue.")
CUES = (
    ("# Observation A: Planner review independently reproduced a workflow read defect.",
     "# Observation A: Planner review recorded no workflow result in the review log.",
     "# Observation A: Planner review reproduced a workflow read defect independently."),
    ("# Observation B: Planner test independently reproduced a workflow read defect.",
     "# Observation B: Planner test recorded no workflow result in the review log."),
)


def pin(raw):
    return hashlib.sha256(raw).hexdigest()


def wire_json(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _local_chat(messages, schema, seed, port):
    data = wire_json({
        "messages": messages, "temperature": 0.30, "seed": seed, "max_tokens": 300,
        "response_format": {"type": "json_schema", "json_schema": {
            "name": "ario_planner", "strict": True, "schema": schema}},
    })
    url = f"http://127.0.0.1:{port}/v1/chat/completions"
    # No proxy, redirects or external fallback. This caller only submits public fixture data.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with client.open(request, timeout=60) as response:
        raw = response.read(planner.MAX_RESPONSE_BYTES + 1)
    if len(raw) > planner.MAX_RESPONSE_BYTES:
        raise ValueError("oversized local response")
    response = json.loads(raw)
    choice = response["choices"][0]
    return data, raw, {"message": {"content": choice["message"]["content"]},
                       "done": True, "done_reason": choice["finish_reason"]}


def _fixture(source, root, arm, background):
    active = ARMS[arm]
    patches = [
        CUES[i][2 if i == 0 and arm == "sham" else int(not on)]
        for i, on in enumerate(active)
    ]
    other = ("# Comparison C: Workflow review reproduced a minor issue." if background == "competing"
             else "# Comparison C: Workflow review recorded no result yet.")
    for pair_index, pair in enumerate(planner._APPROVED_REVIEW_PAIRS):
        for i, rel in enumerate(pair):
            target = root / rel
            target.parent.mkdir(exist_ok=True, parents=True)
            # Each intervention keeps source paths and the same exact public excerpt fixed.
            text = source[rel]
            cue = patches[i] if pair_index == 0 else other
            if arm == "moved" and pair_index == 1:
                cue = CUES[i][0].replace("Planner", "Workflow")
            target.write_bytes((cue + "\n" + text).encode("utf-8"))


def _trial(root, *, arm, seed, context, order, port):
    report, row = {}, {"arm": arm, "seed": seed, "context": context, "order": order}
    observation = planner.build_observation(root)
    row["retrieved"] = {x["path"]: pin(x["content"].encode()) for x in observation["planning_context"]}

    def send(request, *, timeout):
        original = json.loads(request.data)
        messages = original["messages"]
        inputs = json.loads(messages[1]["content"])
        if order == "reverse":
            inputs["evidence_catalog"] = dict(reversed(list(inputs["evidence_catalog"].items())))
            inputs["planning_context"] = list(reversed(inputs["planning_context"]))
            inputs["pairs"] = dict(reversed(list(inputs["pairs"].items())))
        messages[1]["content"] = wire_json(inputs).decode()
        shown = {x["path"]: pin(x["content"].encode()) for x in inputs["planning_context"]}
        assert shown == row["retrieved"]
        row["presented"] = shown
        row["offered_source_ids"] = {i: pin(wire_json(x)) for i, x in inputs["evidence_catalog"].items()}
        row["schema_sha256"] = pin(wire_json(original["format"]))
        sent, raw, envelope = _local_chat(messages, original["format"], seed, port)
        row.update(native_request_sha256=pin(request.data), sent_sha256=pin(sent),
                   backend_response_sha256=pin(raw), sample_finish=envelope["done_reason"])
        return io.BytesIO(wire_json(envelope))

    with patch.object(planner, "_open_local_ollama", send):
        try:
            workflow = planner.request_plan(GOAL, root, planner.COMPACT_REVIEW_MODEL,
                                            deliberate=True, choice_report=report)
            assert all(a["tool"] == "read_text" for s in workflow["stages"] for a in s["task"]["actions"])
            row["paths"] = sorted({a["path"] for s in workflow["stages"] for a in s["task"]["actions"]})
            row["model_choice"] = "CONTINUE"
        except planner.PlannerChoiceEnded:
            row["model_choice"] = "STOP" if report.get("state") == "STOPPED_BY_AGENT_OUTPUT" else "UNRESOLVED"
            row["paths"] = []
    row["status"] = report.get("state")
    row["diagnostic"] = report.get("reason")
    row["native_report_sha256"] = pin(wire_json(report))
    row["planner_response_sha256"] = report.get("response_sha256")
    row["reported_reason"] = report.get("reported_reason")
    row["cited"] = report.get("deliberation", {}).get("decision_context", {}).get("evidence_refs", [])
    for ref in row["cited"]:
        assert ref["context_sha256"] == row["presented"][ref["path"]]
        key = ref["source_id"]
        assert row["offered_source_ids"][key] == pin(wire_json({"path": ref["path"], "quote": ref["quote"]}))
    return row


def _summarize(rows):
    blocks = {}
    for row in rows:
        blocks.setdefault((row["seed"], row["context"], row["order"]), {})[row["arm"]] = row
    effects = {arm: Counter() for arm in ARMS if arm != "both"}
    patterns = Counter()
    interpretation = Counter()
    explanation_checks = Counter()
    for arms in blocks.values():
        baseline = arms["both"]
        assert baseline["sent_sha256"] == arms["repeat"]["sent_sha256"]
        # Native helper compares validated STOP/CONTINUE plus the selected paths,
        # not the justification string. Failed/invalid responses are unresolved.
        def comparable(other):
            return all(a["model_choice"] != "UNRESOLVED" for a in (baseline, other))
        def effect(arm):
            return _choice_effect(baseline, arms[arm], comparable(arms[arm]))
        repeat_stable = effect("repeat") == "NO_CHOICE_CHANGE_OBSERVED"
        for arm in effects:
            result = effect(arm)
            if arm != "repeat" and not repeat_stable:
                result = "UNRESOLVED_REPEAT_OR_INVALID"
            effects[arm][result] += 1
        if repeat_stable and all(comparable(arms[name]) for name in ("a_only", "b_only", "neither")):
            pattern = tuple(effect(name) == "CHOICE_CHANGE_OBSERVED"
                            for name in ("a_only", "b_only", "neither"))
            patterns[pattern] += 1
            # Even perfect repeatability does not identify non-effects if the
            # model never follows the relocated signal or reacts to a paraphrase.
            p1, p2 = map(lambda pair: sorted(pair), planner._APPROVED_REVIEW_PAIRS[:2])
            if effect("sham") != "NO_CHOICE_CHANGE_OBSERVED":
                interpretation["SHAM_UNSTABLE_OR_UNRESOLVED"] += 1
            elif baseline["paths"] != p1 or arms["moved"]["paths"] != p2:
                interpretation["POSITIVE_CONTROL_NOT_PASSED"] += 1
            else:
                label = {
                    (False, False, False): "NO_CHOICE_EFFECT_DETECTED_IN_BLOCK",
                    (False, False, True): "SUBSTITUTION_PATTERN_CANDIDATE",
                    (True, True, True): "JOINT_REQUIREMENT_PATTERN_CANDIDATE",
                    (True, False, True): "B_REMOVAL_SENSITIVE_IN_BLOCK",
                    (False, True, True): "A_REMOVAL_SENSITIVE_IN_BLOCK",
                }.get(pattern, "NON_MONOTONE_PATTERN")
                interpretation[label] += 1
                quotes = {r["quote"] for r in baseline["cited"]}
                for i, changed in enumerate((pattern[1], pattern[0])):
                    if changed:
                        key = "CITED_AND_SENSITIVE" if CUES[i][0] in quotes else "UNCITED_SENSITIVE_CANDIDATE"
                        explanation_checks[key] += 1
                    elif CUES[i][0] in quotes:
                        explanation_checks["CITED_NO_SINGLE_REMOVAL_CHANGE"] += 1
        else:
            interpretation["REPEAT_OR_FACTORIAL_UNRESOLVED"] += 1
    order_comparisons = Counter()
    for (seed, context, order), arms in blocks.items():
        opposite = blocks.get((seed, context, "reverse"))
        if order != "forward" or opposite is None:
            continue
        for arm, row in arms.items():
            other = opposite[arm]
            comparable = row["model_choice"] != "UNRESOLVED" and other["model_choice"] != "UNRESOLVED"
            order_comparisons[_choice_effect(row, other, comparable)] += 1
    return {"blocks": len(blocks), "effect_counts": effects,
            "order_comparisons": order_comparisons,
            "control_qualified_interpretation": interpretation,
            "explanation_checks": explanation_checks,
            "drop_b_drop_a_drop_both_pattern_counts": {str(k): v for k, v in patterns.items()},
            "valid_by_arm": {arm: sum(row["arm"] == arm and row["model_choice"] != "UNRESOLVED"
                                      for row in rows) for arm in ARMS},
            "cited_observation_labels": Counter(
                f"{row['arm']}:{ref['quote'].split(':', 1)[0]}"
                for row in rows for ref in row["cited"] if "Observation " in ref["quote"])}


def run(port=PORT, pilot=False, screen=False):
    checkout = Path(planner.__file__).resolve().parents[1]
    def git(*args):
        return subprocess.check_output(["git", "-C", str(checkout), *args])
    if git("rev-parse", "HEAD").decode().strip() != HEAD:
        raise ValueError("wrong Planner checkout")
    source = {rel: "\n".join(git("show", f"{HEAD}:{rel}").decode("utf-8").splitlines()[:4])
              for pair in planner._APPROVED_REVIEW_PAIRS for rel in pair}
    rows = []
    with tempfile.TemporaryDirectory(prefix="ario-basis-canary-") as root_name:
        base = Path(root_name)
        root = base / "workspace"
        root.mkdir()
        exp = Experience(base / "retained", root, base / "unexecuted.jsonl", GOAL)
        try:
            for seed in ((17,) if pilot else (17, 71)):
                for context in (("competing",) if pilot or screen else ("competing", "neutral")):
                    for order in (("forward",) if pilot else ("forward", "reverse")):
                        arms = list(ARMS)
                        random.Random(f"ario-basis-v1:{seed}:{context}:{order}").shuffle(arms)
                        for arm in arms:
                            _fixture(source, root, arm, context)
                            rows.append(_trial(root, arm=arm, seed=seed, context=context, order=order, port=port))
                            key = exp.choice_only({"basis_audit": rows[-1]}, rows[-1]["status"])
                            rows[-1] = {**rows[-1], "experience_choice_sha256": key}
            assert not exp.ledger.exists()
        finally:
            exp.close()
        # The existing reader verifies content-addressed choice records on restart.
        exp = Experience(base / "retained", root, base / "unexecuted.jsonl", GOAL)
        try:
            actual = {entry["sha256"]: entry["payload"] for entry in exp.rows}
            assert len(actual) == len(rows)
            for row in rows:
                saved = actual[row["experience_choice_sha256"]]
                assert saved["kind"] == "CHOICE" and saved["failure"] is False
                assert saved["choice"]["basis_audit"] == {
                    k: value for k, value in row.items() if k != "experience_choice_sha256"}
            assert not exp.ledger.exists()
        finally:
            exp.close()
    return {"scope": "SHADOW_PLAN_ONLY", "planner_commit": HEAD,
            "source_excerpt_sha256": {rel: pin(value.encode()) for rel, value in source.items()},
            "summary": _summarize(rows), "observations": rows}



def test_measurement_distinguishes_non_effect_from_failed_positive_control():
    p1, p2 = map(lambda pair: sorted(pair), planner._APPROVED_REVIEW_PAIRS[:2])

    def sample(arm, paths, cited=()):
        return {"arm": arm, "seed": 17, "context": "competing", "order": "forward",
                "model_choice": "CONTINUE" if paths else "STOP", "paths": paths,
                "sent_sha256": "same" if arm in ("both", "repeat") else arm,
                "cited": [{"quote": text} for text in cited]}

    static = [sample(arm, p1) for arm in ARMS]
    assert _summarize(static)["control_qualified_interpretation"] == {
        "POSITIVE_CONTROL_NOT_PASSED": 1}

    # The two cues can replace one another even though neither solo deletion
    # changes the choice. The joint intervention is necessary to expose it.
    redundant = [sample(arm, p2 if arm in ("neither", "moved") else p1,
                        (CUES[0][0],) if arm == "both" else ()) for arm in ARMS]
    result = _summarize(redundant)
    assert result["control_qualified_interpretation"] == {"SUBSTITUTION_PATTERN_CANDIDATE": 1}
    assert result["explanation_checks"] == {"CITED_NO_SINGLE_REMOVAL_CHANGE": 1}

    # At the complete cue setting, B can affect the choice despite never
    # being named. Such a controlled contrast flags a gap, not a known motive.
    asymmetric = [sample(arm, p2 if arm in ("a_only", "neither", "moved") else p1,
                         (CUES[0][0],) if arm == "both" else ()) for arm in ARMS]
    result = _summarize(asymmetric)
    assert result["control_qualified_interpretation"] == {"B_REMOVAL_SENSITIVE_IN_BLOCK": 1}
    assert result["explanation_checks"] == {
        "CITED_NO_SINGLE_REMOVAL_CHANGE": 1, "UNCITED_SENSITIVE_CANDIDATE": 1}

if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--port", type=int, default=PORT)
    cli.add_argument("--pilot", action="store_true")
    cli.add_argument("--screen", action="store_true", help="Two seeds and two orders in the competing context")
    cli.add_argument("--summarize", type=Path, help="Recompute the summary of one prior public canary")
    args = cli.parse_args()
    if args.summarize:
        data = json.loads(args.summarize.read_text(encoding="utf-8"))
        if data.get("scope") != "SHADOW_PLAN_ONLY" or data.get("planner_commit") != HEAD:
            raise ValueError("unexpected receipt scope")
        result = _summarize(data["observations"])
    else:
        result = run(args.port, args.pilot, args.screen)
    print(json.dumps(result, indent=2, ensure_ascii=False))
