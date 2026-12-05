import sys,unittest
from pathlib import Path
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
from test_method_synthesis_v20 import task,training,fresh
from causal_scm import FiniteSCM,StructuralEquation as Eq
from concept_transfer import observe_task
from method_synthesis_v20 import invent,freeze as old_freeze,_span
from method_evolution_v21 import evolve,plan,freeze,validate

def evolved():
    m=invent(training());ts=(*fresh(),task("shift",(0,0,0),True))
    p=old_freeze(m,m["sha256"],[t["task_id"] for t in ts],budget=3)
    return evolve(m,m["sha256"],p,p["sha256"],ts)

def novel(tid,coeff,shift=False,outside=False):
    # A distinct noisy mechanism: both rivals share a random bit, but one
    # flips it under the structural rule. Exact TV is 1/2 when rule is true.
    names=("A","B","C","D");models=[]
    for rival in (False,True):
        eq={v:Eq(v,(),{():0}) for v in names}
        def f(a,b,c,d,u):
            rule = (coeff[0]*(a^b)) ^ (coeff[1]*(c^d)) ^ (coeff[2]*((a*b)^(c*d))) ^ (int(shift)*a)
            if outside: rule = 1
            return u^(0 if rival else rule)
        eq["Y"]=Eq("Y",(*names,"U"),{bits:f(*bits) for bits in product((0,1),repeat=5)})
        models.append(FiniteSCM(tid+str(rival),{v:(0,1) for v in (*names,"Y")},{"U":(0,1)},{(0,):F(3,4),(1,):F(1,4)},eq))
    return observe_task(tid,models,{v:v for v in names},"Y")

def new_tasks():
    return tuple(novel("new"+str(i),b,s) for i,(b,s) in enumerate(
        [((1,1,0),False),((0,1,1),False),((1,0,0),True),((1,1,1),True)]))

def score(e,ts,budget=4):
    p=freeze(e,e["sha256"],[t["task_id"] for t in ts],budget=budget)
    return validate(e,e["sha256"],p,p["sha256"],ts)

class EvolutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.e=evolved()
    def test_child_inherits_parent_and_failure(self):
        r=self.e["record"]
        self.assertEqual(r["candidate_counts"],{"parent":8,"residual":2,"child":16})
        self.assertEqual(len(r["residuals"]),1)
        self.assertTrue(set(_span(r["parent_basis"]))<set(_span(r["child_basis"])))
    def test_fresh_methods_compete(self):
        r=score(self.e,new_tasks())
        self.assertEqual(r["status"],"PORTFOLIO_SUPPORTED_ON_ROSTER")
        self.assertEqual(r["totals"]["portfolio"]["correct"],48)
        self.assertEqual(r["totals"]["portfolio"]["wrong"],0)
        self.assertEqual(r["totals"]["portfolio"]["complete"],4)
        self.assertEqual(r["totals"]["child_only"]["correct"],48)
        self.assertFalse(r["strict_superiority"])
        self.assertFalse(r["runtime_registration"])
    def test_switch_and_share_evidence(self):
        r=score(self.e,new_tasks())
        for t in r["tasks"][2:]:
            rec=t["policies"]["portfolio"]["forecast"]["record"]
            self.assertEqual(rec["active"],"child")
            self.assertEqual(rec["switches"],1)
            self.assertEqual(len(rec["trace"]),4)
            self.assertEqual(rec["surviving_counts"]["parent"],0)
    def test_old_tasks_keep_parent(self):
        r=score(self.e,new_tasks())
        self.assertTrue(all(t["policies"]["portfolio"]["forecast"]["record"]["active"]=="parent" for t in r["tasks"][:2]))
    def test_low_budget_not_adopted(self):
        self.assertEqual(score(self.e,new_tasks(),3)["status"],"PORTFOLIO_REJECTED")
    def test_outside_child_fallback(self):
        # A complete conjunction constant-true lies outside both learned spans.
        t=novel("outside",(0,0,0),outside=True)
        r=score(self.e,(*new_tasks(),t),5)
        self.assertEqual(r["status"],"PORTFOLIO_REJECTED")
        self.assertEqual(r["tasks"][-1]["policies"]["portfolio"]["forecast"]["record"]["active"],"degree_two")
    def test_permission_and_history(self):
        p=plan(self.e,self.e["sha256"],"new",budget=4,allowed=())
        self.assertIsNone(p["record"]["next_index"])
        with self.assertRaises(ValueError):plan(self.e,self.e["sha256"],"new",budget=4,history=[{"index":0,"label":True}])
    def test_success_not_revision_trigger(self):
        m=invent(training());ts=fresh();p=old_freeze(m,m["sha256"],[t["task_id"] for t in ts],budget=3)
        self.assertEqual(evolve(m,m["sha256"],p,p["sha256"],ts)["status"],"NO_REVISION_TRIGGER")
    def test_reject_training_or_revision_reuse(self):
        for name in ("train0","shift"):
            with self.assertRaises(ValueError):freeze(self.e,self.e["sha256"],[name,"fresh"],budget=4)
    def test_tamper(self):
        e=deepcopy(self.e);e["record"]["child_basis"][0]=0
        with self.assertRaises(ValueError):plan(e,self.e["sha256"],"new",budget=4)
    def test_missing_task(self):
        ts=new_tasks();p=freeze(self.e,self.e["sha256"],[t["task_id"] for t in ts],budget=4)
        with self.assertRaises(ValueError):validate(self.e,self.e["sha256"],p,p["sha256"],ts[:-1])
    def test_determinism(self):
        self.assertEqual(self.e,evolved())
        self.assertEqual(score(self.e,new_tasks()),score(self.e,tuple(reversed(new_tasks()))))

if __name__=="__main__":unittest.main()
