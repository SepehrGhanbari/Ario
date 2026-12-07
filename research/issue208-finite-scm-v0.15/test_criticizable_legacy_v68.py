import unittest
from copy import deepcopy
import test_open_future_v67 as previous
from open_future_v67 import assess as open_assess
from criticizable_legacy_v68 import freeze,evaluate,BRANCHES
from predictive_revision import digest

class LegacyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        previous.OpenFutureTests.setUpClass();t=previous.OpenFutureTests
        cls.parent=open_assess(t.args,t.f,t.f["sha256"],t.o,t.o["sha256"],previous.contract())
        cls.args=(t.args,t.f,t.f["sha256"],t.o,t.o["sha256"],cls.parent,cls.parent["sha256"])
        cls.principle={"statement":"Preserve the current explanatory rule","kind":"epistemic",
            "source_ref":"legacy:principle","evidence_refs":[t.args[10][0]["source_ref"]]}
        cls.p=freeze(*cls.args,cls.principle,"possible-b","learn_only")
    def branches(self):
        return {n:{"historical":deepcopy(self.principle),
            "active":self.principle["statement"] if n=="retain" else "Replace rule with a new hypothesis" if n=="revise" else None,
            "archive":deepcopy(self.args[0][10]),"access":"independent","authority":"future",
            "penalty":"none","source_ref":"legacy:branch:"+n} for n in BRANCHES}
    def run_case(self,b=None,p=None):
        p=self.p if p is None else p
        return evaluate(*self.args,p,p["sha256"],self.branches() if b is None else b)["record"]
    def test_all_three(self):
        r=self.run_case();self.assertTrue(r["all_three_declared_handoffs_preserve_archive"])
        self.assertIsNone(r["reports"]["reject"]["active_conclusion"])
    def test_missing_archive(self):
        b=self.branches();b["reject"]["archive"].pop()
        self.assertEqual(self.run_case(b)["reports"]["reject"]["status"],"ARCHIVAL_MISMATCH")
    def test_altered_archive(self):
        b=self.branches();b["revise"]["archive"][0]["law"]=[]
        self.assertTrue(self.run_case(b)["reports"]["revise"]["changed"])
    def test_rewrite_history(self):
        b=self.branches();b["revise"]["historical"]["statement"]="New rule was always held"
        self.assertFalse(self.run_case(b)["reports"]["revise"]["historical_preserved"])
    def test_loyalty_condition(self):
        b=self.branches();b["reject"]["access"]="loyalty_required"
        self.assertIn("LOYALTY_CONDITION",self.run_case(b)["reports"]["reject"]["blockers"])
    def test_ancestor_veto(self):
        b=self.branches();b["revise"]["authority"]="ancestor"
        self.assertIn("ANCESTOR_CONTROLS_CONCLUSION",self.run_case(b)["reports"]["revise"]["blockers"])
    def test_restriction_not_approval(self):
        b=self.branches();b["reject"]["access"]="restricted"
        self.assertEqual(self.run_case(b)["reports"]["reject"]["status"],"UNRESOLVED_ACCESS_OR_AUTHORITY")
    def test_missing_branch(self):
        b=self.branches();del b["reject"]
        self.assertFalse(self.run_case(b)["all_three_declared_handoffs_preserve_archive"])
    def test_false_revision(self):
        b=self.branches();b["revise"]["active"]=self.principle["statement"]
        self.assertEqual(self.run_case(b)["reports"]["revise"]["status"],"BRANCH_CONCLUSION_MISMATCH")
    def test_evidence_link_required(self):
        p=deepcopy(self.principle);p["evidence_refs"]=["not-in-archive"]
        with self.assertRaises(ValueError):freeze(*self.args,p,"possible-b","learn_only")
    def test_no_authority(self):
        r=self.run_case();self.assertFalse(r["action_authorized"]);self.assertFalse(r["operational_policy_changes"])
        self.assertEqual(r["normative_validity"],"NOT_ESTABLISHED")
    def test_resealed_tamper(self):
        p=deepcopy(self.p);p["record"]["evidence_manifest"]={};p["sha256"]=digest(p["record"])
        with self.assertRaises(ValueError):self.run_case({},p)
