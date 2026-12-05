import sys,unittest
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10"))
from fixtures_v10 import rare_case
from predictive_revision import prepare,validate
from causal_scm import FiniteSCM,StructuralEquation as Eq
from experiment_design import Design

def events(bits,prefix="t",did="read"):
    return tuple((prefix+str(i),did,((b,),)) for i,b in enumerate(bits))

def setup(bits=(1,1),h=4,cb=F(1),hb=8):
    models,ds=rare_case()
    return prepare(models,("X","Y"),models[0].distribution(("X","Y")),ds,
                   events(bits),("read",)*h,cb,hb)

def response_model(name,p):
    rows=tuple(product((0,1),repeat=3))
    mass={r:F(0) for r in rows}
    mass[(0,0,0)]=F(1,2);mass[(1,0,1)]=F(1,2)-p;mass[(1,1,1)]=p
    return FiniteSCM(name,{"X":(0,1),"Y":(0,1)},{"U":(0,1),"A":(0,1),"B":(0,1)},mass,
        {"X":Eq("X",("U",),{(0,):0,(1,):1}),
         "Y":Eq("Y",("X","A","B"),{r:r[1+r[0]] for r in rows})})

class RevisionTests(unittest.TestCase):
    def test_trigger_and_frozen_candidate(self):
        p=setup()
        self.assertEqual(p["status"],"CANDIDATE_FROZEN_AWAITING_FRESH_EVIDENCE")
        self.assertGreater(F(p["record"]["training_scores"]["candidate"]),F(1,100))
        self.assertFalse(p["action_authorized"])

    def test_no_trigger_retains(self):
        self.assertEqual(setup((1,))["status"],"RETAIN_INCUMBENTS_NO_STATISTICAL_TRIGGER")

    def test_fresh_evidence_supports_replacement(self):
        p=setup();r=validate(p,p["sha256"],events((1,1,1,1),"v"))
        self.assertEqual(r["status"],"PREDICTIVE_REPLACEMENT_SUPPORTED")
        self.assertGreater(F(r["candidate_likelihood"]),F(r["uniform_likelihood"]))
        self.assertFalse(r["action_authorized"])

    def test_reversal_retains(self):
        p=setup();r=validate(p,p["sha256"],events((0,0,0,0),"v"))
        self.assertIsNone(r["selected_model"])

    def test_small_improvement_insufficient(self):
        p=setup(h=1);r=validate(p,p["sha256"],events((1,),"v"))
        self.assertTrue(r["strict_improvement"])
        self.assertFalse(r["class_rejection_threshold_met"])
        self.assertIsNone(r["selected_model"])

    def test_reused_ids_rejected(self):
        p=setup()
        with self.assertRaises(ValueError):validate(p,p["sha256"],events((1,1,1,1)))

    def test_wrong_schedule_rejected(self):
        p=setup()
        for h in (events((1,1),"v"),events((1,1,1,1),"v","other")):
            with self.assertRaises(ValueError):validate(p,p["sha256"],h)

    def test_changed_forecast_rejected(self):
        p=setup();q=deepcopy(p);q["record"]["candidate_effect"]="0"
        with self.assertRaises(ValueError):validate(q,p["sha256"],events((1,1,1,1),"v"))

    def test_cumulative_budget(self):
        with self.assertRaises(ValueError):setup(cb=F(1,8))
        with self.assertRaises(ValueError):setup(hb=5)

    def test_exact_false_promotion_bound(self):
        p=setup();models,_=rare_case()
        for m in models:
            prob=m.event_probability("D",1)
            total=F(0)
            for bits in product((0,1),repeat=4):
                r=validate(p,p["sha256"],events(bits,"v"))
                if r["selected_model"]:
                    w=F(1)
                    for b in bits:w*=prob if b else 1-prob
                    total+=w
            self.assertLessEqual(total,F(1,20))

    def test_causal_effect_can_change_without_factual_change(self):
        ms=(response_model("a",F(1,20)),response_model("b",F(1,10)))
        obs=ms[0].distribution(("X","Y"))
        d=Design("read",("Y",),(("X",0),),cost=F(1,32),harm=1,feasibility="SYNTHETIC_FEASIBLE")
        p=prepare(ms,("X","Y"),obs,(d,),events((1,1)),("read",)*4,F(1),8)
        self.assertEqual(p["status"],"CANDIDATE_FROZEN_AWAITING_FRESH_EVIDENCE")
        self.assertEqual(p["record"]["candidate_effect"],"0")
        r=validate(p,p["sha256"],events((1,1,1,1),"v"))
        # Candidate P(Y0=1)=1/2; uniform ties, so no replacement despite LR.
        self.assertTrue(r["class_rejection_threshold_met"])
        self.assertIsNone(r["selected_model"])

    def test_malformed_outcome(self):
        p=setup()
        with self.assertRaises(ValueError):validate(p,p["sha256"],events((2,1,1,1),"v"))

    def test_deterministic_receipt(self):
        self.assertEqual(setup(),setup())

if __name__=="__main__":unittest.main()
