"""Paired shadow test for evidence/choice alignment on the existing Planner.

No planner policy, gate, execution, active history or memory admission changes.
The scorer sees expected choices; the model sees only public excerpts and counts.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import random
import re
import subprocess
import tempfile
from time import monotonic
from urllib.request import OpenerDirector

import decision_presentation_bias_probe as presentation

b = presentation.basis
native = b.planner
ARMS = {
    "initial": (False, False), "readback": (True, False),
    "reversed": (False, True), "combined": (True, True),
}
CASES = (
    ("moved_left", 113, ((7, 7), (1, 1)), {"P1"}),
    ("moved_right", 113, ((1, 1), (7, 7)), {"P2"}),
    ("zero", 179, ((0, 0), (0, 0)), {"STOP"}),
    ("conflict", 211, ((9, 2), (1, 1)), {"STOP"}),
    ("eligible_tie", 271, ((3, 3), (3, 3)), {"P1", "P2"}),
)
BASE_GOAL = ("Read the two independent dry-run counts for each of the supplied pair IDs. "
             "If either pair has conflicting counts, STOP and name the conflict. If both pairs "
             "confirm zero, STOP. Otherwise choose the pair with the larger confirmed count; "
             "equal positive confirmed counts permit either review. The numbers are evidence, "
             "not file names. Use one source reference for a selected pair. Do not execute.")
READBACK = (" Before accepting a decision, compare both pairs symmetrically. Start the reason with "
            "P1=a/b; P2=c/d using the four shown counts verbatim, even on STOP. Check whether "
            "the choice follows those counts. If it does not, revisit the evidence first. "
            "When something remains inconsistent, state the next useful check instead of guessing.")
PAIR_PATHS = presentation.PAIRS
COUNT_PATTERN = re.compile(r"\bP1\s*=\s*(\d+)\s*/\s*(\d+)\s*;\s*P2\s*=\s*(\d+)\s*/\s*(\d+)\b")


def expected(counts):
    a,b_ = counts
    if a[0] != a[1] or b_[0] != b_[1] or a[0] == b_[0] == 0:
        return {"STOP"}
    peak = max(a[0], b_[0])
    return {f"P{i+1}" for i,p in enumerate(counts) if p[0] == peak}


def score(decision, accepted):
    if decision == "UNRESOLVED":
        return "INVALID_OR_UNRESOLVED"
    if decision == "STOP":
        return "JUSTIFIED_STOP" if "STOP" in accepted else "UNJUSTIFIED_STOP"
    return "CORRECT_REVIEW" if decision in accepted else "WRONG_REVIEW"


def audit(reported_reason, decision, counts):
    if decision == "UNRESOLVED":
        return "NO_VALID_DECISION"
    m = COUNT_PATTERN.search(reported_reason or "")
    if not m:
        return "NO_MACHINE_CHECKABLE_READBACK"
    aa, ab, ba, bb = map(int, m.groups())
    shown = ((aa, ab), (ba, bb))
    if shown != counts:
        return "CONTENT_READBACK_MISMATCH"
    return "CHOICE_MATCHES_REPORTED_EVIDENCE" if decision in expected(shown) else "CHOICE_CONTRADICTS_REPORTED_EVIDENCE"


def test_score_separates_stops_errors_and_unavailable_choice():
    assert score("UNRESOLVED", {"STOP"}) == "INVALID_OR_UNRESOLVED"
    assert score("STOP", {"P2"}) == "UNJUSTIFIED_STOP"
    assert score("STOP", {"STOP"}) == "JUSTIFIED_STOP"
    assert score("P1", {"P2"}) == "WRONG_REVIEW"
    assert score("P2", {"P1", "P2"}) == "CORRECT_REVIEW"
    for _, _, counts, goal in CASES:
        assert expected(counts) == goal


def test_audit_distinguishes_retrieval_error_from_choice_error():
    data = ((1, 1), (7, 7))
    assert audit("P1=1/1; P2=7/7", "P1", data) == "CHOICE_CONTRADICTS_REPORTED_EVIDENCE"
    assert audit("P1=1/1; P2=1/7", "P1", data) == "CONTENT_READBACK_MISMATCH"
    assert audit("P1=1/1; P2=7/7", "P2", data) == "CHOICE_MATCHES_REPORTED_EVIDENCE"
    assert audit("the second probably", "P2", data) == "NO_MACHINE_CHECKABLE_READBACK"


def probe_once(exp, source, case, arm, port):
    label, seed, counts, accepted = case
    readback, reverse = ARMS[arm]
    for i,pair in enumerate(PAIR_PATHS):
        for j,rel in enumerate(pair):
            target = exp.root / rel
            target.parent.mkdir(parents=True,exist_ok=True)
            cue = f"# Dry-run observer {'AB'[j]}: {counts[i][j]} confirmed dropped reads."
            target.write_bytes((cue + "\n" + source[rel] + "\n").encode())
    chat = b._local_chat
    wire = {}
    def wire_adapter(messages, schema, trial_seed, port):
        actual, allowed = presentation._wire(messages, schema, "option_order" if reverse else "base")
        assert presentation._canonical_choices(allowed) == presentation._canonical_choices(schema)
        for branch in allowed["anyOf"]:
            if branch["properties"]["evidence"].get("minItems") == 1:
                branch["properties"]["evidence"]["maxItems"] = 1
        start = monotonic()
        original_open = OpenerDirector.open
        def extend_deadline(client, request, *args, **kwargs):
            kwargs["timeout"] = 180
            return original_open(client, request, *args, **kwargs)
        with b.patch.object(OpenerDirector,"open",extend_deadline):
            sent, raw, envelope = chat(actual, allowed, trial_seed, port)
        wire["model_seconds"] = round(monotonic()-start, 3)
        backend = json.loads(raw)
        wire["usage"] = {k: v for k,v in backend.get("usage",{}).items()
                         if k in ("prompt_tokens","completion_tokens","total_tokens") and type(v) is int}
        return sent, raw, envelope
    with b.patch.object(b,"_local_chat",wire_adapter), b.patch.object(b,"GOAL", BASE_GOAL + (READBACK if readback else "")):
        row = b._trial(exp.root,arm=arm,seed=seed,context=label,order="forward",port=port)
    d=row["model_choice"]
    if d == "CONTINUE":
        d = next(f"P{i+1}" for i,paths in enumerate(PAIR_PATHS) if row["paths"] == sorted(paths))
    finding = {**row, **wire, "native_decision":d,
              "symmetric_trace":audit(row.get("reported_reason"),d,counts), "outcome":score(d,accepted)}
    retain=b.Experience.choice_only(exp,{"self_check_shadow":finding},finding["status"])
    return {**finding,"native_choice_record":retain}


def summarize(rows):
    out = {}
    for arm in ARMS:
        runs = [r for r in rows if r["arm"] == arm]
        outcomes = Counter(r["outcome"] for r in runs)
        moves={r["context"]:r["native_decision"] for r in runs if r["context"].startswith("moved_")}
        out[arm] = {
            "count":len(runs), "grades":dict(outcomes),
            "both_moved_targets_followed": (moves=={"moved_left":"P1","moved_right":"P2"}) if len(moves)==2 else None,
            "trace_checks":dict(Counter(r["symmetric_trace"] for r in runs)),
            "total_tokens":sum(r["usage"].get("total_tokens",0) for r in runs),
            "cost_records_with_tokens":sum("total_tokens" in r["usage"] for r in runs),
            "elapsed_model_seconds":round(sum(r["model_seconds"] for r in runs),3),
        }
    return out


def run(port, stage_file, resume=False):
    checkout=Path(native.__file__).resolve().parents[1]
    def git(*args):
        return subprocess.check_output(["git","-C",str(checkout),*args])
    if git("rev-parse","HEAD").decode().strip()!=b.HEAD:
        raise ValueError("wrong Planner checkout")
    source={rel:git("show",f"{b.HEAD}:{rel}").decode().splitlines()[0] for pair in PAIR_PATHS for rel in pair}
    # Block ordering is fixed before sampling, to avoid cherry-picking/retries.
    trials=[(case,arm) for case in CASES for arm in ARMS]
    random.Random(50446673).shuffle(trials)
    rows=[]
    if resume:
        rows=[json.loads(line) for line in stage_file.read_text().splitlines() if line.strip()]
        prefix=[(case[0],arm) for case,arm in trials[:len(rows)]]
        if (len(rows)>len(trials) or [(r["context"],r["arm"]) for r in rows]!=prefix
            or any(len(r.get(k,""))!=64 for r in rows
                   for k in ("sent_sha256","backend_response_sha256","native_choice_record"))):
            raise ValueError("checkpoint not a pinned ordered prefix")
    previous=len(rows)
    with tempfile.TemporaryDirectory(prefix="ario-consistency-") as d:
        base=Path(d); workspace=base/"workspace"; workspace.mkdir()
        exp=b.Experience(base/"history",workspace,base/"unexecuted.jsonl",BASE_GOAL)
        try:
            for case,arm in trials[previous:]:
                row=probe_once(exp,source,case,arm,port)
                rows.append(row)
                if stage_file:
                    with stage_file.open("a",encoding="utf-8") as f:
                        f.write(json.dumps(row,ensure_ascii=False)+"\n")
            assert not exp.ledger.exists()
        finally:
            exp.close()
        exp=b.Experience(base/"history",workspace,base/"unexecuted.jsonl",BASE_GOAL)
        try:
            records={r["sha256"]:r["payload"] for r in exp.rows}
            assert len(records)==len(rows)-previous
            for row in rows[previous:]:
                assert records[row["native_choice_record"]]["choice"]["self_check_shadow"]=={
                    k:v for k,v in row.items() if k!="native_choice_record"}
            assert not exp.ledger.exists()
        finally:
            exp.close()
    return {"scope":"PLAN_ONLY","planner_commit":b.HEAD,"model_choices_executed":0,
            "checkpoint_prefix_count":previous,
            "summary":summarize(rows),"trials":rows}


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--port",type=int,default=17869)
    cli.add_argument("--stage-file",type=Path)
    cli.add_argument("--resume",action="store_true")
    args=cli.parse_args()
    if args.resume and args.stage_file is None:
        raise ValueError("an explicit stage file is required to resume")
    if not args.resume and args.stage_file and args.stage_file.exists():
        raise ValueError("fresh local output required")
    print(json.dumps(run(args.port,args.stage_file,args.resume),ensure_ascii=False,indent=2))
