import unittest
from itertools import product
from reciprocal_perspective_v44 import freeze,evaluate
from plural_frames_v43 import freeze as freeze_parent,VIEWS
from test_plural_frames_v43 import parent,rows

def previous():
    p=parent()
    return freeze_parent(p,p["sha256"],rows("reciprocal-parent"),
                         query="Declared binary outcome",definitions={v:v for v in VIEWS})

def cases(prefix,shift=False):
    out=[]
    for context in ("ario-specialty","other-specialty","both-unknown"):
        for a,b in product((0,1),repeat=2):
            for repeat in (0,1):
                y=a if context=="ario-specialty" else b if context=="other-specialty" else repeat
                if shift:y=1-y
                i=len(out)
                out.append({"id":prefix+str(i),"source_ref":prefix+"ref"+str(i),
                    "context":context,"label":y,"perspectives":{
                    "ARIO":{"token":str(a),"claim":None,"basis":"Declared structural reading","share":True},
                    "OTHER":{"token":str(b),"claim":None,"basis":"Declared temporal reading","share":True}}})
    return out

class ReciprocalTests(unittest.TestCase):
    def make(self,t=None):
        p=previous()
        return freeze(p,p["sha256"],cases("reciprocal-training") if t is None else t)
    def run_eval(self,p,h=None):
        return evaluate(p,p["sha256"],cases("reciprocal-holdout") if h is None else h)
    def test_both_improve(self):
        r=self.run_eval(self.make())
        self.assertEqual(r["status"],"RECIPROCAL_GAIN_ON_DECLARED_CASES")
        for n in ("ARIO","OTHER"):
            self.assertEqual(r["participants"][n]["before"]["correct"],8)
            self.assertEqual(r["participants"][n]["after"]["correct"],16)
            self.assertEqual(len(r["comparative_strengths"][n]),8)
        self.assertEqual(len(r["shared_unknowns"]),8)
    def test_shift_not_learning_success(self):
        r=self.run_eval(self.make(),cases("reciprocal-holdout",True))
        self.assertEqual(r["status"],"NO_DEMONSTRATED_RECIPROCAL_GAIN")
        self.assertEqual(len(r["shared_unresolved_or_wrong"]),24)
    def test_withheld_content_removed(self):
        t=cases("reciprocal-training")
        t[0]["perspectives"]["OTHER"].update({"share":False,"basis":"private secret","token":"private token","claim":1})
        p=self.make(t)
        self.assertNotIn("private secret",str(p))
        self.assertNotIn("private token",str(p))
        self.assertIsNone(p["record"]["training"][0]["perspectives"]["OTHER"]["claim"])
    def test_no_exchange_without_sharing(self):
        h=cases("reciprocal-holdout")
        for x in h:
            x["perspectives"]["OTHER"]["share"]=False
        r=self.run_eval(self.make(),h)
        self.assertEqual(r["status"],"NO_DEMONSTRATED_RECIPROCAL_GAIN")
        self.assertEqual(r["participants"]["OTHER"]["after"]["abstained"],24)
    def test_declared_disagreement_kept(self):
        h=cases("reciprocal-holdout")
        h[0]["perspectives"]["ARIO"]["claim"]=0
        h[0]["perspectives"]["OTHER"]["claim"]=1
        r=self.run_eval(self.make(),h)
        self.assertEqual(r["disagreements"][0]["claims"],{"ARIO":0,"OTHER":1})
        self.assertEqual(r["disagreements"][0]["declared_bases"]["OTHER"],"Declared temporal reading")
    def test_withheld_claim_not_in_report(self):
        h=cases("reciprocal-holdout")
        h[0]["perspectives"]["OTHER"].update({"claim":1,"basis":"private","share":False})
        h[0]["perspectives"]["ARIO"]["claim"]=0
        r=self.run_eval(self.make(),h)
        self.assertEqual(r["disagreements"],[])
        self.assertNotIn("private",str(r))
    def test_unseen_context_abstains(self):
        h=cases("reciprocal-holdout")
        for x in h:x["context"]="new"
        r=self.run_eval(self.make(),h)
        self.assertEqual(len(r["shared_unknowns"]),24)
    def test_prior_reuse(self):
        t=cases("reciprocal-training");t[0]["id"]="reciprocal-parent0"
        with self.assertRaises(ValueError):self.make(t)
    def test_training_reuse(self):
        with self.assertRaises(ValueError):self.run_eval(self.make(),cases("reciprocal-training"))
    def test_tamper(self):
        p=self.make();p["record"]["query"]="changed"
        with self.assertRaises(ValueError):self.run_eval(p)
    def test_no_authority(self):
        r=self.run_eval(self.make())
        self.assertFalse(r["action_authorized"])
        self.assertFalse(r["adoption_authorized"])
        self.assertEqual(r["perspective_basis_status"],"SELF_DECLARED_NOT_VERIFIED")

if __name__=="__main__":unittest.main()
