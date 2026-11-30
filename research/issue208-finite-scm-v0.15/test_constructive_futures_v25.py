import sys,unittest
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
from test_imagination_v24 import build
from constructive_futures_v25 import invent,plan,replay,DIST,EVENT,KINDS

COST={"design":1,"qualify":2,"integrate":1,"derive":1}
def make(ready=(0,1)):
    w=build()
    return invent(w,w["sha256"],ready_indices=ready,costs=COST)
def pick(x,budget=9,slots=(0,1,2,3),kinds=KINDS):
    return plan(x,x["sha256"],budget=budget,allowed_kinds=kinds,allowed_slots=slots)

class ConstructiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.x=make()
    def test_invent_goals_from_gaps(self):
        r=self.x["record"]
        self.assertEqual(r["baseline_metrics"]["distinct_laws"],1)
        self.assertFalse(r["baseline_metrics"]["event_decidable"])
        self.assertEqual({tuple(g["capabilities"]) for g in r["goals"]},{(DIST,),(EVENT,),(DIST,EVENT)})
        self.assertNotIn(DIST,r["initial_facts"])
    def test_backward_combined_future(self):
        s=pick(self.x)["record"]["selected"]
        self.assertEqual(s["goal"]["capabilities"],[DIST,EVENT])
        self.assertEqual(s["cost"],9)
        self.assertEqual(len(s["actions"]),7)
        self.assertTrue({DIST,EVENT}<=set(s["final_facts"]))
    def test_budget_smaller_future(self):
        s=pick(self.x,5)["record"]["selected"]
        self.assertEqual(s["goal"]["capabilities"],[DIST])
        self.assertEqual(s["cost"],5)
        self.assertIsNone(pick(self.x,4)["record"]["selected"])
    def test_permissions(self):
        s=pick(self.x,9,(0,1,2))["record"]["selected"]
        self.assertEqual(s["goal"]["capabilities"],[DIST])
        self.assertIsNone(pick(self.x,9,kinds=("integrate","derive"))["record"]["selected"])
    def test_existing_future_not_reinvented(self):
        self.assertEqual(make((0,1,2,3))["record"]["goals"],[])
    def test_replay_success_is_not_actual(self):
        p=pick(self.x);s=p["record"]["selected"]
        z=replay(self.x,self.x["sha256"],p,p["sha256"],[True]*len(s["actions"]))["record"]
        self.assertEqual(z["status"],"SIMULATED_GOAL_REACHED")
        self.assertFalse(z["actual_capabilities_changed"])
        self.assertFalse(z["action_authorized"])
        self.assertEqual(z["spent"],9)
    def test_failed_qualification_does_not_create_capability(self):
        p=pick(self.x);s=p["record"]["selected"];i=next(i for i,a in enumerate(s["actions"]) if a.startswith("qualify:"))
        z=replay(self.x,self.x["sha256"],p,p["sha256"],[True]*i+[False])["record"]
        self.assertEqual(z["status"],"SIMULATED_PATH_FAILED")
        self.assertNotIn("access:"+s["actions"][i].split(":")[1],z["simulated_facts"])
        with self.assertRaises(ValueError):replay(self.x,self.x["sha256"],p,p["sha256"],[True]*i+[False,True])
    def test_incomplete(self):
        p=pick(self.x)
        self.assertEqual(replay(self.x,self.x["sha256"],p,p["sha256"],[])["record"]["status"],"SIMULATION_INCOMPLETE")
    def test_changed_cost_changes_feasibility(self):
        w=build();x=invent(w,w["sha256"],ready_indices=(0,1),costs={**COST,"qualify":5})
        self.assertIsNone(pick(x,7)["record"]["selected"])
    def test_tamper(self):
        p=pick(self.x);q=deepcopy(p);q["record"]["selected"]["cost"]=0
        with self.assertRaises(ValueError):replay(self.x,self.x["sha256"],q,p["sha256"],[])
    def test_determinism(self):
        self.assertEqual(self.x,make());self.assertEqual(pick(self.x),pick(self.x))

if __name__=="__main__":unittest.main()
