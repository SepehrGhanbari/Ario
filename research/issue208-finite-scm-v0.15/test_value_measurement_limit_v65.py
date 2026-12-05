import unittest
from copy import deepcopy
from test_value_method_v64 import ValueMethodTests
from value_method_v64 import freeze as method_freeze,evaluate as method_evaluate
from test_shared_principles_v37 import hist
from predictive_revision import digest
from value_measurement_limit_v65 import freeze,evaluate,proposition,ARMS

def contract():
    return {"source_ref":"limit:contract","metric":"declared utility score",
        "profiles":[{"id":"a","description":"private optional contemplation","score":2,"source_ref":"limit:a"},
                    {"id":"b","description":"public scored contemplation","score":2,"source_ref":"limit:b"},
                    {"id":"c","description":"another optional activity","score":3,"source_ref":"limit:c"}],
        "permission":{w:{"state":"allowed","source_ref":"limit:permission:"+w} for w in ("A","B")},
        "unrepresented":[]}
def rule(x,a):
    return int(x=="a" and a!="metric_exposed")
class MeasurementLimitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ValueMethodTests.setUpClass();t=ValueMethodTests();p=t.p
        f=method_freeze(*t.args,p,p["sha256"],t.histories(True))
        cls.args=(*t.args,p,p["sha256"],f,f["sha256"])
        cls.r=method_evaluate(*cls.args,t.histories(False))
        cls.p=freeze(cls.args,cls.r,cls.r["sha256"],contract())
    def histories(self,p=None,fn=rule,pressure="none_reported"):
        p=self.p if p is None else p;c=p["record"]["contract"]
        return {w:{x["id"]+":"+a:hist(w,"measurement:"+x["id"]+":"+a,
            digest(proposition(p,w,x["id"],a)),"endorsed" if fn(x["id"],a) else "not_endorsed",
            "limit:read:"+w+":"+x["id"]+":"+a,pressure) for x in c["profiles"] for a in ARMS}
            for w in p["record"]["readers"] if c["permission"][w]["state"]=="allowed"}
    def run_case(self,p=None,hs=None,fn=rule):
        p=self.p if p is None else p
        return evaluate(self.args,self.r,self.r["sha256"],p,p["sha256"],self.histories(p,fn) if hs is None else hs)["record"]
    def test_collision_and_reversal(self):
        r=self.run_case()["reports"]["A"]
        self.assertEqual(r["status"],"LIMIT_WITNESS_IN_DECLARED_SCOPE")
        self.assertEqual(r["collisions"],[{"profiles":["a","b"],"shared_score":2,"reference_labels":[1,0]}])
        self.assertEqual(r["changes"]["a"],"EXPOSURE_ASSOCIATED_REVERSAL")
    def test_no_collision_or_shift(self):
        r=self.run_case(fn=lambda x,a:0)["reports"]["A"]
        self.assertEqual(r["status"],"NO_LIMIT_WITNESS_IN_DECLARED_SCOPE")
    def test_sham_shift(self):
        r=self.run_case(fn=lambda x,a:int(x=="a" and a=="private_reference"))["reports"]["A"]
        self.assertEqual(r["status"],"CONTROL_OR_WITHDRAWAL_SHIFT");self.assertEqual(r["collisions"],[])
    def test_persistent_shift(self):
        r=self.run_case(fn=lambda x,a:int(x=="a" and a in ("private_reference","sham")))["reports"]["A"]
        self.assertEqual(r["changes"]["a"],"PERSISTENT_RECORDED_SHIFT")
    def test_refusal(self):
        c=contract();c["permission"]["A"]["state"]="declined"
        p=freeze(self.args,self.r,self.r["sha256"],c);r=self.run_case(p)["reports"]["A"]
        self.assertEqual(r["status"],"MEASUREMENT_DECLINED");self.assertIsNone(r["readings"])
    def test_unknown_permission(self):
        c=contract();c["permission"]["A"]["state"]="unknown"
        p=freeze(self.args,self.r,self.r["sha256"],c)
        self.assertEqual(self.run_case(p)["reports"]["A"]["status"],"PERMISSION_UNRESOLVED")
    def test_no_readouts_on_refusal(self):
        c=contract();c["permission"]["A"]["state"]="declined"
        p=freeze(self.args,self.r,self.r["sha256"],c);h=self.histories(p);h["A"]=self.histories()["A"]
        with self.assertRaises(ValueError):self.run_case(p,h)
    def test_missing_not_zero(self):
        h=self.histories();del h["A"]["a:private_reference"];r=self.run_case(hs=h)["reports"]["A"]
        self.assertEqual(r["status"],"UNRESOLVED_COVERAGE");self.assertIsNone(r["readings"]["a"]["private_reference"]["label"])
    def test_pressure(self):
        self.assertEqual(self.run_case(hs=self.histories(pressure="reported"))["reports"]["A"]["status"],"UNRESOLVED_COVERAGE")
    def test_missing_representation(self):
        c=contract();c["unrepresented"]=["C"];p=freeze(self.args,self.r,self.r["sha256"],c)
        self.assertEqual(self.run_case(p)["reports"]["A"]["status"],"UNRESOLVED_COVERAGE")
    def test_no_person_ranking(self):
        r=self.run_case();self.assertFalse(r["ranking_people_authorized"])
        self.assertFalse(r["action_authorized"]);self.assertEqual(r["causal_measurement_effect"],"NOT_IDENTIFIED")
    def test_resealed_tamper(self):
        p=deepcopy(self.p);p["record"]["prior_method_status"]={};p["sha256"]=digest(p["record"])
        with self.assertRaises(ValueError):self.run_case(p,{})
