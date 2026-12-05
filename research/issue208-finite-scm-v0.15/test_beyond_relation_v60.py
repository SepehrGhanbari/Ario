import unittest
from copy import deepcopy
from test_opportunity_closure_v43 import run,find,observations,recipe
from beyond_relation_v60 import assess,GATES

def fixture():
    return {"source_ref":"release:contract","inventory":{},"units":1,"budget":2,
        "recipes":[recipe("adapt","education",{"replication":1},{"adapted":1}),
                   recipe("teach","future education",{"adapted":1},{"lesson":1})],
        "gates":{k:{g:False for g in GATES} for k in ("adapt","teach")},
        "cohorts":[{"id":"future-learners","output":"lesson","minimum_units":1,
            "access":"allowed","refusal":"free","source_ref":"cohort:future"}],
        "unrepresented":[],"release_permission":"allowed"}
class BeyondRelationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=run();cls.op=find(cls.m,"replication")
        cls.t=observations(cls.m,cls.op)
    def run_case(self,c=None,t=None):
        return assess(self.m,self.m["sha256"],self.op["id"],self.t if t is None else t,
                      fixture() if c is None else c)["record"]
    def test_independent_contribution(self):
        r=self.run_case();self.assertEqual(r["status"],"CONDITIONAL_BEYOND_RELATION_WITNESS")
        x=r["rows"][0];self.assertEqual(x["independent_increment"],1)
        self.assertEqual(x["readouts"]["independent"]["trace"],["adapt","teach"])
        self.assertEqual(x["readouts"]["independent_without_contribution"]["units"],0)
    def test_all_four_dependency_controls(self):
        for g in GATES:
            c=fixture();c["gates"]["teach"][g]=True
            r=self.run_case(c);self.assertEqual(r["rows"][0]["status"],"DEPENDENCY_LIMITED_IN_DECLARED_SEARCH")
            self.assertEqual(r["rows"][0]["readouts"]["full"]["units"],1)
    def test_existing_stock_defeats_increment(self):
        c=fixture();c["inventory"]={"replication":1}
        self.assertEqual(self.run_case(c)["status"],"NO_INDEPENDENT_CONTRIBUTION_WITNESS")
    def test_unknown_gate(self):
        c=fixture();c["gates"]["teach"]["reciprocity"]=None
        self.assertEqual(self.run_case(c)["status"],"UNRESOLVED_COVERAGE")
    def test_refusal_constraint(self):
        c=fixture();c["cohorts"][0]["refusal"]="restricted"
        self.assertEqual(self.run_case(c)["rows"][0]["status"],"DECLARED_ACCESS_OR_REFUSAL_CONSTRAINT")
    def test_missing_future_people(self):
        c=fixture();c["unrepresented"]=["other future participants"]
        self.assertEqual(self.run_case(c)["status"],"UNRESOLVED_COVERAGE")
    def test_release_denial(self):
        c=fixture();c["release_permission"]="denied"
        self.assertEqual(self.run_case(c)["status"],"DECLARED_RELEASE_DENIED")
    def test_budget(self):
        c=fixture();c["budget"]=1
        self.assertEqual(self.run_case(c)["status"],"NO_INDEPENDENT_CONTRIBUTION_WITNESS")
    def test_no_minted_units(self):
        c=fixture();c["units"]=2
        with self.assertRaises(ValueError):self.run_case(c)
    def test_source_failure(self):
        t=deepcopy(self.t);t["independence_preserved"]=False
        with self.assertRaises(ValueError):self.run_case(t=t)
    def test_reused_source(self):
        c=fixture();c["source_ref"]=self.t["source_ref"]
        with self.assertRaises(ValueError):self.run_case(c)
    def test_no_consent_or_motive_claim(self):
        r=self.run_case();self.assertEqual(r["recipient_consent"],"NOT_INFERRED")
        self.assertEqual(r["motive"],"NOT_IDENTIFIED");self.assertFalse(r["action_authorized"])
