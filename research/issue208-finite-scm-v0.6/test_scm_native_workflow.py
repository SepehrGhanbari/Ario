"""Real Planner CLI, native Workflow and retained Experience integration."""
import json
from fractions import Fraction as F
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"implementation"))
sys.path.extend(str(ROOT/"research"/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.5","0.7"))
import causal_scm as engine
import experiment_design as d
from adaptive_fixtures import routing_case, routing_world, parity_world
from test_planner_scm_revision import record, seeds, MODULES
from research import ario_scm_adaptive_record as adaptive
from core.planner_experience import Experience


class NativeSCMWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)

    def run_cli(self,root,study,*flags,code=0):
        root.mkdir(exist_ok=True)
        req=root/"study.json"
        req.write_text(json.dumps(study),encoding="utf-8")
        call=subprocess.run([sys.executable,"-B",str(ROOT/"implementation/ario_planner.py"),
            "--scm-simulation",str(req),"--workspace",str(root),"--ledger",str(root/"native.jsonl"),
            "--experience-dir",str(root/"experience"),*flags],
            capture_output=True,text=True,encoding="utf-8",timeout=60)
        self.assertEqual(call.returncode,code,call.stderr+"\n"+call.stdout[-1000:])
        return json.loads(call.stdout) if call.stdout else None

    def routing(self,world):
        r=adaptive.plan(engine,MODULES,*routing_case(),F(1,2),F(1,8),F(2),
            horizon=2,assumptions=["synthetic conditional fresh units"],evidence_refs=["synthetic population"])
        return {"record":r,"world":adaptive._model(engine,world),"quantiles":[["0"],["0"]]}

    def test_observed_execution_changes_next_executed_design_and_restart_replays(self):
        plans=[]
        for group,second in ((0,"L"),(1,"H")):
            root=self.base/str(group)
            study=self.routing(routing_world(group,1))
            first=self.run_cli(root,study,"--execute","--scm-max-new-steps","1")
            self.assertEqual(first["status"],"SCM_STUDY_STEP_LIMIT")
            self.assertEqual(first["new_workflows_executed"],1)
            self.assertEqual(first["steps"][0]["design_id"],"R")
            self.assertEqual(first["steps"][0]["feedback"]["observation"]["outcome"],[[group]])
            self.assertEqual(first["planner"]["task"]["design"]["id"],second)
            plans.append(study["record"])
            before=(root/"native.jsonl").read_bytes()
            prior={p.name:p.read_bytes() for p in (root/"experience").glob("*.experience.json")}
            final=self.run_cli(root,study,"--execute")
            self.assertEqual(final["status"],"SCM_STUDY_TERMINAL")
            self.assertEqual(final["new_workflows_executed"],1)
            self.assertEqual([x["design_id"] for x in final["steps"]],["R",second])
            self.assertEqual([x["source"] for x in final["steps"]],["REPLAYED_NATIVE_LEDGER","EXECUTED_NATIVE_WORKFLOW"])
            self.assertEqual(final["planner"]["task"]["kind"],"STOP_RESEARCH")
            ledger=root/"native.jsonl"
            after=ledger.read_bytes()
            self.assertTrue(after.startswith(before))
            self.assertEqual({p.name:p.read_bytes() for p in (root/"experience").glob("*.experience.json") if p.name in prior},prior)
            events=[json.loads(line) for line in after.splitlines()]
            native=[e for e in events if e["event"]=="STEP_OBSERVED"]
            self.assertEqual([e["observation"]["design_id"] for e in native],["R",second])
            self.assertTrue(all(e["tool"]=="scm_simulate" and e["status"]=="SUCCEEDED" for e in native))
            self.assertEqual(len(list((root/"experience").glob("*.experience.json"))),4)
            recalled=self.run_cli(root,study,"--execute","--scm-max-new-steps","0")
            self.assertEqual(recalled["new_workflows_executed"],0)
            self.assertEqual(recalled["planner"],final["planner"])
            self.assertEqual(ledger.read_bytes(),after)
            exp=Experience(root/"experience",root,ledger,"SCM synthetic study "+final["study_sha256"])
            try:
                self.assertEqual(len(exp.relevant),2)
                self.assertTrue(all(x["scm"]["observation_kind"]=="SYNTHETIC_COMPUTATIONAL_SAMPLE" for x in exp.relevant))
            finally:exp.close()
            import importlib.util
            from core.memory_consolidation import ConsolidationEngine
            from core.source_monitoring import SourceMonitoringGuard
            spec=importlib.util.spec_from_file_location("scm_live_projection",ROOT/"implementation/local_live_memory/ario_live_v09_1.py")
            live=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(live)
            memory=live.PlannerMemory(root/"experience",ledger,ConsolidationEngine,SourceMonitoringGuard)
            self.assertEqual(memory.refresh(),2)
            recalled_rows=memory.recall("SCM causal hypotheses")
            self.assertEqual(len(recalled_rows),2)
            events=[live.planner_event_view(r["planner_experience"]) for r in recalled_rows]
            self.assertEqual({e["scm_observation"]["design_id"] for e in events},{"R",second})
            self.assertTrue(all(e["scm_observation"]["claim_truth"]=="UNKNOWN" for e in events))
        self.assertEqual(plans[0],plans[1])

    def test_native_samples_trigger_revision_then_assess_new_hypotheses(self):
        model=seeds()[0]
        Eq=engine.StructuralEquation
        world=engine.FiniteSCM("outside-seeds",model.endogenous_domains,model.exogenous_domains,
            model.exogenous_distribution,{**model.equations,
                "Y":Eq("Y",("X","Z"),{(0,0):0,(0,1):0,(1,0):1,(1,1):0})})
        study={"record":record(),"world":adaptive._model(engine,world),"quantiles":[["1/2"],["0"]]}
        result=self.run_cli(self.base/"revised",study,"--execute")
        self.assertEqual(result["new_workflows_executed"],2)
        self.assertEqual(result["steps"][0]["feedback"]["observation"]["outcome"],[[1,0]])
        self.assertEqual(result["steps"][1]["feedback"]["observation"]["outcome"],[[0,1]])
        continuation=result["planner"]["revision"]
        self.assertEqual(len(continuation["transitions"]),1)
        final=continuation["transitions"][0]
        self.assertEqual(final["observation"]["outcome"],[[0,1]])
        self.assertEqual(final["remaining_steps"],0)
        self.assertEqual(final["remaining_cost"],"0")
        self.assertTrue(final["surviving_frozen_ids"])
        self.assertTrue(any(final["frozen_candidate_failures"].values()))
        self.assertEqual(final["real_world_causal_truth"],"NOT_ESTABLISHED")

    def test_native_failure_retained_no_silent_retry_and_explicit_execution(self):
        root=self.base/"failure"
        study=self.routing(parity_world(0,1))
        self.assertIsNone(self.run_cli(root,study,code=2))
        self.assertFalse((root/"native.jsonl").exists())
        first=self.run_cli(root,study,"--execute",code=1)
        self.assertEqual(first["status"],"SCM_EXECUTION_FAILED")
        self.assertEqual(first["new_workflows_executed"],1)
        raw=(root/"native.jsonl").read_bytes()
        self.assertTrue(any(json.loads(line).get("status")=="FAILED" for line in raw.splitlines()))
        again=self.run_cli(root,study,"--execute",code=1)
        self.assertEqual(again["new_workflows_executed"],0)
        self.assertEqual((root/"native.jsonl").read_bytes(),raw)
        self.assertEqual(again["steps"][0]["source"],"REPLAYED_NATIVE_LEDGER")


if __name__=="__main__":
    unittest.main()
