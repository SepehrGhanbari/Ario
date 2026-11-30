"""End-to-end exercise of the actual Planner CLI, with retained SCM records."""
import copy
from fractions import Fraction as F
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"implementation"))
sys.path.extend(str(ROOT/"research"/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.5"))
import causal_scm
import scm_extensions
import experiment_design
import adaptive_design
from adaptive_fixtures import marker_case,routing_case
from research import ario_scm_adaptive_record as bridge

MODULES={m.__name__:m for m in (scm_extensions,experiment_design,adaptive_design)}


class PlannerSCMTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.ledger=self.root/"ledger.jsonl"
        self.ledger.write_text("original ledger bytes\n",encoding="utf-8")

    def record(self,fixture=marker_case):
        return bridge.plan(causal_scm,MODULES,*fixture(),F(1,2),F(1,8),2,
                 assumptions=["declared synthetic conditional IID"],
                 evidence_refs=["public synthetic law"])

    def cli(self,request,*flags,ok=True):
        path=self.root/"request.json"
        path.write_text(json.dumps(request),encoding="utf-8")
        result=subprocess.run([sys.executable,"-B",str(ROOT/"implementation/ario_planner.py"),
            "--scm-request",str(path),"--workspace",str(self.root),"--ledger",str(self.ledger),*flags],
            cwd=self.root,capture_output=True,text=True,encoding="utf-8",timeout=30)
        self.assertEqual(self.ledger.read_text(encoding="utf-8"),"original ledger bytes\n")
        if ok:
            self.assertEqual(result.returncode,0,result.stderr)
            parsed=json.loads(result.stdout)
            self.assertFalse(parsed["execution_started"])
            self.assertIsNone(parsed["workflow"])
            return parsed
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertFalse(result.stdout)

    def step(self,parent,design,value,ref="measurement-1",**kw):
        return self.cli({"record":parent,"observation":{"design_id":design,
                  "outcome":[[value]],"evidence_ref":ref}},**kw)

    def test_real_planner_changes_next_task_on_same_initial_plan(self):
        record=self.record(routing_case)
        self.assertEqual(self.cli({"record":record})["task"]["design"]["id"],"R")
        left=self.step(record,"R",0)
        right=self.step(record,"R",1)
        self.assertEqual(left["task"]["design"]["id"],"L")
        self.assertEqual(right["task"]["design"]["id"],"H")
        self.assertEqual(left["record"]["parent_record_sha256"],record["record_sha256"])
        self.assertEqual(right["record"]["parent_record_sha256"],record["record_sha256"])
        final=self.step(left["record"],"L",1,"measurement-2")
        self.assertEqual(final["task"]["kind"],"STOP_RESEARCH")

    def test_stop_continue_and_review_routes(self):
        record=self.record()
        self.assertEqual(self.step(record,"diagnostic","a")["task"]["kind"],"STOP_RESEARCH")
        self.assertEqual(self.step(record,"diagnostic","?")["task"]["kind"],"PROPOSE_EXPERIMENT")
        review=self.step(record,"diagnostic","new")
        self.assertEqual(review["task"]["kind"],"REVIEW_MODEL_SET")
        self.assertEqual(review["task"]["retained_history"][0]["outcome"],[["new"]])
        self.step(review["record"],"diagnostic","?","measurement-2",ok=False)

    def test_reject_forged_decision_and_wrong_observation(self):
        record=self.record()
        forged=copy.deepcopy(record)
        forged["next_task"]={"kind":"STOP_RESEARCH"}
        self.cli({"record":forged},ok=False)
        self.step(record,"wrong","a",ok=False)
        self.step(record,"diagnostic","bad",ok=False)
        self.cli({"record":record},"--execute",ok=False)

    def test_preflight_cartesian_bound(self):
        record=self.record()
        record["inputs"]["models"][0]["exogenous"]=[
            ["V"+str(i),list("abcdefgh")] for i in range(8)]
        self.cli({"record":record},ok=False)


if __name__=="__main__":
    unittest.main()
