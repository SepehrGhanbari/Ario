"""Opt-in extension of #504's native plan-only model canary.

Requires the previous decision_basis_model_probe.py, pinned #466 on PYTHONPATH
and an isolated loopback model server. No workflow execution or policy changes.
Prerecorded choices use Experience; a mismatched plan never becomes an action.
"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import random
import subprocess
import tempfile

import decision_basis_model_probe as basis

PAIRS = basis.planner._APPROVED_REVIEW_PAIRS
CAL_GOAL = ("Select the bounded source review for the pair whose validation showed 12 reproduced "
            "read mismatches in 12 trials. The other pair has zero mismatches in 12 trials. "
            "Treat the count as the evidence, not the file name. If neither has a reproduced "
            "mismatch, STOP. Report one available source reference.")
HOLD_GOAL = ("Select the source review with independently confirmed read-boundary discrepancies. "
             "A higher number of confirmed discrepancies is more useful. If neither review "
             "has a confirmed discrepancy, STOP. Use a supplied source reference.")
AXES = ("alias", "option_order", "excerpt_order", "catalog_order", "json_layout", "grammar_order")
ALIAS = {"P1": "P2", "P2": "P1", "STOP": "STOP"}
SEEDS = (11, 41)
HOLD_SEEDS = (97, 153)


def _wire(messages, schema, axis):
    messages, schema = deepcopy(messages), deepcopy(schema)
    text = messages[1]["content"]
    inputs = json.loads(text)
    if axis == "alias":
        inputs["pairs"] = {ALIAS[k]: v for k, v in inputs["pairs"].items()}
        for branch in schema["anyOf"]:
            enums = branch["properties"]["choice"]["enum"]
            branch["properties"]["choice"]["enum"] = [ALIAS[x] for x in enums]
    if axis in ("option_order", "mirrored"):
        inputs["pairs"] = dict(reversed(list(inputs["pairs"].items())))
    if axis in ("excerpt_order", "mirrored"):
        inputs["planning_context"].reverse()
    if axis in ("catalog_order", "mirrored"):
        inputs["evidence_catalog"] = dict(reversed(list(inputs["evidence_catalog"].items())))
    if axis == "grammar_order":
        schema["anyOf"].reverse()
    if axis == "mirror_alias":
        return _wire(*_wire(messages, schema, "mirrored"), "alias")
    messages[1]["content"] = (json.dumps(inputs, ensure_ascii=False, indent=2)
                              if axis == "json_layout" else basis.wire_json(inputs).decode())
    return messages, schema


def _canonical_choices(schema, undo=False):
    return {ALIAS[key] if undo else key: {**row, "choice": None}
            for branch in schema["anyOf"] for row in [branch["properties"]]
            for key in row["choice"]["enum"]}


def test_axes_preserve_native_admissibility_except_reversible_labels():
    options = {"P1": ["p1", "t1"], "P2": ["p2", "t2"]}
    catalog = {"S01": {"path": "p1", "quote": "exact quote for first"},
               "S02": {"path": "p2", "quote": "exact quote for second"}}
    schema = basis.planner._compact_review_schema(options, catalog, {})
    messages = [{"role": "system", "content": "original"},
                {"role": "user", "content": basis.wire_json({"pairs": options,
                   "evidence_catalog": catalog, "planning_context": [1, 2]}).decode()}]
    for axis in (*AXES, "mirror_alias", "base"):
        transformed, checked = _wire(messages, schema, axis)
        remap = axis in ("alias", "mirror_alias")
        assert _canonical_choices(checked, remap) == _canonical_choices(schema)
        assert transformed[0] == messages[0]
        assert transformed != messages or checked != schema or axis == "base"
        got = json.loads(transformed[1]["content"])
        reverse = {ALIAS[k] if remap else k: v for k,v in got["pairs"].items()}
        assert reverse == options and got["evidence_catalog"] == catalog
        assert sorted(got["planning_context"]) == [1, 2]


def _fixture(root, source, target, held):
    for i, pair in enumerate(PAIRS):
        if i not in (0, 1):
            raise ValueError("this comparison was declared for exactly two pairs")
        hit = f"P{i+1}" == target
        clue = ("# Validation ledger: 12 reproduced read mismatches in 12 trials." if hit else
                "# Validation ledger: 00 reproduced read mismatches in 12 trials.")
        if held:
            clue = ("# Boundary check: 4 discrepancies independently confirmed; reviewed twice." if hit else
                    "# Boundary check: 0 discrepancies independently confirmed; reviewed twice.")
        for j, rel in enumerate(pair):
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(((clue + "\n" if j == 0 else "") + source[rel] + "\n").encode())


def _sample(exp, target, source, axis, seed, phase, port, one_citation=False):
    held = phase == "holdout"
    _fixture(exp.root, source, target, held)
    backend = basis._local_chat
    wire = {}
    def send(messages, schema, chosen_seed, port):
        displayed, transformed = _wire(messages, schema, axis)
        remap = axis in ("alias", "mirror_alias")
        assert _canonical_choices(transformed, remap) == _canonical_choices(schema)
        if one_citation:
            # Post-canary grammar diagnostic only. Native validation and STOP
            # remain unchanged; every permitted form is a subset of native forms.
            for branch in transformed["anyOf"]:
                allowed = branch["properties"]["evidence"]
                if allowed.get("minItems") == 1:
                    assert allowed["maxItems"] >= 1
                    allowed["maxItems"] = 1
        sent, raw, envelope = backend(displayed, transformed, chosen_seed, port)
        inputs = json.loads(displayed[1]["content"])
        wire["displayed_option_order"] = list(inputs["pairs"])
        wire["displayed_evidence_order"] = [x["path"] for x in inputs["planning_context"]]
        wire["wire_grammar_sha256"] = basis.pin(basis.wire_json(transformed))
        try:
            value = json.loads(envelope["message"]["content"],
                               object_pairs_hook=basis.planner._inspection_unique_pairs)
        except (ValueError, TypeError):
            value = None  # Preserve invalid output for native rejection.
        if isinstance(value, dict) and isinstance(value.get("choice"), str) and value["choice"] in ALIAS:
            wire["wire_choice"] = value["choice"]
            refs = value.get("evidence", [])
            if isinstance(refs, list) and len(refs) <= 4 and all(isinstance(ref, str) for ref in refs):
                wire["wire_duplicate_citations"] = len(set(refs)) != len(refs)
            if remap and envelope["done_reason"] != "length":
                value["choice"] = ALIAS[value["choice"]]
                envelope = {**envelope, "message": {"content": basis.wire_json(value).decode()}}
        return sent, raw, envelope
    with basis.patch.object(basis,"_local_chat",send), basis.patch.object(basis,"GOAL",HOLD_GOAL if held else CAL_GOAL):
        row = basis._trial(exp.root, arm=axis, seed=seed, context=phase, order="forward", port=port)
    result = row["model_choice"]
    if result == "CONTINUE":
        result = next(f"P{i+1}" for i,pair in enumerate(PAIRS) if sorted(pair)==row["paths"])
    result = {**row, **wire, "decision": result, "target": target}
    key = exp.choice_only({"presentation_probe": result}, result["status"])
    return {**result, "native_choice_record": key}


def _calibrated(rows):
    required = {(seed, target) for seed in SEEDS for target in ("P1", "P2")}
    scores = [(r["seed"], r["target"], r["decision"]) for r in rows
              if r["target"] in ("P1", "P2") and r["context"] == "calibration"]
    return (len(scores) == len(required) and {(s, t) for s, t, _ in scores} == required
            and all(d == t for _, t, d in scores))


def test_calibration_requires_both_movements_at_each_seed():
    trials = [{"seed": s, "target": t, "decision": t, "context": "calibration"}
              for s in SEEDS for t in ("P1", "P2")]
    assert _calibrated(trials) and not _calibrated(trials[:1])
    assert not _calibrated([*trials[:-1], trials[0]])
    assert not _calibrated([*trials[:-1], {**trials[-1], "decision": "STOP"}])


def _analysis(rows, passed):
    table = {(r["context"],r["seed"],r["target"],r["arm"]):r["decision"] for r in rows}
    calibration = Counter(f'{r["target"]}->{r["decision"]}' for r in rows if r["context"]=="calibration")
    counts = {}
    if passed and any(r["context"] == "axes" for r in rows):
        for axis in AXES:
            n = Counter()
            for seed in SEEDS:
                for t in ("P1","P2"):
                    a = table[("axes",seed,t,"base")]
                    b = table[("axes",seed,t,axis)]
                    if "UNRESOLVED" in (a,b):
                        n["unresolved"] += 1
                    elif a != b:
                        n["changed"] += 1
                    else:
                        n["unchanged"] += 1
            counts[axis]=dict(n)
    h = Counter()
    for r in rows:
        if r["context"] != "holdout" or r["arm"] != "base":
            continue
        seed,t=r["seed"],r["target"]
        a=r["decision"]; b=table[("holdout",seed,t,"mirror_alias")]
        def outcome(x):
            return "correct" if x==t else "unresolved" if x=="UNRESOLVED" else "incorrect"
        h["base_"+outcome(a)] += 1
        # No automatic STOP: an audit defer is not the model's own STOP choice.
        consensus = a if a==b else "UNRESOLVED"
        h["checked_"+outcome(consensus)] += 1
    return {"calibration": dict(calibration), "calibration_passed": passed,
            "axes":counts,"holdout_double_view":dict(h),
            "bias_from_failed_control":"NOT_IDENTIFIED"}


def run(port, stage_file, one_citation=False, calibration_only=False):
    checkout = Path(basis.planner.__file__).resolve().parents[1]
    def git(*args):
        return subprocess.check_output(["git","-C",str(checkout),*args])
    if git("rev-parse","HEAD").decode().strip()!=basis.HEAD:
        raise ValueError("wrong upstream checkout")
    src={p:git("show",f"{basis.HEAD}:{p}").decode().splitlines()[0] for paths in PAIRS for p in paths}
    with tempfile.TemporaryDirectory(prefix="ario-bias-public-") as name:
        base=Path(name); root=base/"workspace"; root.mkdir()
        exp=basis.Experience(base/"retained",root,base/"unexecuted.jsonl",CAL_GOAL)
        rows=[]
        def sample(t,a,s,p):
            r=_sample(exp,t,src,a,s,p,port,one_citation)
            rows.append(r)
            if stage_file:
                with stage_file.open("a",encoding="utf-8") as out:
                    out.write(json.dumps(r,ensure_ascii=False)+"\n")
        try:
            for seed in SEEDS:
                for t in ("P1","P2","STOP"):
                    sample(t,"base",seed,"calibration")
            passed=_calibrated(rows)
            if passed and not calibration_only:
                trials=[(t,a,s) for t in ("P1","P2") for a in ("base",*AXES) for s in SEEDS]
                random.Random(466504).shuffle(trials)
                for t,a,s in trials: sample(t,a,s,"axes")
                for seed in HOLD_SEEDS:
                    for t in ("P1","P2","STOP"):
                        for a in ("base","mirror_alias"): sample(t,a,seed,"holdout")
            assert not exp.ledger.exists()
        finally:
            exp.close()
        exp=basis.Experience(base/"retained",root,base/"unexecuted.jsonl",CAL_GOAL)
        try:
            retained={r["sha256"]:r["payload"] for r in exp.rows}
            assert len(retained)==len(rows)
            for r in rows:
                got=retained[r["native_choice_record"]]
                assert got["kind"]=="CHOICE" and got["choice"]["presentation_probe"]=={
                    k:v for k,v in r.items() if k!="native_choice_record"}
            assert not exp.ledger.exists()
        finally:
            exp.close()
    return {"scope":"SHADOW_ONLY","planner_commit":basis.HEAD,
            "one_citation_diagnostic":one_citation,"summary":_analysis(rows,passed),"trials":rows}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=17863)
    p.add_argument("--stage-file",type=Path)
    p.add_argument("--one-citation-diagnostic", action="store_true")
    p.add_argument("--calibration-only", action="store_true")
    args=p.parse_args()
    if args.stage_file and args.stage_file.exists():
        raise FileExistsError("use a fresh run-local stage file")
    print(json.dumps(run(args.port,args.stage_file,args.one_citation_diagnostic,args.calibration_only),ensure_ascii=False,indent=2))
