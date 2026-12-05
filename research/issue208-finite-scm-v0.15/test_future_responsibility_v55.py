import unittest
from copy import deepcopy
import test_cognition_world_v54 as prior
from future_responsibility_v55 import assess

def contract():
    return {"stocks":{"0":{"archive":1},"1":{"instrument":1}},
            "recipes":[{"id":"read","domain":"history","requires":{"archive":1},"produces":{"history":1},"cost":1,"source_ref":"recipe-read"},
                       {"id":"measure","domain":"science","requires":{"instrument":1},"produces":{"new_measurement":1},"cost":1,"source_ref":"recipe-measure"}],
            "budget":2,"costs":{"defer":0,"learn_only":0,"learn_and_act":1},
            "parties":["researcher","community"],"unrepresented":[],
            "options":[{"id":"history","party":"community","token":"history","protected":True,"minimum_units":1},
                       {"id":"new","party":"researcher","token":"new_measurement","protected":True,"minimum_units":1}],
            "permissions":{a:{"researcher":"allowed","community":"allowed"} for a in ("defer","learn_only","learn_and_act")},
            "source_ref":"future-contract"}

class FutureResponsibilityTests(unittest.TestCase):
    def run_case(self,kind="action",c=None,incomplete=False):
        t=prior.CognitionWorldTests();args,f=t.setup_case()
        obs=[] if incomplete else t.observations(f,prior.world(kind))
        return assess(*args,f,f["sha256"],obs,contract() if c is None else c)["record"]
    def test_action_loses_history_gains_new(self):
        r=self.run_case()["reports"]["action"]
        x=r["contrasts"]["learn_and_act"]["learn_only"]
        self.assertEqual(x["history"],{"lost":"1/2","gained":"0"})
        self.assertEqual(x["new"],{"lost":"0","gained":"1/2"})
    def test_inaction_foregoes_new(self):
        r=self.run_case()["reports"]["action"]
        self.assertEqual(r["contrasts"]["learn_only"]["learn_and_act"]["new"]["lost"],"1/2")
    def test_learning_without_action(self):
        r=self.run_case()["reports"]["action"]["policies"]
        self.assertEqual(r["defer"]["detected"],"0")
        self.assertEqual(r["learn_only"]["detected"],"1/2")
        self.assertEqual(r["defer"]["reach"],r["learn_only"]["reach"])
    def test_natural_change_not_assigned_to_action(self):
        r=self.run_case("natural")["reports"]["natural"]
        self.assertTrue(all(x=={"lost":"0","gained":"0"} for x in r["contrasts"]["learn_and_act"]["learn_only"].values()))
    def test_rival_disagreement_retained(self):
        r=self.run_case(incomplete=True)
        self.assertEqual(len(r["reports"]),3)
        self.assertEqual(r["assessments"]["learn_and_act"]["status"],"UNRESOLVED_COVERAGE")
        risk=next(x for x in r["assessments"]["learn_and_act"]["protected_loss_risks"] if x["alternative"]=="learn_only" and x["option"]=="history")
        self.assertEqual((risk["min"],risk["max"]),("0","1/2"))
    def test_missing_party(self):
        c=contract();c["unrepresented"]=["future_participant"]
        self.assertEqual(self.run_case(c=c)["assessments"]["defer"]["status"],"UNRESOLVED_COVERAGE")
    def test_denial_not_offset(self):
        c=contract();c["permissions"]["learn_and_act"]["community"]="denied"
        self.assertEqual(self.run_case(c=c)["assessments"]["learn_and_act"]["status"],"DECLARED_PERMISSION_DENIED")
    def test_unknown_permission(self):
        c=contract();c["permissions"]["learn_only"]["community"]="unknown"
        self.assertEqual(self.run_case(c=c)["assessments"]["learn_only"]["status"],"UNRESOLVED_COVERAGE")
    def test_budget_cost_can_close_option(self):
        c=contract();c["costs"]["learn_and_act"]=2
        r=self.run_case(c=c)["reports"]["action"]["policies"]
        self.assertEqual(r["learn_and_act"]["reach"]["new"],"0")
    def test_reused_reference(self):
        c=contract();c["source_ref"]="probe:with"
        with self.assertRaises(ValueError):self.run_case(c=c)
    def test_no_permanence_or_authority(self):
        r=self.run_case()
        self.assertEqual(r["permanence"],"NOT_ESTABLISHED")
        self.assertEqual(r["aggregation"],"NONE")
        self.assertFalse(r["action_authorized"])
