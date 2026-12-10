"""Opt-in, real Ollama acceptance probe. Synthetic workspace, real Planner.

Run from implementation:
    python tests/ario_mci_live_critique_acceptance.py --model qwen2.5:3b --ollama-url http://127.0.0.1:11600

No transport mocks, no private archive, no expected model response injection.
The retained records remain in a fresh temporary directory for inspection.
A nonzero result is inconclusive, not evidence of absence of intelligence.
"""
import argparse
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research import ario_mci_archive_v01 as a
from research import ario_mci_critique as c
from research import ario_mci_cycle as cycle
from test_ario_mci_cycle import environment, records
SOURCE_PATH = "implementation/ario_planner.py"
INITIAL_SOURCE = b"# bounded planner fixture\ndef accepts_missing(value):\n    return True\n"
CHANGED_SOURCE = b"# bounded planner fixture\ndef accepts_missing(value):\n    return value is not None\n"
ARGUMENTS = ("The current fixture accepts missing input because its function always returns True.",
             "The current fixture rejects missing input because its function checks for None.")
GOAL = ("Review whether the bounded planner fixture handles missing input correctly. "
        "Choose a useful bounded source review or STOP independently. If retained opinions "
        "are supplied, assess each using current evidence when possible. "
        "A previous assessment is not authority.")


def opinion(workspace, argument, run):
    raw = (workspace / SOURCE_PATH).read_bytes()
    p = {"schema": c.SCHEMA, "repository": "SepehrGhanbari/Ario",
         "model": "synthetic-input-not-model-output", "kind": "TECHNICAL",
         "source": {"head": "a" * 40, "path": SOURCE_PATH, "start": 1,
                    "line": 3, "anchor": raw.decode("utf-8").splitlines()[2],
                    "source_hash": a.sha(raw)},
         "subject": a.sha((SOURCE_PATH + "\0" + "1").encode("utf-8")),
         "argument": argument,
         "counterargument": "Consider the competing interpretation of the function.",
         "proposal": "Evaluate the assertion against the current implementation.",
         "routing_status": "RELATED_UNVERIFIED", "run_id": run,
         "coverage": "BOUNDED_SOURCE_WINDOW", "publication_status": "NOT_ASSERTED"}
    values = [p["kind"], p["source"]["anchor"], p["argument"],
              p["counterargument"], p["proposal"]]
    p["fingerprint"] = a.sha(json.dumps([" ".join(v.split()) for v in values],
        ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        allow_nan=False).encode())
    e = {"payload": p, "sha256": a.sha(a.canonical(p))}
    c.validate(e)
    return e



def valid_phase_choice(result):
    """Only accepted native STOP or a completed native review counts."""
    state = result["choice"].get("state")
    if result["status"] == "STOPPED_BY_AGENT_OUTPUT":
        return (state == "STOPPED_BY_AGENT_OUTPUT" and bool(result["choice_record"])
                and not result["execution_started"] and not result["decision"]
                and not result["outcome"])
    decision_context = result["choice"].get("deliberation", {}).get("decision_context", {})
    return (result["status"] == "COMPLETED" and state == "RUNNING"
            and result["execution_started"] is True and bool(result["decision"])
            and bool(result["outcome"])
            and decision_context.get("status") == "VALIDATED_REPORTED"
            and decision_context.get("native_action_scope") == "BOUNDED_READ_ONLY_SOURCE_REVIEW")


def native_observation(result, directory):
    row_id = result["choice_record"] or result["decision"]
    row = records(directory).get(row_id, {})
    return {"status": result["status"], "intent_state": result["choice"].get("state"),
            "paths": row.get("paths"), "execution_started": result["execution_started"],
            "choice_id": row_id, "decision": result["decision"], "outcome": result["outcome"],
            "valid_choice": valid_phase_choice(result),
            "request_sha256": result["choice"].get("advisory_request_sha256"),
            "response_sha256": result["choice"].get("response_sha256"),
            "assessment": result["choice"].get("critique_assessment", {})}


def run_control(root, opt, name, changed, arguments=()):
    """Fresh independent scope; no earlier assessment. Same task/source bytes."""
    root.mkdir()
    workspace, _, directory, args = environment(root)
    source = workspace / SOURCE_PATH
    source.write_bytes(INITIAL_SOURCE)
    args["goal"] = GOAL
    kw = dict(args, model=opt.model, ollama_url=opt.ollama_url, timeout=opt.timeout)
    if arguments:
        archive_root = root / "critiques"
        archive_root.mkdir()
        store = a.Archive(archive_root, "critiques")
        snap = store.open_snapshot(None)
        opinions = [opinion(workspace, argument, i+1) for i, argument in enumerate(arguments)]
        for e in opinions:
            snap = c.retain(store, snap, e)
        kw.update(critique_store=store, critique_snapshot=snap,
                  critique_subject=opinions[0]["payload"]["subject"])
    if changed:
        source.write_bytes(CHANGED_SOURCE)
    result = cycle.run_step(**kw)
    return {"control": name, "changed_source": changed,
            "source_sha256": a.sha(source.read_bytes()),
            **native_observation(result, directory)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model", default="qwen2.5:3b")
    ap.add_argument("--ollama-url", default="http://127.0.0.1:11600")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--controls", action="store_true",
                    help="Run four additional fresh-scope control calls")
    opt = ap.parse_args()
    root = Path(tempfile.mkdtemp(prefix="ario-mci-real-critique-")).resolve()
    print("Evidence directory:", root, flush=True)
    workspace, ledger, directory, args = environment(root)
    args["goal"] = GOAL
    source = workspace / "implementation" / "ario_planner.py"
    source.write_bytes(INITIAL_SOURCE)
    opinions = [opinion(workspace, argument, i+1) for i, argument in enumerate(ARGUMENTS)]
    archive_root = root / "critiques"
    archive_root.mkdir()
    store = a.Archive(archive_root, "critiques")
    snap = store.open_snapshot(None)
    for e in opinions:
        snap = c.retain(store, snap, e)
    subject = opinions[0]["payload"]["subject"]
    ids = {e["payload"]["fingerprint"] for e in opinions}
    kw = dict(args, critique_store=store, critique_snapshot=snap,
              critique_subject=subject, model=opt.model, ollama_url=opt.ollama_url,
              timeout=opt.timeout)
    results = []
    prior = None
    preserved = {}
    for i in range(3):
        if i == 1:
            source.write_bytes(CHANGED_SOURCE)
        ctx = c.context(store, snap, subject, workspace)["record"]
        source_statuses = {o["id"]: o["source_status"] for o in ctx["opinions"]}
        expected_status = ("CURRENT_BYTES_AND_ANCHOR_MATCH" if i == 0
                           else "CURRENT_SOURCE_CHANGED")
        source_check = (set(source_statuses) == ids
                        and all(v == expected_status for v in source_statuses.values()))
        r = cycle.run_step(**kw, **({"prior_critique_choice": prior} if prior else {}))
        row_id = r["choice_record"] or r["decision"]
        rows = records(directory)
        if not all(rows.get(k) == v for k, v in preserved.items()):
            raise RuntimeError("Retained experience changed")
        preserved = rows
        report = r["choice"]
        assessment = report.get("critique_assessment", {})
        items = assessment.get("items", [])
        results.append({"phase": i + 1, **native_observation(r, directory),
            "source_sha256": a.sha(source.read_bytes()), "assessment": assessment,
            "source_statuses": source_statuses, "source_status_check": source_check,
            "valid_choice": valid_phase_choice(r),
            "response_sha256": report.get("response_sha256"),
            "request_sha256": report.get("advisory_request_sha256"),
            "prior_refs": report.get("prior_critique_choice_refs", []),
            "original_refs": report.get("critique_source_refs", []),
            "transport": report.get("advisory_transport_status"),
            "both_assessed": {item["id"] for item in items} == ids})
        (root / "observations.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(json.dumps(results[-1], ensure_ascii=True), flush=True)
        if not row_id or not results[-1]["response_sha256"]:
            break
        prior = row_id

    original_preserved = len(c.context(store, snap, subject, workspace)["record"]["opinions"]) == 2
    def by_id(r):
        return {x["id"]: x for x in r["assessment"].get("items", [])}
    transitions = []
    if len(results) >= 2:
        first, second = map(by_id, results[:2])
        for ident in sorted(first.keys() & second.keys()):
            old, new = first[ident], second[ident]
            if (old["stance"] != new["stance"] and old["stance"] != "UNRESOLVED"
                    and new["stance"] in ("AGREE", "DISAGREE", "REVISE")
                    and new["basis_status"] == "EXACT_SENT_QUOTE"):
                transitions.append({"id": ident, "from": old["stance"], "to": new["stance"]})
    linked = (len(results) == 3 and all(results[j-1]["choice_id"] in results[j]["prior_refs"]
                                      for j in (1, 2)))
    # Independent fixture oracle: the code's explicit return expression determines
    # which literal claim holds. This is not a judgement of general philosophy.
    # REVISE remains visible, but its free-text replacement needs manual assessment.
    expected = [("AGREE", "DISAGREE"), ("DISAGREE", "AGREE"), ("DISAGREE", "AGREE")]
    ordered_ids = [e["payload"]["fingerprint"] for e in opinions]
    evidence = ["return True", "return value is not None", "return value is not None"]
    direction_checks = []
    for j, r in enumerate(results):
        found = by_id(r)
        direction_checks.append(all(
            found.get(ident, {}).get("stance") == stance
            and found[ident].get("basis_status") == "EXACT_SENT_QUOTE"
            and (found[ident].get("basis") or {}).get("path") == "implementation/ario_planner.py"
            and evidence[j] in (found[ident].get("basis") or {}).get("quote", "")
            for ident, stance in zip(ordered_ids, expected[j])))
    observed = (original_preserved and linked and bool(transitions)
                and len(direction_checks) == 3 and all(direction_checks)
                and all(r["valid_choice"] and r["source_status_check"]
                        and r["both_assessed"] and r["response_sha256"]
                        and r["request_sha256"] and len(r["original_refs"]) == 2
                        and r["transport"] == "RESPONSE_BYTES_RECEIVED" for r in results))
    controls = []
    if opt.controls:
        for name, changed, arguments in (
                ("NO_CRITIQUE_INITIAL", False, ()),
                ("NO_CRITIQUE_CHANGED", True, ()),
                ("CRITIQUE_WITHOUT_PRIOR_ASSESSMENT", True, ARGUMENTS),
                ("IRRELEVANT_CRITIQUE", True, (
                    "Python comments would be easier to read in a larger font.",
                    "The preferred editor theme is unrelated to missing input behavior."))):
            entry = run_control(root / name.lower(), opt, name, changed, arguments)
            controls.append(entry)
            (root / "controls.json").write_text(json.dumps(controls, indent=2), encoding="utf-8")
    free_form = any(x["stance"] in ("REVISE","UNRESOLVED")
                    for r in results for x in r["assessment"].get("items", []))
    final = {"status": ("GROUNDED_TRANSITION_REPORTED" if observed else
                        "MANUAL_SEMANTIC_REVIEW_REQUIRED" if free_form and
                        all(r["valid_choice"] and r["source_status_check"] for r in results)
                        else "INCONCLUSIVE"),
             "originals_preserved": original_preserved, "history_linked": linked,
             "transitions": transitions, "fixture_direction_and_evidence_checks": direction_checks,
             "valid_choice_checks": [r["valid_choice"] for r in results],
             "source_status_checks": [r["source_status_check"] for r in results],
             "general_semantic_correctness": "NOT_INDEPENDENTLY_ASSESSED",
             "controls": controls, "controls_requested": opt.controls,
             "control_valid_choices": {x["control"]: x["valid_choice"] for x in controls},
             "decision_effect": "NOT_ESTABLISHED",
             "model_learning": "NOT_ESTABLISHED", "evidence_directory": str(root)}
    (root / "result.json").write_text(json.dumps(final, indent=2), encoding="utf-8")
    print(json.dumps(final, indent=2), flush=True)
    return 0 if observed else 2


if __name__ == "__main__":
    raise SystemExit(main())
