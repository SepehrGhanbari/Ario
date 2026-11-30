"""Public regression using the original SCM engine, not a new evaluator."""
import copy
from fractions import Fraction
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "implementation"))
import causal_scm as engine
from fixtures import m1_x_causes_y, m2_shared_cause, m3_reverse_causation
from research import ario_scm_research_record as bridge


class RecordTests(unittest.TestCase):
    def make(self, models=None, **kwargs):
        arguments = {"assumptions":["declared exact synthetic population law"],
                     "evidence_refs":["issue208/v0.1/public-fixture"]}
        arguments.update(kwargs)
        return bridge.assess(engine, models if models is not None else
            [m1_x_causes_y(),m2_shared_cause(),m3_reverse_causation()],
            ("X","Y"), {(0,0):Fraction(1,2),(1,1):Fraction(1,2)},
            "X","Y", **arguments)

    def test_original_observational_equivalence_is_preserved(self):
        r = self.make()
        self.assertEqual(r["result"]["status"],"NOT_IDENTIFIABLE_WITHIN_DECLARED_MODEL_SET")
        self.assertEqual(r["result"]["effect_values"],["0","1"])
        self.assertEqual(r["candidate_set_completeness"],"UNVERIFIED")
        self.assertEqual(r["action_authorization"],"NONE")
        self.assertEqual(bridge.replay(engine,r),r)

    def test_single_candidate_is_not_universal_identification(self):
        r = self.make([m1_x_causes_y()])
        self.assertEqual(r["result"]["status"],"IDENTIFIED_WITHIN_DECLARED_MODEL_SET")
        self.assertEqual(r["real_world_causal_truth"],"NOT_ESTABLISHED")

    def test_record_binds_assumptions_models_and_results(self):
        r = self.make()
        for field,value in [("assumptions",["changed"]),("action_authorization","YES")]:
            altered = copy.deepcopy(r)
            altered[field] = value
            with self.assertRaises(ValueError):
                bridge.replay(engine,altered)
        altered = copy.deepcopy(r)
        altered["result"]["effect_values"] = ["1"]
        with self.assertRaises(ValueError):
            bridge.replay(engine,altered)
        self.assertNotEqual(r["record_sha256"],self.make(assumptions=["other"])["record_sha256"])

    def test_order_invariant_and_duplicate_rejected(self):
        self.assertEqual(self.make(),self.make([m3_reverse_causation(),m2_shared_cause(),m1_x_causes_y()]))
        with self.assertRaises(ValueError):
            self.make([m1_x_causes_y(),m1_x_causes_y()])

    def test_invalid_law_and_missing_assumptions(self):
        with self.assertRaises(ValueError):
            self.make(assumptions=[])
        with self.assertRaises(ValueError):
            bridge.assess(engine,[m1_x_causes_y()],("X","Y"),{(0,0):1.0},
                 "X","Y",assumptions=["synthetic"],evidence_refs=["fixture"])


if __name__ == "__main__":
    unittest.main()
