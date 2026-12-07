import unittest
from copy import deepcopy
import test_independent_legacy_v69 as previous
from independent_legacy_v69 import assess as prior,GATES
from shared_future_v70 import assess
from predictive_revision import digest

def contract():
    ps=["A","B"]
    return {"source_ref":"shared:contract","parties":ps,
        "offers":{q:{"stock":{"input-"+q:1},"release":"allowed","attribution":"named","source_ref":"shared:offer:"+q} for q in ps},
        "procedures":{q:{"project_access":"allowed","exit":"free","dissent":"free","personal_authority":"self","source_ref":"shared:procedure:"+q} for q in ps},
        "recipes":[{"id":"combine","domain":"research","requires":{"manual":1,"input-A":1,"input-B":1},"produces":{"joint-result":1},"cost":1,"source_ref":"shared:recipe"}],
        "gates":{"combine":{g:False for g in GATES}},
        "outputs":[{"token":"joint-result","minimum":1,"source_ref":"shared:output"}],"unrepresented":[]}
class SharedFutureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        previous.IndependentLegacyTests.setUpClass();t=previous.IndependentLegacyTests
        cls.args=(t.args,t.p,t.p["sha256"],t.r,t.r["sha256"])
        cls.p=prior(*cls.args,"reject",previous.contract())
    def run_case(self,c=None,p=None):
        p=self.p if p is None else p
        return assess(*self.args,p,p["sha256"],contract() if c is None else c)["record"]
    def test_joint_increment(self):
        r=self.run_case();z=r["rows"][0]
        self.assertEqual(z["status"],"CONDITIONAL_COMPLEMENTARITY");self.assertEqual(z["necessary_contributors"],["A","B"])
        self.assertEqual(z["full"]["units"],1);self.assertEqual(z["baseline"]["units"],0)
        self.assertEqual(r["status"],"UNRESOLVED_COVERAGE")
    def test_declined_offer_excluded(self):
        c=contract();c["offers"]["B"]["release"]="denied";r=self.run_case(c)
        self.assertEqual(r["excluded_offers"],["B"]);self.assertEqual(r["rows"][0]["full"]["units"],0)
    def test_unknown_offer(self):
        c=contract();c["offers"]["B"]["release"]="unknown";r=self.run_case(c)
        self.assertEqual(r["excluded_offers"],["B"]);self.assertEqual(r["status"],"UNRESOLVED_COVERAGE")
    def test_credit_not_control(self):
        c=contract();c["offers"]["A"]["attribution"]="anonymous";r=self.run_case(c)
        self.assertEqual(r["rows"][0]["status"],"CONDITIONAL_COMPLEMENTARITY")
        self.assertFalse(r["contribution_implies_personal_authority"])
    def test_personal_control_blocks_procedure(self):
        c=contract();c["procedures"]["B"]["personal_authority"]="other"
        self.assertEqual(self.run_case(c)["status"],"DECLARED_PROCEDURAL_CONSTRAINT")
    def test_exit_constraint(self):
        c=contract();c["procedures"]["B"]["exit"]="restricted"
        self.assertIn("exit",self.run_case(c)["procedures"]["B"]["blockers"])
    def test_dissent_unknown(self):
        c=contract();c["procedures"]["A"]["dissent"]="unknown"
        self.assertEqual(self.run_case(c)["procedures"]["A"]["status"],"UNRESOLVED")
    def test_creator_gate_excluded(self):
        c=contract();c["gates"]["combine"]["creator_approval"]=True
        self.assertEqual(self.run_case(c)["rows"][0]["full"]["units"],0)
    def test_solo_substitute(self):
        c=contract();c["recipes"][0]["requires"].pop("input-B")
        self.assertEqual(self.run_case(c)["rows"][0]["status"],"NO_COMPLEMENTARITY_WITNESS")
    def test_overlapping_stock_rejected(self):
        c=contract();c["offers"]["B"]["stock"]={"input-A":1}
        with self.assertRaises(ValueError):self.run_case(c)
    def test_no_action_or_property_claim(self):
        r=self.run_case();self.assertFalse(r["action_authorized"]);self.assertEqual(r["property_rights"],"NOT_DETERMINED")
    def test_resealed_parent_tamper(self):
        p=deepcopy(self.p);p["record"]["reports"]={};p["sha256"]=digest(p["record"])
        with self.assertRaises(ValueError):self.run_case(p=p)
