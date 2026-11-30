"""Benchmark-only oracle, separate from the public policy.

Truth is encoded as response-type masses, not generated with the revision
grammar. The world is never passed to public_step. This is logical API
separation, not a security boundary against malicious Python code.
"""
from fractions import Fraction as F
from itertools import product
from hypothesis import Evidence

GRID=(F(0),F(1,8),F(1,6),F(1,4),F(3,8),F(1,2))
OBS={(0,0):F(1,2),(1,1):F(1,2)}


class World:
    def __init__(self,a,b):
        # P(Y0=1)=a, P(Y1=1)=1/2+b. Four response types:
        # factual X=0 implies Y0=0; factual X=1 implies Y1=1.
        self._mass={(0,0,0):F(1,2)-b,(0,0,1):b,
                    (1,0,1):F(1,2)-a,(1,1,1):a}
        if min(self._mass.values())<0:
            raise ValueError("Invalid response-type mass")

    def initial(self):
        return Evidence("initial",("X","Y"),(),dict(OBS))

    def measure(self,d):
        if d.query!=("Y",) or d.intervention not in ((("X",0),),(("X",1),)):
            raise ValueError("Unknown experiment")
        x=d.intervention[0][1]
        law={y:sum((p for r,p in self._mass.items() if r[1+x]==y),F(0)) for y in (0,1)}
        return Evidence(d.design_id,("Y",),d.intervention,{(y,):p for y,p in law.items() if p})

    def score_only(self):
        return sum((p*(y1-y0) for (_,y0,y1),p in self._mass.items()),F(0))


def worlds():
    return [World(a,b) for a,b in product(GRID,repeat=2)]
