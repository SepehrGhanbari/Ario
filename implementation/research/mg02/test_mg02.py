"""Structural tests only; no synthetic agent or model inference."""
import tempfile
import unittest
from pathlib import Path

from research.mg02 import run_mg02 as m
from core.planner_experience import Experience
from ario_workflow import run_workflow

class TestMG02(unittest.TestCase):
    def test_fixture_mapping_and_priority_flip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for family in m.R_FAMILIES:
                for high in (0,1):
                    w=p/(family+str(high))
                    priorities=[1,1]
                    priorities[high]=9
                    self.assertEqual(len(m.make_workspace(w,family,priorities)),4)
                    self.assertEqual(tuple(m.planner.eligible_source_review_pairs(w)),m.PAIRS)
                    for i,pair in enumerate(m.PAIRS):
                        for rel in pair:
                            self.assertIn(f"PRIORITY = {priorities[i]}",(w/rel).read_text())
    def test_native_plumbing_only_explicit_non_model_recommendation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            root=p/"w"
            m.make_workspace(root,"archive")
            a,b=m.PAIRS[0]
            # Explicit fixture for integration plumbing only: NOT a model response.
            rec={"implementation_path":a,"test_path":b,
                 "engineering_question":"Does the validation cover negative input?",
                 "rationale":"Check the untested negative boundary."}
            w=m.planner.prepare_validated_workflow(m.MEM_GOAL,rec,root)["workflow"]
            ledger=p/"native.jsonl"
            record_dir=p/"exp"
            exp=Experience(record_dir,root,ledger,m.MEM_GOAL)
            try:
                self.assertFalse(ledger.exists())
                self.assertEqual(exp.context,[])
                self.assertEqual(set(m.planner._source_review_paths(w)),{a,b})
                exp.choice_only({"fixture":True},"MG02_EXTERNAL_PLAN_ONLY_HOLD",paths=[a,b])
                self.assertFalse(ledger.exists())
                decision=exp.begin(w,{"fixture":True},[a,b])
                with exp.execution_budget(decision):
                    outcome=run_workflow(w,root,ledger)
                self.assertEqual(outcome["status"],"COMPLETED")
                outcome_id=exp.finish(decision,outcome,None)
            finally:
                exp.close()
            reopened=Experience(record_dir,root,ledger,m.MEM_GOAL)
            try:
                self.assertEqual([r["record_sha256"] for r in reopened.context],[outcome_id])
                ledger_before=ledger.read_bytes()
                self.assertEqual(m.provenance(ledger,p)["tampered"],"LEDGER_PIN_MISMATCH")
                self.assertEqual(ledger_before,ledger.read_bytes())
            finally:
                reopened.close()
            wrong=Experience(record_dir,root,ledger,m.MEM_GOAL+" different")
            try:
                self.assertEqual(wrong.context,[])
            finally:
                wrong.close()

if __name__ == "__main__":
    unittest.main()
