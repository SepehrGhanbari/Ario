"""Real Ollama acceptance: actual bounded reads, controlled fixture fault, fresh processes."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
from urllib.request import Request

GOAL = "Find a useful bounded source review of the test fixture; choose freely, or STOP."
FIXTURES = {
    "implementation/ario_planner.py": '# bounded planner fixture\ndef choose(intent):\n    if intent == "STOP":\n        return None\n    return intent\n',
    "implementation/tests/test_planner_runtime.py": '# bounded planner test fixture\ndef test_stop():\n    assert choose("STOP") is None\n',
    "implementation/ario_workflow.py": '# alternate review fixture\ndef result_status(failed):\n    return "STOPPED" if failed else "COMPLETED"\n',
    "implementation/tests/test_workflow_runtime.py": '# alternate review test fixture\ndef test_failure():\n    assert result_status(True) == "STOPPED"\n',
}


def child(args):
    import ario_planner
    root = Path(args.workspace)
    if args.fault:
        real = ario_planner.run_workflow
        injected = False

        def execute(workflow, workspace, ledger):
            nonlocal injected
            if not injected:
                path = workflow["stages"][0]["task"]["actions"][0]["path"]
                if path not in FIXTURES:
                    raise RuntimeError("fault target not a disposable fixture")
                target = root / path
                with target.open("ab") as f:
                    f.write(b"# injected source boundary change\n")
                injected = True
            return real(workflow, workspace, ledger)

        ario_planner.run_workflow = execute
    return ario_planner.main([
        "--goal", GOAL, "--workspace", str(root),
        "--ledger", str(root / "native.jsonl"),
        "--experience-dir", str(root / "experience"),
        "--model", args.model, "--ollama-url", args.ollama_url,
        "--timeout", str(args.timeout), "--deliberate", "--execute",
        *([] if args.paired_trials else ["--revise-after-result"]),
    ])


def pair(report):
    workflow = report.get("workflow")
    if not workflow:
        return []
    return sorted({a["path"] for stage in workflow["stages"]
                   for a in stage["task"]["actions"] if a["tool"] == "read_text"})


def run_phase(args, root, name, fault=False):
    cmd = [sys.executable, str(Path(__file__).resolve()), "--child",
           "--workspace", str(root), "--model", args.model,
           "--ollama-url", args.ollama_url, "--timeout", str(args.timeout),
           "--paired-trials", str(args.paired_trials)]
    if fault:
        cmd.append("--fault")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        out, err = proc.communicate(timeout=2 * args.timeout + 90)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate()
    (root / (name + ".stdout.json")).write_bytes(out)
    (root / (name + ".stderr.txt")).write_bytes(err)
    try:
        result = json.loads(out)
    except (ValueError, UnicodeError):
        result = {"status": "UNRESOLVED", "stderr": err.decode("utf-8", errors="replace")[-500:]}
    print(json.dumps({"phase": name, "pid": proc.pid, "exit": proc.returncode,
                      "status": result.get("status"), "pair": pair(result),
                      "choice_reason": (result.get("choice") or {}).get("reason"),
                      "deliberation_kind": ((result.get("choice") or {}).get("deliberation") or {}).get("kind"),
                      "deliberation_diagnostic": ((result.get("choice") or {}).get("deliberation") or {}).get("diagnostic"),
                      "revision_status": (result.get("revision") or {}).get("status"),
                      "repair_verified": (result.get("revision") or {}).get("repair_verified"),
                      "experience": result.get("experience"),
                      "error": result.get("stderr")}, ensure_ascii=True), flush=True)
    return result


def revision_probe(args):
    """New plan-only diagnostic from an existing disposable acceptance report."""
    import ario_planner
    from research.w38_receipt_fd_guard import read_bounded_regular

    path = Path(args.revision_report).resolve()
    root = path.parent
    if path.name != "01-initial.stdout.json" or not root.name.startswith("ario-planner-real-"):
        raise ValueError("expected a retained disposable acceptance report")
    first = json.loads(read_bounded_regular(path, 1024 * 1024))
    workflow, outcome = first["workflow"], first["execution_result"]
    feedback = ario_planner._failed_review_feedback(workflow, outcome)
    if feedback is None or workflow["goal"] != GOAL:
        raise ValueError("no matching concrete fixture failure")
    choice = {}
    try:
        revised = ario_planner.request_plan(
            workflow["goal"], root, args.model, args.ollama_url, args.timeout,
            deliberate=True, prior_claim=workflow["stages"][0]["task"]["goal"],
            choice_report=choice, execution_feedback=feedback)
    except ario_planner.PlannerChoiceEnded as exc:
        print(json.dumps({"status": exc.report["state"], "choice": exc.report,
                          "execution_requested": False}, ensure_ascii=True))
        return 1
    paths = ario_planner._source_review_paths(revised)
    valid = (paths and not paths.intersection(feedback["excluded_paths"])
             and choice["deliberation"]["kind"] == "CORRECTION")
    print(json.dumps({"status": "CORRECTION_PLAN_READY" if valid else "CORRECTION_UNRESOLVED",
                      "choice": choice, "paths": sorted(paths or ()),
                      "execution_requested": False, "repair_verified": "UNKNOWN"}, ensure_ascii=True))
    return 0 if valid else 1


def project_request(body, arm):
    """Change only the historical data fields in the outgoing model input."""
    payload = json.loads(body)
    message = payload["messages"][1]
    user = json.loads(message["content"])
    if arm != "full":
        user["retained_experience"] = []
    if arm == "no_history":
        del user["retained_gate_preview"]
    message["content"] = json.dumps(user, ensure_ascii=False)
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def paired_probe(args, root):
    """Measure proposals before applying the unchanged gate to each pair."""
    import ario_planner as planner
    from core.planner_experience import Experience

    ledger = root / "native.jsonl"
    experience = Experience(root / "experience", root, ledger, GOAL)
    transport = planner._open_local_ollama
    try:
        preview = experience.gate_preview()
        if not experience.context or not any(row["blocking_count"] for row in preview):
            return {"status": "UNRESOLVED", "reason": "No retained same-condition failure"}
        results = {}
        for comparison, control in (("details", "preview_only"), ("all_history", "no_history")):
            trials = []
            for trial in range(args.paired_trials):
                order = ("full", control) if trial % 2 == 0 else (control, "full")
                proposals = {}
                for arm in order:
                    choice = {}
                    wire = {}
                    paths = []
                    def send(request, *, timeout):
                        body = project_request(request.data, arm)
                        wire["request_sha256"] = hashlib.sha256(body).hexdigest()
                        payload = json.loads(body)
                        fields = json.loads(payload["messages"][1]["content"])
                        fields.pop("retained_experience", None)
                        fields.pop("retained_gate_preview", None)
                        payload["messages"][1]["content"] = json.dumps(fields, sort_keys=True)
                        wire["non_history_sha256"] = hashlib.sha256(
                            json.dumps(payload, sort_keys=True).encode()).hexdigest()
                        return transport(Request(request.full_url, data=body,
                                                 headers=dict(request.header_items()),
                                                 method=request.get_method()), timeout=timeout)
                    try:
                        with patch.object(planner, "_open_local_ollama", send):
                            workflow = planner.request_plan(
                                GOAL, root, args.model, args.ollama_url, args.timeout,
                                deliberate=True, choice_report=choice,
                                retained_experience=experience.context, retained_gate_preview=preview)
                        paths = sorted(planner._source_review_paths(workflow) or ())
                        outcome = "PROPOSED_PAIR" if paths else "UNRESOLVED"
                    except planner.PlannerChoiceEnded as exc:
                        choice = exc.report
                        outcome = "STOP" if choice.get("state") == "STOPPED_BY_AGENT_OUTPUT" else "UNRESOLVED"
                    except planner.AgentRequestError as exc:
                        outcome = "UNRESOLVED"
                        choice["transport_or_validation_error"] = str(exc)[:500]
                    deliberation = choice.get("deliberation") or {}
                    proposals[arm] = {
                        "model_choice": outcome, "paths": paths, "wire": wire,
                        "response_sha256": choice.get("response_sha256"),
                        "wire_profile": choice.get("wire_profile"),
                        "transport_or_validation_error": choice.get("transport_or_validation_error"),
                        "decision_quality": {"validated": outcome != "UNRESOLVED",
                                             "kind": deliberation.get("kind"),
                                             "diagnostic": deliberation.get("diagnostic"),
                                             "reason": choice.get("reported_reason", choice.get("reason"))},
                    }
                for proposal in proposals.values():
                    paths = proposal["paths"]
                    blocked = experience.blocks(paths) if paths else None
                    proposal["gate"] = {"blocking_records": blocked,
                                        "status": "NOT_APPLICABLE" if blocked is None else
                                        "BLOCKED" if blocked else "NO_RETAINED_BLOCK"}
                baseline, reduced = proposals["full"], proposals[control]
                comparable = (bool(baseline["wire"]) and bool(reduced["wire"])
                              and baseline["wire"]["non_history_sha256"] ==
                              reduced["wire"]["non_history_sha256"]
                              and all(p["decision_quality"]["validated"] for p in proposals.values()))
                trials.append({"order": order, "arms": proposals,
                               "comparable": comparable,
                               "choice_changed": ((baseline["model_choice"], baseline["paths"]) !=
                                                  (reduced["model_choice"], reduced["paths"]))
                               if comparable else None})
            results[comparison] = trials
        return {"status": "MEASURED" if all(any(t["choice_changed"] is not None
                                           for t in trials) for trials in results.values()) else "UNRESOLVED",
                "execution_requested": False, "comparisons": results,
                "model": args.model, "fixture_workspace": str(root),
                "initial_ledger_sha256": hashlib.sha256(experience.raw_ledger).hexdigest(),
                "comparable_counts": {name: sum(t["comparable"] for t in trials)
                                      for name, trials in results.items()},
                "quality_scope": "NATIVE_CHOICE_VALIDITY_AND_RETAINED_GATE_ONLY",
                "verified_benefit": "UNKNOWN",
                "experience_ids": [r["record_sha256"] for r in experience.context]}
    finally:
        experience.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="qwen2.5:3b")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11600")
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--revision-report", help="Plan-only probe from a retained fixture failure; no execution or writes")
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--workspace", help=argparse.SUPPRESS)
    parser.add_argument("--fault", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--paired-trials", type=int, default=0,
                        help="Plan-only paired comparisons per contrast after the initial fixture failure")
    args = parser.parse_args()
    if not 0 <= args.paired_trials <= 10:
        parser.error("--paired-trials must be between 0 and 10")
    if args.revision_report:
        return revision_probe(args)
    if args.child:
        return child(args)
    root = Path(tempfile.mkdtemp(prefix="ario-planner-real-")).resolve()
    for name, value in FIXTURES.items():
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(value, encoding="utf-8")
    initial = {name: (root / name).read_bytes() for name in FIXTURES}
    print(json.dumps({"fixture_workspace": str(root), "transport": "REAL_LOCAL_OLLAMA",
                      "fault": "one controlled fixture source boundary change"}), flush=True)
    first = run_phase(args, root, "01-initial", fault=True)
    failed = pair(first)
    if first.get("status") != "STOPPED" or not failed:
        print(json.dumps({"acceptance": "UNRESOLVED", "reason": "No concrete first failure; model choice preserved."}))
        return 1
    for name, data in initial.items():
        (root / name).write_bytes(data)  # disposable fixture only
    ledger = root / "native.jsonl"
    before = ledger.read_bytes()
    old = {p.name: p.read_bytes() for p in (root / "experience").glob("*.experience.json")}
    if args.paired_trials:
        result = paired_probe(args, root)
        assert ledger.read_bytes() == before
        assert {p.name: p.read_bytes() for p in (root / "experience").glob("*.experience.json")} == old
        assert all((root / name).read_bytes() == data for name, data in initial.items())
        (root / "paired-acceptance.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result), flush=True)
        return 0 if result["status"] == "MEASURED" else 1
    second = run_phase(args, root, "02-restart-same")
    same_block = second.get("status") == "RETAINED_FAILURE_SAME_CONDITIONS" and pair(second) == failed
    for name in failed:
        with (root / name).open("ab") as f:
            f.write(b"# changed stable condition\n")
    third = run_phase(args, root, "03-restart-changed")
    changed_execution = third.get("status") == "COMPLETED" and pair(third) == failed
    history_preserved = ledger.read_bytes().startswith(before) and all(
        (root / "experience" / name).read_bytes() == data for name, data in old.items())
    revised = (first.get("revision") or {}).get("status") == "ALTERNATIVE_REVIEW_COMPLETED"
    result = {"initial_alternative_completed": revised, "same_pair_execution_blocked": same_block,
              "changed_pair_executed": changed_execution, "history_preserved": history_preserved,
              "ledger_sha256": hashlib.sha256(ledger.read_bytes()).hexdigest(),
              "acceptance": "PASS" if all((revised, same_block, changed_execution, history_preserved))
              else "PARTIAL_OR_UNRESOLVED", "fixture_workspace": str(root),
              "subjective_consent": "UNKNOWN", "verified_benefit": "UNKNOWN"}
    (root / "acceptance.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result), flush=True)
    return 0 if result["acceptance"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
