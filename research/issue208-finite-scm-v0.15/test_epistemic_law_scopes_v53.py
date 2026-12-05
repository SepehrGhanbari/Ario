import unittest
import test_epistemic_interactions_v52 as prior
from epistemic_interactions_v52 import predict
from epistemic_law_scopes_v53 import freeze,evaluate,FEATURES

TRAIN=((0,0,0),(0,1,1),(1,0,1),(1,1,0))
TARGET=((0,0,1),(0,1,0),(1,0,0),(1,1,1))

def worlds(prefix,features,flip=False):
    out=[]
    for i,fs in enumerate(features):
        name=prefix+str(i)
        rows=prior.rows(name+"row",[name])
        n=("XOR","AND")[fs[0]^int(flip)]
        for r in rows:r["label"]=predict(r,prior.AXES,n)
        out.append({"id":name,"structure":dict(zip(FEATURES,fs)),
                    "structure_ref":name+"structure","rows":rows})
    return out

class ScopeTests(unittest.TestCase):
    def make(self,ws=None):
        a,p=prior.InteractionTests().setup_plan()
        return a,p,freeze(a,a["sha256"],p,p["sha256"],worlds("src",TRAIN) if ws is None else ws)
    def read(self,a,p,f,ws=None):
        return evaluate(a,a["sha256"],p,p["sha256"],f,f["sha256"],
                        worlds("target",TARGET) if ws is None else ws)
    def test_scope_transfer(self):
        a,p,f=self.make()
        self.assertEqual(f["record"]["candidates"],[{"feature":"coupling","rules":["XOR","AND"]}])
        r=self.read(a,p,f)
        self.assertEqual(r["status"],"CONDITIONAL_SCOPE_TRANSFER_SUPPORTED")
        self.assertEqual(r["results"][0]["scores"]["correct"],60)
        self.assertEqual(r["exact_structure_lookup"]["abstained"],60)
        self.assertFalse(r["adoption_authorized"])
    def test_reverse_scope(self):
        a,p,f=self.make()
        self.assertEqual(self.read(a,p,f,worlds("target",TARGET,True))["status"],
                         "SCOPE_TRANSFER_NOT_SUPPORTED")
    def test_missing_structure(self):
        a,p,f=self.make();w=worlds("target",TARGET);w[0]["structure"]["coupling"]=None
        self.assertEqual(self.read(a,p,f,w)["status"],"SCOPE_TRANSFER_NOT_SUPPORTED")
    def test_missing_observation(self):
        a,p,f=self.make();w=worlds("target",TARGET);w[0]["rows"][0]["trace"][0]=None
        r=self.read(a,p,f,w)
        self.assertEqual(r["world_reports"][0]["status"],"INCOMPLETE_OBSERVATIONS")
        self.assertEqual(r["status"],"SCOPE_TRANSFER_NOT_SUPPORTED")
    def test_scope_not_replicated(self):
        a,p,f=self.make()
        self.assertEqual(self.read(a,p,f,worlds("target",TARGET[:2]))["status"],
                         "SCOPE_TRANSFER_NOT_SUPPORTED")
    def test_tied_features_retained(self):
        w=worlds("src",TRAIN)
        for x in w:x["structure"]["ordering"]=x["structure"]["coupling"]
        a,p,f=self.make(w)
        self.assertEqual(len(f["record"]["candidates"]),2)
    def test_constant_world_law_not_meta(self):
        w=worlds("src",TRAIN)
        for x in w:
            for r in x["rows"]:r["label"]=predict(r,prior.AXES,"XOR")
        a,p,f=self.make(w)
        self.assertEqual(f["record"]["status"],"SCOPE_UNRESOLVED")
    def test_outside_grammar_retained(self):
        w=worlds("src",TRAIN)
        for r in w[0]["rows"]:r["label"]=0
        a,p,f=self.make(w)
        self.assertEqual(f["record"]["reports"][0]["status"],"OUTSIDE_LAW_GRAMMAR")
        self.assertEqual(f["record"]["status"],"SCOPE_UNRESOLVED")
    def test_reuse_ref(self):
        a,p,f=self.make();w=worlds("target",TARGET);w[0]["structure_ref"]="src0structure"
        with self.assertRaises(ValueError):self.read(a,p,f,w)
    def test_reuse_world(self):
        a,p,f=self.make()
        with self.assertRaises(ValueError):self.read(a,p,f,worlds("src",TARGET))
    def test_tamper(self):
        a,p,f=self.make();f["record"]["candidates"]=[]
        with self.assertRaises(ValueError):self.read(a,p,f)
