import sys
from pathlib import Path
from fractions import Fraction as F
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.7"))
from benchmark import summarize_exact,summarize_sampled,exact_episode,SEEDS
from environment import worlds,World
from research_policy import public_step,initial_check,interval,BY_ID


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.full=summarize_exact()
        cls.small=summarize_exact(F(1,16),1)
        cls.sampled=summarize_sampled()

    def test_same_observations_different_truths(self):
        ws=worlds()
        self.assertEqual(len(ws),36)
        self.assertEqual(len({w.score_only() for w in ws})>3,True)
        self.assertTrue(all(w.initial()==ws[0].initial() for w in ws))
        self.assertEqual(initial_check(SEEDS,ws[0].initial()),"NOT_IDENTIFIABLE_WITHIN_DECLARED_MODEL_SET")

    def test_initial_policy_same_for_all_worlds(self):
        steps=[public_step(SEEDS,[w.initial()],F(3,32),2) for w in worlds()]
        self.assertEqual({r["selected"] for r in steps},{"x0"})
        self.assertTrue(all(not r["action_authorized"] for r in steps))

    def test_full_outer_bounds_never_miss_truth(self):
        for method in ("integrated","bounds_only","fixed_two","fixed_reverse"):
            self.assertEqual(self.full[method]["coverage_failures"],0)
            self.assertEqual(self.full[method]["wrong_strict"],0)

    def test_both_exact_interventions_identify_effect(self):
        for w in worlds():
            e=[w.initial(),w.measure(BY_ID["x0"]),w.measure(BY_ID["x1"])]
            self.assertEqual(interval(e),(w.score_only(),w.score_only()))

    def test_integrated_saves_queries_without_extra_errors(self):
        a,b=self.full["integrated"],self.full["fixed_two"]
        self.assertLess(F(a["mean_experiments"]),F(b["mean_experiments"]))
        self.assertLess(F(a["mean_cost"]),F(b["mean_cost"]))
        self.assertEqual(a["unresolved"],b["unresolved"])

    def test_simple_bounds_baseline_not_omitted(self):
        a,b=self.full["integrated"],self.full["bounds_only"]
        for key in ("wrong_strict","unresolved","mean_cost","mean_experiments","mean_net_regret"):
            self.assertEqual(a[key],b[key])

    def test_one_query_budget_keeps_uncertainty(self):
        r=self.small["integrated"]
        self.assertGreater(r["unresolved"],0)
        self.assertEqual(r["wrong_strict"],0)
        self.assertEqual(r["coverage_failures"],0)
        self.assertLessEqual(F(r["mean_harm"]),1)

    def test_association_overconfident(self):
        self.assertGreater(self.full["association"]["wrong_strict"],0)

    def test_outside_grammar_does_not_force_model(self):
        w=World(F(1,6),F(1,6))
        r=exact_episode(w,"integrated")
        self.assertGreater(r["nofit"],0)
        self.assertEqual(r["bounds"],(F(1,2),F(1,2)))
        self.assertEqual(r["preference"],"ACT")

    def test_revision_and_reserved_evidence_exercised(self):
        r=self.full["integrated"]
        self.assertGreater(F(r["mean_revisions"]),0)
        self.assertGreater(F(r["mean_rejected"]),0)
        self.assertGreater(F(r["mean_fallback"]),0)

    def test_sampled_analytic_oracles(self):
        s=self.sampled
        self.assertEqual(s["marker"]["adaptive"]["utility"],"9/64")
        self.assertEqual(s["marker"]["fixed"]["utility"],"1/8")
        self.assertEqual(s["marker"]["adaptive"]["experiments"],"3/2")
        self.assertEqual(s["parity"]["adaptive"]["utility"],"3/16")
        self.assertEqual(s["parity"]["greedy"]["utility"],"0")
        self.assertEqual(s["routing"]["adaptive"]["utility"],"11/64")
        self.assertEqual(s["routing"]["fixed"]["utility"],"1/8")

    def test_sampled_expected_value_comparison(self):
        for name in ("marker","parity","routing","frontdoor"):
            r=self.sampled[name]
            for base in ("fixed","greedy"):
                self.assertGreaterEqual(F(r["adaptive"]["utility"]),F(r[base]["utility"]))

    def test_frontdoor_is_conditional_not_truth(self):
        self.assertEqual(self.sampled["frontdoor_conditional_effect"],"1/4")


if __name__=="__main__":
    unittest.main()
