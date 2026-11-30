import sys,unittest
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
from test_method_evolution_v21 import evolved
from test_metacognition_v22 import historical,fresh,case,LEGACY
from metacognition_v22 import learn,freeze
from curiosity_v23 import generate,select,evaluate,STRATEGIES

def build():
    e=evolved();m=learn(e,e["sha256"],historical())
    cases=fresh()+[case("shift-context",(1,0,0),True,LEGACY)]
    p=freeze(m,m["sha256"],[c["task"]["task_id"] for c in cases])
    a=generate(e,e["sha256"],m,m["sha256"],p,p["sha256"],cases)
    return e,a

def pick(a,budget=21,completed=(),task="experiment"):
    return select(a,a["sha256"],task,budget=budget,allowed_methods=STRATEGIES,completed=completed)

class CuriosityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.e,cls.a=build()
    def test_questions_from_history(self):
        qs=self.a["record"]["questions"]
        self.assertEqual(len(qs),3)
        self.assertEqual(sum(q["kind"]=="CROSSED_CONTEXT" for q in qs),2)
        self.assertEqual(sum(q["kind"]=="FAILURE_REPLICATION" for q in qs),1)
        self.assertTrue(all(q["max_probe_cost"]==7 and q["priority"]=="1/7" for q in qs))
    def test_unknown_combinations_not_observed(self):
        qs=[q for q in self.a["record"]["questions"] if q["kind"]=="CROSSED_CONTEXT"]
        self.assertEqual({(q["context"]["source_family"],q["context"]["protocol_revision"]) for q in qs},{("lab-a","r2"),("lab-b","r1")})
        self.assertTrue(all({x["ordering"] for x in q["predictions"]}=={-1,1} for q in qs))
    def test_paired_evaluation_discriminates(self):
        p=pick(self.a);q=p["record"]["question"]
        for shift in (False,True):
            c=case("experiment",(1,1,0),shift,q["context"])
            x=evaluate(self.e,self.e["sha256"],self.a,self.a["sha256"],p,p["sha256"],c)["record"]
            self.assertEqual(x["answer"],"ONE_PREDICTION_MATCHED")
            self.assertEqual(x["actual_probe_cost"],7)
            self.assertFalse(x["action_authorized"])
    def test_completed_not_repeated_and_cost(self):
        p=pick(self.a);q=p["record"]["question"]
        x=evaluate(self.e,self.e["sha256"],self.a,self.a["sha256"],p,p["sha256"],case("experiment",(1,1,0),True,q["context"]))
        y=pick(self.a,21,(x,),task="next")["record"]
        self.assertNotEqual(y["question"]["id"],q["id"])
        self.assertEqual(y["prior_spent"],7)
        self.assertIsNone(pick(self.a,13,(x,),task="next")["record"]["question"])
    def test_budget_and_permissions(self):
        self.assertIsNone(pick(self.a,6)["record"]["question"])
        p=select(self.a,self.a["sha256"],"new",budget=21,allowed_methods=("fast",))
        self.assertIsNone(p["record"]["question"])
    def test_wrong_context(self):
        p=pick(self.a);c=case("experiment",(1,1,0),True,{"source_family":"other","protocol_revision":"r9"})
        with self.assertRaises(ValueError):evaluate(self.e,self.e["sha256"],self.a,self.a["sha256"],p,p["sha256"],c)
    def test_known_task(self):
        with self.assertRaises(ValueError):pick(self.a,task="hist-a1")
    def test_tamper(self):
        a=deepcopy(self.a);a["record"]["questions"][0]["priority"]="100"
        with self.assertRaises(ValueError):pick(a) if a["sha256"]==self.a["sha256"] else None
    def test_deterministic(self):
        self.assertEqual(self.a,build()[1])

if __name__=="__main__":unittest.main()
