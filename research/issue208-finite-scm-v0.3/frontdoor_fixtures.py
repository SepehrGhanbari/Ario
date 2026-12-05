"""Author-designed finite SCMs; no real-world data."""
from fractions import Fraction as F
from itertools import product
from causal_scm import FiniteSCM, StructuralEquation as Eq


def frontdoor_world(defect=None, correlated=False):
    # U confounds X and Y; UX and UM are independent errors in the clean world.
    # X = U xor UX, M = X xor UM, Y = M or U.
    names = ("U", "UX", "UM")
    law = {}
    for u, ux, um in product((0, 1), repeat=3):
        p = F(1, 2) * (F(1, 4) if ux else F(3, 4))
        if correlated:
            # Hidden dependence of mediator noise and common cause.
            q = F(3, 4) if u else F(1, 4)
        else:
            q = F(1, 4)
        law[u, ux, um] = p * (q if um else 1-q)
    eq = {
        "X": Eq("X", ("U", "UX"), {(u,e): u^e for u,e in product((0,1), repeat=2)}),
        "M": Eq("M", ("X", "UM"), {(x,e): x^e for x,e in product((0,1), repeat=2)}),
        "Y": Eq("Y", ("M", "U"), {(m,u): m|u for m,u in product((0,1), repeat=2)}),
    }
    if defect == "bypass":
        eq["Y"] = Eq("Y", ("M","U","X"), {(m,u,x):m|u|x for m,u,x in product((0,1), repeat=3)})
    elif defect == "xm_confounding":
        eq["M"] = Eq("M", ("X","UM","U"), {(x,e,u):x^e^u for x,e,u in product((0,1), repeat=3)})
    elif defect == "my_confounding":
        eq["Y"] = Eq("Y", ("M","U","UM"), {(m,u,e):m|u|e for m,u,e in product((0,1), repeat=3)})
    elif defect == "no_overlap":
        eq["M"] = Eq("M", ("X",), {(0,):0,(1,):1})
    return FiniteSCM("FRONTDOOR_"+str(defect)+"_"+str(correlated),
                     {n:(0,1) for n in ("X","M","Y")},
                     {n:(0,1) for n in names},law,eq)


def dependent_roots_world():
    # Different named noise roots, perfectly correlated: X=UX, Y=UY.
    return FiniteSCM("DEPENDENT_ROOTS", {"X":(0,1),"Y":(0,1)},
                     {"UX":(0,1),"UY":(0,1)},
                     {(0,0):F(1,2),(0,1):F(0),(1,0):F(0),(1,1):F(1,2)},
                     {"X":Eq("X",("UX",),{(0,):0,(1,):1}),
                      "Y":Eq("Y",("UY",),{(0,):0,(1,):1})})


def xor_roots_world():
    # Every pair of roots is independent; the joint law is not.
    law = {(a,b,c): F(1,4) if c == a^b else F(0)
           for a,b,c in product((0,1), repeat=3)}
    return FiniteSCM("XOR_ROOTS", {"X":(0,1),"Y":(0,1)},
                     {n:(0,1) for n in ("A","B","C")},law,
                     {"X":Eq("X",("A","B"),{(a,b):a^b for a,b in product((0,1),repeat=2)}),
                      "Y":Eq("Y",("C",),{(0,):0,(1,):1})})

def observationally_equivalent_no_effect():
    # One arbitrary joint exogenous law reproduces the entire observed law.
    # Each observed variable copies its own root; no endogenous causal edges.
    observed = frontdoor_world().distribution(("X","M","Y"))
    joint = {row: observed.get(row,F(0)) for row in product((0,1),repeat=3)}
    return FiniteSCM("OBS_EQUIVALENT_NO_EFFECT",
        {n:(0,1) for n in ("X","M","Y")},
        {n:(0,1) for n in ("UX","UM","UY")},joint,
        {n:Eq(n,(u,),{(0,):0,(1,):1}) for n,u in
         zip(("X","M","Y"),("UX","UM","UY"))})
