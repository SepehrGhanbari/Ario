"""Standalone research CLI; prepare uses local model, revise is data-only."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
sys.path.insert(0,str(ROOT.parent/"implementation"))
from bounded_json import load_json_file_bounded
from collective_discovery_v30 import discover
from semantic_review_v32 import prepare,prepare_clarification,revise
from semantic_ollama_v32 import local_model

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("agenda","prepare","revise"))
    p.add_argument("input",type=Path)
    p.add_argument("--model",default="qwen2.5:3b")
    p.add_argument("--ollama-url",default="http://127.0.0.1:11600")
    p.add_argument("--timeout",type=int,default=300)
    p.add_argument("--clarification-only",action="store_true")
    a=p.parse_args()
    x=load_json_file_bounded(a.input)
    if a.mode=="agenda":
        result=discover(x["problem"],question_budget=x.get("question_budget",16))
    elif a.mode=="prepare":
        generate=prepare_clarification if a.clarification_only else prepare
        result=generate(x["agenda"],x["agenda_sha256"],x["answer"],
                       local_model(a.model,a.ollama_url,a.timeout),model_ref=a.model)
    else:
        result=revise(x["agenda"],x["agenda_sha256"],x["items"])
    print(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True))

if __name__=="__main__":main()
