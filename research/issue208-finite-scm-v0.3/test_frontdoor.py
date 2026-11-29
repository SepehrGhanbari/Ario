import unittest
import sys
from pathlib import Path
from fractions import Fraction as F
ROOT = Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT / ("issue208-finite-scm-v"+v)) for v in ("0.1","0.2"))
from causal_scm import FiniteSCM, StructuralEquation
from scm_extensions import backdoor_adjustment, binary_ate_bounds
from frontdoor import frontdoor_adjustment
from frontdoor_fixtures import (frontdoor_world, dependent_roots_world, xor_roots_world,
                               observationally_equivalent_no_effect)

VARS = ("X","M","Y")


class FrontdoorTests(unittest.TestCase):
    def test_hidden_confounding_blocks_backdoor(self):
        m=frontdoor_world()
        self.assertEqual(backdoor_adjustment(m,m.distribution(VARS),VARS,"X","Y")["status"],
                         "NOT_BACKDOOR_IDENTIFIED")

    def test_frontdoor_matches_independent_analytic_and_surgical_oracles(self):
        m=frontdoor_world()
        r=frontdoor_adjustment(m,m.distribution(VARS),VARS)
        self.assertEqual(r["status"],"FRONTDOOR_ADJUSTMENT_AVAILABLE")
        self.assertFalse(r["assumptions_empirically_verified"])
        for x,p in [(0,F(5,8)),(1,F(7,8))]:
            self.assertEqual(r["distribution_by_treatment"][x],{(0,):1-p,(1,):p})
            self.assertEqual(r["distribution_by_treatment"][x],m.distribution(("Y",),{"X":x}))

    def test_naive_association_differs_from_total_effect(self):
        m=frontdoor_world()
        naive=m.conditional_distribution(("Y",),{"X":1})[(1,)]-m.conditional_distribution(("Y",),{"X":0})[(1,)]
        self.assertEqual(naive,F(1,2))
        self.assertEqual(m.risk_difference("X","Y"),F(1,4))

    def test_partial_bounds_contain_identified_effect(self):
        m=frontdoor_world()
        b=binary_ate_bounds(m.distribution(VARS),VARS)
        self.assertEqual((b["lower"],b["upper"]),(F(-1,4),F(3,4)))
        self.assertTrue(b["lower"] <= m.risk_difference("X","Y") <= b["upper"])

    def test_direct_bypass_rejected(self):
        m=frontdoor_world("bypass")
        r=frontdoor_adjustment(m,m.distribution(VARS),VARS)
        self.assertIn("all_directed_paths_intercepted",r["failed_checks"])
        self.assertNotIn("distribution_by_treatment",r)

    def test_treatment_mediator_confounding_rejected(self):
        m=frontdoor_world("xm_confounding")
        r=frontdoor_adjustment(m,m.distribution(VARS),VARS)
        self.assertIn("treatment_mediator_backdoor_blocked",r["failed_checks"])

    def test_mediator_outcome_confounding_rejected(self):
        m=frontdoor_world("my_confounding")
        r=frontdoor_adjustment(m,m.distribution(VARS),VARS)
        self.assertIn("mediator_outcome_backdoor_blocked_by_treatment",r["failed_checks"])

    def test_dependent_mediator_noise_rejected(self):
        m=frontdoor_world(correlated=True)
        r=frontdoor_adjustment(m,m.distribution(VARS),VARS)
        self.assertEqual(r["status"],"FRONTDOOR_CRITERION_NOT_MET")

    def test_missing_cells_rejected(self):
        m=frontdoor_world("no_overlap")
        r=frontdoor_adjustment(m,m.distribution(VARS),VARS)
        self.assertEqual(r["status"],"POSITIVITY_VIOLATION")
        self.assertEqual(set(r["missing_treatment_mediator_cells"]),{(0,1),(1,0)})

    def test_hidden_mediator_not_observed_rejected(self):
        m=frontdoor_world()
        with self.assertRaises(ValueError):
            frontdoor_adjustment(m,m.distribution(("X","Y")),("X","Y"))

    def test_invalid_observation_domain_rejected(self):
        with self.assertRaises(ValueError):
            frontdoor_adjustment(frontdoor_world(),{(0,0,2):F(1)},VARS)

    def test_non_normalized_observations_rejected(self):
        with self.assertRaises(ValueError):
            frontdoor_adjustment(frontdoor_world(),{(0,0,0):F(1,2)},VARS)

    def test_reordered_observed_variables(self):
        m=frontdoor_world()
        a=frontdoor_adjustment(m,m.distribution(VARS),VARS)
        b=frontdoor_adjustment(m,m.distribution(("Y","M","X")),("Y","M","X"))
        self.assertEqual(a,b)

    def test_backdoor_regression_correlated_roots(self):
        m=dependent_roots_world()
        self.assertEqual(m.risk_difference("X","Y"),0)
        self.assertEqual(backdoor_adjustment(m,m.distribution(("X","Y")),("X","Y"),"X","Y")["status"],
                         "NOT_BACKDOOR_IDENTIFIED")

    def test_backdoor_regression_pairwise_independence_is_insufficient(self):
        m=xor_roots_world()
        self.assertEqual(m.risk_difference("X","Y"),0)
        self.assertEqual(backdoor_adjustment(m,m.distribution(("X","Y")),("X","Y"),"X","Y")["status"],
                         "NOT_BACKDOOR_IDENTIFIED")

    def test_functional_uses_observations_not_structural_outcome_values(self):
        # Same declared graph, alternate observational law. A functional
        # must respond to the data; this does not verify data/graph compatibility.
        m=frontdoor_world()
        obs=m.distribution(VARS)
        flipped={(x,z,1-y):p for (x,z,y),p in obs.items()}
        r=frontdoor_adjustment(m,flipped,VARS)
        self.assertEqual(r["distribution_by_treatment"][0][(1,)],F(3,8))
        self.assertEqual(r["distribution_by_treatment"][1][(1,)],F(1,8))

    def test_false_graph_assumption_survives_identical_observed_data(self):
        clean=frontdoor_world()
        alt=observationally_equivalent_no_effect()
        observed=alt.distribution(VARS)
        self.assertEqual(observed,clean.distribution(VARS))
        self.assertEqual(alt.risk_difference("X","Y"),0)
        wrong=frontdoor_adjustment(clean,observed,VARS)
        self.assertEqual(wrong["status"],"FRONTDOOR_ADJUSTMENT_AVAILABLE")
        self.assertEqual(wrong["distribution_by_treatment"][1][(1,)]-
                         wrong["distribution_by_treatment"][0][(1,)],F(1,4))
        self.assertEqual(frontdoor_adjustment(alt,observed,VARS)["status"],
                         "FRONTDOOR_CRITERION_NOT_MET")

    def test_failure_not_general_nonidentification(self):
        m=frontdoor_world("bypass")
        self.assertEqual(frontdoor_adjustment(m,m.distribution(VARS),VARS)["general_identification"],
                         "NOT_ASSESSED")


if __name__=="__main__":
    unittest.main()
