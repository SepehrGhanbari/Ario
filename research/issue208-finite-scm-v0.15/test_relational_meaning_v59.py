import unittest
from copy import deepcopy
from itertools import product
from test_relational_transfer_v58 import RelationalTests
from relational_transfer_v58 import evaluate
from relational_meaning_v59 import freeze,assess
from predictive_revision import digest

def lexicons():
    return {mode:{p:{"mapping":{mode+p+"0":0,mode+p+"1":1},"source_ref":"lex:"+mode+p}
                  for p in ("A","B")} for mode in ("source","target")}
def training(fn=lambda a,b:a^b):
    return [{"id":"cal"+str(i),"source_ref":"calref"+str(i),"symbols":{"A":"sourceA"+str(a),"B":"sourceB"+str(b)},"reference":fn(a,b)}
            for i,(a,b) in enumerate(product((0,1),repeat=2))]
def fresh(fn=lambda a,b:a^b):
    return [{"id":"fresh"+str(i),"source_ref":"freshref"+str(i),"sender":s,"symbols":{"A":"targetA"+str(a),"B":"targetB"+str(b)},
             "reference":fn(a,b),"readouts":{p:{"action":fn(a,b),"source_ref":"read:"+str(i)+p} for p in ("A","B")}}
            for i,(s,a,b) in enumerate(product(("A","B"),(0,1),(0,1)))]
class MeaningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        RelationalTests.setUpClass()
        t=RelationalTests();p=t.f;r=evaluate(*t.args,p,p["sha256"],t.rows(),t.histories())
        cls.args=(t.args,p,p["sha256"],r,r["sha256"]);cls.f=freeze(*cls.args,lexicons(),training())
    def run_a(self,rows=None,f=None):
        f=self.f if f is None else f
        return assess(*self.args,f,f["sha256"],fresh() if rows is None else rows)["record"]
    def test_transfer_with_distinct_symbols_and_roles(self):
        r=self.run_a();self.assertEqual(r["status"],"CONDITIONAL_OPERATIONAL_MEANING_TRANSFER")
        self.assertEqual(r["covered_role_cells"],8);self.assertTrue(r["value_dissent_preserved"])
    def test_agreement_not_correctness(self):
        rows=fresh(lambda a,b:0)
        for x,y in zip(rows,fresh()):x["reference"]=y["reference"]
        r=self.run_a(rows);self.assertEqual(r["status"],"FROZEN_RULE_OR_USE_REFUTED")
        self.assertTrue(all(x["agreement"] for x in r["rows"]))
    def test_reversed_alignment_refutes(self):
        l=lexicons();l["target"]["A"]["mapping"]={"targetA0":1,"targetA1":0}
        f=freeze(*self.args,l,training());self.assertEqual(self.run_a(f=f)["status"],"FROZEN_RULE_OR_USE_REFUTED")
    def test_one_sided_rule_not_bilateral(self):
        fn=lambda a,b:a
        f=freeze(*self.args,lexicons(),training(fn));self.assertEqual(self.run_a(fresh(fn),f)["status"],"NO_BILATERAL_OPERATIONAL_DISTINCTION")
    def test_missing_readout_is_unknown(self):
        rows=fresh();rows[0]["readouts"]["A"]["action"]=None
        self.assertEqual(self.run_a(rows)["status"],"INCOMPLETE_ROLE_OR_READOUT_COVERAGE")
    def test_ambiguous_source_rule(self):
        rows=training();rows[-1]["symbols"]=deepcopy(rows[0]["symbols"]);rows[-1]["reference"]=rows[0]["reference"]
        f=freeze(*self.args,lexicons(),rows);self.assertEqual(self.run_a(f=f)["status"],"UNRESOLVED_SOURCE_RULE")
    def test_duplicate_reference_rejected(self):
        rows=fresh();rows[0]["source_ref"]="calref0"
        with self.assertRaises(ValueError):self.run_a(rows)
    def test_tamper_rejected(self):
        f=deepcopy(self.f);f["record"]["rules"]=[[0,0,0,0]];f["sha256"]=digest(f["record"])
        with self.assertRaises(ValueError):self.run_a(f=f)
    def test_no_authority_or_subjectivity_claim(self):
        r=self.run_a();self.assertFalse(r["action_authorized"]);self.assertEqual(r["subjective_meaning"],"NOT_ESTABLISHED")
if __name__=="__main__":unittest.main()
