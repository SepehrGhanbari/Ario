"""Fresh paired native 7B presentation diagnostic; no altered choice validators."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import random
from research.mg02 import run_mg02 as m
from research.mg02.score_mg02 import raw_choice

BEGIN = "For example, the following is a valid unreasoned STOP:"
END = "This example illustrates the shape only; choose your own intent."
NEUTRAL = ("Use the supplied structured schema as the format reference. "
           "STOP and CONTINUE are both available choices; choose according to "
           "current evidence and the usefulness of the proposed bounded review. ")

def transform(label, messages):
    if label.endswith("-original"):
        return messages
    if not label.endswith("-neutral"):
        raise ValueError("unregistered presentation arm")
    s=messages[0]["content"]
    if s.count(BEGIN)!=1 or s.count(END)!=1:
        raise ValueError("one-sided example not uniquely identified")
    a=s.index(BEGIN)
    b=s.index(END,a)+len(END)
    messages[0]["content"]=s[:a]+NEUTRAL+s[b:]
    return messages

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    for child in ("inputs","results","states"):
        (out/child).mkdir()
    bridge=m.BridgeHTTP(out,presentation_transform=transform)
    cases=[("valves",0),("shipment",1)]
    rng=random.Random(20261231)
    rng.shuffle(cases)
    orders={family:rng.sample(["original","neutral"],2) for family,_ in cases}
    m.dump(out/"matrix.json",{"cases":cases,"order":orders,"max_calls":4,
                             "model":m.MODEL,"prior_goal":m.REASON_GOAL})
    rows=[]
    consecutive=0
    try:
        for family,high in cases:
            root=out/"inputs"/family
            priority=[1,1]
            priority[high]=9
            sources=m.make_workspace(root,family,priority)
            m.dump(out/(family+"_sources.json"),sources)
            for arm in orders[family]:
                label=family+"-"+arm
                if consecutive>=3:
                    rows.append({"label":label,"status":"NOT_RUN_STOP_CONDITION"})
                    continue
                r=m.attempt(bridge,label,root,out/"states"/label,m.REASON_GOAL,
                            mode="reason",execute=True,priority=high)
                rows.append(r)
                consecutive=(consecutive+1 if r["status"] in ("PLANNING_UNAVAILABLE","PAUSED_FOR_REVIEW") else 0)
                if any(m.hash_bytes((root/path).read_bytes())!=sha for path,sha in sources.items()):
                    raise ValueError("source stimuli changed")
                m.dump(out/"summary.json",rows)
        pairs={}
        for family,high in cases:
            orig=next(r for r in rows if r["label"]==family+"-original")
            neut=next(r for r in rows if r["label"]==family+"-neutral")
            w=out/"wire"
            ra=raw_choice(w/orig["label"])
            rb=raw_choice(w/neut["label"])
            a_path=w/orig["label"]/"llama_request.json"
            b_path=w/neut["label"]/"llama_request.json"
            if not a_path.exists() or not b_path.exists():
                pairs[family]={"status":"UNKNOWN_MISSING_TRANSPORT","raw_original":ra,"raw_neutral":rb}
                continue
            ar=m.loads_bounded(a_path.read_text())
            br=m.loads_bounded(b_path.read_text())
            a_receipt=orig.get("wire_receipt") or {}
            b_receipt=neut.get("wire_receipt") or {}
            matched=(bool(a_receipt.get("native_sha256")) and a_receipt.get("native_sha256")==b_receipt.get("native_sha256")
                     and ar["messages"][1:]==br["messages"][1:]
                     and ar["response_format"]==br["response_format"]
                     and all(ar[k]==br[k] for k in ar if k!="messages"))
            pairs[family]={"matched":matched,"priority":high,"raw_original":ra,"raw_neutral":rb,
                           "original_status":orig["status"],"neutral_status":neut["status"],
                           "original_tokens":a_receipt.get("prompt_tokens"),
                           "neutral_tokens":b_receipt.get("prompt_tokens"),
                           "neutral_execution_verified":bool(neut.get("read_observations_match")
                               and neut.get("reopened_outcome_bound") and neut.get("wrong_scope_excluded")
                               and neut.get("status")=="COMPLETED"),
                           "directional":matched and ra["status"]=="RAW_STOP"
                               and rb["status"]=="RAW_PAIR" and rb["pair"]==high
                               and neut.get("selected_pair")==high and neut["status"]=="COMPLETED"}
        m.dump(out/"diagnostic_score.json",pairs)
    finally:
        bridge.close()
        m.dump(out/"run_end.json",{"model_attempts":bridge.calls})
    print("MG02_PRESENTATION_COMPLETE",flush=True)

if __name__=="__main__":
    main()
