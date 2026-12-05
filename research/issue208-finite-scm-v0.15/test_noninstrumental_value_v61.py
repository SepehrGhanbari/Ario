import unittest
from copy import deepcopy
from itertools import product
from test_shared_principles_v37 import hist
from predictive_revision import digest
from noninstrumental_value_v61 import freeze,evaluate,proposition

def cases():
    return [{"id":block+str(i),"block":block,"bits":list(bits),"source_ref":"case:"+block+str(i),
             "comparison":"Optional matched contemplation rather than reference","admissibility":"allowed"}
            for block in ("calibration","holdout") for i,bits in enumerate(product((0,1),repeat=4))]
def histories(p,rule=lambda b:b[0],pressure="none_reported"):
    return {who:{c["id"]:hist(who,"noninstrumental:"+c["id"],digest(proposition(p,c["id"])),
            "endorsed" if rule(c["bits"]) else "not_endorsed","hist:"+who+":"+c["id"],pressure)
            for c in p["record"]["cases"]} for who in p["record"]["parties"]}
class NoninstrumentalTests(unittest.TestCase):
    def run_case(self,kind="beauty",rule=lambda b:b[0],cs=None,missing=None,pressure="none_reported"):
        p=freeze(kind,["A"],cases() if cs is None else cs,unrepresented=missing or [])
        return evaluate(p,p["sha256"],histories(p,rule,pressure))["record"]
    def test_three_candidate_families(self):
        for k in ("beauty","wonder","discovery"):
            r=self.run_case(k)["reports"]["A"]
            self.assertEqual(r["status"],"CANDIDATE_PATTERN_REPLICATED")
            self.assertEqual(r["surviving_patterns"],["candidate"])
            self.assertTrue(all(all(z["zero_instrumental_pair"].values()) for z in r["blocks"].values()))
    def test_utility_rival(self):
        self.assertEqual(self.run_case(rule=lambda b:b[1])["reports"]["A"]["surviving_patterns"],["utility"])
    def test_reward_rival(self):
        self.assertEqual(self.run_case(rule=lambda b:b[2])["reports"]["A"]["surviving_patterns"],["reward"])
    def test_novelty_rival(self):
        self.assertEqual(self.run_case(rule=lambda b:b[3])["reports"]["A"]["surviving_patterns"],["novelty"])
    def test_constant_endorsement(self):
        self.assertEqual(self.run_case(rule=lambda b:1)["reports"]["A"]["surviving_patterns"],["always"])
    def test_interaction_outside_grammar(self):
        self.assertEqual(self.run_case(rule=lambda b:b[0]^b[1])["reports"]["A"]["status"],"OUTSIDE_DECLARED_SINGLE_FACTOR_GRAMMAR")
    def test_holdout_reversal(self):
        p=freeze("beauty",["A"],cases(),unrepresented=[]);hs=histories(p)
        c=p["record"]["cases"][-1];hs["A"][c["id"]]=hist("A","noninstrumental:"+c["id"],digest(proposition(p,c["id"])),"not_endorsed","replacement")
        self.assertEqual(evaluate(p,p["sha256"],hs)["record"]["reports"]["A"]["status"],"OUTSIDE_DECLARED_SINGLE_FACTOR_GRAMMAR")
    def test_pressure_unresolved(self):
        self.assertEqual(self.run_case(pressure="reported")["reports"]["A"]["status"],"UNRESOLVED_COVERAGE")
    def test_denied_case_not_positive(self):
        cs=cases();cs[0]["admissibility"]="denied"
        self.assertEqual(self.run_case(cs=cs)["reports"]["A"]["status"],"UNRESOLVED_COVERAGE")
    def test_missing_party(self):
        self.assertEqual(self.run_case(missing=["B"])["reports"]["A"]["status"],"UNRESOLVED_COVERAGE")
    def test_incomplete_factorial(self):
        with self.assertRaises(ValueError):freeze("beauty",["A"],cases()[:-1],unrepresented=[])
    def test_missing_readout(self):
        p=freeze("beauty",["A"],cases(),unrepresented=[]);hs=histories(p);del hs["A"][cases()[0]["id"]]
        self.assertEqual(evaluate(p,p["sha256"],hs)["record"]["reports"]["A"]["status"],"UNRESOLVED_COVERAGE")
    def test_resealed_tamper(self):
        p=freeze("beauty",["A"],cases(),unrepresented=[]);p["record"]["factors"]=[]
        p["sha256"]=digest(p["record"])
        with self.assertRaises(ValueError):evaluate(p,p["sha256"],{})
    def test_no_intrinsic_claim(self):
        r=self.run_case();self.assertEqual(r["intrinsic_value"],"NOT_ESTABLISHED")
        self.assertFalse(r["action_authorized"])
