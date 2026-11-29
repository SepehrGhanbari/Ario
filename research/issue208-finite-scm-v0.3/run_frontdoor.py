"""Emit exact results for the bounded research scenarios."""
import json
import sys
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT / ("issue208-finite-scm-v"+v)) for v in ("0.1","0.2"))
from frontdoor import frontdoor_adjustment
from frontdoor_fixtures import frontdoor_world, dependent_roots_world, xor_roots_world
from scm_extensions import backdoor_adjustment, binary_ate_bounds

def main():
    m=frontdoor_world()
    v=("X","M","Y")
    d=m.distribution(v)
    r=frontdoor_adjustment(m,d,v)
    b=binary_ate_bounds(d,v)
    out={"scope":"RESEARCH_ONLY_SYNTHETIC",
         "frontdoor":r["status"],
         "backdoor":backdoor_adjustment(m,d,v,"X","Y")["status"],
         "frontdoor_y1":[str(r["distribution_by_treatment"][x][(1,)]) for x in (0,1)],
         "oracle_y1":[str(m.event_probability("Y",1,{"X":x})) for x in (0,1)],
         "naive_risk_difference":str(m.conditional_distribution(("Y",),{"X":1})[(1,)]-m.conditional_distribution(("Y",),{"X":0})[(1,)]),
         "causal_risk_difference":str(m.risk_difference("X","Y")),
         "partial_bounds":[str(b["lower"]),str(b["upper"])],
         "negative_controls":{},
         "dependent_root_regressions":{}}
    for defect in ("bypass","xm_confounding","my_confounding","no_overlap","dependent_noise"):
        n=frontdoor_world(None,True) if defect=="dependent_noise" else frontdoor_world(defect)
        out["negative_controls"][defect]=frontdoor_adjustment(n,n.distribution(v),v)["status"]
    for n in (dependent_roots_world(),xor_roots_world()):
        out["dependent_root_regressions"][n.model_id]=backdoor_adjustment(
            n,n.distribution(("X","Y")),("X","Y"),"X","Y")["status"]
    print(json.dumps(out,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
