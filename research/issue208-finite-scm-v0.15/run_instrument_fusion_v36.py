"""Reproducible synthetic comparison and a separate live revision replay."""
import json
import sys
from pathlib import Path
from instrument_fusion_v36 import freeze_competition,evaluate_competition
from test_instrument_fusion_v36 import cases,instruments
from test_concept_proposal_v31 import plan
from method_audit_v34 import revise_proposal
from live_concept_v33 import synthetic_observations,llama_call,MODEL

def demo():
    p=plan()
    output={}
    for scenario,train_mode,test_mode,budget in (
        ("complementary","xor","xor",2),("redundant","single","single",2),
        ("shifted","xor","shift",2),("limited_budget","xor","xor",1)):
        f=freeze_competition(p,p["sha256"],instruments(),cases("training",train_mode),budget=budget)
        output[scenario]=evaluate_competition(f,f["sha256"],cases("holdout",test_mode))
    return output

def live_revision():
    history=json.loads(Path(__file__).with_name("retained_live_revision_v34.json").read_text(encoding="utf-8"))
    result=revise_proposal(synthetic_observations(),llama_call,model_label=MODEL,previous=history["record"]["attempts"][-1])
    result["previous_source"]={k:v for k,v in history.items() if k!="record"}
    return result

if __name__=="__main__":
    if sys.argv[1:]==["--live-revision"]:
        r=live_revision()
        print(json.dumps(r,ensure_ascii=True,sort_keys=True))
        if r["status"] in ("MODEL_PROPOSAL_INVALID","MODEL_CALL_FAILED"): raise SystemExit(1)
    elif not sys.argv[1:]:
        print(json.dumps(demo(),ensure_ascii=True,sort_keys=True))
    else:
        raise SystemExit("unknown arguments")
