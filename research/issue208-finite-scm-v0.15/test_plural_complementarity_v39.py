import unittest
from copy import deepcopy
from discovery_fixtures_v30 import problem,responses_for
from collective_discovery_v30 import discover
from predictive_revision import digest
from test_shared_principles_v37 import hist
from plural_complementarity_v39 import analyze,review

def fixture(p=None):
    a=discover(problem() if p is None else p)
    return a,responses_for(a)
def result(p=None):
    a,rs=fixture(p);return analyze(a,a["sha256"],rs)
def approvals(a,oid,states=("endorsed","endorsed")):
    ph=digest({"analysis_sha256":a["sha256"],"option_id":oid,"scope":"DECLARED_OPTION_NOT_SHARED_VALUE"})
    return {p:hist(p,"plural-option:"+oid,ph,s,"plural:"+p) for p,s in zip(("A","B"),states) if s is not None}

class PluralTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a,cls.rs=fixture();cls.m=analyze(cls.a,cls.a["sha256"],cls.rs)
    def test_both_contributions_enable_feasibility(self):
        r=self.m["record"]
        self.assertEqual(r["status"],"COMPLEMENTARITY_WITHIN_DECLARED_SCOPE")
        self.assertEqual(r["candidate_count"],324)
        self.assertEqual(r["controls"]["common_only_feasible"],0)
        self.assertEqual(r["controls"]["single_source_feasible"],{"A":0,"B":0})
        self.assertGreater(r["feasible_count"],0)
        c=r["certificates"][0]
        self.assertEqual(c["kind"],"FEASIBILITY_COMPLEMENTARITY")
        self.assertEqual(c["contributors"],["A","B"])
        self.assertEqual(c["option"]["selected_capabilities"],["extended-window","secure-channel"])
        self.assertEqual(c["option"]["cost"],2)
        self.assertEqual(c["option"]["satisfaction"],{"A":1000,"B":1000})
        self.assertTrue(all(not x["no_worse_substitute_ids"] for x in c["ablation"]))
    def test_preserve_need_identity_and_provenance(self):
        c=self.m["record"]["certificates"][0]
        self.assertIn("a-collaboration",c["option"]["satisfied_needs"]["A"])
        self.assertIn("b-extended-access",c["option"]["satisfied_needs"]["B"])
        self.assertEqual({x["party"] for x in c["capability_need_routes"]},{"A","B"})
        self.assertEqual(self.m["record"]["controls"]["needs_boundaries_costs"],"IDENTICAL_IN_ALL_CONTROLS")
    def test_feasible_single_source_can_still_have_frontier_gain(self):
        p=problem()
        for x in p["parties"].values():x["minimum_satisfaction"]=700
        r=result(p)["record"]
        self.assertGreater(r["controls"]["common_only_feasible"],0)
        self.assertTrue(all(v>0 for v in r["controls"]["single_source_feasible"].values()))
        self.assertTrue(any(c["kind"]=="NEED_COST_FRONTIER_COMPLEMENTARITY" for c in r["certificates"]))
    def test_redundant_diversity_not_certified(self):
        a,rs=fixture()
        for response in rs:
            response["new_needs"]=[]
            cap=response["capability_proposals"][0]
            cap["need_routes"]=[cap["need_routes"][0]]
            if response["party"]=="B":cap["need_routes"][0]["need_id"]="b-access"
        r=analyze(a,a["sha256"],rs)["record"]
        self.assertGreater(r["feasible_count"],0)
        self.assertEqual(r["certificates"],[])
        self.assertEqual(r["status"],"NO_COMPLEMENTARITY_WITNESS")
    def test_single_contribution_is_not_diversity(self):
        r=analyze(self.a,self.a["sha256"],[self.rs[0]])["record"]
        self.assertFalse(r["certificates"])
    def test_budget_not_overridden(self):
        p=problem();p["budget"]=1
        r=result(p)["record"]
        self.assertEqual(r["feasible_count"],0)
        self.assertFalse(r["certificates"])
    def test_hard_boundary_not_overridden(self):
        p=problem();p["parties"]["A"]["hard_boundaries"]=[{"feature":"privacy","op":"eq","value":2}]
        r=result(p)["record"]
        self.assertEqual(r["feasible_count"],0)
        self.assertFalse(r["certificates"])
    def test_missing_coverage_provisional(self):
        p=problem();p["unrepresented"]=["C"]
        r=result(p)["record"]
        self.assertEqual(r["status"],"PROVISIONAL_COMPLEMENTARITY_INCOMPLETE_COVERAGE")
        self.assertFalse(r["action_authorized"])
    def test_review_allows_different_values_and_dissent(self):
        oid=self.m["record"]["suggested_option"]
        a=review(self.a,self.a["sha256"],self.m,self.m["sha256"],oid,approvals(self.m,oid))["record"]
        self.assertEqual(a["status"],"DECLARED_OPTION_ENDORSEMENT_WITHIN_SCOPE")
        self.assertFalse(a["shared_values_required"])
        b=review(self.a,self.a["sha256"],self.m,self.m["sha256"],oid,approvals(self.m,oid,("endorsed","not_endorsed")))["record"]
        self.assertEqual(b["status"],"DISSENT_RETAINED")
        c=review(self.a,self.a["sha256"],self.m,self.m["sha256"],oid,approvals(self.m,oid,("endorsed",None)))["record"]
        self.assertEqual(c["status"],"OPTION_REVIEW_UNRESOLVED")
    def test_review_replays_and_rejects_rehashed_tamper(self):
        oid=self.m["record"]["suggested_option"];bad=deepcopy(self.m)
        bad["record"]["controls"]["common_only_feasible"]=42;bad["sha256"]=digest(bad["record"])
        with self.assertRaises(ValueError):review(self.a,self.a["sha256"],bad,bad["sha256"],oid,{})
    def test_no_actual_causal_or_consent_claim(self):
        r=self.m["record"]
        self.assertEqual(r["normative_diversity_causality"],"NOT_IDENTIFIED")
        self.assertEqual(r["agreement_or_consent"],"NOT_AUTHENTICATED")
        self.assertFalse(r["action_authorized"])
        self.assertEqual(self.m,analyze(self.a,self.a["sha256"],self.rs))
if __name__=="__main__":unittest.main()
