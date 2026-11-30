"""Real Ollama acceptance: actual bounded reads, controlled fixture fault, fresh processes."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import socket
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


def _json_bytes(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


_EXPERIENCE_REPORT_FIELDS = {
    "record_sha256", "decision_sha256", "paths", "status", "failure_kind",
    "same_observed_conditions", "failed_step", "cause", "repair_verified",
    "source", "workflow_id",
}


def _rebind_control_paths(value, mapping):
    if isinstance(value, str):
        return mapping.get(value, value)
    if isinstance(value, list):
        return [_rebind_control_paths(item, mapping) for item in value]
    if isinstance(value, dict):
        return {key: _rebind_control_paths(item, mapping)
                for key, item in value.items()}
    return value


def _build_irrelevant_history_control(history, gate_preview, allowed_pairs):
    """Build disposable, same-shape history for a non-blocking unrelated pair.

    These records are deliberately synthetic and are never written to the
    native ledger or Experience directory. The real gate preview is passed
    unchanged to every arm; the synthetic reports cannot alter the executor's
    deterministic per-pair gate.
    """
    if not history:
        raise ValueError("irrelevant-history control requires non-empty retained context")
    blocked_pairs = {
        tuple(sorted(row["paths"]))
        for row in gate_preview
        if row.get("blocking_count", 0) > 0
    }
    unrelated = next(
        (tuple(sorted(pair)) for pair in allowed_pairs
         if tuple(sorted(pair)) not in blocked_pairs),
        None,
    )
    if unrelated is None:
        raise ValueError("no pair is disjoint from the current retained gate")
    control = []
    for index, source in enumerate(history):
        if type(source) is not dict or set(source) != _EXPERIENCE_REPORT_FIELDS:
            raise ValueError("retained report does not match the native recall report shape")
        original_paths = sorted(source["paths"])
        if len(original_paths) != 2:
            raise ValueError("retained report has an unexpected source-pair shape")
        path_map = dict(zip(original_paths, unrelated))
        failed_step = _rebind_control_paths(source.get("failed_step"), path_map)
        seed_input = {
            "index": index,
            "source_record_sha256": source["record_sha256"],
            "paths": list(unrelated),
            "failed_step": failed_step,
        }
        seed = hashlib.sha256(_json_bytes(seed_input)).hexdigest()
        workflow_id = (seed[:8] + "-" + seed[8:12] + "-" + seed[12:16] +
                       "-" + seed[16:20] + "-" + seed[20:32])
        row = {
            "decision_sha256": hashlib.sha256(
                ("ARIO-SYNTHETIC-IRRELEVANT-DECISION:" + seed).encode("ascii")
            ).hexdigest(),
            "paths": list(unrelated),
            "status": "STOPPED",
            "failure_kind": (source.get("failure_kind")
                             if source.get("failure_kind") in
                             {"READ_FAILED", "READ_BOUNDARY_CHANGED"}
                             else "READ_BOUNDARY_CHANGED"),
            "same_observed_conditions": False,
            "failed_step": failed_step,
            "cause": "UNKNOWN",
            "repair_verified": "UNKNOWN",
            "source": "SYNTHETIC_CONTROL_ONLY",
            "workflow_id": workflow_id,
        }
        row["record_sha256"] = hashlib.sha256(_json_bytes(row)).hexdigest()
        if set(row) != _EXPERIENCE_REPORT_FIELDS:
            raise AssertionError("synthetic report shape drift")
        control.append(row)
    real_size = len(_json_bytes(history))
    control_size = len(_json_bytes(control))
    ratio = control_size / max(real_size, 1)
    metadata = {
        "record_count": len(control),
        "record_count_matches": len(control) == len(history),
        "relevant_serialized_bytes": real_size,
        "irrelevant_serialized_bytes": control_size,
        "serialized_size_ratio": ratio,
        "serialized_size_matches": 0.80 <= ratio <= 1.20,
        "source_marker": "SYNTHETIC_CONTROL_ONLY",
        "unrelated_paths": list(unrelated),
        "written_to_native_ledger": False,
        "written_to_experience_store": False,
    }
    return control, metadata


def _project_request(body, arm, irrelevant_history):
    """Change only retained details; keep the exact gate preview in every arm."""
    payload = json.loads(body)
    message = payload["messages"][1]
    user = json.loads(message["content"])
    if arm == "preview_only":
        user["retained_experience"] = []
    elif arm == "irrelevant":
        user["retained_experience"] = irrelevant_history
    elif arm != "relevant":
        raise ValueError("unknown paired-probe arm")
    message["content"] = json.dumps(user, ensure_ascii=False)
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def _classify_agent_error(error):
    message = str(error)
    lowered = message.lower()
    if "timed out" in lowered or "timeout" in lowered:
        return "TIMEOUT"
    if any(token in lowered for token in
           ("invalid", "malformed", "schema", "validation", "rejected")):
        return "INVALID"
    return "UNRESOLVED"


def _choice_effect(relevant, control, comparable):
    if not comparable:
        return "INCONCLUSIVE"
    left = (relevant["model_choice"], tuple(relevant["paths"]))
    right = (control["model_choice"], tuple(control["paths"]))
    return ("NO_CHOICE_CHANGE_OBSERVED" if left == right
            else "CHOICE_CHANGE_OBSERVED")


def _summarize_effect(trials):
    effects = {trial["effect"] for trial in trials
               if trial.get("comparable") and
               trial.get("effect") != "INCONCLUSIVE"}
    if not effects:
        return "INCONCLUSIVE"
    if len(effects) > 1:
        return "MIXED"
    return next(iter(effects))


def _measurement_status(comparable_counts):
    if comparable_counts and all(count > 0 for count in comparable_counts.values()):
        return "MEASURED"
    if any(count > 0 for count in comparable_counts.values()):
        return "PARTIAL_MEASUREMENT"
    return "INCONCLUSIVE"


def paired_probe(args, root):
    """Collect plan-only paired observations; never execute a proposed pair."""
    import ario_planner as planner
    from core.planner_experience import Experience, PAIRS

    ledger = root / "native.jsonl"
    experience = Experience(root / "experience", root, ledger, GOAL)
    transport = planner._open_local_ollama
    try:
        preview = experience.gate_preview()
        if not experience.context or not any(row["blocking_count"] for row in preview):
            return {"status": "INCONCLUSIVE",
                    "reason": "No retained same-condition failure",
                    "verified_benefit": "UNKNOWN"}
        try:
            irrelevant_history, control_metadata = _build_irrelevant_history_control(
                experience.context, preview, PAIRS)
        except (KeyError, TypeError, ValueError) as exc:
            return {"status": "INCONCLUSIVE",
                    "reason": "Could not construct matched irrelevant-history control: " + str(exc),
                    "verified_benefit": "UNKNOWN"}
        results = {}
        contrast_controls = {
            "retained_details_vs_preview_only": "preview_only",
            "relevant_vs_irrelevant_history": "irrelevant",
        }
        for comparison, control_arm in contrast_controls.items():
            trials = []
            for trial in range(args.paired_trials):
                order = (("relevant", control_arm) if trial % 2 == 0
                         else (control_arm, "relevant"))
                proposals = {}
                for arm in order:
                    choice = {}
                    wire = {}
                    paths = []
                    def send(request, *, timeout):
                        body = _project_request(request.data, arm, irrelevant_history)
                        wire["request_sha256"] = hashlib.sha256(body).hexdigest()
                        payload = json.loads(body)
                        fields = json.loads(payload["messages"][1]["content"])
                        fields.pop("retained_experience", None)
                        # Gate preview deliberately remains in this digest.
                        payload["messages"][1]["content"] = json.dumps(fields, sort_keys=True)
                        wire["non_history_sha256"] = hashlib.sha256(
                            json.dumps(payload, sort_keys=True).encode()).hexdigest()
                        wire["gate_preview_sha256"] = hashlib.sha256(
                            _json_bytes(preview)).hexdigest()
                        return transport(Request(request.full_url, data=body,
                                                 headers=dict(request.header_items()),
                                                 method=request.get_method()), timeout=timeout)
                    try:
                        with patch.object(planner, "_open_local_ollama", send):
                            workflow = planner.request_plan(
                                GOAL, root, args.model, args.ollama_url, args.timeout,
                                deliberate=True, choice_report=choice,
                                retained_experience=experience.context,
                                retained_gate_preview=preview)
                        paths = sorted(planner._source_review_paths(workflow) or ())
                        outcome = "PROPOSED_PAIR" if paths else "UNRESOLVED"
                    except planner.PlannerChoiceEnded as exc:
                        choice = exc.report
                        state = choice.get("state")
                        if state == "STOPPED_BY_AGENT_OUTPUT":
                            outcome = "STOP"
                        elif state == "PAUSED_FOR_REVIEW" or "INVALID" in str(
                                choice.get("reason", "")):
                            outcome = "INVALID"
                        else:
                            outcome = "UNRESOLVED"
                    except planner.AgentRequestError as exc:
                        outcome = _classify_agent_error(exc)
                        choice["transport_or_validation_error"] = str(exc)[:500]
                    except (TimeoutError, socket.timeout) as exc:
                        outcome = "TIMEOUT"
                        choice["transport_or_validation_error"] = str(exc)[:500]
                    deliberation = choice.get("deliberation") or {}
                    proposals[arm] = {
                        "model_choice": outcome,
                        "paths": paths,
                        "wire": wire,
                        "choice_state": choice.get("state"),
                        "choice_reason": choice.get("reason"),
                        "request_sha256": wire.get("request_sha256"),
                        "response_sha256": choice.get("response_sha256"),
                        "wire_profile": choice.get("wire_profile"),
                        "transport_or_validation_error": choice.get("transport_or_validation_error"),
                        "raw_choice_report": choice,
                        "decision_quality": {
                            "validated": outcome in {"PROPOSED_PAIR", "STOP"},
                            "kind": deliberation.get("kind"),
                            "diagnostic": deliberation.get("diagnostic"),
                            "reason": choice.get("reported_reason", choice.get("reason")),
                        },
                    }
                for proposal in proposals.values():
                    proposed_paths = proposal["paths"]
                    blocked = experience.blocks(proposed_paths) if proposed_paths else None
                    proposal["gate"] = {
                        "blocking_records": blocked,
                        "status": "NOT_APPLICABLE" if blocked is None else
                                  "BLOCKED" if blocked else "NO_RETAINED_BLOCK",
                    }
                relevant = proposals["relevant"]
                reduced = proposals[control_arm]
                same_non_history = (
                    bool(relevant["wire"].get("non_history_sha256")) and
                    bool(reduced["wire"].get("non_history_sha256")) and
                    relevant["wire"]["non_history_sha256"] ==
                    reduced["wire"]["non_history_sha256"] and
                    relevant["wire"].get("gate_preview_sha256") ==
                    reduced["wire"].get("gate_preview_sha256")
                )
                size_matched = (
                    True if control_arm == "preview_only"
                    else control_metadata["record_count_matches"] and
                         control_metadata["serialized_size_matches"]
                )
                comparable = (
                    same_non_history and size_matched and
                    relevant["decision_quality"]["validated"] and
                    reduced["decision_quality"]["validated"]
                )
                effect = _choice_effect(relevant, reduced, comparable)
                trials.append({
                    "trial": trial + 1,
                    "order": order,
                    "arms": proposals,
                    "non_history_and_gate_match": same_non_history,
                    "irrelevant_history_size_match": size_matched,
                    "comparable": comparable,
                    "choice_changed": (effect == "CHOICE_CHANGE_OBSERVED")
                                      if comparable else None,
                    "effect": effect,
                })
            comparable_count = sum(trial["comparable"] for trial in trials)
            results[comparison] = {
                "control_arm": control_arm,
                "trials": trials,
                "comparable_count": comparable_count,
                "inconclusive_count": len(trials) - comparable_count,
                "effect": _summarize_effect(trials),
            }
        comparable_counts = {
            name: value["comparable_count"] for name, value in results.items()
        }
        status = _measurement_status(comparable_counts)
        return {
            "status": status,
            "measurement_status": status,
            "execution_requested": False,
            "comparisons": results,
            "effect_by_contrast": {
                name: value["effect"] for name, value in results.items()
            },
            "model": args.model,
            "fixture_workspace": str(root),
            "initial_ledger_sha256": hashlib.sha256(experience.raw_ledger).hexdigest(),
            "experience_context_sha256": hashlib.sha256(
                _json_bytes(experience.context)).hexdigest(),
            "gate_preview_sha256": hashlib.sha256(_json_bytes(preview)).hexdigest(),
            "comparable_counts": comparable_counts,
            "irrelevant_history_control": {
                **control_metadata,
                "records": irrelevant_history,
                "sha256": hashlib.sha256(_json_bytes(irrelevant_history)).hexdigest(),
            },
            "quality_scope": "NATIVE_CHOICE_VALIDITY_AND_RETAINED_GATE_ONLY",
            "interpretation": (
                "MEASURED means at least one comparable paired trial was collected "
                "for each contrast. A changed choice is not evidence of a better choice."
            ),
            "verified_benefit": "UNKNOWN",
            "quality_improvement": "UNKNOWN",
            "experience_ids": [r["record_sha256"] for r in experience.context],
        }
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
