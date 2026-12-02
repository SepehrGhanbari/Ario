import unittest
from copy import deepcopy
from test_structural_invention_v41 import fixture
from predictive_revision import digest
from capability_invention_v42 import synthesize,qualify

def inputs():
    p,c=fixture()
    n={k:v for k,v in c.items() if k!="resources"}
    k=[{"id":"s","kind":"supply","domain":"distributed systems","interface":"unit-stream","capacity":3,"cost":1,"features":["access"],"source_ref":"synthetic:supply"},
       {"id":"t","kind":"separation","domain":"compartment design","interface":"unit-stream","capacity":3,"cost":1,"features":["access"],"source_ref":"synthetic:separation"}]
    return p,n,k
def model():
    p,n,k=inputs();return synthesize(p,n,k)
def obs(m,**kw):
    c=m["record"]["candidates"][0]
    return {**{"candidate_id":c["id"],"capacity":3,"independent":True,"features":["access"],"cost":2,"source_ref":"synthetic:qualification"},**kw}
class CapabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.m=model()
    def test_gap_inferred_without_known_resource(self):
        r=self.m["record"]
        self.assertEqual(r["known_resources"],[])
        self.assertTrue(any(x["moved_features"]==["access"] and x["minimum_capacity"]==2 and x["maximum_activation_cost"]==2 for x in r["gap_specifications"]))
    def test_cross_domain_composition_replayed(self):
        r=self.m["record"];self.assertEqual(r["status"],"HYPOTHETICAL_CAPABILITY_PROPOSED")
        c=r["candidates"][0];self.assertEqual(c["primitives"],["s","t"])
        self.assertEqual(c["structure"]["example"]["cost"],2)
        self.assertTrue(c["structure"]["example"]["all_needs_met"])
        self.assertEqual(c["new_opportunities"]["new_bank_unused_capacity"],1)
        self.assertEqual(c["new_opportunities"]["original_bank_unused_capacity"],1)
    def test_no_knowledge_still_infers_spec(self):
        p,n,k=inputs();r=synthesize(p,n,[])["record"]
        self.assertTrue(r["gap_specifications"]);self.assertFalse(r["candidates"])
        self.assertEqual(r["status"],"NO_MECHANISM_IN_DECLARED_KNOWLEDGE")
    def test_incompatible_interface(self):
        p,n,k=inputs();k[1]["interface"]="other"
        self.assertFalse(synthesize(p,n,k)["record"]["candidates"])
    def test_same_domain_not_cross_domain(self):
        p,n,k=inputs();k[1]["domain"]=k[0]["domain"]
        self.assertFalse(synthesize(p,n,k)["record"]["candidates"])
    def test_cost_and_capacity_bounds(self):
        for field,val in (("cost",2),("capacity",1)):
            p,n,k=inputs();k[1][field]=val
            self.assertFalse(synthesize(p,n,k)["record"]["candidates"])
    def test_other_conflict_no_gap(self):
        p,n,k=inputs();p["global_rules"].append({"feature":"access","op":"lte","value":1})
        self.assertEqual(synthesize(p,n,k)["record"]["status"],"NO_FULL_NEED_TARGET_AFTER_DIAGNOSTIC")
    def test_known_resource_suffices(self):
        p,n,k=inputs();_,c=fixture()
        self.assertEqual(synthesize(p,n,k,known_resources=c["resources"])["record"]["status"],"KNOWN_RESOURCE_ALREADY_SUFFICIENT")
    def test_baseline_feasible(self):
        p,n,k=inputs();p["global_rules"][0]["value"]=4
        self.assertEqual(synthesize(p,n,k)["record"]["status"],"BASELINE_ALREADY_FEASIBLE")
    def test_qualification_and_falsifiers(self):
        m=self.m;cid=m["record"]["selected_id"]
        self.assertEqual(qualify(m,m["sha256"],cid,obs(m))["record"]["status"],"CONDITIONALLY_SUPPORTED_BY_DECLARED_OBSERVATIONS")
        for kw in ({"independent":False},{"capacity":1},{"features":[]},{"cost":3}):
            self.assertEqual(qualify(m,m["sha256"],cid,obs(m,**kw))["record"]["status"],"ORIGINAL_ALLOCATION_FAILS_DECLARED_QUALIFICATION")
    def test_forged_measurement_and_record_rejected(self):
        m=self.m;cid=m["record"]["selected_id"]
        with self.assertRaises(ValueError):qualify(m,m["sha256"],cid,obs(m,candidate_id="wrong"))
        b=deepcopy(m);b["record"]["engineering_validity"]="VERIFIED";b["sha256"]=digest(b["record"])
        with self.assertRaises(ValueError):qualify(b,b["sha256"],cid,obs(m))
    def test_determinism_and_no_authority(self):
        self.assertEqual(self.m,model())
        self.assertFalse(self.m["record"]["action_authorized"])
        self.assertEqual(self.m["record"]["engineering_validity"],"NOT_ESTABLISHED")
if __name__=="__main__":unittest.main()
