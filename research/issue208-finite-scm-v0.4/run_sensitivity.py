"""Reproduce the declared synthetic v0.4 experiment."""
import sys
import json
from pathlib import Path
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3"))
from frontdoor_fixtures import frontdoor_world, observationally_equivalent_no_effect
from sensitivity import selection_bounds, selection_tipping_budget, mixture_bounds, mixture_tipping_budget, decision

def main():
    a,b=frontdoor_world(),observationally_equivalent_no_effect()
    obs=a.distribution(("X","Y"))
    v=("X","M","Y")
    t=F(1,8)
    selection=[]
    for delta in (F(0),F(1,4),F(3,8),F(1,2),F(1)):
        r=selection_bounds(obs,delta)
        selection.append({"budget":str(delta),"bounds":[str(r["lower"]),str(r["upper"])],
                          "decision":decision(r["lower"],r["upper"],t)})
    mixture=[]
    for epsilon in (F(0),F(1,4),F(1,2),F(3,4),F(1)):
        r=mixture_bounds(a,[b],a.distribution(v),v,epsilon)
        mixture.append({"budget":str(epsilon),"bounds":[str(r["lower"]),str(r["upper"])],
                        "decision":decision(r["lower"],r["upper"],t)})
    out={"scope":"RESEARCH_ONLY_SYNTHETIC","threshold":str(t),
         "selection":selection,"mixture":mixture,
         "selection_tipping":str(selection_tipping_budget(obs,t)["delta"]),
         "mixture_tipping":str(mixture_tipping_budget(a,[b],a.distribution(v),v,t)["epsilon"]),
         "candidate_set_completeness":"UNVERIFIED","assumptions_verified":False}
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=="__main__":
    main()
