import sys,unittest
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
from test_method_evolution_v21 import evolved,novel
from metacognition_v22 import learn,choose,freeze,validate

LEGACY={"source_family":"lab-a","protocol_revision":"r1"}
NEW={"source_family":"lab-b","protocol_revision":"r2"}
UNKNOWN={"source_family":"lab-c","protocol_revision":"r3"}

def case(tid,coeff,shift,context,budget=16):
    return {"task":novel(tid,coeff,shift),"context":dict(context),"budget":budget}

def historical():
    return [case("hist-a1",(1,0,1),False,LEGACY),case("hist-a2",(0,1,0),False,LEGACY),
            case("hist-b1",(1,0,1),True,NEW),case("hist-b2",(0,1,0),True,NEW)]

def fresh():
    return [case("fresh-a1",(1,1,1),False,LEGACY),case("fresh-a2",(0,0,1),False,LEGACY),
            case("fresh-b1",(1,1,1),True,NEW),case("fresh-b2",(0,0,1),True,NEW)]

def score(e,m,cases):
    p=freeze(m,m["sha256"],[c["task"]["task_id"] for c in cases])
    return validate(e,e["sha256"],m,m["sha256"],p,p["sha256"],cases)

class MetacognitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.e=evolved();cls.m=learn(cls.e,cls.e["sha256"],historical())
    def test_contextual_choice_before_outcome(self):
        a=choose(self.m,self.m["sha256"],"new-a",LEGACY,budget=16)["record"]
        b=choose(self.m,self.m["sha256"],"new-b",NEW,budget=16)["record"]
        self.assertEqual(a["selected"],"fast")
        self.assertIn(b["selected"],("expanded","adaptive"))
        self.assertEqual((a["support"],b["support"]),(2,2))
    def test_real_replayed_cost_and_errors(self):
        h=self.m["record"]["history"]
        self.assertEqual(h[0]["outcomes"]["fast"]["score"]["probes"],3)
        self.assertGreater(h[2]["outcomes"]["fast"]["score"]["wrong"],0)
        self.assertTrue(h[0]["outcomes"]["fast"]["forecast_sha256"])
    def test_fresh_utility_gain(self):
        r=score(self.e,self.m,fresh());x=r["totals"]["contextual"]
        self.assertEqual(r["status"],"CONTEXTUAL_ROUTING_SUPPORTED_ON_ROSTER")
        self.assertEqual((x["correct"],x["wrong"],x["probes"],x["utility"]),(64,0,14,36))
        self.assertGreater(x["utility"],r["totals"]["pooled"]["utility"])
        self.assertFalse(r["runtime_registration"])
    def test_shift_falsifies_intuition(self):
        cases=fresh()+[case("shift-context",(1,0,0),True,LEGACY)]
        r=score(self.e,self.m,cases)
        self.assertEqual(r["status"],"CONTEXTUAL_ROUTING_REJECTED")
        self.assertGreater(r["totals"]["contextual"]["wrong"],0)
        self.assertEqual(r["tasks"][-1]["modes"]["contextual"]["revision_signal"],"REVIEW_METHOD_OR_CONTEXT")
    def test_unknown_context_fallback(self):
        self.assertEqual(choose(self.m,self.m["sha256"],"new",UNKNOWN,budget=16)["record"]["selected"],"empirical")
        self.assertEqual(choose(self.m,self.m["sha256"],"new",UNKNOWN,budget=4)["record"]["selected"],"abstain")
    def test_budget_enforced(self):
        self.assertEqual(choose(self.m,self.m["sha256"],"new",NEW,budget=2)["record"]["selected"],"abstain")
        r=choose(self.m,self.m["sha256"],"new",NEW,budget=3)["record"]
        self.assertEqual(r["selected"],"abstain")
    def test_metadata_permutation_changes_choice(self):
        swapped=historical()
        for c in swapped:c["context"]=dict(NEW if c["context"]==LEGACY else LEGACY)
        m=learn(self.e,self.e["sha256"],swapped)
        self.assertNotEqual(choose(m,m["sha256"],"new",LEGACY,budget=16)["record"]["selected"],"fast")
    def test_history_tamper(self):
        q=deepcopy(self.m);q["record"]["history"][0]["outcomes"]["fast"]["utility"]="100"
        with self.assertRaises(ValueError):choose(q,self.m["sha256"],"new",LEGACY,budget=16)
    def test_reuse_rejected(self):
        with self.assertRaises(ValueError):freeze(self.m,self.m["sha256"],["hist-a1","fresh"])
    def test_missing_roster(self):
        f=fresh();p=freeze(self.m,self.m["sha256"],[c["task"]["task_id"] for c in f])
        with self.assertRaises(ValueError):validate(self.e,self.e["sha256"],self.m,self.m["sha256"],p,p["sha256"],f[:-1])
    def test_determinism(self):
        self.assertEqual(self.m,learn(self.e,self.e["sha256"],list(reversed(historical()))))
        self.assertEqual(score(self.e,self.m,fresh()),score(self.e,self.m,list(reversed(fresh()))))

if __name__=="__main__":unittest.main()
