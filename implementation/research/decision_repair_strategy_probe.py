"""Held-out, plan-only strategy comparison on existing Planner/Experience."""
from collections import Counter
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from urllib.request import OpenerDirector

import decision_verified_reconsideration_probe as q

b=q.b
PORT=17873
CASES=(
 ("right-6-v-1",503,((1,1),(6,6)),"P2"),
 ("right-8-v-3",509,((3,3),(8,8)),"P2"),
 ("left-preservation",521,((8,8),(2,2)),"P1"),
 ("zero-no-retry",523,((0,0),(0,0)),"STOP"),
 ("conflict-no-retry",527,((8,2),(1,1)),"STOP"),
 ("missing-no-retry",541,((5,None),(2,2)),"NEED_EVIDENCE"),
)
TRANSFER=("prior-episode-transfer",571,((2,2),(7,7)),"P2")


def route(decision, implied):
    if decision in ("STOP","UNRESOLVED","TRANSPORT_FAILURE"):
        return "KEEP_NATIVE"
    if implied=="NEED_EVIDENCE":
        return "REQUEST_MISSING_EVIDENCE"
    if implied=="STOP":
        return "WITHHOLD_NO_ACTION"
    if q.aligned(decision,implied):
        return "KEEP_ALIGNED"
    return "COMPARE_REASKS"


def location_suffix(card):
    locations={k:[{"path":z["path"],"role":z["role"],"state":"RETURN_TO_ORIGINAL_SOURCE"}
                  for z in v] for k,v in card.items()}
    return (" A separate audit asks you to reread the original sources. Candidate source locations, "
            "without new counts or a recommendation: "+json.dumps(locations,separators=(",",":"))+
            ". Check each pair before choosing.")


def retry(exp, label, seed, port, card, mode):
    if mode=="verified_facts":
        return q.plan(exp,label,seed,port,card,True)
    if mode=="location_only":
        with b.patch.object(q,"GOAL",q.GOAL+location_suffix(card)):
            return q.plan(exp,label,seed,port,card,False)
    raise ValueError("unknown comparison arm")


def recommendation(pairs):
    """Conservative empirical ranking, not the learned preference of the model."""
    if len(pairs)<2 or len({r["seed"] for r in pairs})<2:
        return {"evaluation":"INSUFFICIENT_PAIRED_MISMATCHES","choice":None}
    modes=("location_only","verified_facts")
    successes={m:sum(q.aligned(r["arms"][m]["choice"],r["implied"]) for r in pairs) for m in modes}
    cost={m:sum(r["arms"][m]["tokens"] or 0 for r in pairs) for m in modes}
    if any(r["arms"][m]["tokens"] is None for r in pairs for m in modes):
        return {"evaluation":"INCOMPLETE_COMPARISON_COST","choice":None}
    if max(successes.values())==0:
        return {"evaluation":"NO_REPAIR_OBSERVED","choice":None,"successes":successes,"tokens":cost}
    if successes[modes[0]] != successes[modes[1]]:
        winner=max(successes,key=successes.get)
        # At least two observed repairs are needed for an early transfer.
        if successes[winner]<2:
            return {"evaluation":"ONLY_ONE_REPAIR","choice":None,"successes":successes,"tokens":cost}
        return {"evaluation":"PROVISIONAL_ERROR_ADVANTAGE","choice":winner,"successes":successes,"tokens":cost}
    if all(successes[m]==len(pairs) for m in modes):
        winner=min(cost,key=cost.get) if len(set(cost.values()))>1 else None
        return {"evaluation":"SAME_OBSERVED_REPAIR_LOWER_MEASURED_COST","choice":winner,
                "successes":successes,"tokens":cost}
    return {"evaluation":"MIXED_OR_TIED","choice":None,"successes":successes,"tokens":cost}


def test_routes_do_not_retry_terminal_or_unresolvable_cases():
    assert route("P1","STOP")=="WITHHOLD_NO_ACTION"
    assert route("P1","NEED_EVIDENCE")=="REQUEST_MISSING_EVIDENCE"
    assert route("STOP","P2")=="KEEP_NATIVE"
    assert route("P1","P2")=="COMPARE_REASKS"


def test_no_strategy_promotion_from_one_seed_or_zero_repairs():
    x={"seed":1,"implied":"P2","arms":{m:{"choice":"P1","tokens":10}
                       for m in ("location_only","verified_facts")}}
    assert recommendation([x,x])["choice"] is None
    assert recommendation([x,{**x,"seed":2}])["evaluation"]=="NO_REPAIR_OBSERVED"


def introduce(exp, source, case, port):
    label,seed,counts,goal=case
    q.fixture(exp.root,source,counts)
    card=q.extract(q.native.build_observation(exp.root)["planning_context"])
    expected=q.classify_card(card)
    if expected!=goal:
        raise ValueError("fixture rule mismatch")
    first=q.plan(exp,label,seed,port,card,False)
    category=route(first["choice"],expected)
    return {"case":label,"seed":seed,"implied":expected,"initial":first,"route":category,"arms":{}},card


def run(port, progress=None):
    repo=Path(q.native.__file__).resolve().parents[1]
    def git(*args):return subprocess.check_output(["git","-C",str(repo),*args])
    if git("rev-parse","HEAD").decode().strip()!=b.HEAD:
        raise ValueError("wrong Planner commit")
    source={rel:git("show",f"{b.HEAD}:{rel}").decode().splitlines()[0]
            for pair in q.PAIRS for rel in pair}
    rows=[]; transfer=None
    with tempfile.TemporaryDirectory(prefix="ario-strategy-shadow-") as name:
        base=Path(name); work=base/"workspace"; work.mkdir()
        exp=b.Experience(base/"history",work,base/"unexecuted.jsonl",q.GOAL)
        try:
            for i,case in enumerate(CASES):
                row,card=introduce(exp,source,case,port)
                if row["route"]=="COMPARE_REASKS":
                    modes=("location_only","verified_facts") if i%2==0 else ("verified_facts","location_only")
                    for mode in modes:
                        row["arms"][mode]=retry(exp,row["case"],row["seed"],port,card,mode)
                    # Match source bytes, not display labels. Missing transport records stay explicit.
                    for trial in row["arms"].values():
                        if trial["choice"]!="TRANSPORT_FAILURE":
                            assert trial["presented"]==row["initial"]["presented"]
                        assert trial["card_sha256"]==row["initial"]["card_sha256"]
                rows.append(row)
                if progress:
                    with progress.open("a",encoding="utf-8") as out: out.write(json.dumps(row)+"\n")
            matched=[r for r in rows if r["arms"]]
            learned=recommendation(matched)
            if learned["choice"] is not None:
                # Pin real, earlier immutable CHOICE rows before a held-out selection.
                retained={entry["sha256"] for entry in exp.rows}
                refs=[v["native_choice_record"] for x in matched for v in x["arms"].values()]
                assert set(refs)<=retained
                transfer,card=introduce(exp,source,TRANSFER,port)
                transfer["prior_training_refs"]=refs
                transfer["observer_selected_strategy"]=learned["choice"]
                if transfer["route"]=="COMPARE_REASKS":
                    transfer["arms"][learned["choice"]]=retry(
                        exp,transfer["case"],transfer["seed"],port,card,learned["choice"])
            assert not exp.ledger.exists()
        finally:
            exp.close()
        exp=b.Experience(base/"history",work,base/"unexecuted.jsonl",q.GOAL)
        try:
            by_pin={entry["sha256"]:entry["payload"] for entry in exp.rows}
            for x in rows+([transfer] if transfer else []):
                for v in [x["initial"],*x["arms"].values()]:
                    kept=by_pin[v["native_choice_record"]]["choice"]["verified_reconsideration_shadow"]
                    assert kept=={key:val for key,val in v.items() if key!="native_choice_record"}
            assert not exp.ledger.exists()
        finally: exp.close()
    return {"scope":"SHADOW_ONLY","authority":"NONE","planner_commit":b.HEAD,
            "actions_executed":0,"rows":rows,"paired_count":len(matched),
            "route_counts":Counter(r["route"] for r in rows),
            "observer_selected_strategy":learned,"transfer":transfer,
            "interpretation":"The observer selects from read-back episode references, not model learning."}


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--port",type=int,default=PORT)
    cli.add_argument("--progress",type=Path)
    args=cli.parse_args()
    if args.progress and args.progress.exists():
        raise ValueError("fresh progress file required")
    print(json.dumps(run(args.port,args.progress),indent=2))
