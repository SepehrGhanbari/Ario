import unittest
from fractions import Fraction as F
from itertools import product
from copy import deepcopy
# Reuse the existing test harness's SCM import paths.
from test_value_relations_v51 import equation,FiniteSCM
import test_epistemic_law_scopes_v53 as prior
from cognition_world_v54 import freeze,read,ARMS,V,profile
from value_relations_v51 import law
from predictive_revision import digest

def world(kind):
    e={"C0":equation("C0",("C",),lambda c:c),
       "P0":equation("P0",("P",),lambda p:p),
       "K":equation("K",("U",),lambda u:u),
       "A":equation("A",("K",),lambda k:k),
       "D1":equation("D1",("P0","K"),lambda p,k:p*k),
       "L0":equation("L0",("C0",),lambda c:c),
       "L1":equation("L1",("C1",),lambda c:c)}
    par={"action":"A","natural":"U","direct":"K","outside":"A","scope_break":"A"}[kind]
    e["C1"]=equation("C1",("C0",par),lambda c,x:int(c or x))
    if kind=="outside":e["C1"]=equation("C1",(),lambda:0)
    if kind=="scope_break":e["L1"]=equation("L1",("C1",),lambda c:1-c)
    return FiniteSCM(kind,{v:(0,1) for v in V},{v:(0,1) for v in ("C","P","U")},
                     {s:F(1,8) for s in product((0,1),repeat=3)},e)

class CognitionWorldTests(unittest.TestCase):
    def setup_case(self):
        a,p,s=prior.ScopeTests().make()
        h=prior.worlds("target",prior.TARGET)
        ms=[world(n) for n in ("action","natural","direct")]
        args=(a,a["sha256"],p,p["sha256"],s,s["sha256"],h,ms)
        f=freeze(*args,law(ms[0],V,{}))
        return args,f
    def observations(self,f,m):
        return [{"arm":n,"plan_sha256":f["sha256"],"source_ref":"probe:"+n,"law":law(m,V,iv)}
                for n,iv in ARMS.items() if n!="natural"]
    def test_observational_equivalence(self):
        args,f=self.setup_case()
        self.assertEqual(f["record"]["retained"],["action","natural","direct"])
    def test_discovery_and_creation_distinct(self):
        r=profile(world("action"))
        self.assertEqual(r["existing_discovery"],"1/2")
        self.assertEqual(r["new_regime_due_to_knowledge"],"1/2")
        self.assertEqual(r["new_regime_without_knowledge"],"0")
        self.assertEqual(r["law_switch_due_to_knowledge"],"1/2")
    def test_natural_change_not_credited(self):
        r=profile(world("natural"))
        self.assertEqual(r["new_regime_due_to_knowledge"],"0")
        self.assertEqual(r["new_regime_without_knowledge"],"1/4")
    def test_action_control_distinguishes_direct(self):
        self.assertEqual(profile(world("action"))["action_clamp_0_difference"],"0")
        self.assertEqual(profile(world("direct"))["action_clamp_0_difference"],"1/2")
    def test_all_rivals_discriminated_by_controls(self):
        args,f=self.setup_case()
        for n in ("action","natural","direct"):
            r=read(*args,f,f["sha256"],self.observations(f,world(n)))
            self.assertEqual(r["retained"],[n])
            self.assertEqual(r["status"],"ONE_MODEL_RETAINED_NOT_PROVEN")
            self.assertFalse(r["action_authorized"])
    def test_incomplete_retains_uncertainty(self):
        args,f=self.setup_case()
        r=read(*args,f,f["sha256"],[])
        self.assertEqual(r["status"],"INCOMPLETE_INTERVENTION_COVERAGE")
        self.assertEqual(len(r["retained"]),3)
    def test_outside_roster(self):
        args,f=self.setup_case()
        r=read(*args,f,f["sha256"],self.observations(f,world("outside")))
        self.assertEqual(r["status"],"MODEL_CLASS_REFUTED")
    def test_scope_can_break(self):
        self.assertEqual(profile(world("scope_break"))["scope_mismatch"],"1")
    def test_duplicate_reference_rejected(self):
        args,f=self.setup_case();o=self.observations(f,world("action"))
        o[1]["source_ref"]=o[0]["source_ref"]
        with self.assertRaises(ValueError):read(*args,f,f["sha256"],o)
    def test_wrong_pin_rejected(self):
        args,f=self.setup_case();o=self.observations(f,world("action"))
        o[0]["plan_sha256"]="0"*64
        with self.assertRaises(ValueError):read(*args,f,f["sha256"],o)
    def test_resealed_tamper_rejected(self):
        args,f=self.setup_case();bad=deepcopy(f)
        bad["record"]["retained"]=[];bad["sha256"]=digest(bad["record"])
        with self.assertRaises(ValueError):read(*args,bad,bad["sha256"],[])
