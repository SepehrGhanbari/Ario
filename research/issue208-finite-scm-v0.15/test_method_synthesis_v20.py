import sys,unittest
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
from causal_scm import FiniteSCM,StructuralEquation as Eq
from concept_transfer import observe_task
from method_synthesis_v20 import invent,plan,freeze,validate,_anf,_span,_basis

def task(tid,coeff,shift=False):
    # Each profile is computed from an exact pair of SCMs, not a supplied label.
    names=("A","B","C","D");models=[]
    for rival in (False,True):
        eq={v:Eq(v,(),{():0}) for v in names}
        def f(a,b,c,d):
            return (coeff[0]*(a^b))^(coeff[1]*(c^d))^(coeff[2]*((a*b)^(c*d)))^(int(shift)*a)
        eq["Y"]=Eq("Y",names,{b:0 if rival else f(*b) for b in product((0,1),repeat=4)})
        models.append(FiniteSCM(tid+str(rival),{v:(0,1) for v in (*names,"Y")},{"U":(0,1)},{(0,):F(1,2),(1,):F(1,2)},eq))
    return observe_task(tid,models,{v:v for v in names},"Y")

def training():
    return tuple(task("train"+str(i),b) for i,b in enumerate(((1,0,0),(0,1,0),(0,0,1))))
def fresh():
    return tuple(task("test"+str(i),b) for i,b in enumerate(((1,1,0),(1,0,1),(0,1,1),(1,1,1))))
def score(m,tasks,budget=3):
    p=freeze(m,m["sha256"],[t["task_id"] for t in tasks],budget=budget)
    return validate(m,m["sha256"],p,p["sha256"],tasks)

class MethodTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.m=invent(training())
    def test_constructs_language_from_data(self):
        r=self.m["record"]
        self.assertEqual(r["candidate_count"],8)
        self.assertEqual(len(r["basis"]),3)
        self.assertTrue(any(len(x["anf_monomial_masks"])>1 for x in r["basis"]))
        self.assertEqual(self.m,invent(tuple(reversed(training()))))
    def test_fresh_compositions(self):
        r=score(self.m,fresh())
        self.assertEqual(r["status"],"RESEARCH_METHOD_SUPPORTED_ON_DECLARED_ROSTER")
        self.assertEqual(r["totals"]["learned_span"],{"correct_unseen":52,"wrong_unseen":0,"abstained_unseen":0,"complete_tasks":4,"falsified_tasks":0,"probes":12})
        self.assertFalse(r["runtime_registration"])
        self.assertFalse(r["action_authorized"])
        self.assertEqual(r["totals"]["unrestricted"]["correct_unseen"],0)
    def test_shift_rejects_method_even_if_inclass_success(self):
        r=score(self.m,(*fresh(),task("shift",(0,0,0),True)))
        self.assertEqual(r["status"],"RESEARCH_METHOD_REJECTED")
        self.assertTrue(r["totals"]["learned_span"]["wrong_unseen"] or r["totals"]["learned_span"]["abstained_unseen"])
    def test_insufficient_budget(self):
        self.assertEqual(score(self.m,fresh(),2)["status"],"RESEARCH_METHOD_REJECTED")
    def test_restricted_probe_permissions(self):
        p=plan(self.m,self.m["sha256"],"new",budget=3,allowed=())
        self.assertIsNone(p["record"]["next_index"])
        self.assertEqual(p["record"]["status"],"PARTIAL_PREDICTION")
    def test_falsification_after_unique(self):
        # The out-of-span world can be caught when additional probes are allowed.
        r=score(self.m,(*fresh(),task("shift",(0,0,0),True)),budget=15)
        self.assertEqual(r["status"],"RESEARCH_METHOD_REJECTED")
        self.assertEqual(r["totals"]["learned_span"]["falsified_tasks"],1)
    def test_anf_all_three_bit_truth_functions(self):
        for mask in range(256):
            mons=_anf(mask,3)
            rebuilt=sum((sum((i&m)==m for m in mons)%2)<<i for i in range(8))
            self.assertEqual(mask,rebuilt)
    def test_span_no_duplicate(self):
        self.assertEqual(_span(_basis([3,5,6])),(0,3,5,6))
    def test_tampering(self):
        q=deepcopy(self.m);q["record"]["basis"][0]["truth_mask"]=0
        with self.assertRaises(ValueError):plan(q,self.m["sha256"],"fresh",budget=3)
    def test_training_roster_reuse(self):
        with self.assertRaises(ValueError):freeze(self.m,self.m["sha256"],["train0","new"],budget=3)
    def test_missing_validation_task(self):
        t=fresh();p=freeze(self.m,self.m["sha256"],[x["task_id"] for x in t],budget=3)
        with self.assertRaises(ValueError):validate(self.m,self.m["sha256"],p,p["sha256"],t[:-1])
    def test_wrong_schedule(self):
        with self.assertRaises(ValueError):plan(self.m,self.m["sha256"],"new",budget=3,history=[{"index":0,"label":True}])
    def test_other_training_changes_method(self):
        new=invent((*training()[:2],task("different",(0,0,0),True)))
        self.assertNotEqual(new["record"]["basis"],self.m["record"]["basis"])
    def test_deterministic_validation(self):
        self.assertEqual(score(self.m,fresh()),score(self.m,tuple(reversed(fresh()))))

if __name__=="__main__":unittest.main()
