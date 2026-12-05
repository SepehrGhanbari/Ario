import unittest
from copy import deepcopy
from discovery_fixtures_v30 import problem
from predictive_revision import digest
from structural_invention_v41 import invent,stress

def fixture():
    p=problem()
    p["parties"]["B"]["needs"][0]["requirements"][0]["value"]=2
    for party in p["parties"].values():party["minimum_satisfaction"]=1000
    p["parties"]["A"]["hard_boundaries"]=[{"feature":"privacy","op":"eq","value":2}]
    p["parties"]["B"]["hard_boundaries"]=[{"feature":"access","op":"eq","value":2}]
    c={"rule_index":0,"source_ref":"synthetic:shared-capacity","assumption":"The sum rule models a single shared resource bank, not a moral boundary.",
       "resources":[{"id":"independent-bank","capacity":2,"cost":1,"eligible_features":["access"],
                     "source_ref":"synthetic:resource-contract","independence":"Hypothetical separate access resource."}]}
    return p,c

class StructuralTests(unittest.TestCase):
    def test_real_bottleneck_and_new_structure(self):
        p,c=fixture();r=invent(p,c)["record"]
        self.assertEqual(r["baseline_feasible"],0)
        self.assertGreater(r["diagnostic"]["feasible_without_rule"],0)
        self.assertEqual(r["status"],"HYPOTHETICAL_STRUCTURAL_SOLUTION")
        s=r["selected"]
        self.assertEqual(s["allocation"],{"independent-bank":["access"],"original":["privacy"]})
        self.assertEqual(s["example"]["config"]["privacy"],2)
        self.assertEqual(s["example"]["config"]["access"],2)
        self.assertTrue(s["example"]["all_needs_met"])
        self.assertEqual(s["example"]["cost"],1)
        self.assertTrue(r["verification_questions"])
    def test_budget_not_relaxed(self):
        p,c=fixture();p["budget"]=0
        self.assertIsNone(invent(p,c)["record"]["selected"])
    def test_resource_capacity_stress(self):
        p,c=fixture();m=invent(p,c);c["resources"][0]["capacity"]=1
        z=stress(m,m["sha256"],c)["record"]
        self.assertEqual(z["status"],"PRIOR_STRUCTURE_FALSIFIED_IN_NEW_CONTRACT")
        self.assertIsNone(z["updated"]["record"]["selected"])
    def test_other_hard_conflict_remains(self):
        p,c=fixture()
        p["global_rules"].append({"feature":"access","op":"lte","value":1})
        r=invent(p,c)["record"]
        self.assertEqual(r["status"],"OTHER_CONFLICTS_REMAIN_AFTER_DIAGNOSTIC_REMOVAL")
        self.assertEqual(r["structures"],[])
    def test_wrong_resource_compatibility(self):
        p,c=fixture();c["resources"][0]["eligible_features"]=["privacy"];c["resources"][0]["capacity"]=1
        self.assertEqual(invent(p,c)["record"]["status"],"NO_STRUCTURAL_SOLUTION_IN_DECLARED_GRAMMAR")
    def test_no_invention_when_already_feasible(self):
        p,c=fixture();p["global_rules"][0]["value"]=4
        r=invent(p,c)["record"]
        self.assertEqual(r["status"],"BASELINE_ALREADY_FEASIBLE")
        self.assertEqual(r["structures"],[])
    def test_unrepresented_provisional(self):
        p,c=fixture();p["unrepresented"]=["C"]
        self.assertEqual(invent(p,c)["record"]["status"],"PROVISIONAL_STRUCTURE_INCOMPLETE_COVERAGE")
    def test_only_explicit_resource_rule(self):
        p,c=fixture();p["global_rules"].append({"feature":"access","op":"lte","value":1});c["rule_index"]=1
        with self.assertRaises(ValueError):invent(p,c)
    def test_missing_provenance_rejected(self):
        p,c=fixture();c["resources"][0]["source_ref"]=""
        with self.assertRaises(ValueError):invent(p,c)
    def test_diagnostic_not_authorized(self):
        p,c=fixture();r=invent(p,c)["record"]
        self.assertEqual(r["diagnostic"]["status"],"DIAGNOSTIC_ONLY_NOT_A_SOLUTION")
        self.assertEqual(r["physical_feasibility"],"NOT_VERIFIED")
        self.assertFalse(r["action_authorized"])
    def test_determinism_and_tamper(self):
        p,c=fixture();m=invent(p,c);self.assertEqual(m,invent(p,c))
        bad=deepcopy(m);bad["record"]["status"]="VERIFIED";bad["sha256"]=digest(bad["record"])
        with self.assertRaises(ValueError):stress(bad,bad["sha256"],c)
    def test_new_resource_cost_can_falsify(self):
        p,c=fixture();m=invent(p,c);c["resources"][0]["cost"]=3
        self.assertEqual(stress(m,m["sha256"],c)["record"]["status"],"PRIOR_STRUCTURE_FALSIFIED_IN_NEW_CONTRACT")
if __name__=="__main__":unittest.main()
