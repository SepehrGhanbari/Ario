import sys,unittest
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
from test_imagination_v24 import build
from constructive_futures_v25 import invent
from goal_critique_v26 import alternatives
from perspective_futures_v27 import collaborate,revise,FEATURES

def profile(weights=None,limits=None):
    return {"weights":weights or {"knowledge":450,"event":350,"cost":100,"new_slots":50,"joint_width":50},
            "limits":limits or {"max_cost":9,"max_new_slots":2,"max_joint_width":4,"minimum_satisfaction":0}}
def scenario(participant_limit=None,unrepresented=None):
    return {"id":"declared-two-perspectives","budget":9,"permitted_new_slots":[2,3],"max_joint_width":4,
            "participants":{"researcher":profile(limits={"max_cost":9,"max_new_slots":2,"max_joint_width":4,"minimum_satisfaction":300}),
             "participant":profile({"knowledge":100,"event":50,"cost":200,"new_slots":400,"joint_width":250},
                participant_limit or {"max_cost":9,"max_new_slots":2,"max_joint_width":2,"minimum_satisfaction":500})},
            "unrepresented":unrepresented or []}
def make():
    w=build();p=invent(w,w["sha256"],ready_indices=(0,1),costs={"design":1,"qualify":2,"integrate":1,"derive":1})
    a=alternatives(w,w["sha256"],p,p["sha256"])
    return a
def assess(a,s=None):return collaborate(a,a["sha256"],s or scenario())

class PerspectiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.a=make()
    def test_different_views_and_shared_future(self):
        r=assess(self.a)["record"]
        self.assertTrue(r["perspective_conflicts"])
        self.assertNotEqual(r["participant_rankings"]["researcher"][0],r["participant_rankings"]["participant"][0])
        self.assertEqual(r["status"],"SHARED_FUTURE_WITHIN_DECLARED_SCOPE")
        self.assertEqual(r["selected"]["candidate"]["distinct_laws"],6)
        self.assertTrue(all(x["accepted"] for x in r["selected"]["participants"].values()))
    def test_explain_each_perspective(self):
        r=assess(self.a)["record"]
        p=r["selected"]["participants"]
        self.assertEqual(set(p),{"researcher","participant"})
        self.assertGreater(p["researcher"]["contributions"]["knowledge"],p["participant"]["contributions"]["knowledge"])
        self.assertGreater(p["participant"]["contributions"]["new_slots"],p["researcher"]["contributions"]["new_slots"])
    def test_hard_boundary_not_compensated(self):
        s=scenario({"max_cost":9,"max_new_slots":2,"max_joint_width":1,"minimum_satisfaction":0})
        s["participants"]["participant"]["weights"]={"knowledge":1000,"event":0,"cost":0,"new_slots":0,"joint_width":0}
        r=assess(self.a,s)["record"]
        self.assertFalse(r["selected"])
        self.assertTrue(any("MAX_JOINT_WIDTH" in x["participants"]["participant"]["violations"] for x in r["assessments"]))
    def test_no_shared_future(self):
        s=scenario({"max_cost":0,"max_new_slots":0,"max_joint_width":0,"minimum_satisfaction":1000})
        r=assess(self.a,s)["record"]
        self.assertEqual(r["status"],"NO_SHARED_FUTURE_WITHIN_DECLARED_OPTIONS")
        self.assertIsNone(r["selected"])
    def test_unrepresented_party_blocks_complete_claim(self):
        r=assess(self.a,scenario(unrepresented=["community-not-consulted"]))["record"]
        self.assertEqual(r["status"],"PROVISIONAL_SHARED_FUTURE_INCOMPLETE_COVERAGE")
        self.assertFalse(r["coverage"]["complete_claim"])
        self.assertEqual(r["consent"],"NOT_AUTHENTICATED")
    def test_no_change_is_candidate(self):
        r=assess(self.a)["record"]
        self.assertTrue(any(not x["candidate"]["capabilities"] for x in r["assessments"]))
    def test_revision_on_new_perspective(self):
        old=assess(self.a);s=scenario()
        s["participants"]["participant"]["limits"]["max_joint_width"]=0
        new=revise(self.a,self.a["sha256"],old,old["sha256"],s,evidence_id="new-declared-boundary")["record"]
        self.assertEqual(new["status"],"NO_SHARED_FUTURE")
        self.assertIsNotNone(new["prior_future_under_new_perspectives"])
    def test_retained_future_when_same(self):
        old=assess(self.a);new=revise(self.a,self.a["sha256"],old,old["sha256"],scenario(),evidence_id="same-perspectives")
        self.assertEqual(new["record"]["status"],"FUTURE_RETAINED")
    def test_weights_are_explicit_and_normalized(self):
        s=scenario();s["participants"]["participant"]["weights"]["knowledge"]=999
        with self.assertRaises(ValueError):assess(self.a,s)
    def test_two_perspectives_required(self):
        s=scenario();del s["participants"]["participant"]
        with self.assertRaises(ValueError):assess(self.a,s)
    def test_tamper(self):
        old=assess(self.a);q=deepcopy(old);q["record"]["selected"]["worst_satisfaction"]=1000
        with self.assertRaises(ValueError):revise(self.a,self.a["sha256"],q,old["sha256"],scenario(),evidence_id="x")
    def test_determinism_and_scope(self):
        self.assertEqual(self.a,make())
        self.assertEqual(assess(self.a),assess(self.a))
        r=assess(self.a)["record"]
        self.assertFalse(r["action_authorized"])
        self.assertEqual(r["coverage"]["represented"],["participant","researcher"])

if __name__=="__main__":unittest.main()
