import unittest
from itertools import product
from plural_frames_v43 import VIEWS,freeze,evaluate
from frame_revision_v40 import freeze as freeze_parent
from test_frame_revision_v40 import blind,cases

def parent():
    b=blind()
    return freeze_parent(b,b["sha256"],cases("plural-parent"))

def rows(prefix,mode="parity"):
    out=[]
    for repeat in range(2):
        for bits in product((0,1),repeat=4):
            label=sum(bits)%2
            if mode=="reverse": label=1-label
            if mode=="single": label=bits[0]
            i=len(out)
            out.append({"id":prefix+str(i),"source_ref":prefix+"ref"+str(i),
                        "views":dict(zip(VIEWS,map(str,bits))),
                        "claims":dict.fromkeys(VIEWS),"label":label})
    return out

class PluralFrameTests(unittest.TestCase):
    def make(self,t=None):
        p=parent()
        return freeze(p,p["sha256"],rows("plural-train") if t is None else t,
                      query="Declared binary reference outcome",
                      definitions={v:"Synthetic categorical "+v+" perspective" for v in VIEWS})
    def run_eval(self,p,h=None):
        return evaluate(p,p["sha256"],rows("plural-holdout") if h is None else h)

    def test_joint_beats_all_proper_subsets(self):
        r=self.run_eval(self.make())
        self.assertEqual(r["status"],"PLURAL_GAIN_SUPPORTED_ON_DECLARED_HOLDOUT")
        self.assertEqual(len(r["scores"]),16)
        self.assertEqual(r["scores"][-1]["correct"],32)
        self.assertTrue(all(s["abstained"]==32 for s in r["scores"][:-1]))

    def test_redundancy_not_gain(self):
        r=self.run_eval(self.make(rows("plural-train","single")),rows("plural-holdout","single"))
        self.assertEqual(r["status"],"NO_DEMONSTRATED_FULL_PLURAL_GAIN")

    def test_shift_refutes(self):
        r=self.run_eval(self.make(),rows("plural-holdout","reverse"))
        self.assertEqual(r["status"],"JOINT_FRAME_REFUTED_ON_HOLDOUT")
        self.assertEqual(r["scores"][-1]["wrong"],32)

    def test_ambiguous_translation_preserved(self):
        r=self.run_eval(self.make())
        self.assertTrue(all(t["status"]=="AMBIGUOUS_TRANSLATION" for t in r["translations"]))

    def test_directional_loss(self):
        t=rows("plural-train")
        for r in t:
            r["views"]["CAUSAL"]="group"
        p=self.make(t)
        tables={(t["from"],t["to"]):t["mapping"] for t in p["record"]["translations"]}
        self.assertEqual(tables[("CAUSAL","TEMPORAL")]["group"],["0","1"])
        self.assertEqual(tables[("TEMPORAL","CAUSAL")]["0"],["group"])

    def test_translation_can_be_refuted(self):
        t=rows("plural-train")
        for r in t: r["views"]["CAUSAL"]=r["views"]["TEMPORAL"]
        p=self.make(t)
        h=rows("plural-holdout")
        r=self.run_eval(p,h)
        self.assertTrue(any(x["status"]=="TRANSLATION_CONTRADICTED" for x in r["translations"]))

    def test_same_query_conflict_not_averaged(self):
        h=rows("plural-holdout")
        h[0]["claims"].update({"CAUSAL":0,"TEMPORAL":1})
        r=self.run_eval(self.make(),h)
        self.assertEqual(r["conflicts"][0]["claims"],{"CAUSAL":0,"TEMPORAL":1})
        self.assertFalse(r["adoption_authorized"])

    def test_missing_view_abstains(self):
        h=rows("plural-holdout")
        for r in h:r["views"]["TEMPORAL"]=None
        r=self.run_eval(self.make(),h)
        self.assertEqual(r["scores"][-1]["abstained"],32)
        self.assertTrue(any(x["status"]=="UNKNOWN_SOURCE_OR_TARGET" for x in r["translations"]))

    def test_unseen_value(self):
        h=rows("plural-holdout");h[0]["views"]["CAUSAL"]="new"
        r=self.run_eval(self.make(),h)
        self.assertTrue(any(x["status"]=="UNSEEN_SOURCE" for x in r["translations"]))

    def test_reuse_rejected(self):
        p=self.make()
        with self.assertRaises(ValueError): self.run_eval(p,rows("plural-train"))

    def test_prior_reuse_rejected(self):
        t=rows("plural-train");t[0]["id"]="plural-parent0"
        with self.assertRaises(ValueError): self.make(t)

    def test_tamper_rejected(self):
        p=self.make();p["record"]["query"]="changed"
        with self.assertRaises(ValueError): self.run_eval(p)

if __name__=="__main__": unittest.main()
