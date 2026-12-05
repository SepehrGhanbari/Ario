"""Same-author synthetic reciprocal correction and regression controls."""
import copy,unittest
from test_contradiction_synthesis import setup,plan,cases
from epistemic_coevolution import start,freeze_round,evaluate_round,inspect

def root():
    p,f,d,q=setup();t=plan(p,f,d,q)
    return start(p,p["sha256"],f,f["sha256"],d,d["sha256"],t,t["sha256"],cases("eco-root"))

def observations(prefix,reverse=False):
    out=[]
    for i in range(8):
        x=i%2;y=1-x
        # In missing structural scope A knows what S cannot infer.
        # In the other scope S can correct A. Temporal distinguishes them.
        missing=i<4
        label=x if missing else y
        if reverse:label=1-label
        out.append({"id":prefix+str(i),"source_ref":prefix+"ref"+str(i),
                    "views":{"CAUSAL":str(x),"SEMANTIC":str(y),
                             "STRUCTURAL":None if missing else "1",
                             "TEMPORAL":"a_scope" if missing else "b_scope"},
                    "claims":{"CAUSAL":x,"SEMANTIC":y,"STRUCTURAL":None,"TEMPORAL":None},
                    "label":label})
    return out

def freeze(s,rows=None):
    return freeze_round(s,s["sha256"],observations("eco-diag") if rows is None else rows)

def advance(s,p,h=None):
    return evaluate_round(s,s["sha256"],p,p["sha256"],observations("eco-fresh") if h is None else h)

class CoevolutionTests(unittest.TestCase):
    def test_bidirectional_correction(self):
        s=root();p=freeze(s);u=advance(s,p)
        r=u["record"]["history"][-1]
        self.assertEqual(r["status"],"RECIPROCAL_REPAIR_SUPPORTED")
        self.assertIn(["CAUSAL","SYNTHESIS"],r["mutual_edges"])
        self.assertIn(["SYNTHESIS","CAUSAL"],r["mutual_edges"])
        self.assertEqual(len(r["reports"]["CAUSAL"]["comparison"]["gains"]),4)
        self.assertEqual(len(r["reports"]["SYNTHESIS"]["comparison"]["gains"]),4)

    def test_root_retained_and_new_version_not_global_authority(self):
        s=root();u=advance(s,freeze(s))
        self.assertTrue(set(s["record"]["versions"])<=set(u["record"]["versions"]))
        self.assertFalse(u["record"]["action_authorized"])
        r=inspect(u,u["sha256"],observations("review"))["record"]
        self.assertGreater(len(r["versions"]),3)
        self.assertEqual(r["use"],"REVIEW_NOT_FRESH_VALIDATION")

    def test_reversed_labels_reject_repairs(self):
        s=root();u=advance(s,freeze(s),observations("eco-fresh",True))
        self.assertEqual(u["record"]["active"],s["record"]["active"])
        self.assertEqual(u["record"]["history"][-1]["status"],"NO_SUPPORTED_REPAIR")

    def test_regression_blocks_despite_gains(self):
        s=root();p=freeze(s);h=observations("eco-fresh");h[4]["label"]=h[4]["claims"]["CAUSAL"]
        u=advance(s,p,h);r=u["record"]["history"][-1]["reports"]["CAUSAL"]
        self.assertTrue(r["comparison"]["gains"])
        self.assertTrue(r["comparison"]["regressions"])
        self.assertEqual(r["status"],"REPAIR_NOT_SUPPORTED")

    def test_historical_regression_not_eligible(self):
        s=root();p=freeze(s)
        for c in p["record"]["candidates"]:
            if c["retrospective"]["regressions"]:self.assertFalse(c["eligible"])

    def test_reuse_rejected(self):
        s=root();p=freeze(s)
        with self.assertRaises(ValueError):advance(s,p,observations("eco-diag"))
        u=advance(s,p)
        with self.assertRaises(ValueError):freeze(u)

    def test_source_reference_reuse(self):
        s=root();p=freeze(s);h=observations("eco-fresh");h[0]["source_ref"]="eco-diagref0"
        with self.assertRaises(ValueError):advance(s,p,h)

    def test_tampering(self):
        s=root();p=freeze(s);bad=copy.deepcopy(p);bad["record"]["selected"]={}
        with self.assertRaises(ValueError):evaluate_round(s,s["sha256"],bad,p["sha256"],observations("eco-fresh"))

    def test_second_generation_no_forced_repair(self):
        s=root();u=advance(s,freeze(s))
        p=freeze(u,observations("eco-diag2"))
        self.assertNotIn("CAUSAL",p["record"]["selected"])
        self.assertNotIn("SYNTHESIS",p["record"]["selected"])
        v=advance(u,p,observations("eco-fresh2"))
        self.assertEqual(len(v["record"]["history"]),2)
        self.assertEqual(v["record"]["active"]["SYNTHESIS"],u["record"]["active"]["SYNTHESIS"])
