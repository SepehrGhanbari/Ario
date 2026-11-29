"""Analytic controls: conditional stopping and nonmyopic experiment choice."""
from fractions import Fraction as F
from itertools import product
from causal_scm import FiniteSCM, StructuralEquation as Eq
from experiment_design import Design
from adaptive_design import plan


def marker_world(label,causal):
    # Engineered diagnostic: with probability 1/2 reveal the model's label,
    # otherwise return '?'. 'new' is well-formed but impossible in this class.
    law={(u,r):F(1,4) for u,r in product((0,1),repeat=2)}
    return FiniteSCM(label,{"X":(0,1),"Y":(0,1),"D":("a","b","?","new")},
        {"U":(0,1),"R":(0,1)},law,
        {"X":Eq("X",("U",),{(0,):0,(1,):1}),
         "Y":Eq("Y",("X",) if causal else ("U",),{(0,):0,(1,):1}),
         "D":Eq("D",("R",),{(0,):"?",(1,):label})})


def marker_case():
    models=(marker_world("a",True),marker_world("b",False))
    designs=(Design("diagnostic",("D",),cost=F(1,32),harm=F(1),
                    feasibility="SYNTHETIC_FEASIBLE"),)
    return models,{"a":F(1,2),"b":F(1,2)},("X","Y"),models[0].distribution(("X","Y")),designs


def parity_world(a,b):
    # Observationally equivalent models. The causal effect is 1 iff parity
    # is odd; revealing just one bit tells nothing about that effect.
    return FiniteSCM(str(a)+str(b),{"X":(0,1),"Y":(0,1),"A":(0,1),"B":(0,1)},
        {"U":(0,1)},{(0,):F(1,2),(1,):F(1,2)},
        {"X":Eq("X",("U",),{(0,):0,(1,):1}),
         "Y":Eq("Y",("X",) if a^b else ("U",),{(0,):0,(1,):1}),
         "A":Eq("A",(),{():a}),"B":Eq("B",(),{():b})})


def parity_case():
    models=tuple(parity_world(a,b) for a,b in product((0,1),repeat=2))
    designs=tuple(Design(v,(v,),cost=F(1,32),harm=F(1),
                         feasibility="SYNTHETIC_FEASIBLE") for v in ("A","B"))
    return models,{m.model_id:F(1,4) for m in models},("X","Y"),models[0].distribution(("X","Y")),designs


def run_case(case,**kw):
    params=dict(threshold=F(1,2),cost_budget=F(1,16),harm_budget=2,horizon=2)
    params.update(kw)
    return plan(*case,**params)


def routing_world(group,bit):
    # R tells which measurement is informative, not the effect itself.
    # L and H reveal the effect bit only in their respective groups.
    return FiniteSCM(str(group)+str(bit),
        {"X":(0,1),"Y":(0,1),"R":(0,1),"L":(0,1,"?"),"H":(0,1,"?")},
        {"U":(0,1)},{(0,):F(1,2),(1,):F(1,2)},
        {"X":Eq("X",("U",),{(0,):0,(1,):1}),
         "Y":Eq("Y",("X",) if bit else ("U",),{(0,):0,(1,):1}),
         "R":Eq("R",(),{():group}),
         "L":Eq("L",(),{():bit if group==0 else "?"}),
         "H":Eq("H",(),{():bit if group==1 else "?"})})


def routing_case():
    models=tuple(routing_world(g,b) for g,b in product((0,1),repeat=2))
    designs=tuple(Design(v,(v,),cost=F(1,64) if v=="R" else F(1,16),
                    harm=F(1),feasibility="SYNTHETIC_FEASIBLE") for v in ("R","L","H"))
    return models,{m.model_id:F(1,4) for m in models},("X","Y"),models[0].distribution(("X","Y")),designs
