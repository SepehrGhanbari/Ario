import copy
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.5"))
sys.path.insert(0,str(ROOT.parent/"implementation"))
import causal_scm as engine
import scm_extensions
import experiment_design
import adaptive_design
from adaptive_fixtures import marker_case,parity_case,routing_case
from research import ario_scm_adaptive_record as bridge

MODULES={m.__name__:m for m in (scm_extensions,experiment_design,adaptive_design)}


class AdaptiveRecordTests(unittest.TestCase):
    def plan(self,case=marker_case,**kwargs):
        params=dict(threshold=F(1,2),cost_budget=F(1,16),harm_budget=2,
                    assumptions=["synthetic independent fresh units conditional on model"],
                    evidence_refs=["declared population law"])
        params.update(kwargs)
        return bridge.plan(engine,MODULES,*case(),**params)

    def verify(self,r):
        self.assertEqual(bridge.replay(engine,MODULES,r),r)
        self.assertEqual(r["action_authorization"],"NONE")
        self.assertEqual(r["observation_authentication"],"NOT_ESTABLISHED")

    def observe(self,r,design,value,ref="measurement-1"):
        new=bridge.observe(engine,MODULES,r,design,((value,),),evidence_ref=ref)
        self.verify(new)
        self.assertEqual(new["parent_record_sha256"],r["record_sha256"])
        return new

    def test_marker_stop_or_continue_and_two_step_budget(self):
        r=self.plan()
        self.verify(r)
        self.assertEqual(r["policy"]["adaptive_gain"],"1/64")
        self.assertEqual(r["next_task"]["design_id"],"diagnostic")
        stop=self.observe(r,"diagnostic","a")
        self.assertEqual(stop["next_task"]["kind"],"STOP_RESEARCH")
        self.assertEqual(stop["state"]["node"]["posterior"]["a"],"1")
        go=self.observe(r,"diagnostic","?")
        self.assertEqual(go["next_task"]["kind"],"PROPOSE_EXPERIMENT")
        self.assertEqual(go["state"]["node"]["remaining_cost"],"1/32")
        end=self.observe(go,"diagnostic","?","measurement-2")
        self.assertEqual(end["next_task"]["kind"],"STOP_RESEARCH")
        self.assertEqual(end["state"]["node"]["remaining_harm"],"0")
        self.assertEqual(r["history"],[])

    def test_routing_selects_different_experiments(self):
        r=self.plan(routing_case,cost_budget=F(1,8))
        self.assertEqual(r["next_task"]["design_id"],"R")
        for value,expected in ((0,"L"),(1,"H")):
            child=self.observe(r,"R",value)
            self.assertEqual(child["next_task"]["design_id"],expected)
            stop=self.observe(child,expected,1,"measurement-2")
            self.assertEqual(stop["next_task"]["kind"],"STOP_RESEARCH")

    def test_impossible_valid_outcome_preserved_and_review_required(self):
        r=self.plan()
        bad=self.observe(r,"diagnostic","new")
        self.assertEqual(bad["next_task"]["kind"],"REVIEW_MODEL_SET")
        self.assertIsNone(bad["state"]["posterior"])
        self.assertEqual(bad["history"][0]["outcome"],[["new"]])
        with self.assertRaises(ValueError):
            self.observe(bad,"diagnostic","?","measurement-2")
        r=self.plan(routing_case,cost_budget=F(1,8))
        child=self.observe(r,"R",0)
        self.assertEqual(self.observe(child,"L","?","measurement-2")["next_task"]["kind"],"REVIEW_MODEL_SET")

    def test_reject_wrong_step_wrong_domain_reused_ref_and_after_stop(self):
        r=self.plan()
        for design,value,ref in (("other","a","new"),("diagnostic","bad","new"),
                                 ("diagnostic","a","declared population law")):
            with self.assertRaises(ValueError):
                self.observe(r,design,value,ref)
        child=self.observe(r,"diagnostic","?")
        with self.assertRaises(ValueError):
            self.observe(child,"diagnostic","?")
        stopped=self.observe(r,"diagnostic","b")
        with self.assertRaises(ValueError):
            self.observe(stopped,"diagnostic","?","measurement-2")

    def test_nonmyopic_choice_and_budget_stop(self):
        r=self.plan(parity_case)
        self.assertEqual(r["next_task"]["design_id"],"A")
        self.assertEqual(self.observe(r,"A",0)["next_task"]["design_id"],"B")
        r=self.plan(parity_case,horizon=1)
        self.assertEqual(r["next_task"]["kind"],"STOP_RESEARCH")
        r=self.plan(harm_budget=1)
        self.assertEqual(self.observe(r,"diagnostic","?")["next_task"]["kind"],"STOP_RESEARCH")

    def test_record_tampering_and_parent_binding(self):
        r=self.observe(self.plan(),"diagnostic","?")
        for field,value in (("parent_record_sha256","0"*64),("next_task",{"kind":"STOP_RESEARCH"})):
            modified=copy.deepcopy(r)
            modified[field]=value
            with self.assertRaises(ValueError):
                bridge.replay(engine,MODULES,modified)
        modified=copy.deepcopy(r)
        modified["history"][0]["evidence_ref"]="different"
        with self.assertRaises(ValueError):
            bridge.replay(engine,MODULES,modified)

    def test_initial_mismatch_and_horizon_zero(self):
        def mismatched():
            m,p,v,o,d=marker_case()
            return m,p,v,{(0,0):F(1)},d
        r=self.plan(mismatched)
        self.verify(r)
        self.assertEqual(r["next_task"]["kind"],"REVIEW_MODEL_SET")
        self.assertEqual(self.plan(horizon=0)["next_task"]["kind"],"STOP_RESEARCH")


if __name__=="__main__":
    unittest.main()
