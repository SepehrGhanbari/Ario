import unittest
from copy import deepcopy
from test_opportunity_closure_v43 import run,find
from opportunity_value_v47 import assess,revise,AXES,BASE
from predictive_revision import digest

PARTIES=["researcher","participant"]
def interval(n):return {"low":n,"high":n,"source_ref":"synthetic:impact"}
def scenarios(m):
    options={}
    for x in m["record"]["opportunities"]:
        name=x["output"];effects={p:{a:interval(0) for a in AXES} for p in PARTIES}
        if name=="sample":
            effects["researcher"]["efficiency"]=interval(9)
            effects["participant"]["freedom"]=interval(-3)
        elif name=="comparison":
            effects["researcher"]["knowledge"]=interval(3)
        elif name=="replication":
            for p in PARTIES:
                for a in AXES:effects[p][a]=interval(4)
        options[x["id"]]={"permission":"allowed","original_service":"preserved","effects":effects}
    return [{"id":"nominal","source_ref":"synthetic:scenario","budget":4,
             "floors":{"researcher":{},"participant":{"freedom":0}},"options":options}]
def call(m,s=None,missing=None):
    return assess(m,m["sha256"],PARTIES,scenarios(m) if s is None else s,unrepresented=missing or [])
def row(r,id):return next(x for x in r["record"]["rows"] if x["id"]==id)

class ValueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.m=run();cls.a=call(cls.m)
    def id(self,name):return find(self.m,name)["id"]
    def test_value_not_efficiency_alone(self):
        r=self.a["record"]
        self.assertEqual(r["conditional_value_leader"],self.id("replication"))
        self.assertEqual(r["status"],"CONDITIONAL_VALUE_LEADER")
        self.assertEqual(row(self.a,self.id("sample"))["status"],"DECLARED_CONSTRAINT_VIOLATION")
        self.assertIn(BASE,r["cost_aware_frontier"])
        self.assertIn(self.id("replication"),r["cost_aware_frontier"])
    def test_preserves_each_dimension_and_party(self):
        r=row(self.a,self.id("replication"))
        self.assertEqual(set(r["scenario_effects"][0]["effects"]),set(PARTIES))
        self.assertEqual(set(r["scenario_effects"][0]["effects"]["participant"]),set(AXES))
        self.assertTrue(row(self.a,BASE)["alternative_tradeoffs"])
    def test_unknown_is_not_zero(self):
        s=scenarios(self.m);s[0]["options"][self.id("comparison")]["effects"]["participant"]["growth"]=None
        a=call(self.m,s)
        self.assertEqual(a["record"]["status"],"UNRESOLVED_OPTIONS_REMAIN")
        self.assertIsNone(a["record"]["conditional_value_leader"])
    def test_possible_floor_violation_blocks_leader(self):
        s=scenarios(self.m);s[0]["options"][self.id("replication")]["effects"]["participant"]["freedom"]={"low":-1,"high":4,"source_ref":"synthetic:uncertainty"}
        a=call(self.m,s)
        self.assertEqual(row(a,self.id("replication"))["status"],"UNRESOLVED_IMPACT_OR_CONSTRAINT")
        self.assertIsNone(a["record"]["conditional_value_leader"])
    def test_incomparable_values_not_collapsed(self):
        s=scenarios(self.m);s[0]["options"][self.id("comparison")]["effects"]["researcher"]["knowledge"]=interval(8)
        a=call(self.m,s)["record"]
        self.assertEqual(set(a["value_frontier"]),{self.id("comparison"),self.id("replication")})
        self.assertIsNone(a["conditional_value_leader"])
    def test_second_scenario_can_falsify_preference(self):
        s=scenarios(self.m);t=deepcopy(s[0]);t["id"]="changed"
        t["options"][self.id("replication")]["original_service"]="lost";s.append(t)
        z=revise(self.m,self.m["sha256"],self.a,self.a["sha256"],s,evidence_ref="synthetic:service-loss")["record"]
        self.assertEqual(z["status"],"LEADER_REVISED")
        self.assertEqual(z["new_leader"],self.id("comparison"))
        self.assertEqual(z["prior_under_new_evidence"]["status"],"DECLARED_CONSTRAINT_VIOLATION")
    def test_budget_and_permission_not_overridden(self):
        s=scenarios(self.m);s[0]["budget"]=3
        s[0]["options"][self.id("comparison")]["permission"]="denied"
        a=call(self.m,s)
        self.assertNotIn(self.id("replication"),a["record"]["value_frontier"])
        self.assertNotIn(self.id("comparison"),a["record"]["value_frontier"])
    def test_no_action_when_all_new_uses_harmful(self):
        s=scenarios(self.m)
        for o in s[0]["options"].values():
            for p in PARTIES:
                for axis in AXES:o["effects"][p][axis]=interval(-1)
        a=call(self.m,s)["record"]
        self.assertEqual(a["conditional_value_leader"],BASE)
    def test_missing_participant_prevents_leader(self):
        a=call(self.m,missing=["community"])["record"]
        self.assertEqual(a["status"],"INCOMPLETE_REPRESENTATION")
        self.assertIsNone(a["conditional_value_leader"])
    def test_interval_overlap_retains_rivals(self):
        s=scenarios(self.m)
        s[0]["options"][self.id("comparison")]["effects"]["researcher"]["knowledge"]={"low":2,"high":6,"source_ref":"synthetic:uncertainty"}
        a=call(self.m,s)["record"]
        self.assertIsNone(a["conditional_value_leader"])
    def test_incomplete_axes_and_unknown_option_rejected(self):
        s=scenarios(self.m);del s[0]["options"][self.id("comparison")]["effects"]["participant"]["growth"]
        with self.assertRaises(ValueError):call(self.m,s)
        s=scenarios(self.m);del s[0]["options"][self.id("comparison")]
        with self.assertRaises(ValueError):call(self.m,s)
    def test_rehashed_prior_tamper_rejected(self):
        a=deepcopy(self.a);a["record"]["conditional_value_leader"]=BASE;a["sha256"]=digest(a["record"])
        with self.assertRaises(ValueError):revise(self.m,self.m["sha256"],a,a["sha256"],scenarios(self.m),evidence_ref="synthetic:revision")
    def test_determinism_no_action_or_consent(self):
        self.assertEqual(self.a,call(self.m))
        self.assertFalse(self.a["record"]["action_authorized"])
        self.assertEqual(self.a["record"]["consent"],"NOT_AUTHENTICATED")
if __name__=="__main__":unittest.main()
