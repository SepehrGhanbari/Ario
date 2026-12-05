import sys,unittest
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
from test_imagination_v24 import build
from constructive_futures_v25 import invent,DIST,EVENT
from goal_critique_v26 import alternatives,critique,revise

def make():
    w=build();p=invent(w,w["sha256"],ready_indices=(0,1),costs={"design":1,"qualify":2,"integrate":1,"derive":1})
    return alternatives(w,w["sha256"],p,p["sha256"])

def scenario(name="initial",width=4,burden=10,budget=9,slots=(2,3)):
    return {"id":name,"budget":budget,"permitted_new_slots":list(slots),"max_joint_width":width,
            "stakeholders":{"researcher":{"law_gain":2,"event_gain":8,"new_slot_burden":0,"joint_slot_burden":0,"burden_limit":10,"weight":1},
                            "participant":{"law_gain":0,"event_gain":0,"new_slot_burden":1,"joint_slot_burden":1,"burden_limit":burden,"weight":1}}}
def assess(a,*ss):return critique(a,a["sha256"],ss)
class GoalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.a=make()
    def test_initial_combined_goal(self):
        r=assess(self.a,scenario())["record"]
        self.assertEqual(set(r["selected"]["candidate"]["capabilities"]),{DIST,EVENT})
        self.assertEqual(r["selected"]["candidate"]["cost"],9)
        self.assertEqual(r["selected"]["worst_score"],9)
    def test_new_goal_generated_not_in_parent(self):
        r=assess(self.a,scenario(width=2))["record"]
        c=r["selected"]["candidate"]
        self.assertEqual(c["origin"],"NEW_PARTIAL_GOAL")
        self.assertEqual(c["distinct_laws"],6)
        self.assertEqual(c["cost"],5)
        self.assertEqual(r["selected"]["worst_score"],2)
    def test_revise_on_new_constraints(self):
        p=assess(self.a,scenario())
        q=revise(self.a,self.a["sha256"],p,p["sha256"],[scenario("new",width=2)],evidence_id="declared-new-limit")["record"]
        self.assertEqual(q["status"],"GOAL_REVISED")
        self.assertIn(["new","JOINT_WIDTH"],q["prior_under_new_conditions"]["violations"])
        self.assertEqual(q["new_goal"]["origin"],"NEW_PARTIAL_GOAL")
        self.assertFalse(q["action_authorized"])
    def test_robust_uncertainty(self):
        x=assess(self.a,scenario(),scenario("restrictive",width=2))["record"]
        self.assertEqual(x["selected"]["candidate"]["distinct_laws"],6)
    def test_hard_burden_not_offset_by_benefit(self):
        s=scenario(burden=0);s["stakeholders"]["researcher"]["event_gain"]=1000
        r=assess(self.a,s)["record"]
        self.assertEqual(r["status"],"NO_CHANGE_PREFERRED")
        self.assertTrue(any(any("STAKEHOLDER_BURDEN" in v[1] for v in x["violations"]) for x in r["assessments"]))
    def test_permission_withdrawal(self):
        p=assess(self.a,scenario())
        q=revise(self.a,self.a["sha256"],p,p["sha256"],[scenario("withdrawal",slots=())],evidence_id="declared-withdrawal")["record"]
        self.assertEqual(q["status"],"GOAL_WITHDRAWN")
    def test_negative_value_even_if_feasible(self):
        s=scenario()
        s["stakeholders"]["researcher"]["law_gain"]=0;s["stakeholders"]["researcher"]["event_gain"]=0
        self.assertEqual(assess(self.a,s)["record"]["status"],"NO_CHANGE_PREFERRED")
    def test_pareto_retained(self):
        r=assess(self.a,scenario())["record"]
        self.assertIn(r["selected"]["candidate"]["id"],r["pareto_ids"])
        self.assertGreater(len(r["pareto_ids"]),1)
    def test_retain_unchanged(self):
        p=assess(self.a,scenario())
        q=revise(self.a,self.a["sha256"],p,p["sha256"],[scenario("same")],evidence_id="same-conditions")
        self.assertEqual(q["record"]["status"],"GOAL_RETAINED")
    def test_tamper(self):
        p=assess(self.a,scenario());q=deepcopy(p);q["record"]["selected"]["worst_score"]=999
        with self.assertRaises(ValueError):revise(self.a,self.a["sha256"],q,p["sha256"],[scenario()],evidence_id="x")
    def test_determinism(self):
        self.assertEqual(self.a,make())
        self.assertEqual(assess(self.a,scenario(),scenario("b",width=2)),assess(self.a,scenario("b",width=2),scenario()))

if __name__=="__main__":unittest.main()
