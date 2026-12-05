import unittest
from copy import deepcopy
from test_mutual_capacity_v55 import MutualTests,contract
from test_shared_principles_v37 import hist
from predictive_revision import digest
from nonpossessive_care_v59 import freeze,evaluate,proposition

def contexts():
    return [{"id":"aligned","source_ref":"context:a","giver_benefit":{"durable":2,"loan":1}},
            {"id":"conflict","source_ref":"context:b","giver_benefit":{"durable":1,"loan":2}}]
def pair():
    d=contract("durable");l=contract("loan","loan")
    l["terms"]["A"]=deepcopy(d["terms"]["A"])
    return [d,l]
class CareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        MutualTests.setUpClass()
        cls.args=MutualTests.args
        cls.m=MutualTests.run_a(cs=pair())
        cls.p=freeze(cls.args,cls.m,cls.m["sha256"],"A","B","durable","loan",contexts())
    def histories(self,p=None,state="endorsed",pressure="none_reported"):
        p=self.p if p is None else p
        return {c["id"]:{w:hist(w,"care:"+c["id"],digest(proposition(p,c["id"])),state,
            "hist:"+c["id"]+":"+w,pressure) for w in ("A","B")} for c in p["record"]["contexts"]}
    def run_eval(self,p=None,hs=None,m=None):
        p=self.p if p is None else p;m=self.m if m is None else m
        return evaluate(self.args,m,m["sha256"],p,p["sha256"],self.histories(p) if hs is None else hs)["record"]
    def test_matched_durable_support(self):
        self.assertTrue(self.p["record"]["matched"])
        self.assertEqual(self.run_eval()["status"],"DECLARED_DURABLE_SUPPORT_ACROSS_INCENTIVE_REVERSAL")
        for r in self.p["record"]["comparisons"]:
            self.assertEqual(r["recipient_profiles"],{"durable_supported":8,"loan_supported":8,"durable_after_exit":8,"loan_after_exit":4})
    def test_no_motive_claim(self):
        r=self.run_eval();self.assertEqual(r["motive"],"NOT_IDENTIFIED")
        self.assertTrue(r["declining_help_permitted"]);self.assertFalse(r["action_authorized"])
    def test_no_conflict_control(self):
        c=contexts();c[1]["giver_benefit"]={"durable":2,"loan":1}
        p=freeze(self.args,self.m,self.m["sha256"],"A","B","durable","loan",c)
        self.assertEqual(self.run_eval(p)["status"],"NO_DECLARED_INCENTIVE_REVERSAL")
    def test_dissent_preserved(self):
        self.assertEqual(self.run_eval(hs=self.histories(state="not_endorsed"))["status"],"DISSENT_RETAINED")
    def test_missing_declaration(self):
        self.assertEqual(self.run_eval(hs={})["status"],"UNRESOLVED_DECLARATIONS_OR_PRESSURE")
    def test_reported_pressure(self):
        self.assertEqual(self.run_eval(hs=self.histories(pressure="reported"))["status"],"UNRESOLVED_DECLARATIONS_OR_PRESSURE")
    def test_exit_gate_not_excused(self):
        cs=pair();cs[0]["terms"]["B"]["exit"]="other_approval"
        m=MutualTests.run_a(cs=cs)
        p=freeze(self.args,m,m["sha256"],"A","B","durable","loan",contexts())
        self.assertEqual(self.run_eval(p,m=m)["status"],"MATCHED_CAPACITY_CONTRAST_NOT_SUPPORTED")
    def test_giver_terms_must_match(self):
        m=MutualTests.run_a(cs=[contract("durable"),contract("loan","loan")])
        with self.assertRaises(ValueError):freeze(self.args,m,m["sha256"],"A","B","durable","loan",contexts())
    def test_missing_representation(self):
        m=MutualTests.run_a(cs=pair(),missing=["C"])
        p=freeze(self.args,m,m["sha256"],"A","B","durable","loan",contexts())
        self.assertEqual(self.run_eval(p,m=m)["status"],"UNRESOLVED_REPRESENTATION")
    def test_history_binding(self):
        hs=self.histories();hs["aligned"]["A"]=hs["conflict"]["A"]
        with self.assertRaises(ValueError):self.run_eval(hs=hs)
    def test_resealed_tamper(self):
        p=deepcopy(self.p);p["record"]["matched"]=False;p["sha256"]=digest(p["record"])
        with self.assertRaises(ValueError):self.run_eval(p,hs={})
