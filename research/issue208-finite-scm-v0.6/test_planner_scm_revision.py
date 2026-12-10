"""Exercise constructive revision through the real Planner, not a mock."""
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"implementation"))
sys.path.extend(str(ROOT/"research"/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.5","0.7"))
import causal_scm as engine
import hypothesis
import scm_extensions
import experiment_design as d
import adaptive_design
from research import ario_scm_adaptive_record as adaptive
from research import ario_scm_advanced_record as advanced
from research import ario_scm_research_record as base
import test_planner_scm_route as cli_harness
from adaptive_fixtures import marker_case

MODULES={m.__name__:m for m in (engine,hypothesis,scm_extensions,d,adaptive_design)}


def seeds():
    # X is always zero in the population. Z is a measured binary
    # background variable. At do(X=1), neither seed allows Y=1,Z=0.
    Eq=engine.StructuralEquation
    return [engine.FiniteSCM(name,{"X":(0,1),"Y":(0,1),"Z":(0,1)},
             {"U":(0,1)},{(0,):F(1,2),(1,):F(1,2)},
             {"X":Eq("X",(),{():0}),"Z":Eq("Z",("U",),{(0,):0,(1,):1}),
              "Y":Eq("Y",("X","Z"),{(0,0):0,(0,1):0,(1,0):0,(1,1):active})})
             for name,active in (("zero",0),("partial",1))]


def record(horizon=2,cost=F(1,64)):
    models=seeds()
    designs=[d.Design("joint",("Y","Z"),(("X",1),),cost=F(1,128),
                      harm=F(1),feasibility="SYNTHETIC_FEASIBLE")]
    return adaptive.plan(engine,MODULES,models,{"zero":F(1,2),"partial":F(1,2)},
                         ("X","Y","Z"),models[0].distribution(("X","Y","Z")),
                         designs,F(1,4),cost,F(2),horizon=horizon,
                         assumptions=["synthetic fresh units"],evidence_refs=["original-law"])


class RevisionTests(unittest.TestCase):
    def setUp(self):
        # Reuse the real CLI test harness without inheriting its test cases.
        self.harness=cli_harness.PlannerSCMTests()
        self.harness.setUp()
        self.addCleanup(self.harness.doCleanups)

    def mismatch(self,parent):
        return self.harness.cli({"record":parent,"observation":{
            "design_id":"joint","outcome":[[1,0]],"evidence_ref":"contrary-sample"}})

    def test_contrary_sample_constructs_and_ranks_models(self):
        parent=record()
        self.assertEqual(parent["next_task"]["design_id"],"joint")
        result=self.mismatch(parent)
        rev=result["revision"]
        self.assertEqual(rev["status"],"NEW_HYPOTHESES_COMPATIBLE")
        self.assertEqual(rev["parent_record_sha256"],result["record_sha256"])
        rr=rev["revision_record"]
        self.assertEqual(rr,advanced.replay(engine,MODULES,rr))
        self.assertEqual(rr["inputs"]["training"][0]["population"],parent["inputs"]["observed"])
        self.assertIsNone(rr["inputs"]["training"][1]["population"])
        self.assertEqual(rr["inputs"]["training"][1]["event"],[1,0])
        self.assertTrue(rr["result"]["revision"]["survivors"])
        self.assertTrue(all(v==["sample-0-0"] for v in rr["result"]["revision"]["seed_failures"].values()))
        self.assertEqual(result["task"]["kind"],"PROPOSE_EXPERIMENT")
        self.assertEqual(result["task"]["basis"],"V07_PRIOR_FREE_DISCRIMINATION")
        self.assertEqual(result["task"]["design"]["id"],"joint")
        self.assertEqual(rev["remaining_cost"],"1/128")
        self.assertEqual(rev["remaining_harm"],"1")
        self.assertEqual(rev["remaining_steps"],1)
        self.assertEqual(self.harness.cli({"record":result["record"]}),result)

    def test_horizon_and_cost_are_not_reset_by_revision(self):
        r=self.mismatch(record(horizon=1))
        self.assertEqual(r["revision"]["status"],"NEW_HYPOTHESES_COMPATIBLE")
        self.assertEqual(r["revision"]["remaining_steps"],0)
        self.assertEqual(r["task"]["kind"],"REVIEW_MODEL_SET")
        self.assertIsNone(r["revision"]["revision_record"]["result"]["ranking"]["selected"])
        self.assertEqual(r["revision"]["excluded_designs"]["joint"],"ADAPTIVE_HORIZON_EXHAUSTED")
        r=self.mismatch(record(cost=F(1,128)))
        self.assertEqual(r["revision"]["remaining_cost"],"0")
        self.assertEqual(r["task"]["kind"],"REVIEW_MODEL_SET")

    def test_categorical_models_keep_mismatch_without_fabricating_revision(self):
        r=self.harness.record(marker_case)
        result=self.harness.step(r,"diagnostic","new")
        self.assertEqual(result["task"]["kind"],"REVIEW_MODEL_SET")
        self.assertEqual(result["revision"]["status"],"OUTSIDE_V07_GRAMMAR")
        self.assertIsNone(result["revision"]["revision_record"])
        self.assertEqual(result["record"]["history"][0]["outcome"],[["new"]])

    def test_second_step_mismatch_preserves_earlier_sample(self):
        parent=record()
        first=self.harness.cli({"record":parent,"observation":{
            "design_id":"joint","outcome":[[0,0]],"evidence_ref":"first-sample"}})
        self.assertEqual(first["task"]["kind"],"PROPOSE_EXPERIMENT")
        result=self.mismatch(first["record"])
        rev=result["revision"]
        self.assertEqual(rev["remaining_steps"],0)
        self.assertEqual(rev["remaining_cost"],"0")
        self.assertEqual(rev["remaining_harm"],"0")
        training=rev["revision_record"]["inputs"]["training"]
        self.assertEqual([e["event"] for e in training],[None,[0,0],[1,0]])
        self.assertEqual([e["evidence_ref"] for e in rev["evidence_lineage"][1:]],
                         ["first-sample","contrary-sample"])
        self.assertEqual(result["task"]["kind"],"REVIEW_MODEL_SET")

    def test_ordinary_observation_does_not_trigger_revision(self):
        r=record()
        result=self.harness.cli({"record":r,"observation":{
            "design_id":"joint","outcome":[[1,1]],"evidence_ref":"ordinary"}})
        self.assertNotIn("revision",result)
        self.assertEqual(result["task"]["kind"],"STOP_RESEARCH")


    def test_followup_evaluates_frozen_hypotheses_and_replays(self):
        first=self.mismatch(record())
        parent=first["record"]
        initial=first["revision"]
        models=[base._rebuild(engine,x["model"]) for x in initial["revision_record"]["result"]["revision"]["survivors"]]
        # A real finite-model calculation, not an external measurement.
        design=first["task"]["design"]
        query=tuple(design["query"])
        intervention=dict(design["intervention"])
        laws=[m.distribution(query,intervention) for m in models]
        outcomes=sorted(set().union(*(set(law) for law in laws)))
        signatures=set()
        for row in outcomes:
            observation={"design_id":design["id"],"outcome":[list(row)],"evidence_ref":"synthetic-calculation"}
            result=self.harness.cli({"record":parent,"revision_history":[],"observation":observation})
            last=result["revision"]["transitions"][-1]
            expected=[m.model_id for m,law in zip(models,laws) if law.get(row,F(0))>0]
            self.assertEqual(last["surviving_frozen_ids"],expected)
            self.assertEqual(last["parent_record_sha256"],initial["record_sha256"])
            self.assertEqual(last["remaining_steps"],0)
            self.assertEqual(last["remaining_cost"],"0")
            self.assertEqual(last["remaining_harm"],"0")
            self.assertEqual(result["record"],parent)
            self.assertEqual(self.harness.cli({"record":parent,"revision_history":[observation]}),result)
            self.assertEqual(last["action_authorization"],"NONE")
            signatures.add(tuple(expected))
        self.assertGreater(len(signatures),1)

    def test_followup_rejects_wrong_design_reused_reference_and_budget_reset(self):
        first=self.mismatch(record())
        parent=first["record"]
        observation={"design_id":"joint","outcome":[[1,0]],"evidence_ref":"followup"}
        for bad in ({**observation,"design_id":"other"},
                    {**observation,"evidence_ref":"contrary-sample"},
                    {**observation,"outcome":[[True,0]]}):
            self.harness.cli({"record":parent,"revision_history":[],"observation":bad},ok=False)
        self.harness.cli({"record":parent,"revision_history":[observation],
                          "observation":{**observation,"evidence_ref":"third"}},ok=False)

    def test_all_frozen_hypotheses_fail_without_original_seed_fallback(self):
        models=seeds()
        designs=[d.Design("joint",("X","Y","Z"),(("X",1),),cost=F(1,128),
                          harm=F(1),feasibility="SYNTHETIC_FEASIBLE")]
        parent=adaptive.plan(engine,MODULES,models,{"zero":F(1,2),"partial":F(1,2)},
            ("X","Y","Z"),models[0].distribution(("X","Y","Z")),designs,F(1,4),F(1,64),F(2),
            horizon=2,assumptions=["synthetic fresh units"],evidence_refs=["original-law"])
        first=self.harness.cli({"record":parent,"observation":{"design_id":"joint",
            "outcome":[[1,1,0]],"evidence_ref":"first-contradiction"}})
        self.assertEqual(first["task"]["kind"],"PROPOSE_EXPERIMENT")
        # Incompatible with the declared intervention; this is a synthetic
        # inconsistency, not a valid empirical measurement of do(X=1).
        result=self.harness.cli({"record":first["record"],"revision_history":[],
            "observation":{"design_id":"joint","outcome":[[0,1,0]],"evidence_ref":"second-contradiction"}})
        last=result["revision"]["transitions"][-1]
        self.assertFalse(last["surviving_frozen_ids"])
        self.assertFalse(last["survivors"])
        self.assertEqual(result["task"]["kind"],"REVIEW_MODEL_SET")
        self.assertTrue(set(last["revision_seed_ids"])<=set(last["frozen_candidate_ids"]))
        self.assertFalse(set(last["revision_seed_ids"])&{"zero","partial"})
        self.assertEqual(last["remaining_steps"],0)
        self.assertEqual([x["evidence_ref"] for x in last["evidence_lineage"] if "evidence_ref" in x],
                         ["first-contradiction","second-contradiction"])


if __name__=="__main__":
    unittest.main()
