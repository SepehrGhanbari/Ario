from fractions import Fraction as F
from fixtures import m1_x_causes_y,m2_shared_cause
from experiment_design import Design
from hypothesis import Evidence,revise,rank_tests,validate_holdout


def case():
    seeds=(m1_x_causes_y(),m2_shared_cause())
    training=(Evidence("original",("X","Y"),(),{(0,0):F(1,2),(1,1):F(1,2)}),
              Evidence("new_population",("Y",),(("X",0),),{(0,):F(3,4),(1,):F(1,4)}))
    holdout=(Evidence("reserved_population",("Y",),(("X",1),),{(0,):F(1,4),(1,):F(3,4)}),)
    designs=(Design("repeat",("Y",),(("X",0),),harm=F(0),feasibility="SYNTHETIC_FEASIBLE"),
             Design("passive",("X","Y"),harm=F(0),feasibility="SYNTHETIC_FEASIBLE"),
             Design("x1",("Y",),(("X",1),),cost=F(1,16),harm=F(1),feasibility="SYNTHETIC_FEASIBLE"),
             Design("x1_high_harm",("Y",),(("X",1),),harm=F(2),feasibility="SYNTHETIC_FEASIBLE"))
    return seeds,training,holdout,designs


def run():
    seeds,training,holdout,designs=case()
    r=revise(seeds,training)
    rank=rank_tests(r,designs,training,F(1,16),F(1))
    h=validate_holdout(r,holdout)
    return r,rank,h
