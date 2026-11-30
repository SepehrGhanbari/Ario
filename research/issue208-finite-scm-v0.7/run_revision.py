import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.5"))
from revision_fixtures import run

if __name__=="__main__":
    r,rank,h=run()
    out={"status":r["status"],"seed_failures":r["seed_failures"],
         "surviving_hypotheses":len(r["survivors"]),
         "effects":sorted({str(x["model"].risk_difference("X","Y")) for x in r["survivors"]}),
         "selected_test":rank["selected"],"test_status":rank["status"],
         "holdout_survivors":sum(not v for v in h.values()),
         "holdout_effects":sorted({str(x["model"].risk_difference("X","Y"))
                                   for x in r["survivors"] if not h[x["model"].model_id]}),
         "candidate_set_completeness":"UNVERIFIED","action_authorized":False}
    print(json.dumps(out,indent=2,sort_keys=True))
