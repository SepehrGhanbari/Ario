import unittest
from epistemic_interactions_v52 import freeze,evaluate
import test_epistemic_dimensions_v51 as prior

PATTERNS=("aaaa","aaab","aaba","aabb","aabc","abaa","abab","abac",
          "abba","abbb","abbc","abca","abcb","abcc","abcd")
AXES=["EQ_0_2","EQ_0_1"]

def rows(prefix,domains,reverse=False):
    out=[]
    for d in domains:
        for t in PATTERNS:
            i=len(out)
            out.append({"id":prefix+str(i),"source_ref":prefix+"ref"+str(i),
                        "domain":d,"old":"four observations","trace":list(t),
                        "label":int((t[0]==t[2])!=(t[0]==t[1]))^int(reverse),
                        "quality":"DECLARED_USABLE"})
    return out

class InteractionTests(unittest.TestCase):
    def parent(self):
        def edit(t):
            t[:]=[r for r in t if "".join(r["trace"]) in ("aabb","abab")]
        return prior.DimensionTests().make(edit)
    def setup_plan(self):
        p=self.parent()
        return p,freeze(p,p["sha256"],AXES,rows("law-src",["A","B"]))
    def run_eval(self,p,f,h=None):
        return evaluate(p,p["sha256"],f,f["sha256"],rows("law-target",["C"]) if h is None else h)
    def test_xor_and_pooled_tie(self):
        p,f=self.setup_plan()
        self.assertEqual(f["record"]["survivors"],["XOR"])
        r=self.run_eval(p,f)
        self.assertEqual(r["status"],"COMPOSITION_TRANSFER_SUPPORTED")
        self.assertEqual(r["results"]["XOR"]["correct"],15)
        self.assertEqual(r["pair_lookup"]["correct"],15)
        self.assertFalse(r["beats_pair_lookup"])
        self.assertFalse(r["adoption_authorized"])
    def test_reverse_refutes(self):
        p,f=self.setup_plan()
        self.assertEqual(self.run_eval(p,f,rows("law-target",["C"],True))["supported"],[])
    def test_missing_observation(self):
        p,f=self.setup_plan();h=rows("law-target",["C"]);h[0]["trace"][0]=None
        self.assertEqual(self.run_eval(p,f,h)["supported"],[])
    def test_rename(self):
        p,f=self.setup_plan();h=rows("law-target",["C"])
        for r in h:r["trace"]=[v.upper() for v in r["trace"]]
        self.assertEqual(self.run_eval(p,f,h)["supported"],["XOR"])
    def test_source_reuse(self):
        p,f=self.setup_plan()
        with self.assertRaises(ValueError):self.run_eval(p,f,rows("law-target",["A"]))
    def test_ref_reuse(self):
        p,f=self.setup_plan();h=rows("law-target",["C"]);h[0]["source_ref"]="law-srcref0"
        with self.assertRaises(ValueError):self.run_eval(p,f,h)
    def test_incomplete_grid(self):
        p=self.parent();t=rows("law-src",["A","B"])
        t=[r for r in t if not(r["trace"][0]==r["trace"][1]==r["trace"][2])]
        with self.assertRaises(ValueError):freeze(p,p["sha256"],AXES,t)
    def test_no_interaction(self):
        p=self.parent();t=rows("law-src",["A","B"])
        for r in t:r["label"]=int(r["trace"][0]==r["trace"][1])
        f=freeze(p,p["sha256"],AXES,t)
        self.assertEqual(f["record"]["status"],"NO_LAW_IN_GRAMMAR")
    def test_tamper(self):
        p,f=self.setup_plan();f["record"]["survivors"]=["OR"]
        with self.assertRaises(ValueError):self.run_eval(p,f)
