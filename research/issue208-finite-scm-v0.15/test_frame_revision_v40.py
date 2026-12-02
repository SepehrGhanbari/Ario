import unittest
from frame_revision_v40 import freeze,evaluate
from test_blind_spot_v38 import setup,rows,lineage
from blind_spot_v38 import audit

def blind():
    f=setup()
    return audit(f,f["sha256"],rows("fresh",True),lineage(),[],budget=2)

def cases(prefix,mode="path"):
    out=[]
    for context in ("alpha","beta"):
        for _ in range(2):
            for yes in (False,True):
                edges=[["a","b"],["b","c"]] if yes else [["c","b"],["b","a"]]
                label=int(yes)
                if mode=="reverse": label=1-label
                if mode=="constant": label=0
                i=len(out)
                out.append({"id":prefix+str(i),"source_ref":prefix+"ref"+str(i),
                    "context":context,"nodes":["a","b","c"],"edges":edges,
                    "source":"a","target":"c","label":label})
    return out

class FrameRevisionTests(unittest.TestCase):
    def make(self,train=None):
        b=blind()
        return freeze(b,b["sha256"],cases("structural-train") if train is None else train)

    def test_repeated_aliasing_and_path(self):
        p=self.make()
        self.assertEqual(p["record"]["status"],"CANDIDATE_FRAME_EXPANSION")
        self.assertEqual(p["record"]["survivors"],["DIRECTED_PATH"])
        self.assertEqual(len(p["record"]["old_collisions"]),2)
        r=evaluate(p,p["sha256"],cases("structural-test"))
        self.assertEqual(r["status"],"EXPANSION_SUPPORTED_ON_DECLARED_HOLDOUT")
        self.assertEqual(r["old_frame"]["abstained"],8)
        self.assertEqual(r["results"][0]["correct"],8)

    def test_shift_refutes(self):
        p=self.make()
        r=evaluate(p,p["sha256"],cases("structural-test","reverse"))
        self.assertEqual(r["status"],"EXPANSIONS_NOT_SUPPORTED_ON_HOLDOUT")
        self.assertEqual(r["results"][0]["wrong"],8)

    def test_no_contradiction_no_expansion(self):
        p=self.make(cases("structural-train","constant"))
        self.assertEqual(p["record"]["status"],"NO_REPEATED_STRUCTURAL_CONTRADICTION")

    def test_one_context_not_repeated(self):
        p=self.make(cases("structural-train")[:4])
        self.assertEqual(p["record"]["status"],"NO_REPEATED_STRUCTURAL_CONTRADICTION")

    def test_unrepresentable_contradictions_retained(self):
        t=cases("structural-train")
        for row in t: row["edges"]=[["a","b"],["b","c"]]
        p=self.make(t)
        self.assertEqual(p["record"]["status"],"NO_SUPPORTED_EXPANSION_IN_DECLARED_GRAMMAR")

    def test_equivalent_expansions_remain_rivals(self):
        t=cases("structural-train")
        for row in t:
            row["edges"]=[["a","b"],["b","a"]] if row["label"] else [["c","b"],["b","a"]]
        p=self.make(t)
        self.assertEqual(p["record"]["status"],"COMPETING_FRAME_EXPANSIONS")
        self.assertEqual(p["record"]["survivors"],["RECIPROCITY","DIRECTED_CYCLE"])

    def test_training_reuse(self):
        p=self.make()
        with self.assertRaises(ValueError): evaluate(p,p["sha256"],cases("structural-train"))

    def test_prior_reuse(self):
        t=cases("structural-train");t[0]["id"]="fresh0"
        with self.assertRaises(ValueError): self.make(t)

    def test_tamper(self):
        p=self.make();p["record"]["survivors"]=[]
        with self.assertRaises(ValueError): evaluate(p,p["sha256"],cases("structural-test"))

    def test_unseen_context_abstains(self):
        p=self.make()
        h=cases("structural-test")
        for row in h: row["context"]="new"
        r=evaluate(p,p["sha256"],h)
        self.assertEqual(r["status"],"EXPANSIONS_NOT_SUPPORTED_ON_HOLDOUT")
        self.assertEqual(r["results"][0]["abstained"],8)

    def test_node_renaming_preserves_relation(self):
        p=self.make()
        h=cases("structural-test")
        for row in h:
            m={"a":"x","b":"y","c":"z"}
            row["nodes"]=[m[n] for n in row["nodes"]]
            row["edges"]=[[m[a],m[b]] for a,b in row["edges"]]
            row["source"]="x";row["target"]="z"
        self.assertEqual(evaluate(p,p["sha256"],h)["status"],"EXPANSION_SUPPORTED_ON_DECLARED_HOLDOUT")

if __name__=="__main__": unittest.main()
