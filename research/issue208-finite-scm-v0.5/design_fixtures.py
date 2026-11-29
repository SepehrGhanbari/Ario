"""Reuse the v0.3 observationally equivalent causal rivals."""
from fractions import Fraction as F
from frontdoor_fixtures import frontdoor_world, observationally_equivalent_no_effect
from experiment_design import Design, assess

V=("X","M","Y")


def case():
    a,b=frontdoor_world(),observationally_equivalent_no_effect()
    models=(a,b)
    prior={m.model_id:F(1,2) for m in models}
    designs=(
        Design("passive",V,cost=F(0),harm=F(0),feasibility="SYNTHETIC_FEASIBLE"),
        Design("x0_y",("Y",),(("X",0),),cost=F(1,256),harm=F(1),feasibility="SYNTHETIC_FEASIBLE"),
        Design("x1_y",("Y",),(("X",1),),cost=F(1,256),harm=F(1),feasibility="SYNTHETIC_FEASIBLE"),
        Design("x1_my",("M","Y"),(("X",1),),cost=F(3,256),harm=F(1),feasibility="SYNTHETIC_FEASIBLE"),
        Design("x1_y_twice",("Y",),(("X",1),),samples=2,cost=F(1,64),harm=F(2),feasibility="SYNTHETIC_FEASIBLE"),
        Design("m1_y_high_harm",("Y",),(("M",1),),cost=F(0),harm=F(3),feasibility="SYNTHETIC_FEASIBLE"),
        Design("unknown_harm",("Y",),(("M",1),),cost=F(0),feasibility="SYNTHETIC_FEASIBLE"),
        Design("unknown_feasibility",("Y",),(("M",1),),cost=F(0),harm=F(0)),
    )
    return models,prior,a.distribution(V),designs


def run():
    m,p,o,d=case()
    return assess(m,p,V,o,d,F(1,8),F(1,32),F(2))
