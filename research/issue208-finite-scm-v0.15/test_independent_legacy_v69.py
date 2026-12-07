import unittest
from copy import deepcopy
import test_criticizable_legacy_v68 as previous
from criticizable_legacy_v68 import evaluate as legacy
from independent_legacy_v69 import assess,ROLES,GATES
from predictive_revision import digest

def contract():
    rs=[{"id":"use","domain":"service","requires":{"manual":1},"produces":{"service":1},"cost":1,"source_ref":"continuity:use"},
        {"id":"maintain","domain":"maintenance","requires":{"manual":1},"produces":{"maintained":1},"cost":1,"source_ref":"continuity:maintain"},
        {"id":"recover","domain":"recovery","requires":{"manual":1},"produces":{"recovered":1},"cost":1,"source_ref":"continuity:recover"},
        {"id":"extend","domain":"research","requires":{"manual":1},"produces":{"extended":1},"cost":1,"source_ref":"continuity:extend"}]
    return {"source_ref":"continuity:contract","stocks":{"community":{},"transferred":{"manual":1},"creator_held":{"secret":1}},
        "recipes":rs,"gates":{x["id"]:{g:False for g in GATES} for x in rs},"budget":1,
        "routes":{n:{"requirements":{t:1},"permission":"allowed","source_ref":"continuity:route:"+n}
            for n,t in zip(ROLES,("service","maintained","recovered","extended"))},"unrepresented":[]}
class IndependentLegacyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        previous.LegacyTests.setUpClass();t=previous.LegacyTests()
        cls.args=t.args;cls.p=t.p;cls.branches=t.branches()
        cls.r=legacy(*cls.args,cls.p,cls.p["sha256"],cls.branches)
    def run_case(self,c=None,r=None):
        r=self.r if r is None else r
        return assess(self.args,self.p,self.p["sha256"],r,r["sha256"],"reject",contract() if c is None else c)["record"]
    def test_continuation_without_creator(self):
        r=self.run_case()
        self.assertTrue(all(v["status"]=="CONDITIONAL_TRANSFERRED_LEGACY_ROUTE" for v in r["reports"].values()))
        self.assertEqual(r["status"],"UNRESOLVED_COVERAGE") # inherited unknown forms
    def test_runtime_dependency(self):
        c=contract();c["gates"]["maintain"]["creator_runtime"]=True
        self.assertEqual(self.run_case(c)["reports"]["maintain"]["status"],"CREATOR_DEPENDENT_IN_DECLARED_SCOPE")
    def test_approval_dependency(self):
        c=contract();c["gates"]["extend"]["creator_approval"]=True
        self.assertIsNone(self.run_case(c)["reports"]["extend"]["witnesses"]["creator_unavailable"])
    def test_held_secret_dependency(self):
        c=contract();c["recipes"][2]["requires"]["secret"]=1
        self.assertEqual(self.run_case(c)["reports"]["recover"]["status"],"CREATOR_DEPENDENT_IN_DECLARED_SCOPE")
    def test_baseline_not_attributed(self):
        c=contract();c["stocks"]["community"]={"manual":1}
        self.assertEqual(self.run_case(c)["reports"]["use"]["status"],"INDEPENDENT_ROUTE_WITHOUT_LEGACY_TOO")
    def test_unknown_gate(self):
        c=contract();c["gates"]["recover"]["creator_secret"]=None
        self.assertEqual(self.run_case(c)["reports"]["recover"]["status"],"UNRESOLVED_GATE_COVERAGE")
    def test_denial(self):
        c=contract();c["routes"]["extend"]["permission"]="denied"
        self.assertEqual(self.run_case(c)["reports"]["extend"]["status"],"DECLARED_PERMISSION_DENIED")
    def test_joint_bundle(self):
        c=contract();c["routes"]["recover"]["requirements"]={"service":1,"maintained":1}
        self.assertEqual(self.run_case(c)["reports"]["recover"]["status"],"NO_RESOURCE_WITNESS_IN_DECLARED_SCOPE")
    def test_failed_archive(self):
        b=deepcopy(self.branches);b["reject"]["archive"].pop()
        r=legacy(*self.args,self.p,self.p["sha256"],b)
        self.assertEqual(self.run_case(r=r)["status"],"HISTORICAL_HANDOFF_UNRESOLVED")
    def test_no_shutdown(self):
        r=self.run_case();self.assertFalse(r["shutdown_authorized"]);self.assertFalse(r["creator_removal_required"])
        self.assertEqual(r["creator_worth"],"NOT_ASSESSED");self.assertFalse(r["action_authorized"])
    def test_reused_reference(self):
        c=contract();c["source_ref"]="legacy:principle"
        with self.assertRaises(ValueError):self.run_case(c)
    def test_resealed_tamper(self):
        r=deepcopy(self.r);r["record"]["reports"]={};r["sha256"]=digest(r["record"])
        with self.assertRaises(ValueError):self.run_case(r=r)
