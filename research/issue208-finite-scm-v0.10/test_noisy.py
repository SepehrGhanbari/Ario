import sys,unittest
from pathlib import Path
from fractions import Fraction as F
from itertools import product
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6"))
from adaptive_fixtures import routing_case
from experiment_design import Design,likelihoods
from noisy_research import noisy_sensor,monitor
from fixtures_v10 import routing,parity,rare_case


class NoisyTests(unittest.TestCase):
    def test_channel_preserves_causal_effect_and_observation(self):
        models,*_=routing_case()
        for m in models:
            n=noisy_sensor(m,"R","sensor",F(1,8),F(1,4))
            self.assertEqual(n.risk_difference("X","Y"),m.risk_difference("X","Y"))
            self.assertEqual(n.distribution(("X","Y")),m.distribution(("X","Y")))
            true=next(iter(m.distribution(("R",))))[0]
            self.assertEqual(n.distribution(("sensor",)),{(true,):F(21,32),(1-true,):F(3,32),("?",):F(1,4)})

    def test_channel_identity(self):
        m=routing_case()[0][0]
        n=noisy_sensor(m,"R","sensor",0,0)
        self.assertEqual(n.distribution(("sensor",)),m.distribution(("R",)))

    def test_invalid_channel(self):
        m=routing_case()[0][0]
        for flip,miss in ((F(-1,2),0),(0,2),(0.1,0)):
            with self.assertRaises((TypeError,ValueError)):
                noisy_sensor(m,"R","sensor",flip,miss)
        with self.assertRaises(ValueError):
            noisy_sensor(m,"R","X",0,0)

    def test_routing_reuses_prior_planner(self):
        r=routing()
        self.assertEqual(r["adaptive_net"],F(11,64))
        self.assertEqual(r["fixed_net"],F(1,8))
        self.assertEqual(r["selected"],"adaptive")
        self.assertFalse(r["action_authorized"])

    def test_tie_prefers_simple(self):
        r=parity()
        self.assertEqual(r["adaptive_net"],r["fixed_net"])
        self.assertEqual(r["selected"],"fixed")

    def test_overhead_can_reverse_preference(self):
        self.assertEqual(routing(overhead=F(1,16))["selected"],"fixed")

    def test_noise_does_not_increase_optimal_value(self):
        # Known independent degradation of R cannot improve the optimum.
        r=routing(F(1,8),F(1,8))
        self.assertLessEqual(r["adaptive_net"],routing()["adaptive_net"])
        self.assertGreaterEqual(r["adaptive_net"],r["fixed_net"])

    def test_uninformative_sensor(self):
        r=routing(F(1,2))
        self.assertGreaterEqual(r["adaptive_net"],r["fixed_net"])
        self.assertLess(r["adaptive_net"],routing()["adaptive_net"])

    def test_positive_support_mismatch_after_three(self):
        models,ds=rare_case()
        for m in models:
            self.assertGreater(m.distribution(("D",))[(1,)],0)
        self.assertEqual(monitor(models,ds,[("read",((1,),))])["status"],"CLASS_NOT_REJECTED")
        r=monitor(models,ds,[("read",((1,),))]*2)
        self.assertEqual(r["status"],"MODEL_CLASS_REVIEW_REQUIRED")
        self.assertFalse(r["action_authorized"])

    def test_exact_null_false_class_rejection(self):
        models,ds=rare_case()
        for m in models:
            law=m.distribution(("D",))
            mass=F(0)
            for bits in product((0,1),repeat=4):
                p=F(1)
                for b in bits:
                    p*=law[(b,)]
                r=monitor(models,ds,[("read",((b,),)) for b in bits])
                if r["status"]=="MODEL_CLASS_REVIEW_REQUIRED":
                    mass+=p
            self.assertLessEqual(mass,F(1,20))

    def test_adaptive_design_null_control(self):
        models,ds=rare_case()
        ds=ds+(Design("batch",("D",),samples=2,cost=F(1,16),harm=F(1),feasibility="SYNTHETIC_FEASIBLE"),)
        laws={d.design_id:likelihoods(models,d) for d in ds}
        for m in models:
            def visit(h,p):
                if monitor(models,ds,h)["status"]=="MODEL_CLASS_REVIEW_REQUIRED":
                    return p
                if len(h)==3:
                    return F(0)
                did="batch" if h and h[-1][1][-1]==(1,) else "read"
                return sum(visit(h+[(did,o)],p*q) for o,q in laws[did][m.model_id].items())
            self.assertLessEqual(visit([],F(1)),F(1,20))

    def test_exclusion_is_not_reversed(self):
        models,ds=rare_case()
        h=[("read",((1,),))]*2+[("read",((0,),))]*2
        self.assertEqual(monitor(models,ds,h)["status"],"MODEL_CLASS_REVIEW_REQUIRED")

    def test_ordinary_zeros_not_model_confirmation(self):
        models,ds=rare_case()
        r=monitor(models,ds,[("read",((0,),))]*4)
        self.assertEqual(r["status"],"CLASS_NOT_REJECTED")
        self.assertFalse(r["assumptions_verified"])

    def test_budget_and_schema(self):
        models,ds=rare_case()
        for h,kwargs in (([("read",((2,),))],{}),([("bad",((1,),))],{}),
                         ([("read",((1,),))],{"cost_budget":0}),
                         ([("read",((1,),))]*5,{})):
            with self.assertRaises(ValueError):
                monitor(models,ds,h,**kwargs)


if __name__=="__main__":
    unittest.main()
