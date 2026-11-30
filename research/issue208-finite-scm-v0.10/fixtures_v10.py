from fractions import Fraction as F
from causal_scm import FiniteSCM, StructuralEquation as Eq
from experiment_design import Design
from adaptive_fixtures import routing_case,parity_case
from noisy_research import noisy_sensor,choose_policy,monitor


def routing(flip=F(0),missing=F(0),overhead=F(0)):
    models,prior,variables,obs,designs=routing_case()
    models=tuple(noisy_sensor(m,"R","sensor",flip,missing) for m in models)
    ds=tuple(Design(d.design_id,("sensor",) if d.design_id=="R" else d.query,
                    d.intervention,d.samples,d.cost,d.harm,d.feasibility) for d in designs)
    return choose_policy(models,prior,variables,obs,ds,F(1,2),F(1,8),2,overhead)


def parity():
    return choose_policy(*parity_case(),F(1,2),F(1,16),2)


def rare_model(name,p):
    # Common positive support, different rare-event rates.
    return FiniteSCM(name,{"X":(0,1),"Y":(0,1),"D":(0,1)},
                    {"U":(0,1),"V":(0,1)},
                    {(u,v):F(1,2)*(p if v else 1-p) for u in (0,1) for v in (0,1)},
                    {"X":Eq("X",("U",),{(0,):0,(1,):1}),
                     "Y":Eq("Y",("X",),{(0,):0,(1,):1}),
                     "D":Eq("D",("V",),{(0,):0,(1,):1})})


def rare_case():
    return ((rare_model("a",F(1,20)),rare_model("b",F(1,10))),
            (Design("read",("D",),cost=F(1,32),harm=F(1),feasibility="SYNTHETIC_FEASIBLE"),))


def run():
    out={}
    for name,f,m,o in (("clean",F(0),F(0),F(0)),
                       ("noisy",F(1,8),F(1,8),F(0)),
                       ("uninformative",F(1,2),F(0),F(0)),
                       ("overhead",F(0),F(0),F(1,16))):
        r=routing(f,m,o)
        out[name]={k:str(r[k]) for k in ("selected","adaptive_net","fixed_net","advantage_after_overhead")}
    r=parity()
    out["parity"]={k:str(r[k]) for k in ("selected","adaptive_net","fixed_net")}
    models,ds=rare_case()
    for n in (1,2,3):
        r=monitor(models,ds,[("read",((1,),))]*n)
        out["rare_"+str(n)]={"status":r["status"],"remaining":r["remaining_models"]}
    return out
