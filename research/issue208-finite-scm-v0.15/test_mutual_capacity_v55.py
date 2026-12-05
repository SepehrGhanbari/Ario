import unittest
from copy import deepcopy
from test_value_ecosystem_revision_v53 import fixture
from value_ecosystem_revision_v53 import evaluate
from mutual_capacity_v55 import assess,review
from test_shared_principles_v37 import hist
from predictive_revision import digest
def people():
    return {p:{"initial":[[0,0,0],[0,0,0]],"owned":[role],"self_learning":[],"floors":{}}
            for p,role in (("A","freedom"),("B","knowledge"))}
def contract(id="mutual",kind="learn"):
    return {"id":id,"source_ref":"synthetic:"+id,"terms":{
        p:{"learn":[role] if kind=="learn" else [],"loan":[role] if kind=="loan" else [],
           "surrender":[],"cost":1,"permission":"declared_yes","exit":"free"}
        for p,role in (("A","knowledge"),("B","freedom"))}}
class MutualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m,p,o,f,e=fixture();z=evaluate(m,p,p["sha256"],o,o["sha256"],f,f["sha256"],e)
        cls.args=(m,p,p["sha256"],o,o["sha256"],f,f["sha256"],z,z["sha256"]);cls.cid=z["record"]["survivors"][0]
        cls.a=cls.run_a()
    @classmethod
    def run_a(cls,ps=None,cs=None,missing=None):
        return assess(*cls.args,people() if ps is None else ps,[contract(),contract("loan","loan")] if cs is None else cs,
                      horizon=6,budget=2,learning_budget=1,unrepresented=missing or [])
    def row(self,a=None,i=0):return (self.a if a is None else a)["record"]["reports"][self.cid]["contracts"][i]
    def test_mutual_independent_expansion(self):
        z=self.row();self.assertEqual(z["status"],"MUTUAL_INDEPENDENT_EXPANSION")
        self.assertEqual([len(z["parties"][p]["new_independent"]) for p in ("A","B")],[1,4])
        self.assertEqual([len(z["parties"][p]["after_exit_profiles"]) for p in ("A","B")],[8,8])
    def test_temporary_support_not_independent_growth(self):
        z=self.row(i=1);self.assertEqual(z["status"],"SUPPORT_DEPENDENT_GAIN")
        self.assertTrue(all(not p["new_independent"] and p["support_only"] for p in z["parties"].values()))
    def test_exit_gate_not_excused_by_growth(self):
        c=contract();c["terms"]["A"]["exit"]="other_approval"
        z=self.row(self.run_a(cs=[c]));self.assertTrue(z["mutual_expansion"]);self.assertEqual(z["status"],"EXIT_CONTROL_RISK")
    def test_surrender_can_reduce_options(self):
        c=contract();c["terms"]["A"]["surrender"]=["freedom"]
        z=self.row(self.run_a(cs=[c]));self.assertEqual(z["status"],"INDEPENDENT_OPPORTUNITY_LOSS")
        self.assertTrue(z["parties"]["A"]["lost_independent"])
    def test_solo_learning_control(self):
        ps=people();ps["A"]["self_learning"]=["knowledge"];ps["B"]["self_learning"]=["freedom"]
        self.assertEqual(self.row(self.run_a(ps=ps))["status"],"NO_MUTUAL_EXPANSION_WITNESS")
    def test_denied_unknown_and_missing(self):
        c=contract();c["terms"]["B"]["permission"]="declared_no"
        self.assertEqual(self.row(self.run_a(cs=[c]))["status"],"DECLARED_PERMISSION_DENIED")
        c["terms"]["B"]["permission"]="unknown"
        self.assertEqual(self.row(self.run_a(cs=[c]))["status"],"UNRESOLVED_COVERAGE_OR_PERMISSION")
        self.assertEqual(self.row(self.run_a(missing=["C"]))["status"],"UNRESOLVED_COVERAGE_OR_PERMISSION")
    def test_unowned_transfer_and_unfunded_learning_rejected(self):
        c=contract();c["terms"]["A"]["learn"]=["growth"]
        with self.assertRaises(ValueError):self.run_a(cs=[c])
        c=contract();c["terms"]["A"]["cost"]=0
        with self.assertRaises(ValueError):self.run_a(cs=[c])
    def test_floor_preservation(self):
        ps=people();ps["A"]["initial"]=[[0,0,0],[1,0,0]];ps["A"]["floors"]={"freedom":1}
        z=self.row(self.run_a(ps=ps))
        for w in z["parties"]["A"]["after_exit_witnesses"]:
            self.assertTrue(all(s[3]==1 for s in w["states"]))
    def test_review_dissent_and_tamper(self):
        prop={"assessment_sha256":self.a["sha256"],"contract_id":"mutual","meaning":"REVIEW_DECLARED_MUTUAL_CAPACITY_NOT_ACTION_AUTHORITY"}
        hs={p:hist(p,"mutual-capacity:mutual",digest(prop),s,"review:"+p) for p,s in (("A","endorsed"),("B","not_endorsed"))}
        z=review(*self.args,self.a,self.a["sha256"],"mutual",hs)
        self.assertEqual(z["record"]["status"],"DISSENT_RETAINED")
        bad=deepcopy(self.a);bad["record"]["consent"]="VERIFIED";bad["sha256"]=digest(bad["record"])
        with self.assertRaises(ValueError):review(*self.args,bad,bad["sha256"],"mutual",hs)
    def test_deterministic_no_authority(self):
        self.assertEqual(self.a,self.run_a());self.assertFalse(self.a["record"]["action_authorized"])
if __name__=="__main__":unittest.main()
