import sys,unittest
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in
                ("0.1","0.2","0.3","0.4","0.5","0.6","0.7","0.10","0.11"))
from causal_scm import FiniteSCM,StructuralEquation as Eq
from experiment_design import Design
from mechanism_revision import prepare,validate
from predictive_revision import prepare as mass_prepare
from fixtures_v10 import rare_case

def seed(name,and_gate):
    return FiniteSCM(name,{"X":(0,1),"Y":(0,1)},{"U":(0,1)},
        {(0,):F(9,10),(1,):F(1,10)},
        {"X":Eq("X",("U",),{(0,):0,(1,):1}),
         "Y":Eq("Y",("X","U"),{(x,u):x*u if and_gate else u for x,u in product((0,1),repeat=2)})})

def events(bits,prefix="t",did="x1"):
    return tuple((prefix+str(i),did,((b,),)) for i,b in enumerate(bits))

def setup(h=4,bits=(1,1),method=prepare):
    ms=(seed("a",False),seed("b",True))
    ds=(Design("x1",("Y",),(("X",1),),cost=F(1,32),harm=1,feasibility="SYNTHETIC_FEASIBLE"),
        Design("x0",("Y",),(("X",0),),cost=F(1,32),harm=1,feasibility="SYNTHETIC_FEASIBLE"))
    return method(ms,("X","Y"),ms[0].distribution(("X","Y")),ds,
                  events(bits),("x1",)*h,F(1),8)

class MechanismTests(unittest.TestCase):
    def test_mass_only_cannot_repair(self):
        self.assertEqual(setup(method=mass_prepare)["status"],"NO_TRAINING_IMPROVEMENT_RETAIN_INCUMBENTS")

    def test_structural_search_repairs(self):
        p=setup();r=p["record"]
        self.assertEqual(r["edit"]["family"],"mechanism")
        self.assertEqual(r["training_scores"]["candidate"],"1")
        self.assertEqual(r["training_scores"]["a"],"1/100")
        self.assertGreater(r["mechanism_search"]["counts"]["factual_rejections"],0)

    def test_ambiguous_counterfactuals_not_hidden(self):
        r=setup()["record"]
        self.assertGreater(len(r["mechanism_search"]["best_training_effects_by_family"]["mechanism"]),1)
        self.assertEqual(r["mechanism_search"]["completeness"],"UNVERIFIED")

    def test_fresh_positive_beats_learned_baseline(self):
        p=setup();r=validate(p,p["sha256"],events((1,1,1,1),"v"))
        self.assertEqual(r["status"],"PREDICTIVE_REPLACEMENT_SUPPORTED")
        self.assertEqual(r["laplace_likelihood"],"81/256")
        self.assertEqual(r["candidate_likelihood"],"1")
        self.assertFalse(r["action_authorized"])
        self.assertEqual(r["causal_truth"],"NOT_ESTABLISHED")

    def test_fresh_reversal(self):
        p=setup();r=validate(p,p["sha256"],events((0,0,0,0),"v"))
        self.assertIsNone(r["selected_model"])

    def test_laplace_prevents_weak_rival(self):
        from predictive_revision import validate as validate_v11
        ms,ds=rare_case()
        # Y mechanism changes cannot improve forecasts of independent D;
        # the mass family wins training but loses to the simple learner.
        p=prepare(ms,("X","Y"),ms[0].distribution(("X","Y")),ds,
                  events((1,1),did="read"),("read",)*4,F(1),8,targets=("Y",))
        h=events((1,1,1,1),"v","read")
        self.assertEqual(p["record"]["edit"]["family"],"mass")
        self.assertEqual(validate_v11(p,p["sha256"],h)["status"],"PREDICTIVE_REPLACEMENT_SUPPORTED")
        r=validate(p,p["sha256"],h)
        self.assertFalse(r["beats_laplace"])
        self.assertIsNone(r["selected_model"])
        self.assertEqual(r["laplace_likelihood"],"81/256")
        self.assertIn("mass",p["record"]["mechanism_search"]["best_training_by_family"])
        self.assertIn("mechanism",p["record"]["mechanism_search"]["best_training_by_family"])

    def test_no_trigger(self):
        self.assertEqual(setup(bits=(1,))["status"],"RETAIN_INCUMBENTS_NO_STATISTICAL_TRIGGER")

    def test_small_validation(self):
        p=setup(h=1);r=validate(p,p["sha256"],events((1,),"v"))
        self.assertTrue(r["beats_laplace"])
        self.assertFalse(r["class_rejection_threshold_met"])
        self.assertIsNone(r["selected_model"])

    def test_baseline_frozen(self):
        p=setup();q=deepcopy(p);q["record"]["laplace_baseline"]["x1"]=[]
        with self.assertRaises(ValueError):validate(q,p["sha256"],events((1,1,1,1),"v"))

    def test_fresh_ids(self):
        p=setup()
        with self.assertRaises(ValueError):validate(p,p["sha256"],events((1,1,1,1)))

    def test_exact_false_promotion(self):
        p=setup()
        for m in (seed("a",False),seed("b",True)):
            mass=F(0)
            q=m.event_probability("Y",1,{"X":1})
            for bits in product((0,1),repeat=4):
                if validate(p,p["sha256"],events(bits,"v"))["selected_model"]:
                    mass+=q**sum(bits)*(1-q)**(4-sum(bits))
            self.assertLessEqual(mass,F(1,20))

    def test_deterministic(self):
        self.assertEqual(setup(),setup())

if __name__=="__main__":unittest.main()
