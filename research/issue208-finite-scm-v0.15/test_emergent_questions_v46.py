import unittest
from emergent_questions_v46 import discover,replicate
from test_joint_epistemic_v45 import JointTests,measurements

def calibration():
    return JointTests().calibration()

def traces(c,prefix,mode="mixed"):
    out=[]
    for i in range(8):
        pattern=[["a","a","a"],["a","b","a"],["a","b","b"],["a","a","b"]][i%4]
        if mode=="constant":pattern=["a","a","a"]
        if mode=="unknown":pattern=["a",None,None]
        out.append({"id":prefix+str(i),"source_ref":prefix+"ref"+str(i),
                    "proposal_id":c["record"]["proposal_id"],"context":"both-unknown",
                    "old":{"ARIO":"0","OTHER":"0"},"initial":"a","trace":pattern,
                    "quality":"DECLARED_USABLE"})
    return out

class EmergentQuestionsTests(unittest.TestCase):
    def make(self,mode="mixed"):
        c=calibration()
        h=measurements(c["record"]["proposal_id"],"question-parent-holdout")
        return c,discover(c,c["sha256"],h,traces(c,"question-discovery",mode))

    def test_three_questions_from_new_trace(self):
        c,p=self.make()
        self.assertEqual(p["record"]["status"],"NEW_QUESTIONS_PROPOSED")
        self.assertEqual(len(p["record"]["questions"]),3)
        r=replicate(p,p["sha256"],traces(c,"question-fresh"))
        self.assertEqual(r["status"],"AT_LEAST_ONE_NEW_DISTINCTION_REPLICATED")
        self.assertTrue(all(x["status"]=="DISTINCTION_REPLICATED_ON_DECLARED_CASES" for x in r["results"]))
        self.assertTrue(all(x["survivors"]==["BOTH_OUTCOMES_POSSIBLE"] for x in r["results"]))

    def test_constant_control_no_question(self):
        c,p=self.make("constant")
        self.assertEqual(p["record"]["status"],"NO_NEW_QUESTION_IN_DECLARED_GRAMMAR")

    def test_nonreplication_retained(self):
        c,p=self.make()
        r=replicate(p,p["sha256"],traces(c,"question-fresh","constant"))
        self.assertEqual(r["status"],"NO_REPLICATED_NEW_DISTINCTION")
        self.assertTrue(all("INVARIANT_0" in x["survivors"] for x in r["results"]))

    def test_unknown_does_not_eliminate_rivals(self):
        c,p=self.make()
        r=replicate(p,p["sha256"],traces(c,"question-fresh","unknown"))
        self.assertTrue(all(x["status"]=="NO_USABLE_MATCHED_READOUT" and len(x["survivors"])==3 for x in r["results"]))

    def test_different_initial_response_not_matched(self):
        c,p=self.make()
        h=traces(c,"question-fresh")
        for x in h:x["initial"]="c";x["trace"][0]="c"
        r=replicate(p,p["sha256"],h)
        self.assertTrue(all(x["status"]=="NO_USABLE_MATCHED_READOUT" for x in r["results"]))

    def test_bad_parent_gain_blocks(self):
        c=calibration()
        h=measurements(c["record"]["proposal_id"],"question-parent-holdout","reverse")
        with self.assertRaises(ValueError):discover(c,c["sha256"],h,traces(c,"question-discovery"))

    def test_reuse_blocks(self):
        c,p=self.make()
        with self.assertRaises(ValueError):replicate(p,p["sha256"],traces(c,"question-discovery"))

    def test_reference_reuse_blocks(self):
        c,p=self.make()
        h=traces(c,"question-fresh");h[0]["source_ref"]="question-discoveryref0"
        with self.assertRaises(ValueError):replicate(p,p["sha256"],h)

    def test_wrong_protocol(self):
        c,p=self.make()
        h=traces(c,"question-fresh");h[0]["proposal_id"]="wrong"
        with self.assertRaises(ValueError):replicate(p,p["sha256"],h)

    def test_initial_mismatch(self):
        c,p=self.make()
        h=traces(c,"question-fresh");h[0]["initial"]="wrong"
        with self.assertRaises(ValueError):replicate(p,p["sha256"],h)

    def test_tamper(self):
        c,p=self.make();p["record"]["questions"]=[]
        with self.assertRaises(ValueError):replicate(p,p["sha256"],traces(c,"question-fresh"))

if __name__=="__main__":unittest.main()
