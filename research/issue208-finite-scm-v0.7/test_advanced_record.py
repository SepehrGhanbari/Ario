"""Exercise existing lab methods through the same inspectable record contract."""
import copy
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5"))
sys.path.insert(0,str(ROOT.parent/"implementation"))
import causal_scm as engine
import scm_extensions
import sensitivity
import experiment_design
import hypothesis
from frontdoor_fixtures import frontdoor_world, observationally_equivalent_no_effect
from design_fixtures import case as design_case
from revision_fixtures import case as revision_case
from research import ario_scm_advanced_record as bridge

MODULES={m.__name__:m for m in (scm_extensions,sensitivity,experiment_design,hypothesis)}
META={"assumptions":["declared synthetic models and population laws"],
      "evidence_refs":["issue208/public development fixtures"]}


class AdvancedRecordTests(unittest.TestCase):
    def verify(self,r):
        self.assertEqual(bridge.replay(engine,MODULES,r),r)
        self.assertEqual(r["authority"],"NONE")
        self.assertEqual(r["action_authorization"],"NONE")
        self.assertEqual(r["candidate_set_completeness"],"UNVERIFIED")
        self.assertEqual(r["real_world_causal_truth"],"NOT_ESTABLISHED")

    def test_selection_bounds_and_tipping(self):
        a=frontdoor_world()
        r=bridge.selection(engine,MODULES,a.distribution(("X","Y")),F(3,8),F(1,8),**META)
        self.verify(r)
        self.assertEqual(r["result"]["tipping"]["delta"],"3/8")
        self.assertEqual(r["result"]["decision"],"THRESHOLD_NOT_ROBUST")
        self.assertIn("tuple_key_entries",r["result"]["bounds"]["lower_witness"])

    def test_structural_mixture_kept_distinct(self):
        a,b=frontdoor_world(),observationally_equivalent_no_effect()
        r=bridge.mixture(engine,MODULES,a,[b],a.distribution(("X","M","Y")),
                         ("X","M","Y"),F(1,2),F(1,8),**META)
        self.verify(r)
        self.assertEqual(r["result"]["bounds"]["lower"],"1/8")
        self.assertEqual(r["result"]["tipping"]["epsilon"],"1/2")
        self.assertEqual(r["result"]["decision"],"THRESHOLD_NOT_ROBUST")

    def test_design_uses_existing_utility_and_harm_gates(self):
        m,p,o,d=design_case()
        r=bridge.fixed_design(engine,MODULES,m,p,o,("X","M","Y"),d,
                              F(1,8),F(1,32),F(2),**META)
        self.verify(r)
        self.assertEqual(r["result"]["selected"],"x1_y")
        rejected={x["id"]:x["reasons"] for x in r["result"]["designs"]}
        self.assertIn("HARM_BUDGET_EXCEEDED",rejected["m1_y_high_harm"])
        self.assertIn("HARM_UNKNOWN",rejected["unknown_harm"])

    def test_revision_keeps_training_and_holdout_separate(self):
        m,t,h,d=revision_case()
        r=bridge.revision(engine,MODULES,m,t,d,F(1,16),1,holdout=h,**META)
        self.verify(r)
        rev=r["result"]["revision"]
        self.assertEqual(rev["status"],"NEW_HYPOTHESES_COMPATIBLE")
        self.assertEqual(len(rev["survivors"]),4)
        self.assertEqual(set(r["result"]["survivor_effects"].values()),{"1/4","1/2","3/4"})
        self.assertEqual(r["result"]["ranking"]["selected"],"x1")
        passing=[k for k,v in r["result"]["holdout"].items() if not v]
        self.assertEqual(len(passing),2)
        self.assertEqual({r["result"]["survivor_effects"][k] for k in passing},{"1/2"})
        self.assertEqual(len(r["inputs"]["training"]),2)

    def test_replay_rejects_modified_claim(self):
        r=bridge.selection(engine,MODULES,frontdoor_world().distribution(("X","Y")),0,0,**META)
        altered=copy.deepcopy(r)
        altered["result"]["decision"]="FAKE"
        with self.assertRaises(ValueError):
            bridge.replay(engine,MODULES,altered)
        altered=copy.deepcopy(r)
        altered["inputs"]["delta"]="1"
        with self.assertRaises(ValueError):
            bridge.replay(engine,MODULES,altered)

    def test_incompatible_or_missing_assumptions_never_become_positive(self):
        with self.assertRaises(ValueError):
            bridge.selection(engine,MODULES,{(0,0):1},0,0,assumptions=[],evidence_refs=["fixture"])
        r=bridge.selection(engine,MODULES,{(0,0):1},0,0,**META)
        self.verify(r)
        self.assertEqual(r["result"]["bounds"]["status"],"POSITIVITY_VIOLATION")


if __name__=="__main__":
    unittest.main()
