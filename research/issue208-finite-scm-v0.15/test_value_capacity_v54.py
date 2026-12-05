import unittest
from copy import deepcopy
from test_value_ecosystem_revision_v53 import fixture
from value_ecosystem_revision_v53 import evaluate
from value_capacity_v54 import assess,check_witness
from predictive_revision import digest
POLICIES=[{"id":"F","flip_roles":["freedom"],"source_ref":"synthetic:F"},{"id":"K","flip_roles":["knowledge"],"source_ref":"synthetic:K"},{"id":"G","flip_roles":["growth"],"source_ref":"synthetic:G"}]
class CapacityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m,p,o,f,e=fixture();z=evaluate(m,p,p["sha256"],o,o["sha256"],f,f["sha256"],e)
        cls.args=(m,p,p["sha256"],o,o["sha256"],f,f["sha256"],z,z["sha256"])
        cls.a=cls.run_a()
        cls.cid=z["record"]["survivors"][0]
    @classmethod
    def run_a(cls,initial=None,policies=None,budget=2,floors=None):
        return assess(*cls.args,[[0,0,0],[0,0,0]] if initial is None else initial,POLICIES if policies is None else policies,horizon=6,budget=budget,floors={} if floors is None else floors)
    def report(self,a=None):
        return (self.a if a is None else a)["record"]["reports"][self.cid]
    def test_same_present_different_future(self):
        r=self.report();self.assertEqual(len(r["baseline"]["endpoints"]),1)
        self.assertEqual([len(r["policies"][k]["endpoints"]) for k in ("F","K","G")],[11,7,16])
        self.assertEqual([len(r["policies"][k]["current_profiles"]) for k in ("F","K","G")],[7,4,8])
    def test_novel_profiles_not_given_targets(self):
        r=self.report()
        self.assertEqual([len(r["policies"][k]["new_terminal_profiles"]) for k in ("F","K","G")],[6,3,7])
        self.assertTrue(r["policies"]["G"]["research_questions"])
    def test_recovery_preserves_lag_not_only_current(self):
        for z in self.report()["policies"].values():
            self.assertTrue(z["recoverable_state_time_pairs"])
            w=z["return_witnesses"][0]
            self.assertEqual(w["states"][-1],z["reference_path"][w["return_step"]])
            self.assertTrue(any(x!=z["reference_path"][i] for i,x in enumerate(w["states"])))
    def test_zero_budget_no_gain(self):
        r=self.report(self.run_a(budget=0))
        self.assertTrue(all(not x["new_terminal_profiles"] for x in r["policies"].values()))
    def test_floor_prunes_paths(self):
        r=self.report(self.run_a(initial=[[0,0,0],[1,0,0]],floors={"freedom":1}))
        self.assertGreater(sum(x["pruned_floor_violations"] for x in r["policies"].values()),0)
        for z in r["policies"].values():
            self.assertTrue(all(s[3]==1 for w in z["minimum_cost_witnesses"] for s in w["states"]))
    def test_incompatible_floor_rejected(self):
        with self.assertRaises(ValueError):self.run_a(floors={"freedom":1})
    def test_no_authority_or_value_claim(self):
        r=self.a["record"];self.assertFalse(r["action_authorized"])
        self.assertEqual(r["new_moral_values"],"NOT_ESTABLISHED")
        self.assertNotIn("winner",r)
    def witness(self):
        w=self.report()["policies"]["G"]["minimum_cost_witnesses"][0]
        o={"assessment_sha256":self.a["sha256"],"witness_sha256":digest(w),"source_ref":"synthetic:new-trace","states":deepcopy(w["states"]),"actions":w["actions"]}
        return w,o
    def check(self,w,o,a=None):
        a=self.a if a is None else a
        return check_witness(*self.args,a,a["sha256"],self.cid,"G",w["endpoint"],o)["record"]
    def test_frozen_trace_match_and_counterexample(self):
        w,o=self.witness();self.assertEqual(self.check(w,o)["status"],"DECLARED_TRACE_MATCHES_WITNESS")
        o["states"][-1][-1]^=1
        self.assertEqual(self.check(w,o)["counterexample_steps"],[6])
    def test_reused_ref_and_wrong_binding(self):
        w,o=self.witness();o["source_ref"]=self.args[5]["record"]["used_refs"][0]
        with self.assertRaises(ValueError):self.check(w,o)
        w,o=self.witness();o["witness_sha256"]="0"*64
        with self.assertRaises(ValueError):self.check(w,o)
    def test_rehashed_tamper(self):
        w,o=self.witness();a=deepcopy(self.a);a["record"]["new_moral_values"]="VERIFIED";a["sha256"]=digest(a["record"])
        with self.assertRaises(ValueError):self.check(w,o,a)
    def test_deterministic(self):
        self.assertEqual(self.a,self.run_a())
if __name__=="__main__":unittest.main()
