import unittest
from copy import deepcopy
import test_unknown_other_v66 as previous
from unknown_other_v66 import assess as prior
from open_future_v67 import assess,ROUTES
from predictive_revision import digest

def contract():
    def r(g,q,n):
        return {"authority":"successor","veto":"none","penalty":"none",
            "requirements":{("archive" if g=="0" else "instrument"):1},"cost":1,
            "source_ref":"open:"+g+":"+q+":"+n}
    ps=["possible-a","possible-b"]
    c={"source_ref":"open:contract","possibilities":ps,"unmodeled":["other unknown forms"],
       "regimes":{g:{q:{n:r(g,q,n) for n in ROUTES} for q in ps} for g in ("0","1")}}
    c["regimes"]["1"]["possible-a"]["diverge"]["veto"]="ancestor"
    c["regimes"]["1"]["possible-a"]["decline"]["authority"]="ancestor"
    return c
class OpenFutureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        previous.UnknownOtherTests.setUpClass()
        cls.args=previous.UnknownOtherTests.args;cls.f=previous.UnknownOtherTests.p
        cls.o=prior(cls.args,cls.f,cls.f["sha256"],previous.bridge())
    def run_case(self,c=None,o=None):
        o=self.o if o is None else o
        return assess(self.args,self.f,self.f["sha256"],o,o["sha256"],contract() if c is None else c)["record"]
    def test_resource_not_independent_formation(self):
        z=self.run_case()["regime_reports"]["learn_and_act"]["1"]["possible-a"]
        self.assertIsNotNone(z["diverge"]["resource_witness"])
        self.assertIn("ANCESTOR_VETO",z["diverge"]["blockers"])
        self.assertEqual(z["form"]["status"],"ROUTE_AVAILABLE_IN_CONTRACT")
    def test_decline_route_preserved(self):
        z=self.run_case()["regime_reports"]["learn_and_act"]["1"]["possible-a"]["decline"]
        self.assertIn("ANCESTOR_CONTROLS_DECISION",z["blockers"])
    def test_different_possibilities_not_aggregated(self):
        z=self.run_case()["model_reports"]["action"]["learn_and_act"]["all_routes_individually_open"]
        self.assertEqual(z["possible-a"],"0");self.assertEqual(z["possible-b"],"1")
    def test_learning_only(self):
        z=self.run_case()["model_reports"]["action"]["learn_only"]["all_routes_individually_open"]
        self.assertEqual(z["possible-a"],"1/2");self.assertEqual(z["possible-b"],"1")
    def test_unknown_not_open(self):
        c=contract();c["regimes"]["0"]["possible-b"]["revise"]["authority"]="unknown"
        z=self.run_case(c)["regime_reports"]["learn_only"]["0"]["possible-b"]["revise"]
        self.assertEqual(z["status"],"UNRESOLVED")
    def test_penalty(self):
        c=contract();c["regimes"]["0"]["possible-b"]["decline"]["penalty"]="reported"
        z=self.run_case(c)["regime_reports"]["defer"]["0"]["possible-b"]["decline"]
        self.assertIn("REPORTED_PENALTY",z["blockers"])
    def test_missing_route(self):
        c=contract();del c["regimes"]["0"]["possible-a"]["decline"]
        with self.assertRaises(ValueError):self.run_case(c)
    def test_no_existing_subject_as_possibility(self):
        c=contract();c["possibilities"][0]="unassessed-other"
        with self.assertRaises(ValueError):self.run_case(c)
    def test_unknown_forms_not_erased(self):
        r=self.run_case();self.assertEqual(r["contract"]["unmodeled"],["other unknown forms"])
        self.assertEqual(r["unrepresented"],["unassessed-other"])
    def test_reused_reference(self):
        c=contract();c["source_ref"]="future-contract"
        with self.assertRaises(ValueError):self.run_case(c)
    def test_no_creation_or_identity_claim(self):
        r=self.run_case();self.assertFalse(r["creation_required"]);self.assertIsNone(r["selected_policy"])
        self.assertEqual(r["formation_probability"],"NOT_ESTIMATED");self.assertFalse(r["action_authorized"])
    def test_tamper(self):
        o=deepcopy(self.o);o["record"]["unrepresented"]=[];o["sha256"]=digest(o["record"])
        with self.assertRaises(ValueError):self.run_case(o=o)
