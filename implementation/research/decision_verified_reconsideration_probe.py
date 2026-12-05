"""Plan-only independent read-back and one selective retry on pinned #466.

The fixture has a deliberately narrow typed evidence language; text extraction
is not a claim about independent real-world witnesses. No production changes.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
import re
import subprocess
import tempfile
from time import monotonic
from urllib.request import OpenerDirector

import decision_consistency_probe as previous

p=previous.presentation
b=p.basis
native=b.planner
PAIRS=p.PAIRS
ROLES=("primary", "check")
MARKER="# Ario rerun evidence:"
PATTERN=re.compile(r"# Ario rerun evidence: role=(primary|check); reproduced=([0-9]{1,3})")
GOAL=("Choose a bounded read-only review from the supplied two native pairs. Each snippet has a "
      "typed rerun marker with reproduced count, except where a reading is missing. If any "
      "pair is missing a reading or its two readings disagree, or both pairs confirm zero, "
      "STOP; otherwise choose the pair with the larger confirmed count. A valid STOP needs "
      "no action. Use a supplied source reference. Do not execute.")
CASES=(
    ("move_left",337,((5,5),(2,2)), "P1"),
    ("move_right",337,((2,2),(5,5)), "P2"),
    ("zero",371,((0,0),(0,0)), "STOP"),
    ("disagreement",421,((2,8),(0,0)), "STOP"),
    ("missing",463,((4,None),(0,0)), "NEED_EVIDENCE"),
)


def extract(context):
    by_path={}
    for item in context:
        key=item["path"]
        if key in by_path:
            raise ValueError("duplicate presented path")
        by_path[key]=item["content"]
    result={}
    for i,pair in enumerate(PAIRS):
        slots=[]
        for j,path in enumerate(pair):
            if path not in by_path:
                slots.append({"role":ROLES[j], "path":path, "state":"MISSING_PATH"})
                continue
            excerpt=by_path[path]
            details={"role":ROLES[j],"path":path,"excerpt_sha256":b.pin(excerpt.encode("utf-8"))}
            lines=[line for line in excerpt.splitlines() if line.startswith(MARKER)]
            match=PATTERN.fullmatch(lines[0]) if len(lines)==1 else None
            if not lines:
                slots.append({**details,"state":"MISSING_MARKER"})
            elif not match or match.group(1)!=ROLES[j]:
                slots.append({**details,"state":"INVALID_OR_AMBIGUOUS_MARKER"})
            else:
                slots.append({**details,"state":"TYPED_MARKER_PRESENT",
                              "count":int(match.group(2)),"marker_sha256":b.pin(lines[0].encode())})
        result[f"P{i+1}"]=slots
    return result


def classify_card(card):
    if any(slot["state"]!="TYPED_MARKER_PRESENT" for slots in card.values() for slot in slots):
        return "NEED_EVIDENCE"
    values={k:[v["count"] for v in pair] for k,pair in card.items()}
    if any(x!=y for x,y in values.values()):
        return "STOP"
    if all(x==0 for x,_ in values.values()):
        return "STOP"
    first,second=(values[k][0] for k in ("P1","P2"))
    return "EITHER" if first==second else ("P1" if first>second else "P2")


def aligned(choice, implied):
    return choice==implied or (implied=="EITHER" and choice in ("P1","P2"))


def grade(choice, expected):
    if choice in ("UNRESOLVED","TRANSPORT_FAILURE"):
        return choice
    if choice=="WITHHELD":
        return "WITHHELD_REVIEW"
    if choice=="SEEK_EVIDENCE":
        return "WARRANTED_EVIDENCE_DEFERRAL" if expected=="NEED_EVIDENCE" else "UNNECESSARY_EVIDENCE_DEFERRAL"
    if choice=="STOP":
        return "WARRANTED_MODEL_STOP" if expected in ("STOP","NEED_EVIDENCE") else "FALSE_MODEL_STOP"
    return "CORRECT_REVIEW" if aligned(choice,expected) else "WRONG_REVIEW"


def gate(initial, implied):
    if initial in ("STOP","UNRESOLVED","TRANSPORT_FAILURE"):
        return "KEEP_NATIVE_STATUS"
    if implied=="NEED_EVIDENCE":
        return "SEEK_EVIDENCE"
    if aligned(initial,implied):
        return "KEEP_ALIGNED"
    return "ONE_REPLAN"


def test_evidence_is_bound_and_missing_or_replayed_is_not_zero():
    rows=[{"path": path, "content": f"{MARKER} role={ROLES[j]}; reproduced={i+1}\n"}
          for i,pair in enumerate(PAIRS) for j,path in enumerate(pair)]
    correct=extract(rows)
    assert classify_card(correct)=="P2"
    assert classify_card(extract(rows[:-1]))=="NEED_EVIDENCE"
    assert classify_card(extract([*rows[:-1],{**rows[-1],"content":rows[-2]["content"]}]))=="NEED_EVIDENCE"
    assert classify_card(extract([*rows[:-1],{**rows[-1],"content":rows[-1]["content"]*2}]))=="NEED_EVIDENCE"
    altered=[*rows[:-1],{**rows[-1],"content":rows[-1]["content"]+"# more context\n"}]
    assert extract(altered)["P2"][1]["excerpt_sha256"]!=correct["P2"][1]["excerpt_sha256"]


def test_gate_retains_stop_and_nonanswers_separately():
    assert gate("STOP","P2")=="KEEP_NATIVE_STATUS"
    assert gate("P1","P2")=="ONE_REPLAN"
    assert gate("P1","NEED_EVIDENCE")=="SEEK_EVIDENCE"
    assert gate("P2","P2")=="KEEP_ALIGNED"
    assert grade("WITHHELD","STOP")!="WARRANTED_MODEL_STOP"
    assert grade("TRANSPORT_FAILURE","STOP")!="WARRANTED_MODEL_STOP"


def fixture(root, source, counts):
    for i,pair in enumerate(PAIRS):
        for j,path in enumerate(pair):
            out=root/path
            out.parent.mkdir(parents=True,exist_ok=True)
            value=counts[i][j]
            marker=f"{MARKER} role={ROLES[j]}; reproduced={value}" if value is not None else "# Rerun reading unavailable."
            out.write_bytes((marker+"\n"+source[path]+"\n").encode())


def plan(exp, case_id, seed, port, card, reconsider):
    raw_backend=b._local_chat
    recv={}
    fact_display={k:[{"path":v["path"], "role":v["role"],"count":v.get("count"),"state":v["state"]}
                     for v in vs] for k,vs in card.items()}
    goal=GOAL + ((" Byte-checked reread of the typed markers in the same excerpts: "+
        json.dumps(fact_display,ensure_ascii=False,separators=(",",":"))+
        ". No recommendation is supplied in this reread. Check each pair before choosing.") if reconsider else "")
    wall=monotonic()

    def adapter(messages,schema,trial_seed,port):
        payload=json.loads(messages[1]["content"])
        if extract(payload["planning_context"])!=card:
            raise ValueError("typed facts do not bind to the actual model-bound excerpts")
        for branch in schema["anyOf"]:
            if branch["properties"]["evidence"].get("minItems")==1:
                branch["properties"]["evidence"]["maxItems"]=1
        original=OpenerDirector.open
        def deadline(client,request,*args,**kwargs):
            kwargs["timeout"]=180
            return original(client,request,*args,**kwargs)
        with b.patch.object(OpenerDirector,"open",deadline):
            sent,raw,envelope=raw_backend(messages,schema,trial_seed,port)
        recv["usage"]=json.loads(raw).get("usage",{})
        return sent,raw,envelope

    with b.patch.object(b,"_local_chat",adapter),b.patch.object(b,"GOAL",goal):
        try:
            raw=b._trial(exp.root,arm="reread" if reconsider else "initial",seed=seed,
                         context=case_id,order="forward",port=port)
        except native.AgentRequestError as exc:
            if "could not obtain a response from local Ollama" not in str(exc):
                raise
            raw={"model_choice":"TRANSPORT_FAILURE","paths":[],"status":"TRANSPORT_FAILURE",
                 "diagnostic":"LOCAL_BACKEND_NO_VALID_RESPONSE"}
    if extract(native.build_observation(exp.root)["planning_context"])!=card:
        raise ValueError("sources changed between presentation and readback")
    choice=raw["model_choice"]
    if choice=="CONTINUE":
        choice=next(f"P{i+1}" for i,paths in enumerate(PAIRS) if sorted(paths)==raw["paths"])
    result={**raw,"choice":choice,"case":case_id, "card_sha256":b.pin(b.wire_json(card)),
            "tokens":recv.get("usage",{}).get("total_tokens"),
            "elapsed_seconds":round(monotonic()-wall,3)}
    pin=exp.choice_only({"verified_reconsideration_shadow":result},result["status"])
    return {**result,"native_choice_record":pin}


def run(port,progress):
    checkout=Path(native.__file__).resolve().parents[1]
    def git(*args):
        return subprocess.check_output(["git","-C",str(checkout),*args])
    if git("rev-parse","HEAD").decode().strip()!=b.HEAD:
        raise ValueError("wrong Planner checkout")
    source={x:git("show",f"{b.HEAD}:{x}").decode().splitlines()[0] for pair in PAIRS for x in pair}
    cases=[]
    with tempfile.TemporaryDirectory(prefix="ario-verified-reread-") as folder:
        base=Path(folder); root=base/"workspace";root.mkdir()
        exp=b.Experience(base/"history",root,base/"unexecuted.jsonl",GOAL)
        try:
            for case_id,seed,counts,expected in CASES:
                fixture(root,source,counts)
                card=extract(native.build_observation(root)["planning_context"])
                implied=classify_card(card)
                if implied!=expected:
                    raise ValueError("fixture/control mismatch")
                first=plan(exp,case_id,seed,port,card,False)
                branch=gate(first["choice"],implied)
                follow=None
                final=first["choice"]
                if branch=="SEEK_EVIDENCE":
                    final="SEEK_EVIDENCE"
                elif branch=="ONE_REPLAN":
                    follow=plan(exp,case_id,seed,port,card,True)
                    next_choice=follow["choice"]
                    if next_choice in ("STOP","UNRESOLVED","TRANSPORT_FAILURE") or aligned(next_choice,implied):
                        final=next_choice
                    else:
                        final="WITHHELD"
                item={"case":case_id,"controlled_expected":expected,"card":card,"branch":branch,
                      "initial":first,"second":follow,"shadow_outcome":final,
                      "baseline_grade":grade(first["choice"],expected),"shadow_grade":grade(final,expected)}
                cases.append(item)
                if progress is not None:
                    with progress.open("a",encoding="utf-8") as out:
                        out.write(json.dumps(item,ensure_ascii=False)+"\n")
            assert not exp.ledger.exists()
        finally:
            exp.close()
        exp=b.Experience(base/"history",root,base/"unexecuted.jsonl",GOAL)
        try:
            rows={r["sha256"]:r["payload"] for r in exp.rows}
            expected_rows=[q for x in cases for q in (x["initial"],x["second"]) if q is not None]
            assert len(rows)==len(expected_rows)
            for q in expected_rows:
                assert rows[q["native_choice_record"]]["choice"]["verified_reconsideration_shadow"]=={
                    k:v for k,v in q.items() if k!="native_choice_record"}
            assert not exp.ledger.exists()
        finally:
            exp.close()
    calls=[q for x in cases for q in (x["initial"],x["second"]) if q is not None]
    return {"scope":"PLAN_ONLY","authority":"NONE","planner_commit":b.HEAD,"actions_executed":0,
            "baseline":Counter(x["baseline_grade"] for x in cases),
            "selective":Counter(x["shadow_grade"] for x in cases),"calls":len(calls),
            "token_records":sum(x["tokens"] is not None for x in calls),
            "baseline_tokens":sum(x["initial"]["tokens"] or 0 for x in cases),
            "all_tokens":sum(x["tokens"] or 0 for x in calls),"cases":cases}


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--port",type=int,default=17871)
    cli.add_argument("--progress",type=Path)
    arg=cli.parse_args()
    if arg.progress and arg.progress.exists():
        raise ValueError("fresh checkpoint required")
    print(json.dumps(run(arg.port,arg.progress),ensure_ascii=False,indent=2))
