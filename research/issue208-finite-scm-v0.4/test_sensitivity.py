import sys
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from collections import defaultdict
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3"))
from causal_scm import FiniteSCM, StructuralEquation as Eq
from scm_extensions import binary_ate_bounds
from frontdoor_fixtures import frontdoor_world, observationally_equivalent_no_effect
from sensitivity import selection_bounds, selection_tipping_budget, decision, mixture_bounds, mixture_tipping_budget

V=("X","M","Y")
D={(0,0):F(9,32),(0,1):F(7,32),(1,0):F(1,32),(1,1):F(15,32)}
T=F(1,8)


def check_witness(w,observed,delta):
    factual=defaultdict(F)
    for (x,y0,y1),p in w.items():
        assert p>=0
        factual[x,(y0,y1)[x]]+=p
    assert dict(factual)=={k:p for k,p in observed.items() if p}
    for t in (0,1):
        means=[]
        for x in (0,1):
            p=sum((p for k,p in w.items() if k[0]==x),F(0))
            means.append(sum((p*k[t+1] for k,p in w.items() if k[0]==x),F(0))/p)
        assert abs(means[1]-means[0])<=delta
    return sum((p*(y1-y0) for (x,y0,y1),p in w.items()),F(0))


def explicit_mixture(epsilon):
    # A single SCM whose exogenous root encodes the class and its noise.
    # X is assigned naturally; intervention replaces only the X equation.
    a,b=frontdoor_world(),observationally_equivalent_no_effect()
    states=tuple((j,)+s for j,m in enumerate((a,b)) for s in m.exogenous_distribution)
    law={(j,)+s: ((1-epsilon) if j==0 else epsilon)*p
         for j,m in enumerate((a,b)) for s,p in m.exogenous_distribution.items()}
    return FiniteSCM("EXPLICIT_MIXTURE", {n:(0,1) for n in V},{"R":states},
        {(r,):p for r,p in law.items()},{
        "X":Eq("X",("R",),{(r,):(r[1]^r[2] if r[0]==0 else r[1]) for r in states}),
        "M":Eq("M",("R","X"),{(r,x):(x^r[3] if r[0]==0 else r[2]) for r,x in product(states,(0,1))}),
        "Y":Eq("Y",("R","M"),{(r,m):(m|r[1] if r[0]==0 else r[3]) for r,m in product(states,(0,1))})})


class SensitivityTests(unittest.TestCase):
    def test_fixture_observation(self):
        self.assertEqual(frontdoor_world().distribution(("X","Y")),D)

    def test_zero_budget_equal_observed_difference(self):
        r=selection_bounds(D,0)
        self.assertEqual((r["lower"],r["upper"]),(F(1,2),F(1,2)))

    def test_unit_budget_equals_manski(self):
        r=selection_bounds(D,1)
        b=binary_ate_bounds(D,("X","Y"))
        self.assertEqual((r["lower"],r["upper"]),(b["lower"],b["upper"]))

    def test_sharp_endpoints_construct_actual_witnesses(self):
        for delta in (F(0),F(1,4),F(3,8),F(1,2),F(1)):
            r=selection_bounds(D,delta)
            self.assertEqual(check_witness(r["lower_witness"],D,delta),r["lower"])
            self.assertEqual(check_witness(r["upper_witness"],D,delta),r["upper"])

    def test_exhaustive_small_response_type_population_containment(self):
        # All integer compositions of mass 4 over eight response types.
        # The oracle reads potential outcomes directly, not the bound formula.
        types=list(product((0,1),repeat=3))
        def compositions(n,k):
            if k==1:
                yield (n,)
            else:
                for j in range(n+1):
                    for tail in compositions(n-j,k-1):
                        yield (j,)+tail
        checked=0
        for counts in compositions(4,8):
            w={k:F(c,4) for k,c in zip(types,counts) if c}
            obs=defaultdict(F)
            for (x,y0,y1),p in w.items():
                obs[x,(y0,y1)[x]]+=p
            px=[sum((p for k,p in w.items() if k[0]==x),F(0)) for x in (0,1)]
            if not all(px):
                continue
            gap=max(abs(sum((p*k[t+1] for k,p in w.items() if k[0]==1),F(0))/px[1]-
                        sum((p*k[t+1] for k,p in w.items() if k[0]==0),F(0))/px[0]) for t in (0,1))
            ate=sum((p*(k[2]-k[1]) for k,p in w.items()),F(0))
            r=selection_bounds(obs,gap)
            self.assertTrue(r["lower"]<=ate<=r["upper"])
            checked+=1
        self.assertEqual(checked,260)

    def test_monotone_widening(self):
        prev=selection_bounds(D,0)
        for j in range(1,17):
            r=selection_bounds(D,F(j,16))
            self.assertLessEqual(r["lower"],prev["lower"])
            self.assertGreaterEqual(r["upper"],prev["upper"])
            prev=r

    def test_threshold_tipping_is_exact(self):
        self.assertEqual(selection_tipping_budget(D,T)["delta"],F(3,8))
        for q,status in [(F(1,4),"ROBUST_ABOVE_THRESHOLD_WITHIN_ASSUMPTIONS"),(F(3,8),"THRESHOLD_NOT_ROBUST"),(F(1,2),"THRESHOLD_NOT_ROBUST")]:
            r=selection_bounds(D,q)
            self.assertEqual(decision(r["lower"],r["upper"],T),status)

    def test_reverse_preference_tipping(self):
        flipped={(x,1-y):p for (x,y),p in D.items()}
        self.assertEqual(selection_tipping_budget(flipped,-T)["delta"],F(3,8))

    def test_already_tied_and_never_tips(self):
        self.assertEqual(selection_tipping_budget(D,F(1,2))["delta"],0)
        self.assertEqual(selection_tipping_budget(D,-1)["status"],"NO_TIPPING_WITHIN_UNIT_BUDGET")

    def test_no_overlap_is_explicit(self):
        self.assertEqual(selection_bounds({(0,0):F(1)},1)["status"],"POSITIVITY_VIOLATION")

    def test_invalid_input(self):
        for q in (-1,2,0.5):
            with self.assertRaises((TypeError,ValueError)):
                selection_bounds(D,q)
        with self.assertRaises(ValueError):
            selection_bounds({(0,2):F(1)},0)

    def test_mixture_reproduces_full_observation_and_exact_effect(self):
        a,b=frontdoor_world(),observationally_equivalent_no_effect()
        obs=a.distribution(V)
        for e in (F(0),F(1,4),F(1,2),F(1)):
            r=mixture_bounds(a,[b],obs,V,e)
            oracle=explicit_mixture(e)
            self.assertEqual(oracle.distribution(V),obs)
            self.assertEqual(r["lower"],oracle.risk_difference("X","Y"))
            self.assertEqual(r["upper"],F(1,4))

    def test_mixture_tipping(self):
        a,b=frontdoor_world(),observationally_equivalent_no_effect()
        obs=a.distribution(V)
        self.assertEqual(mixture_tipping_budget(a,[b],obs,V,T)["epsilon"],F(1,2))
        r=mixture_bounds(a,[b],obs,V,F(1,2))
        self.assertEqual(decision(r["lower"],r["upper"],T),"THRESHOLD_NOT_ROBUST")

    def test_mismatching_alternative_not_silently_discarded(self):
        a,b=frontdoor_world(),frontdoor_world("bypass")
        self.assertEqual(mixture_bounds(a,[b],a.distribution(V),V,1)["status"],"MODEL_OBSERVATION_MISMATCH")

    def test_duplicate_and_empty_candidates_rejected(self):
        a=frontdoor_world()
        for models in ([],[a]):
            with self.assertRaises(ValueError):
                mixture_bounds(a,models,a.distribution(V),V,1)

    def test_nominal_model_is_not_proof_of_robustness(self):
        a,b=frontdoor_world(),observationally_equivalent_no_effect()
        r=mixture_bounds(a,[b],a.distribution(V),V,1)
        self.assertEqual((r["lower"],r["upper"]),(0,F(1,4)))
        self.assertEqual(r["candidate_set_completeness"],"UNVERIFIED")
        self.assertFalse(r["assumptions_verified"])

    def test_decision_equality_not_robust(self):
        self.assertEqual(decision(T,T,T),"THRESHOLD_NOT_ROBUST")
        self.assertEqual(decision(0,F(1,16),T),"ROBUST_BELOW_THRESHOLD_WITHIN_ASSUMPTIONS")


if __name__=="__main__":
    unittest.main()
