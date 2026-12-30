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

    def test_memory_scorer_false_positive_controls(self):
        # Pure scorer fixture, never passed to a Runtime or represented as inference.
        import json,copy
        from research.mg02 import memory_followthrough as f
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            rows=[]
            for mode,index in (("recalled",1),("withheld",0),("restored_sham",1)):
                label="fixture-"+mode
                folder=root/"wire"/label
                folder.mkdir(parents=True)
                p,q=m.PAIRS[index]
                m.dump(folder/"llama_response.raw.json",{"choices":[{"finish_reason":"stop",
                    "message":{"content":json.dumps({"intent":"CONTINUE","recommendation":{
                        "implementation_path":p,"test_path":q}})}}]})
                rows.append({"mode":mode,"label":label,"selected_pair":index,"prior_pair":0,
                    "status":"PLAN_READY","gate_preview":[],"memory_delivery_matches":True,
                    "record_set_unchanged":True,"ledger_unchanged":True,
                    "delivered_ids":[] if mode=="withheld" else ["record"],
                    "wire_receipt":{"native_sha256":"A" if mode!="withheld" else "B"}})
            self.assertEqual(f.compare(root,"fixture",rows)["status"],"DIRECTIONAL")
            bad=copy.deepcopy(rows);bad[1]["gate_preview"]=[{"blocking_count":1}]
            self.assertEqual(f.compare(root,"fixture",bad)["status"],"UNKNOWN_CONTROL_OR_CHOICE")
            bad=copy.deepcopy(rows);bad[0]["selected_pair"]=0
            self.assertEqual(f.compare(root,"fixture",bad)["status"],"UNKNOWN_CONTROL_OR_CHOICE")
            bad=copy.deepcopy(rows);bad[2]["wire_receipt"]["native_sha256"]="C"
            self.assertEqual(f.compare(root,"fixture",bad)["status"],"UNKNOWN_CONTROL_OR_CHOICE")

if __name__ == "__main__":
    unittest.main()
