import unittest
from copy import deepcopy
import test_cognition_world_v54 as world
from test_future_responsibility_v55 import contract as future_contract
from future_responsibility_v55 import assess as future
from unknown_other_v66 import assess
from predictive_revision import digest

def source():
    c=future_contract();c["unrepresented"]=["unassessed-other"]
    c["recipes"].append({"id":"challenge","domain":"review","requires":{"archive":1},
        "produces":{"challenge":1},"cost":1,"source_ref":"recipe-challenge"})
    c["options"].append({"id":"challenge","party":"community","token":"challenge","protected":True,"minimum_units":1})
    return c
def bridge():
    return {"source_ref":"unknown:contract","subjects":[{"id":"unassessed-other",
        "channel":"unavailable","measurement_permission":"unknown","source_ref":"unknown:subject",
        "routes":{"future_observation":"history","future_expression":"new","future_challenge":"challenge"}}]}
class UnknownOtherTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        t=world.CognitionWorldTests();args,f=t.setup_case()
        cls.args=(*args,f,f["sha256"],t.observations(f,world.world("action")))
        cls.p=future(*cls.args,source())
    def run_case(self,c=None,p=None,args=None):
        p=self.p if p is None else p
        return assess(self.args if args is None else args,p,p["sha256"],bridge() if c is None else c)["record"]
    def test_action_closes_observation(self):
        r=self.run_case()["reports"]["unassessed-other"]["policies"]
        x=r["learn_and_act"]["routes"]["future_observation"]
        self.assertEqual(x["comparisons"]["learn_only"]["lost"],{"min":"1/2","max":"1/2"})
    def test_inaction_can_close_expression(self):
        r=self.run_case()["reports"]["unassessed-other"]["policies"]
        x=r["defer"]["routes"]["future_expression"]
        self.assertEqual(x["comparisons"]["learn_and_act"]["lost"]["max"],"1/2")
    def test_neither_experience_nor_absence_inferred(self):
        r=self.run_case();self.assertEqual(r["subjective_experience"],"NOT_ESTABLISHED")
        self.assertEqual(r["absence_of_experience"],"NOT_ESTABLISHED")
        s=r["reports"]["unassessed-other"];self.assertEqual(s["preferences"],"NOT_INFERRED")
        self.assertFalse(s["measurement_authorized"])
    def test_refusal_preserved(self):
        c=bridge();c["subjects"][0].update(channel="limited_refusal_signal",measurement_permission="declined")
        self.assertEqual(self.run_case(c)["reports"]["unassessed-other"]["measurement_permission"],"declined")
    def test_unmapped_not_zero(self):
        c=bridge();c["subjects"][0]["routes"]["future_challenge"]=None
        x=self.run_case(c)["reports"]["unassessed-other"]["policies"]["defer"]["routes"]["future_challenge"]
        self.assertIsNone(x["reach"]);self.assertEqual(x["status"],"UNMAPPED_ROUTE")
    def test_no_joint_or_action_claim(self):
        r=self.run_case();self.assertIsNone(r["selected_policy"]);self.assertFalse(r["action_authorized"])
        self.assertEqual(r["joint_reachability"],"NOT_ESTABLISHED")
    def test_custodian_permission_not_subject_permission(self):
        c=source();c["permissions"]["learn_only"]["community"]="denied"
        p=future(*self.args,c)
        s=self.run_case(p=p)["reports"]["unassessed-other"]["policies"]["learn_only"]
        self.assertEqual(s["declared_parent_permissions"]["community"],"denied")
        self.assertEqual(s["subject_permission"],"NOT_INFERRED")
    def test_rival_worlds_retained(self):
        args=(*self.args[:-1],[]);p=future(*args,source())
        r=self.run_case(p=p,args=args)
        x=r["reports"]["unassessed-other"]["policies"]["learn_and_act"]["routes"]["future_observation"]
        self.assertEqual(x["comparisons"]["learn_only"]["lost"],{"min":"0","max":"1/2"})
        self.assertTrue(r["missing_world_arms"])
    def test_cannot_replace_unrepresented_subject(self):
        c=bridge();c["subjects"][0]["id"]="community"
        with self.assertRaises(ValueError):self.run_case(c)
    def test_no_inferred_permission(self):
        c=bridge();c["subjects"][0]["measurement_permission"]="allowed"
        with self.assertRaises(ValueError):self.run_case(c)
    def test_unprotected_route_rejected(self):
        c=source();c["options"][0]["protected"]=False;p=future(*self.args,c)
        with self.assertRaises(ValueError):self.run_case(p=p)
    def test_reused_reference_rejected(self):
        c=bridge();c["source_ref"]="future-contract"
        with self.assertRaises(ValueError):self.run_case(c)
    def test_resealed_parent_tamper(self):
        p=deepcopy(self.p);p["record"]["reports"]={};p["sha256"]=digest(p["record"])
        with self.assertRaises(ValueError):self.run_case(p=p)
