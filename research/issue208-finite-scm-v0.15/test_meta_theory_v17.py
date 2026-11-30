import sys, unittest
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
from causal_scm import FiniteSCM, StructuralEquation as Eq
from test_revision_v16 import registry
from meta_theory_v17 import measure, fit, plan

FEATURES=("indicator","mode","nuisance")
ROLES=("context","driver","other")
MAP={"context":"B","driver":"A","other":"C"}
BIND={"indicator":"P","mode":"S","nuisance":"N"}

def world(task,level,noise=0,kind="mode"):
    models=[]
    names=("A","B","C","Y","P","S","N")
    for rival in (False,True):
        eq={v:Eq(v,(),{():0}) for v in ("A","B","C")}
        eq["S"]=Eq("S",(),{():level})
        eq["P"]=Eq("P",("S",),{(s,):s for s in (0,1)})
        eq["N"]=Eq("N",(),{():noise})
        def response(a,b,p,s):
            regime=s if kind=="mode" else p if kind=="proxy" else (s or p)
            if kind=="outside" and s and p:return int(a or b)
            return (a^b) if regime else a*b
        eq["Y"]=Eq("Y",("A","B","P","S"),{(a,b,p,s):0 if rival else response(a,b,p,s) for a,b,p,s in product((0,1),repeat=4)})
        models.append(FiniteSCM(task+str(rival),{v:(0,1) for v in names},{"U":(0,1)},{(0,):F(1,2),(1,):F(1,2)},eq))
    return tuple(models)

def observed(task,level,noise):
    return measure(task,world(task,level,noise),ROLES,MAP,"Y",FEATURES,BIND)

def learned():
    reg=registry()
    evidence=[observed("natural-"+str(s)+str(n),s,n) for s,n in product((0,1),repeat=2)]
    return fit(reg,reg["sha256"],FEATURES,evidence)

def walk(theory,kind,budget=8,permissions=FEATURES,harm_budget=0,probe_harm=0):
    models=world("held-"+kind,1,1,kind)
    history=[]
    while True:
        p=plan(theory,theory["sha256"],"held-"+kind,BIND,permissions=permissions,probe_cost=1,probe_harm=probe_harm,cost_budget=budget,harm_budget=harm_budget,history=history)
        step=p["record"]["next_probe"]
        if step is None:return p["record"]
        e=measure("held-"+kind,models,ROLES,MAP,"Y",FEATURES,BIND,step["setting"])
        history.append({"setting":step["setting"],"labels":e["labels"]})

class MetaTheoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.t=learned()
    def test_observations_cannot_distinguish_proxy(self):
        self.assertEqual({c["feature"] for c in self.t["theory"]["candidates"]},{"indicator","mode"})
        self.assertEqual(self.t["theory"]["grammar_size"],8)
        self.assertEqual(self.t["theory"]["causal_status"],"NATURAL_ASSOCIATION_ONLY")
    def test_first_probe_breaks_natural_correlation(self):
        r=walk(self.t,"mode",1)
        self.assertEqual(r["trace"][0]["probe"]["setting"],[0,1,0])
        self.assertEqual(r["trace"][0]["probe"]["split"],1)
        self.assertEqual(r["remaining"][0]["feature"],"mode")
        self.assertEqual(r["status"],"PROVISIONAL_SELECTOR_WITHIN_ROSTER")
    def test_all_controlled_settings(self):
        r=walk(self.t,"mode")
        self.assertEqual(r["coverage"],[8,8])
        self.assertEqual(r["remaining"][0]["feature"],"mode")
        self.assertEqual(r["status"],"EXACT_CONTROLLED_PROFILE_MATCH_WITHIN_TASK")
        self.assertFalse(r["action_authorized"])
    def test_proxy_can_really_be_causal_in_another_world(self):
        r=walk(self.t,"proxy")
        self.assertEqual(r["remaining"][0]["feature"],"indicator")
        self.assertEqual(r["coverage"],[8,8])
    def test_third_mechanism_rejects_all(self):
        r=walk(self.t,"outside")
        self.assertEqual(r["status"],"OUTSIDE_META_THEORY_GRAMMAR_OR_CONCEPT_ROSTER")
        self.assertEqual(r["remaining"],[])
        self.assertEqual(len(r["trace"][0]["remaining"]),1)
    def test_no_permission_abstains(self):
        r=walk(self.t,"mode",permissions=("mode","indicator"))
        self.assertEqual(r["status"],"SELECTOR_UNRESOLVED")
        self.assertEqual(r["coverage"],[0,8])
    def test_harm_budget_abstains(self):
        r=walk(self.t,"mode",probe_harm=1)
        self.assertEqual(r["coverage"],[0,8])
    def test_budget_is_cumulative(self):
        self.assertEqual(walk(self.t,"mode",2)["spent_cost"],"2")
    def test_invalid_history(self):
        with self.assertRaises(ValueError):
            plan(self.t,self.t["sha256"],"new",BIND,permissions=FEATURES,probe_cost=1,probe_harm=0,cost_budget=8,harm_budget=0,history=[{"setting":[0,0,0],"labels":[False]*8}])
    def test_tamper(self):
        t=deepcopy(self.t);t["theory"]["candidates"][0]["feature"]="nuisance"
        with self.assertRaises(ValueError):walk(t,"mode")
    def test_inconsistent_evidence(self):
        r=registry()
        e=[observed("a",0,0),observed("b",1,0)]
        e[1]["setting"]=e[0]["setting"]
        self.assertEqual(fit(r,r["sha256"],FEATURES,e)["status"],"NO_EXACT_META_THEORY_IN_GRAMMAR")
    def test_natural_context_not_stable(self):
        models=world("unstable",0)
        for m in models:m.equations["S"]=Eq("S",("A",),{(0,):0,(1,):1})
        with self.assertRaises(ValueError):measure("unstable",models,ROLES,MAP,"Y",FEATURES,BIND)
    def test_deterministic(self):
        self.assertEqual(self.t,learned())
        self.assertEqual(walk(self.t,"mode"),walk(self.t,"mode"))

if __name__=="__main__":unittest.main()
