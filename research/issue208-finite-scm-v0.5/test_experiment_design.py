import sys
from pathlib import Path
from fractions import Fraction as F
from dataclasses import replace
import unittest
from itertools import product
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3"))
from experiment_design import assess, Design, likelihoods, posterior, tv
from design_fixtures import case, run, V


class DesignTests(unittest.TestCase):
    def setUp(self):
        self.m,self.p,self.o,self.d=case()
        self.r=run()
        self.rows={r["id"]:r for r in self.r["designs"]}

    def assess(self, designs=None, **kw):
        args=dict(threshold=F(1,8),cost_budget=F(1,32),harm_budget=2)
        args.update(kw)
        return assess(self.m,self.p,V,self.o,self.d if designs is None else designs,**args)

    def test_observational_equivalence_no_information(self):
        r=self.rows["passive"]
        self.assertEqual((r["evsi"],r["min_pair_tv"],r["accuracy_gain"]),(0,0,0))

    def test_intervention_analytic_oracles(self):
        for name,t in [("x0_y",F(1,16)),("x1_y",F(3,16)),("x1_my",F(1,4)),("m1_y_high_harm",F(5,16))]:
            r=self.rows[name]
            self.assertEqual(r["min_pair_tv"],t)
            self.assertEqual(r["accuracy_gain"],t/2)
            self.assertEqual(r["evsi"],t/16)

    def test_iid_two_draws_exact(self):
        r=self.rows["x1_y_twice"]
        self.assertEqual(r["min_pair_tv"],F(75,256))
        self.assertEqual(r["evsi"],F(75,4096))

    def test_expected_utility_selects_cheaper_not_max_tv(self):
        self.assertEqual(self.r["selected"],"x1_y")
        self.assertGreater(self.rows["x1_my"]["min_pair_tv"],self.rows["x1_y"]["min_pair_tv"])
        self.assertEqual(self.rows["x1_y"]["net_evsi"],F(1,128))

    def test_harm_gate_not_overridden_by_information(self):
        r=self.rows["m1_y_high_harm"]
        self.assertGreater(r["evsi"],self.rows["x1_y"]["evsi"])
        self.assertFalse(r["eligible"])
        self.assertIn("HARM_BUDGET_EXCEEDED",r["reasons"])

    def test_unknown_harm_and_feasibility(self):
        self.assertIn("HARM_UNKNOWN",self.rows["unknown_harm"]["reasons"])
        self.assertIn("FEASIBILITY_NOT_ESTABLISHED",self.rows["unknown_feasibility"]["reasons"])

    def test_budget_constraint(self):
        r=self.assess(cost_budget=0)
        self.assertIsNone(r["selected"])
        self.assertIn("COST_BUDGET_EXCEEDED",next(x for x in r["designs"] if x["id"]=="x1_y")["reasons"])

    def test_harm_constraint(self):
        self.assertIsNone(self.assess(harm_budget=0)["selected"])

    def test_zero_information_free_does_not_select(self):
        self.assertIsNone(self.assess([self.d[0]])["selected"])

    def test_information_can_have_no_decision_value(self):
        r=self.assess(threshold=F(1,2))
        self.assertIsNone(r["selected"])
        self.assertTrue(any(x["min_pair_tv"]>0 for x in r["designs"]))
        self.assertTrue(all(x["evsi"]==0 for x in r["designs"]))

    def test_prior_dependence(self):
        p={self.m[0].model_id:F(9,10),self.m[1].model_id:F(1,10)}
        r=assess(self.m,p,V,self.o,[self.d[2]],F(1,8),1,1)
        self.assertEqual(r["designs"][0]["evsi"],0)
        self.assertEqual(r["designs"][0]["min_pair_tv"],F(3,16))

    def test_posterior_predictive_support(self):
        l=likelihoods(self.m,self.d[2])
        r=posterior(self.p,l,((1,),))
        self.assertEqual(r["posterior"][self.m[0].model_id],F(14,25))
        self.assertIsNone(posterior(self.p,l,((2,),))["posterior"])

    def test_no_action_authorization(self):
        self.assertFalse(self.r["action_authorized"])
        self.assertFalse(self.r["assumptions_verified"])
        self.assertEqual(self.r["candidate_set_completeness"],"UNVERIFIED")

    def test_pareto_excludes_blocked_and_dominated(self):
        self.assertEqual(set(self.r["pareto"]),{"passive","x1_y","x1_my","x1_y_twice"})

    def test_invalid_designs(self):
        for bad in [replace(self.d[2],samples=5),replace(self.d[2],cost=-1),
                    replace(self.d[2],query=("Y","Y")),replace(self.d[2],intervention=(("X",2),)),
                    replace(self.d[2],intervention=(("X",0),("X",1))),
                    replace(self.d[2],harm=0.5)]:
            with self.assertRaises((TypeError,ValueError)):
                self.assess([bad])

    def test_prior_must_cover_all_models(self):
        with self.assertRaises(ValueError):
            assess(self.m,{self.m[0].model_id:1},V,self.o,self.d,0,1,1)

    def test_mismatch_fails_closed(self):
        r=assess(self.m,self.p,V,{(0,0,0):F(1)},self.d,0,1,1)
        self.assertEqual(r["status"],"MODEL_OBSERVATION_MISMATCH")
        self.assertIsNone(r["selected"])

    def test_order_invariance(self):
        r=self.assess(tuple(reversed(self.d)))
        self.assertEqual(r["selected"],self.r["selected"])
        self.assertEqual(r["pareto"],self.r["pareto"])

    def test_utility_gain_nonnegative_and_bounded(self):
        for r in self.r["designs"]:
            self.assertTrue(0<=r["evsi"]<=F(1,16))

    def test_exhaustive_terminal_action_rule_oracle(self):
        # Enumerate every deterministic policy over the sample outcomes.
        # Direct expected utility, rather than the closed-form EVSI sum.
        for d in (self.d[1],self.d[2],self.d[3],self.d[4]):
            laws=likelihoods(self.m,d)
            outcomes=tuple(set().union(*(set(l) for l in laws.values())))
            effects={m.model_id:m.risk_difference("X","Y")-F(1,8) for m in self.m}
            scores=[]
            for choices in product((0,1),repeat=len(outcomes)):
                policy=dict(zip(outcomes,choices))
                scores.append(sum(self.p[i]*p*policy[o]*effects[i]
                                  for i,law in laws.items() for o,p in law.items()))
            base=max(F(0),sum(self.p[i]*effects[i] for i in self.p))
            self.assertEqual(max(scores)-base,self.rows[d.design_id]["evsi"])

    def test_three_models_decision_separation_not_identity_separation(self):
        duplicate=replace(self.m[1],model_id="NO_EFFECT_ALIAS")
        models=self.m+(duplicate,)
        p={models[0].model_id:F(1,2),models[1].model_id:F(1,4),
           duplicate.model_id:F(1,4)}
        r=assess(models,p,V,self.o,[self.d[2]],F(1,8),1,1)["designs"][0]
        self.assertEqual(r["min_pair_tv"],0)
        self.assertEqual(r["min_decision_pair_tv"],F(3,16))
        self.assertEqual(r["evsi"],self.rows["x1_y"]["evsi"])

    def test_malformed_likelihoods_rejected(self):
        l=likelihoods(self.m,self.d[2])
        for bad in (-1,F(2),0.5):
            malformed={**l,self.m[0].model_id:{((1,),):bad}}
            with self.assertRaises((ValueError,TypeError)):
                posterior(self.p,malformed,((1,),))

    def test_tv_is_symmetric(self):
        a,b=likelihoods(self.m,self.d[2]).values()
        self.assertEqual(tv(a,b),tv(b,a))
        self.assertEqual(tv(a,a),0)


if __name__=="__main__":
    unittest.main()
