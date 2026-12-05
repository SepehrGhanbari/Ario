import sys, unittest
from pathlib import Path
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
ROOT = Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
from concept_transfer import _laws, _matches
from concept_revision_v16 import revise, plan, grid, symbolic
from fixtures_v15 import training, concept, target, world
from causal_scm import FiniteSCM, StructuralEquation as Eq

def registry():
    p, _ = target(True)
    _, models, _, _ = world("test-xor", ("stimulus","permissive","decoy","readout"), "negative", F(1,8))
    return revise(training(), concept(), p, p["sha256"], models)

def or_world():
    names = ("A","B","C","Y")
    models = []
    for rival in (False, True):
        eq = {v: Eq(v, (), {():0}) for v in names[:3]}
        eq["Y"] = Eq("Y", ("A","B"), {(a,b):int(not rival and (a or b)) for a,b in product((0,1), repeat=2)})
        models.append(FiniteSCM("or-"+str(rival), {v:(0,1) for v in names}, {"U":(0,1)}, {(0,):F(1,2),(1,):F(1,2)}, eq))
    return "fresh-or", tuple(models), {"driver":"A","context":"B","other":"C"}, "Y"

def walk(reg, task, budget=12, charges=None, harm_budget=0, measurement_charge=(0,0)):
    tid, models, mapping, query = task
    history=[]
    if charges is None: charges={r:(1,0) for r in mapping}
    while True:
        result=plan(reg,reg["sha256"],tid,mapping,query,charges,cost_budget=budget,harm_budget=harm_budget,history=history,measurement_charge=measurement_charge)
        p=result["record"]["next_probe"]
        if p is None: return result["record"]
        # Target law is only queried after the public proposal is formed.
        label=_laws(models,mapping,query,tuple(reg["record"]["roles"]),p["bits"])>0
        history.append({"bits":p["bits"],"label":label})

class RevisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.reg=registry()
    def test_retains_parent_and_failure(self):
        r=self.reg["record"]
        self.assertEqual(r["parent"],concept())
        self.assertEqual(r["counterexample"]["status"],"TRANSFER_COUNTEREXAMPLE")
        self.assertEqual(sorted(len(c["evidence"]) for c in r["concepts"]),[1,3])
        self.assertFalse(r["action_authorized"])
    def test_concept_rules_are_exhaustively_exact(self):
        roles=self.reg["record"]["roles"]
        for c in self.reg["record"]["concepts"]:
            self.assertEqual([any(_matches(t,b) for t in c["prime_implicants"]) for b in grid(roles)],c["labels"])
        self.assertEqual(sorted(len(c["prime_implicants"]) for c in self.reg["record"]["concepts"]),[1,2])
    def test_all_three_role_boolean_functions(self):
        roles=("a","b","c")
        for labels in product((False,True),repeat=8):
            terms=symbolic(roles,labels)
            self.assertEqual(tuple(any(_matches(t,b) for t in terms) for b in grid(roles)),labels)
    def test_fresh_and(self):
        r=walk(self.reg,world("fresh-and",("A","B","C","Y"),"novel"))
        self.assertEqual(r["status"],"EXACT_PROFILE_MATCH_WITHIN_TASK")
        self.assertEqual(r["coverage"],[8,8])
        self.assertEqual(r["spent_cost"],"12")
        self.assertEqual(len(r["remaining"]),1)
        self.assertFalse(r["action_authorized"])
    def test_fresh_xor(self):
        r=walk(self.reg,world("fresh-xor",("X","Z","W","Y"),"negative"))
        self.assertEqual(r["status"],"EXACT_PROFILE_MATCH_WITHIN_TASK")
        self.assertEqual(r["coverage"],[8,8])
    def test_outside_roster_even_after_initial_match(self):
        r=walk(self.reg,or_world())
        self.assertEqual(r["status"],"OUTSIDE_RETAINED_CONCEPTS")
        self.assertEqual(r["remaining"],[])
        self.assertEqual(len(r["trace"][0]["remaining"]),1)
    def test_limited_budget_not_certified(self):
        r=walk(self.reg,or_world(),1)
        self.assertEqual(r["status"],"CONDITIONAL_MATCH_UNVERIFIED")
        self.assertLess(r["coverage"][0],8)
    def test_no_budget_with_measurement_cost(self):
        r=walk(self.reg,or_world(),0,measurement_charge=(1,0))
        self.assertEqual(r["status"],"UNRESOLVED_SCOPE")
        self.assertEqual(r["coverage"],[0,8])
    def test_harm_and_permission(self):
        r=walk(self.reg,or_world(),12,charges={"other":(1,0),"driver":(1,1)})
        self.assertEqual(r["status"],"UNRESOLVED_SCOPE")
        self.assertTrue(all(not t["probe"]["bits"][0] and not t["probe"]["bits"][1] for t in r["trace"]))
    def test_first_probe_is_informative_and_cheap(self):
        r=walk(self.reg,or_world(),1)
        p=r["trace"][0]["probe"]
        self.assertEqual((p["predicted_positive"],p["predicted_negative"],p["cost"]),(1,1,"1"))
    def test_invalid_history_rejected(self):
        with self.assertRaises(ValueError):
            plan(self.reg,self.reg["sha256"],"new",{"driver":"A","context":"B","other":"C"},"Y",{"driver":(1,0),"context":(1,0)},cost_budget=2,harm_budget=0,history=[{"bits":[0,0,0],"label":False}])
    def test_registry_tamper(self):
        q=deepcopy(self.reg);q["record"]["concepts"][0]["labels"][0]=True
        with self.assertRaises(ValueError):
            plan(q,self.reg["sha256"],"new",{"driver":"A","context":"B","other":"C"},"Y",{},cost_budget=2,harm_budget=0)
    def test_positive_transfer_not_revision_trigger(self):
        p,_=target()
        _,m,_,_=world("test-novel",("stimulus","permissive","decoy","readout"),"novel",F(1,8))
        with self.assertRaises(ValueError): revise(training(),concept(),p,p["sha256"],m)
    def test_determinism(self):
        self.assertEqual(self.reg,registry())
        self.assertEqual(walk(self.reg,or_world()),walk(self.reg,or_world()))
    def test_reused_task_rejected(self):
        with self.assertRaises(ValueError):
            plan(self.reg,self.reg["sha256"],"test-xor",{"driver":"A","context":"B","other":"C"},"Y",{},cost_budget=1,harm_budget=0)

if __name__=="__main__": unittest.main()
