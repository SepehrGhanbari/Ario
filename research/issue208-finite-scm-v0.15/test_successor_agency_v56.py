import unittest
from copy import deepcopy
import test_cognition_world_v54 as world
import test_future_responsibility_v55 as future
from future_responsibility_v55 import assess as old_assess
from successor_agency_v56 import assess,ROUTES,route

def contract():
    def r(g,n):
        return {"authority":"successor","veto":"none","penalty":"none",
                "requirements":{("archive" if g=="0" else "instrument"):1},"cost":1,"source_ref":g+n}
    c={"source_ref":"successor-contract","successors":["next"],"unrepresented":[],
       "regimes":{g:{"next":{n:r(g,n) for n in ROUTES}} for g in ("0","1")}}
    c["regimes"]["1"]["next"]["revise"]["authority"]="ancestor"
    c["regimes"]["1"]["next"]["reject"]["veto"]="ancestor"
    return c

class SuccessorTests(unittest.TestCase):
    def run_case(self,c=None,kind="action",incomplete=False,old_contract=None):
        t=world.CognitionWorldTests();args,f=t.setup_case()
        obs=[] if incomplete else t.observations(f,world.world(kind))
        old=old_assess(*args,f,f["sha256"],obs,future.contract() if old_contract is None else old_contract)
        return assess(*args,f,f["sha256"],obs,old,old["sha256"],contract() if c is None else c)["record"]
    def test_more_current_gain_not_more_agency(self):
        r=self.run_case()["model_reports"]["action"]
        self.assertEqual(r["learn_and_act"]["current_discovery"],"1/2")
        self.assertEqual(r["learn_and_act"]["all_alternatives_individually_available"]["next"],"0")
        self.assertEqual(r["learn_only"]["all_alternatives_individually_available"]["next"],"1/2")
    def test_ancestor_veto_not_resource_failure(self):
        r=self.run_case()["regime_reports"]["learn_and_act"]["1"]["next"]["reject"]
        self.assertIsNotNone(r["resource_witness"])
        self.assertIn("ANCESTOR_VETO",r["blockers"])
    def test_joint_prerequisites_not_individual_maxima(self):
        rs=[{"id":"x","requires":{"stock":1},"produces":{"x":1},"cost":0},
            {"id":"y","requires":{"stock":1},"produces":{"y":1},"cost":0}]
        r={"authority":"successor","veto":"none","penalty":"none","requirements":{"x":1,"y":1},"cost":0}
        self.assertEqual(route({"stock":1},rs,0,r)["status"],"CONSTRAINED_IN_CONTRACT")
        self.assertEqual(route({"stock":2},rs,0,r)["status"],"ROUTE_AVAILABLE_IN_CONTRACT")
    def test_unknown_authority_not_consent(self):
        c=contract();c["regimes"]["0"]["next"]["challenge"]["authority"]="unknown"
        self.assertEqual(self.run_case(c)["assessments"]["learn_only"]["status"],"UNRESOLVED_COVERAGE")
    def test_penalty_preserved(self):
        c=contract();c["regimes"]["0"]["next"]["reject"]["penalty"]="reported"
        r=self.run_case(c)["regime_reports"]["learn_only"]["0"]["next"]["reject"]
        self.assertIn("REPORTED_PENALTY",r["blockers"])
    def test_future_party_missing(self):
        c=contract();c["unrepresented"]=["unknown future party"]
        self.assertEqual(self.run_case(c)["assessments"]["learn_only"]["status"],"UNRESOLVED_COVERAGE")
    def test_model_uncertainty(self):
        r=self.run_case(incomplete=True)
        self.assertEqual(len(r["model_reports"]),3)
        self.assertEqual(r["assessments"]["learn_and_act"]["status"],"UNRESOLVED_COVERAGE")
    def test_missing_route_rejected(self):
        c=contract();del c["regimes"]["0"]["next"]["amend_procedure"]
        with self.assertRaises(ValueError):self.run_case(c)
    def test_parent_denial_preserved(self):
        c=future.contract();c["permissions"]["learn_and_act"]["community"]="denied"
        self.assertEqual(self.run_case(old_contract=c)["assessments"]["learn_and_act"]["status"],"PARENT_PERMISSION_DENIED")
    def test_reused_source_rejected(self):
        c=contract();c["source_ref"]="probe:with"
        with self.assertRaises(ValueError):self.run_case(c)
    def test_no_authorization(self):
        r=self.run_case()
        self.assertFalse(r["action_authorized"])
        self.assertEqual(r["future_values"],"NOT_INFERRED")
        self.assertEqual(r["aggregation"],"NONE")
