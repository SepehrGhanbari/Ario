import unittest
from copy import deepcopy
from test_negotiation_v28 import problem as old_problem
from negotiation_v30 import SCHEMA
from value_coexistence_v57 import assess,review,proposition
from predictive_revision import digest
from test_shared_principles_v37 import hist

def fixture():
    p=old_problem();p["schema"]=SCHEMA
    p["dimensions"].update({"valueA":["a","b"],"valueB":["a","b"],"exit":[0,1],"challenge":[0,1]})
    for name,x in p["parties"].items():
        x["proposal"].update({"valueA":"a","valueB":"b","exit":1,"challenge":1})
    c={"value_features":{"A":"valueA","B":"valueB"},"source_ref":"coexistence",
       "contributions":{},"safeguards":{}}
    for name in ("A","B"):
        c["safeguards"][name]={k:{"source_ref":name+":"+k,"rule":{"feature":f,"op":"eq","value":v}}
            for k,f,v in (("harm","privacy",2),("exit","exit",1),("challenge","challenge",1))}
    return p,c

class CoexistenceTests(unittest.TestCase):
    def test_preserve_distinct_values(self):
        p,c=fixture();r=assess(p,c)["record"]
        self.assertTrue(r["preserving_ids"])
        self.assertTrue(r["uniform_ids"])
        self.assertEqual(r["status"],"COEXISTENCE_CANDIDATES")
        self.assertFalse(r["action_authorized"])
    def test_no_forced_consensus(self):
        p,c=fixture()
        p["global_rules"].append({"op":"any","conditions":[
            {"op":"all","conditions":[{"feature":"valueA","op":"eq","value":"a"},{"feature":"valueB","op":"eq","value":"a"}]},
            {"op":"all","conditions":[{"feature":"valueA","op":"eq","value":"b"},{"feature":"valueB","op":"eq","value":"b"}]}]})
        r=assess(p,c)["record"]
        self.assertFalse(r["preserving_ids"]);self.assertTrue(r["uniform_ids"])
        self.assertEqual(r["status"],"NO_VALUE_PRESERVING_SOLUTION_IN_DECLARED_SPACE")
    def test_guard_not_compensated(self):
        p,c=fixture();c["safeguards"]["B"]["harm"]["rule"]={"feature":"access","op":"eq","value":2}
        r=assess(p,c)["record"];self.assertFalse(r["preserving_ids"])
    def test_unknown_guard(self):
        p,c=fixture();c["safeguards"]["A"]["exit"]["rule"]=None
        self.assertEqual(assess(p,c)["record"]["status"],"UNRESOLVED_SAFEGUARDS")
    def test_exit_and_challenge(self):
        p,c=fixture();r=assess(p,c)["record"]
        self.assertTrue(all(x["config"]["exit"]==x["config"]["challenge"]==1 for x in r["rows"] if x["eligible"]))
    def test_missing_party(self):
        p,c=fixture();p["unrepresented"]=["C"]
        self.assertEqual(assess(p,c)["record"]["status"],"INCOMPLETE_REPRESENTATION")
    def test_dissent_and_agreement_are_distinct(self):
        p,c=fixture();a=assess(p,c);oid=a["record"]["preserving_ids"][0]
        ph=digest(proposition(a,a["sha256"],oid))
        hs={n:hist(n,"coexistence:"+oid,ph,s,"review:"+n) for n,s in (("A","endorsed"),("B","not_endorsed"))}
        self.assertEqual(review(a,a["sha256"],oid,hs)["record"]["status"],"DISSENT_RETAINED")
        hs["B"]=hist("B","coexistence:"+oid,ph,"endorsed","review:B:2")
        self.assertEqual(review(a,a["sha256"],oid,hs)["record"]["status"],"DECLARED_COOPERATION_ENDORSEMENT")
    def test_missing_review(self):
        p,c=fixture();a=assess(p,c)
        self.assertEqual(review(a,a["sha256"],a["record"]["preserving_ids"][0],{})["record"]["status"],"REVIEW_UNRESOLVED")
    def test_no_complementarity_without_contributions(self):
        p,c=fixture();self.assertEqual(assess(p,c)["record"]["complementarity"],[])
    def test_complementarity_controls(self):
        p,c=fixture()
        p["capability_costs"]=[{"feature":"exit","value":1,"amount":0,"capability_id":"exit-tool"},
                               {"feature":"challenge","value":1,"amount":0,"capability_id":"challenge-tool"}]
        c["contributions"]={"exit-tool":"A","challenge-tool":"B"}
        r=assess(p,c)["record"];self.assertTrue(r["complementarity"])
        self.assertTrue(all(all(not v for v in x["no_worse_substitutes"].values()) for x in r["complementarity"]))
    def test_resealed_tamper(self):
        p,c=fixture();a=assess(p,c);oid=a["record"]["preserving_ids"][0]
        a["record"]["status"]="FORCED";a["sha256"]=digest(a["record"])
        with self.assertRaises(ValueError):review(a,a["sha256"],oid,{})
