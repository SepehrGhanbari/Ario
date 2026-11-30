"""Deterministic synthetic summary; no live experiments."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.5"))
from adaptive_fixtures import marker_case,parity_case,routing_case,run_case
from fractions import Fraction as F
from adaptive_design import follow

def main():
    a=run_case(marker_case())
    b=run_case(parity_case())
    c=run_case(routing_case(),cost_budget=F(1,8))
    out={"scope":"RESEARCH_ONLY_SYNTHETIC",
         "conditional_stopping":{"adaptive_value":str(a["policy"]["value"]),
             "fixed_value":str(a["best_fixed_value"]),"gain":str(a["adaptive_gain"]),
             "expected_experiments":str(a["policy"]["expected_experiments"]),
             "first":a["policy"]["design_id"],
             "revealed":follow(a,[("diagnostic",(("a",),))])["node"]["action"],
             "ambiguous":follow(a,[("diagnostic",(("?",),))])["node"]["action"],
             "impossible":follow(a,[("diagnostic",(("new",),))])["status"]},
         "nonmyopic":{"one_step":run_case(parity_case(),horizon=1)["policy"]["action"],
                      "two_step_first":b["policy"]["design_id"],
                      "two_step_second":follow(b,[("A",((0,),))])["node"]["design_id"],
                      "value":str(b["policy"]["value"]),
                      "best_fixed_value":str(b["best_fixed_value"])},
         "routing":{"first":c["policy"]["design_id"],
                    "after_0":follow(c,[("R",((0,),))])["node"]["design_id"],
                    "after_1":follow(c,[("R",((1,),))])["node"]["design_id"],
                    "value":str(c["policy"]["value"]),"fixed":str(c["best_fixed_value"]),
                    "gain":str(c["adaptive_gain"])},
         "action_authorized":False,"candidate_set_completeness":"UNVERIFIED"}
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=="__main__":
    main()
