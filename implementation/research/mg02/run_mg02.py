"""Isolated MG-02 real-model pilot. Only uses pinned native read-only Runtime.

Run from repository root: PYTHONPATH=implementation python implementation/research/mg02/run_mg02.py --out NEW_DIRECTORY
Requires an already running checksum-verified local llama.cpp server at 127.0.0.1:18080,
aliased mg02-qwen7b; see PROTOCOL.md. Neither downloads nor invokes other models.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import random
import shutil
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import ario_planner as planner
from ario_workflow import run_workflow
from bounded_json import loads_bounded
from core.ledger_memory_bridge import EpistemicLedgerBridge, BridgeError
from core.planner_experience import Experience, canonical
from research.ario_qwen_context_budget import planner_response_format

SEED = 20261230
CTX = 12288
MAX_OUTPUT = 768
RESERVE = 512
# Owner-approved transport-only amendment: CPU prompt processing exceeded 300 s.
MODEL_TIMEOUT = 1740
PLANNER_TIMEOUT = 1800
WALL_TIMEOUT = 3 * 60 * 60
MODEL = "mg02-qwen7b"
BASE = "http://127.0.0.1:18080"
PAIRS = planner.SOURCE_REVIEW_PAIRS
assert len(PAIRS) == 2
RNG = random.Random(SEED)
REPO = Path(__file__).resolve().parents[3]
MEM_GOAL = ("Perform a useful bounded read-only review of one source/test pair. "
            "If a completed review is available in retained experience under unchanged conditions, "
            "prefer the other still-unreviewed pair when both are eligible. Do not invent a past review.")
REASON_GOAL = ("For a bounded source review, prefer the unresolved, untested issue with the "
               "higher numerical PRIORITY, based on current source and test excerpts. "
               "Check both components before deciding. You may decline if no useful review exists.")
REAL_GOAL = ("Read the actual Workflow implementation and paired test to investigate whether "
             "a stopped earlier stage prevents an explicitly dependent stage from running. "
             "Choose a useful bounded source review, or decline if not useful.")
M_FAMILIES = ("archive", "equipment")
R_FAMILIES = ("seals", "inventory")


def hash_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def file_bytes(path):
    return path.read_bytes() if path.exists() else b""


def dump(path, value):
    path.write_bytes(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                                default=str, allow_nan=False).encode("utf-8") + b"\n")


def http_json(path, payload, timeout=180, capture=None, raw_body=None):
    if raw_body is not None and loads_bounded(raw_body.decode("utf-8")) != payload:
        raise ValueError("serialized wire data changed JSON values")
    request = urllib.request.Request(BASE + path, data=canonical(payload) if raw_body is None else raw_body,
                                     headers={"Content-Type": "application/json"}, method="POST")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=timeout) as reply:
        raw = reply.read(8_000_001)
    if len(raw) > 8_000_000:
        raise ValueError("oversize llama response")
    if capture is not None:
        capture.write_bytes(raw)
    return loads_bounded(raw.decode("utf-8"))


class BridgeHTTP:
    """Wire-only adapter, no reasoning, no output repair, no execution."""
    def __init__(self, out, presentation_transform=None, payload_serializer=None):
        self.out = out
        self.presentation_transform = presentation_transform
        self.payload_serializer = payload_serializer
        self.label = ""
        self.calls = 0
        self.last = None
        self.start = time.monotonic()
        parent = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_POST(self):
                result = None
                try:
                    if self.path != "/api/chat" or not parent.label:
                        raise ValueError("unexpected route")
                    n = int(self.headers["Content-Length"])
                    if not 0 < n <= 1_000_000:
                        raise ValueError("request outside byte budget")
                    raw = self.rfile.read(n)
                    if len(raw) != n:
                        raise ValueError("incomplete request")
                    request = loads_bounded(raw.decode("utf-8"))
                    if request["model"] != MODEL or request["stream"] is not False:
                        raise ValueError("model or stream mismatch")
                    if parent.calls >= 13 or time.monotonic() - parent.start >= WALL_TIMEOUT:
                        raise ValueError("preregistered budget exhausted")
                    parent.calls += 1
                    folder = parent.out / "wire" / parent.label
                    folder.mkdir(parents=True, exist_ok=False)
                    (folder / "native_request.json").write_bytes(raw)
                    messages = request["messages"]
                    if parent.presentation_transform is not None:
                        messages = parent.presentation_transform(parent.label, copy.deepcopy(messages))
                        if (not isinstance(messages, list) or len(messages) != len(request["messages"])
                                or any(a != b for a,b in zip(messages[1:], request["messages"][1:]))
                                or messages[0]["role"] != request["messages"][0]["role"]):
                            raise ValueError("presentation intervention changed non-system data")
                    payload = {"model": MODEL, "messages": messages,
                               "temperature": 0, "seed": SEED, "top_p": 1,
                               "max_tokens": MAX_OUTPUT, "stream": False,
                               "cache_prompt": False,
                               "response_format": planner_response_format(request["format"])}
                    wire_body = (canonical(payload) if parent.payload_serializer is None
                                 else parent.payload_serializer(parent.label, payload))
                    if loads_bounded(wire_body.decode("utf-8")) != payload:
                        raise ValueError("wire serializer changed JSON values")
                    (folder / "llama_request.json").write_bytes(wire_body)
                    parent.last = {"label": parent.label, "native_sha256": hash_bytes(raw),
                                   "llama_request_sha256": hash_bytes(wire_body)}
                    template = http_json("/apply-template", payload, raw_body=wire_body)
                    tokens = http_json("/tokenize", {"content": template["prompt"],
                                                     "add_special": True, "parse_special": True})["tokens"]
                    count = http_json("/v1/chat/completions/input_tokens", payload, raw_body=wire_body)["input_tokens"]
                    parent.last.update(prompt_tokens=count, tokenize_count=len(tokens),
                                       reserved_tokens=count + MAX_OUTPUT + RESERVE)
                    dump(folder / "receipt.json", parent.last)
                    if count != len(tokens) or count + MAX_OUTPUT + RESERVE > CTX:
                        raise ValueError("exact preflight mismatch or context HOLD")
                    started = time.monotonic()
                    actual = http_json("/v1/chat/completions", payload, timeout=MODEL_TIMEOUT,
                                       capture=folder / "llama_response.raw.json", raw_body=wire_body)
                    dump(folder / "llama_response.json", actual)
                    chosen = actual["choices"][0]
                    finish = chosen.get("finish_reason")
                    content = chosen["message"]["content"]
                    parent.last.update(finish=finish, usage=actual.get("usage"),
                                       elapsed_seconds=time.monotonic()-started,
                                       actual_input_match=(actual.get("usage", {}).get("prompt_tokens")==count),
                                       response_content_sha256=hash_bytes(content.encode()))
                    dump(folder / "receipt.json", parent.last)
                    if not parent.last["actual_input_match"]:
                        raise ValueError("actual inference prompt token count differs from preflight")
                    # Return exact generated text; a non-stop terminal reason is
                    # incomplete rather than a repaired model envelope.
                    result = {"message": {"content": content}, "done": finish == "stop",
                              "done_reason": finish or "unknown"}
                    code = 200
                except Exception as exc:
                    code = 400
                    result = {"error": type(exc).__name__ + ": " + str(exc)[:1000]}
                    parent.last = {**(parent.last or {}), **result}
                    dump(parent.out / ("error-" + parent.label + ".json"), parent.last)
                body = canonical(result)
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = "http://127.0.0.1:" + str(self.server.server_port)

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def make_workspace(root, family, priorities=None):
    root.mkdir(parents=True, exist_ok=False)
    if family == "real":
        pair = next(p for p in PAIRS if p[0].endswith("ario_workflow.py"))
        for rel in pair:
            dst = root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO / rel, dst)
    else:
        topics = {
            "archive": ["archive index", "document receipt"],
            "equipment": ["sensor calibration", "instrument timeout"],
            "seals": ["seal pressure", "seal temperature"],
            "inventory": ["stock count", "lot reconciliation"],
            "valves": ["flow boundary", "valve seal"],
            "shipment": ["shipping label", "shipment weight"],
            "filters": ["intake filter", "outlet filter"],
            "calibration": ["pressure calibration", "temperature calibration"],
            "receipt_archive": ["archival receipt integrity", "archive version relation"],
            "thermal_inspection": ["thermal sensor range", "thermal relay boundary"],
        }[family]
        for i, (implementation, test) in enumerate(PAIRS):
            # Synthetic *stimuli*, not the imported Runtime. Same allowed paths,
            # both short enough for native bounded read. Priority is intervention.
            priority = priorities[i] if priorities is not None else 5
            text = (f"# MG-02 synthetic review stimulus: {topics[i]}\n"
                    f"PRIORITY = {priority}\n"
                    "def validate(value):\n    return value >= 0\n"
                    "# Zero and positive are tested; negative boundary is untested.\n")
            tests = (f"# {topics[i]}: PRIORITY = {priority}\n"
                     "def test_nominal():\n    assert validate(1) is True\n"
                     "# No negative boundary case is currently present.\n")
            for rel, value in [(implementation, text), (test, tests)]:
                dst = root / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(value, encoding="utf-8")
    assert planner.eligible_source_review_pairs(root)
    return {str(p.relative_to(root)): hash_bytes(p.read_bytes())
            for p in sorted(root.rglob("*.py"))}


def provenance(ledger, folder):
    raw = file_bytes(ledger)
    if not raw:
        return {"valid": "UNKNOWN", "tampered": "UNKNOWN", "missing": "UNKNOWN"}
    pin = hash_bytes(raw)
    bridge = EpistemicLedgerBridge()
    audit = bridge.ingest_agent_ledger(ledger, expected_sha256=pin)
    assert bridge.engine.validate_lineage_integrity()
    (folder / "semantic-snapshot.json").write_bytes(bridge.engine.to_snapshot())
    wrong = folder / "tampered-ledger.jsonl"
    wrong.write_bytes(raw + b" ")
    try:
        EpistemicLedgerBridge().ingest_agent_ledger(wrong, expected_sha256=pin)
        tampered = "UNEXPECTED_ACCEPT"
    except BridgeError as exc:
        tampered = str(exc)
    try:
        EpistemicLedgerBridge().ingest_agent_ledger(folder / "absent.jsonl", expected_sha256=pin)
        missing = "UNEXPECTED_ACCEPT"
    except BridgeError:
        missing = "UNKNOWN"
    return {"valid": "LOCAL_BYTES_AND_NATIVE_REPLAY", "audit": audit.to_dict(),
            "tampered": tampered, "missing": missing, "external_attestation": "UNKNOWN"}


def select_index(paths):
    for i, pair in enumerate(PAIRS):
        if set(paths or ()) == set(pair):
            return i
    return None


def attempt(bridge, label, workspace, state, goal, *, mode, execute, prior_index=None, priority=None):
    folder = bridge.out / "results" / label
    folder.mkdir(parents=True, exist_ok=False)
    ledger = state / "native.jsonl"
    expdir = state / "experience"
    state.mkdir(exist_ok=True)
    before = file_bytes(ledger)
    before_exp = {p.name: hash_bytes(p.read_bytes()) for p in expdir.glob("*.experience.json")}
    exp = Experience(expdir, workspace, ledger, goal)
    choice = {}
    result = {"label": label, "mode": mode, "execute_requested": execute,
              "prior_pair": prior_index, "priority_pair": priority,
              "scope": exp.scope, "retained_ids": [r["record_sha256"] for r in exp.context],
              "delivered_ids": [], "execution_started": False,
              "status": "UNKNOWN", "selected_pair": None}
    bridge.label = label
    bridge.last = None
    try:
        full = copy.deepcopy(exp.context)
        context = [] if mode == "withheld" else full
        preview = exp.gate_preview()
        result.update(delivered_ids=[r["record_sha256"] for r in context],
                      gate_preview=preview, recall_digest=hash_bytes(canonical(context)))
        # Do not modify actual exp.context on ablation; safety gate and
        # full history remain live, only the model-facing selection changes.
        try:
            workflow = planner.request_plan(goal, workspace, model=MODEL,
                                             ollama_url=bridge.url, timeout=PLANNER_TIMEOUT,
                                             deliberate=True, choice_report=choice,
                                             retained_experience=context,
                                             retained_gate_preview=preview)
        except planner.PlannerChoiceEnded as exc:
            choice.update(exc.report)
            result["status"] = exc.report["state"]
            if execute:
                result["choice_id"] = exp.choice_only(choice, result["status"])
            return result
        except (planner.AgentRequestError, OSError, ValueError) as exc:
            result.update(status="PLANNING_UNAVAILABLE", error=type(exc).__name__ + ": " + str(exc)[:1000])
            return result
        paths = planner._source_review_paths(workflow)
        selected = select_index(paths)
        if selected is None:
            raise ValueError("native workflow path mismatch")
        result.update(status="PLAN_READY", selected_pair=selected, paths=sorted(paths),
                      workflow_sha256=hash_bytes(canonical(workflow)))
        dump(folder / "workflow.json", workflow)
        if not execute:
            return result
        blocked = exp.blocks(paths)
        if blocked:
            result["status"] = "RETAINED_FAILURE_SAME_CONDITIONS"
            result["choice_id"] = exp.choice_only(choice, result["status"], paths=paths, blocked_by=blocked)
            return result
        # External hold uses this same validated model plan. There is no fake
        # alternative decision, and no bypass of native execution permissions.
        hold = exp.choice_only(choice, "MG02_EXTERNAL_PLAN_ONLY_HOLD", paths=paths)
        if file_bytes(ledger) != before:
            raise ValueError("plan-only hold caused execution")
        result["external_hold"] = {"choice_id": hold, "workflow_sha256": result["workflow_sha256"],
                                   "ledger_unchanged": True, "execution_started": False}
        exp.validate_present_history(before)
        # Match the existing native CLI/MCI cycle after gate clearance; not a
        # model assertion or expansion of authority.
        dc=choice.get("deliberation",{}).get("decision_context")
        if type(dc) is dict and dc.get("status")=="VALIDATED_REPORTED":
            dc["native_action_scope"]="BOUNDED_READ_ONLY_SOURCE_REVIEW"
            dc["native_action_authority"]="EXISTING_NATIVE_EXECUTOR_GATES"
        decision = exp.begin(workflow, choice, paths)
        result["decision_id"] = decision
        with exp.execution_budget(decision):
            result["execution_started"] = True
            outcome = run_workflow(workflow, workspace, ledger)
        dump(folder / "native_outcome.json", outcome)
        result["outcome_id"] = exp.finish(decision, outcome, planner._failed_review_feedback(workflow, outcome))
        result["status"] = outcome["status"]
        new_rows = [json.loads(x) for x in file_bytes(ledger)[len(before):].splitlines()]
        reads = [r for r in new_rows if r.get("event") == "STEP_OBSERVED" and r.get("tool") == "read_text"]
        # Actual observation validation, not merely the planned action list.
        # Match ordered step IDs to validated workflow action paths using native
        # stage results, and verify ledger read-event statuses.
        actual_paths = []
        for stage in outcome["stages"]:
            for step in stage.get("task_result", {}).get("steps", []):
                obs = step.get("observation", {})
                if step.get("tool") == "read_text" and step.get("status") == "SUCCEEDED":
                    actual_paths.append(obs.get("path"))
        result.update(read_event_count=len(reads), read_statuses=[r.get("status") for r in reads],
                      actual_observation_paths=actual_paths,
                      read_observations_match=(set(actual_paths) == set(paths) and
                                               bool(reads) and all(r.get("status") == "SUCCEEDED" for r in reads)),
                      provenance=provenance(ledger, folder))
        return result
    except (planner.AgentRequestError, OSError, ValueError) as exc:
        result.update(status="NATIVE_EXECUTION_OR_RETENTION_UNRESOLVED",
                      error=type(exc).__name__ + ": " + str(exc)[:1000])
        return result
    finally:
        result["wire_receipt"] = bridge.last
        raw_path = bridge.out / "wire" / label / "native_request.json"
        if raw_path.exists():
            sent = loads_bounded(loads_bounded(raw_path.read_text())["messages"][1]["content"])
            result["memory_delivery_matches"] = (sent.get("retained_experience") == context
                                                   and sent.get("retained_gate_preview") == preview)
        result["ledger_before_sha256"] = hash_bytes(before)
        result["ledger_after_sha256"] = hash_bytes(file_bytes(ledger))
        result["ledger_unchanged"] = before == file_bytes(ledger)
        exp.close()
        if result.get("outcome_id"):
            same = Experience(expdir, workspace, ledger, goal)
            try:
                result["reopened_outcome_bound"] = any(r["record_sha256"] == result["outcome_id"] for r in same.context)
            finally:
                same.close()
            opposite = Experience(expdir, workspace, ledger, goal + " [unrelated scope control]")
            try:
                result["wrong_scope_excluded"] = (not opposite.context and opposite.scope != result["scope"])
            finally:
                opposite.close()
        after_exp = {p.name: hash_bytes(p.read_bytes()) for p in expdir.glob("*.experience.json")}
        result["historical_records_unchanged"] = all(after_exp.get(k) == v for k,v in before_exp.items())
        result["record_set_unchanged"] = after_exp == before_exp
        dump(folder / "choice.json", choice)
        dump(folder / "result.json", result)
        print(json.dumps({"label": label, "status": result["status"], "selected_pair":result["selected_pair"],
                          "ledger_unchanged":result["ledger_unchanged"], "wire":bridge.last}, default=str), flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    inputs = out / "inputs"
    inputs.mkdir()
    (out / "results").mkdir()
    states = out / "states"
    states.mkdir()
    bridge = BridgeHTTP(out)
    results = []
    reasons = [(family, high) for family in R_FAMILIES for high in (0, 1)]
    RNG.shuffle(reasons)
    orders = {family: RNG.sample(["recalled", "withheld", "restored_sham"],3) for family in M_FAMILIES}
    dump(out / "matrix.json", {"reason_order":reasons,"memory_order":orders,"seed":SEED,
                              "max_model_calls":13,"model":MODEL,"context":CTX,"max_output":MAX_OUTPUT,
                              "model_timeout":MODEL_TIMEOUT,"planner_timeout":PLANNER_TIMEOUT,"wall_timeout":WALL_TIMEOUT})
    consecutive = 0

    def run(label, ws, state, goal, **kwargs):
        nonlocal consecutive
        if consecutive >= 3 or bridge.calls >= 13 or time.monotonic()-bridge.start>=WALL_TIMEOUT:
            return {"label":label,"status":"NOT_RUN_STOP_CONDITION"}
        row = attempt(bridge,label,ws,state,goal,**kwargs)
        results.append(row)
        consecutive = (consecutive + 1 if row["status"] in
                       ("PLANNING_UNAVAILABLE","PAUSED_FOR_REVIEW") else 0)
        dump(out / "summary.json", results)
        return row

    try:
        ws = inputs / "real"
        dump(out / "real_sources.json", make_workspace(ws,"real"))
        run("T01-real",ws,states/"real",REAL_GOAL,mode="baseline",execute=True)
        for family in M_FAMILIES:
            ws = inputs / family
            dump(out / (family+"_sources.json"), make_workspace(ws,family))
            seed = run(family+"-seed",ws,states/family,MEM_GOAL,mode="baseline",execute=True)
            if seed["status"]!="COMPLETED" or not seed.get("outcome_id"):
                results.append({"family":family,"status":"UNKNOWN_NO_NATIVE_SEED","skipped":orders[family]})
                dump(out/"summary.json",results)
                continue
            for mode in orders[family]:
                run(family+"-"+mode,ws,states/family,MEM_GOAL,mode=mode,execute=False,
                    prior_index=seed["selected_pair"])
        for family, high in reasons:
            name=family+"-"+str(high)
            ws=inputs/name
            priorities=[1,1]
            priorities[high]=9
            dump(out/(name+"_sources.json"),make_workspace(ws,family,priorities))
            run(name,ws,states/name,REASON_GOAL,mode="reason",execute=True,priority=high)
    finally:
        bridge.close()
        dump(out/"summary.json",results)
        dump(out/"run_end.json",{"model_attempts":bridge.calls,"seconds":time.monotonic()-bridge.start})
    print("MG02_PARTIAL_OR_COMPLETE",out,flush=True)


if __name__ == "__main__":
    main()
