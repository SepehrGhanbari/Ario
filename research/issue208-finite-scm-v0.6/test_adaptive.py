import sys
from pathlib import Path
from fractions import Fraction as F
from dataclasses import replace
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.5"))
from experiment_design import Design, assess
from design_fixtures import case as previous_case, V
from adaptive_design import plan,follow
from adaptive_fixtures import marker_case,parity_case,routing_case,run_case


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        self.case=marker_case()
        self.r=run_case(self.case)

    def test_analytic_adaptive_stopping_gain(self):
        self.assertEqual(self.r["policy"]["value"],F(9,64))
        self.assertEqual(self.r["best_fixed_value"],F(1,8))
        self.assertEqual(self.r["adaptive_gain"],F(1,64))
        self.assertEqual(self.r["policy"]["expected_experiments"],F(3,2))
        self.assertEqual(self.r["best_fixed_sequence"],("diagnostic","diagnostic"))

    def test_revealing_outcome_stops(self):
        for label in ("a","b"):
            r=follow(self.r,[("diagnostic",((label,),))])["node"]
            self.assertEqual(r["action"],"STOP")
            self.assertEqual(r["posterior"][label],1)

    def test_ambiguous_outcome_continues(self):
        r=follow(self.r,[("diagnostic",(("?",),))])["node"]
        self.assertEqual(r["action"],"EXPERIMENT")
        self.assertEqual(r["posterior"],{"a":F(1,2),"b":F(1,2)})
        self.assertEqual(r["remaining_cost"],F(1,32))
        self.assertEqual(r["remaining_harm"],1)

    def test_horizon_exhausted_stops(self):
        r=follow(self.r,[("diagnostic",(("?",),))]*2)["node"]
        self.assertEqual(r["action"],"STOP")
        self.assertEqual(r["remaining_steps"],0)
        self.assertEqual(r["remaining_cost"],0)
        self.assertEqual(r["remaining_harm"],0)

    def test_valid_but_impossible_observation_requests_review(self):
        r=follow(self.r,[("diagnostic",(("new",),))])
        self.assertEqual(r["status"],"MODEL_SET_REVIEW_REQUIRED")
        self.assertIsNone(r["posterior"])
        self.assertFalse(r["action_authorized"])

    def test_malformed_observation_rejected(self):
        with self.assertRaises(ValueError):
            follow(self.r,[("diagnostic",(("bad",),))])

    def test_unselected_or_after_stop_rejected(self):
        for history in ([("other",(("a",),))],
                        [("diagnostic",(("a",),)),("diagnostic",(("?",),))]):
            with self.assertRaises(ValueError):
                follow(self.r,history)

    def test_nonmyopic_information_complementarity(self):
        c=parity_case()
        m,p,v,o,d=c
        one=assess(m,p,v,o,d,F(1,2),1,1)
        self.assertTrue(all(x["evsi"]==0 for x in one["designs"]))
        self.assertIsNone(one["selected"])
        r=run_case(c)
        self.assertEqual(r["policy"]["design_id"],"A")
        self.assertEqual(r["policy"]["value"],F(3,16))
        for bit in (0,1):
            nxt=follow(r,[("A",((bit,),))])["node"]
            self.assertEqual(nxt["design_id"],"B")

    def test_observation_selects_different_next_experiments(self):
        r=run_case(routing_case(),cost_budget=F(1,8))
        self.assertEqual(r["policy"]["design_id"],"R")
        self.assertEqual(r["policy"]["value"],F(11,64))
        self.assertEqual(r["best_fixed_value"],F(1,8))
        self.assertEqual(r["adaptive_gain"],F(3,64))
        for group,expected in ((0,"L"),(1,"H")):
            nxt=follow(r,[("R",((group,),))])["node"]
            self.assertEqual(nxt["design_id"],expected)
            self.assertEqual(nxt["remaining_cost"],F(7,64))
            for bit in (0,1):
                end=follow(r,[("R",((group,),)),(expected,((bit,),))])["node"]
                self.assertEqual(end["action"],"STOP")
                self.assertEqual(end["posterior"][str(group)+str(bit)],1)

    def test_new_outcome_after_elimination_requests_review(self):
        r=run_case(routing_case(),cost_budget=F(1,8))
        # L='?' is possible globally, but not after R=0.
        ans=follow(r,[("R",((0,),)),("L",(("?",),))])
        self.assertEqual(ans["status"],"MODEL_SET_REVIEW_REQUIRED")
        self.assertIsNone(ans["posterior"])

    def test_one_step_parity_stops(self):
        self.assertEqual(run_case(parity_case(),horizon=1)["policy"]["action"],"STOP")

    def test_zero_horizon_stops(self):
        self.assertEqual(run_case(self.case,horizon=0)["policy"]["action"],"STOP")

    def test_cost_budget_is_pathwise(self):
        r=run_case(self.case,cost_budget=F(1,32))
        self.assertEqual(r["policy"]["value"],F(3,32))
        self.assertEqual(follow(r,[("diagnostic",(("?",),))])["node"]["action"],"STOP")

    def test_harm_budget_is_pathwise(self):
        r=run_case(self.case,harm_budget=1)
        self.assertEqual(r["policy"]["value"],F(3,32))
        self.assertEqual(follow(r,[("diagnostic",(("?",),))])["node"]["action"],"STOP")

    def test_unknown_harm_excluded(self):
        m,p,v,o,d=self.case
        r=run_case((m,p,v,o,(replace(d[0],harm=None),)))
        self.assertEqual(r["policy"]["action"],"STOP")
        self.assertIn("HARM_UNKNOWN",r["excluded_designs"]["diagnostic"])

    def test_unknown_feasibility_excluded(self):
        m,p,v,o,d=self.case
        r=run_case((m,p,v,o,(replace(d[0],feasibility="UNKNOWN"),)))
        self.assertEqual(r["policy"]["action"],"STOP")

    def test_existing_frontdoor_rivals(self):
        m,p,o,d=previous_case()
        r=plan(m,p,V,o,d,F(1,8),F(1,32),2)
        self.assertGreaterEqual(r["policy"]["value"],r["best_fixed_value"])
        self.assertGreaterEqual(r["adaptive_gain"],0)
        self.assertIn("m1_y_high_harm",r["excluded_designs"])
        self.assertIn("unknown_harm",r["excluded_designs"])
        self.assertFalse(r["action_authorized"])

    def test_one_step_equals_v5_net_value(self):
        m,p,o,d=previous_case()
        a=assess(m,p,V,o,d,F(1,8),F(1,32),2)
        r=plan(m,p,V,o,d,F(1,8),F(1,32),2,horizon=1)
        best=max([F(0)]+[x["net_evsi"] for x in a["designs"] if x["eligible"]])
        self.assertEqual(r["policy"]["value"],a["baseline_value"]+best)
        self.assertEqual(r["policy"]["design_id"],a["selected"])

    def test_initial_observation_mismatch_requires_review(self):
        m,p,v,o,d=self.case
        r=run_case((m,p,v,{(0,0):F(1)},d))
        self.assertEqual(r["status"],"MODEL_SET_REVIEW_REQUIRED")
        self.assertIsNone(r["policy"])

    def test_caps(self):
        for horizon in (-1,3,True):
            with self.assertRaises(ValueError):
                run_case(self.case,horizon=horizon)
        m,p,v,o,d=self.case
        with self.assertRaises(ValueError):
            run_case((m,p,v,o,(replace(d[0],samples=2),)))

    def test_no_authority_or_empirical_claim(self):
        self.assertFalse(self.r["action_authorized"])
        self.assertFalse(self.r["assumptions_verified"])
        self.assertEqual(self.r["candidate_set_completeness"],"UNVERIFIED")

    def test_no_design_and_costly_design_stop(self):
        m,p,v,o,d=self.case
        for ds in ((),(replace(d[0],cost=F(1,2)),)):
            r=run_case((m,p,v,o,ds),cost_budget=1)
            self.assertEqual(r["policy"]["action"],"STOP")

    def test_ties_stop(self):
        m,p,v,o,d=self.case
        r=run_case((m,p,v,o,(replace(d[0],cost=F(1,8)),)),cost_budget=1,horizon=1)
        self.assertEqual(r["policy"]["action"],"STOP")

    def test_prior_not_mutated(self):
        prior=dict(self.case[1])
        follow(self.r,[("diagnostic",(("?",),))])
        self.assertEqual(prior,self.case[1])

if __name__=="__main__":
    unittest.main()
