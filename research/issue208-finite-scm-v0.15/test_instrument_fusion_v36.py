import unittest
from instrument_fusion_v36 import freeze_competition,evaluate_competition
from test_concept_proposal_v31 import plan

def instruments():
    return [{"id":n,"definition":"Read categorical reference channel "+n,
             "cost":1,"calibration":"DECLARED_PASS","harm":0} for n in ("A","B")]

def cases(prefix, mode="xor"):
    out=[]
    for repeat in range(2):
        for a,b in ((0,0),(0,1),(1,0),(1,1)):
            label=(a^b) if mode!="single" else a
            if mode=="shift": label=1-label
            idx=len(out)
            out.append({"id":prefix+str(idx),"source_ref":prefix+"ref"+str(idx),
                        "label":label,"readings":{"A":str(a),"B":str(b)}})
    return out

class FusionTests(unittest.TestCase):
    def freeze(self,training=None,roster=None,budget=2):
        p=plan()
        return freeze_competition(p,p["sha256"],roster or instruments(),
                                  training if training is not None else cases("training"),budget=budget)

    def evaluate(self,p,h=None):
        return evaluate_competition(p,p["sha256"],cases("holdout") if h is None else h)

    def test_complementary_channels(self):
        r=self.evaluate(self.freeze())
        self.assertEqual(r["status"],"COMPLEMENTARITY_SUPPORTED_ON_DECLARED_HOLDOUT")
        scores={tuple(x["instruments"]):x for x in r["results"]}
        self.assertEqual(scores[("A","B")]["correct"],8)
        self.assertEqual(scores[("A",)]["abstained"],8)
        self.assertEqual(scores[("B",)]["abstained"],8)
        self.assertFalse(r["adoption_authorized"])

    def test_redundant_tool_not_superior(self):
        r=self.evaluate(self.freeze(cases("training","single")),cases("holdout","single"))
        self.assertEqual(r["status"],"NO_DEMONSTRATED_COMPLEMENTARITY")

    def test_distribution_shift_refutes(self):
        r=self.evaluate(self.freeze(),cases("holdout","shift"))
        self.assertEqual(r["status"],"COMPOSITE_REFUTED_ON_HOLDOUT")
        self.assertEqual(next(x for x in r["results"] if x["instruments"]==["A","B"])["wrong"],8)

    def test_missing_channel_abstains(self):
        h=cases("holdout")
        for row in h: row["readings"]["B"]=None
        r=self.evaluate(self.freeze(),h)
        self.assertEqual(r["status"],"NO_DEMONSTRATED_COMPLEMENTARITY")

    def test_budget_blocks_pair(self):
        self.assertEqual(self.evaluate(self.freeze(budget=1))["status"],"NO_AFFORDABLE_PAIR")

    def test_uncalibrated_and_unknown_harm_block(self):
        for field,value in (("calibration","UNKNOWN"),("harm",None)):
            with self.subTest(field=field):
                roster=instruments();roster[1][field]=value
                self.assertEqual(self.evaluate(self.freeze(roster=roster))["status"],"NO_AFFORDABLE_PAIR")

    def test_training_id_reuse_rejected(self):
        with self.assertRaises(ValueError): self.evaluate(self.freeze(),cases("training"))

    def test_reference_alias_reuse_rejected(self):
        h=cases("holdout");h[0]["source_ref"]="trainingref0"
        with self.assertRaises(ValueError): self.evaluate(self.freeze(),h)

    def test_tamper_rejected(self):
        p=self.freeze();p["record"]["selected_pair"]=["B","A"]
        with self.assertRaises(ValueError): self.evaluate(p)

    def test_conflicting_training_reference_abstains(self):
        t=cases("training");t[0]["label"]=1
        r=self.evaluate(self.freeze(t))
        pair=next(x for x in r["results"] if x["instruments"]==["A","B"])
        self.assertEqual(pair["abstained"],2)
        self.assertEqual(pair["wrong"],0)

    def test_holdout_not_used_for_pair_selection(self):
        p=self.freeze()
        self.assertEqual(p["record"]["selected_pair"],["A","B"])
        self.assertEqual(self.evaluate(p,cases("shifted","shift"))["selected_pair"],["A","B"])

if __name__=="__main__": unittest.main()
