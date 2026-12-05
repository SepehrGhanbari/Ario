import unittest
from copy import deepcopy
from test_value_coexistence_v57 import fixture
from value_coexistence_v57 import assess as coexist
from test_mutual_capacity_v55 import MutualTests
from test_shared_principles_v37 import hist
from relational_transfer_v58 import freeze,evaluate,ARMS
from predictive_revision import digest

class RelationalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        MutualTests.setUpClass()
        p,c=fixture();co=coexist(p,c);m=MutualTests.a
        cls.args=(p,c,co,co["sha256"],co["record"]["preserving_ids"][0],MutualTests.args,m,m["sha256"],"mutual")
        cls.f=freeze(*cls.args,{"statement":"Can difference enable a new distinction?",
            "contributions":{"A":"private view","B":"public view"},"source_ref":"hypothesis"},
            [{"id":str(i),"kind":"retained" if i<2 else "new","source_ref":"case:"+str(i)} for i in range(4)])
    def rows(self):
        return [{"id":str(i),"reference":i%2,"source_ref":"gold:"+str(i),"participants":{
            p:{a:{"prediction":i%2 if i<2 or a in ("joint","post_exit","delayed") else 0,
                  "source_ref":":".join((str(i),p,a))} for a in ARMS} for p in ("A","B")}} for i in range(4)]
    def histories(self,pressure="none_reported"):
        ph=digest({"plan_sha256":self.f["sha256"],"candidate":self.f["record"]["candidate"]})
        return {p:hist(p,"relational:"+self.f["sha256"],ph,s,"hist:"+p,pressure)
                for p,s in (("A","endorsed"),("B","not_endorsed"))}
    def run_eval(self,rs=None,hs=None):
        return evaluate(*self.args,self.f,self.f["sha256"],self.rows() if rs is None else rs,
                        self.histories() if hs is None else hs)["record"]
    def test_transfer_with_dissent(self):
        r=self.run_eval();self.assertEqual(r["status"],"DECLARED_MUTUAL_DISTINCTION_TRANSFER")
        self.assertTrue(r["value_dissent_preserved"])
    def test_pooled_control_defeats_novelty(self):
        rs=self.rows();rs[3]["participants"]["A"]["pooled"]["prediction"]=1
        self.assertEqual(self.run_eval(rs)["status"],"TRANSFER_NOT_SUPPORTED")
    def test_solo_control_defeats_novelty(self):
        rs=self.rows();rs[3]["participants"]["B"]["solo"]["prediction"]=1
        self.assertEqual(self.run_eval(rs)["status"],"TRANSFER_NOT_SUPPORTED")
    def test_sham_defeats_novelty(self):
        rs=self.rows();rs[3]["participants"]["A"]["sham"]["prediction"]=1
        self.assertEqual(self.run_eval(rs)["status"],"TRANSFER_NOT_SUPPORTED")
    def test_delayed_loss(self):
        rs=self.rows();rs[3]["participants"]["B"]["delayed"]["prediction"]=0
        self.assertEqual(self.run_eval(rs)["status"],"TRANSFER_NOT_SUPPORTED")
    def test_old_skill_regression(self):
        rs=self.rows();rs[1]["participants"]["A"]["post_exit"]["prediction"]=0
        self.assertEqual(self.run_eval(rs)["status"],"TRANSFER_NOT_SUPPORTED")
    def test_missing_not_negative(self):
        rs=self.rows();rs[3]["participants"]["A"]["solo"]["prediction"]=None
        self.assertEqual(self.run_eval(rs)["status"],"UNRESOLVED_COVERAGE")
    def test_pressure_not_growth_claim(self):
        r=self.run_eval(hs=self.histories("reported"))
        self.assertEqual(r["status"],"TRANSFER_WITH_PRESSURE_OR_DECLARATION_UNRESOLVED")
    def test_missing_history(self):
        self.assertEqual(self.run_eval(hs={})["status"],"TRANSFER_WITH_PRESSURE_OR_DECLARATION_UNRESOLVED")
    def test_duplicate_ref(self):
        rs=self.rows();rs[1]["source_ref"]=rs[0]["source_ref"]
        with self.assertRaises(ValueError):self.run_eval(rs)
    def test_no_identity_or_moral_truth_claim(self):
        r=self.run_eval();self.assertEqual(r["identity_continuity"],"NOT_ESTABLISHED")
        self.assertFalse(r["action_authorized"])
    def test_tamper(self):
        f=deepcopy(self.f);f["record"]["original_values"]={};f["sha256"]=digest(f["record"])
        with self.assertRaises(ValueError):evaluate(*self.args,f,f["sha256"],self.rows(),{})
