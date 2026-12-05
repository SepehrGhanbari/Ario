import sys,unittest
from pathlib import Path
from copy import deepcopy
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.3","0.4","0.5","0.6","0.10","0.11"))
from concept_transfer import induce,propose,evaluate
from fixtures_v15 import training,concept,target,world

class ConceptTests(unittest.TestCase):
    def test_induced_not_hardcoded(self):
        c=concept()["concept"]
        self.assertEqual(c["required_present"],["context","driver"])
        self.assertEqual(c["irrelevant_in_training"],["other"])
        self.assertEqual(c["training_rows"],24)

    def test_unseen_transfer(self):
        p,r=target()
        self.assertEqual(r["status"],"TRANSFER_CONFIRMED_WITHIN_TASK")
        self.assertEqual(r["counts"],{"tp":2,"tn":6,"fp":0,"fn":0})
        self.assertEqual(r["selected"]["tv"],"3/4")
        self.assertEqual(r["selected"]["cost"],r["oracle"]["cost"])
        self.assertEqual(r["baseline"]["tv"],"0")
        self.assertEqual(r["target_law_evaluations_before_freeze"],0)
        self.assertEqual(r["exhaustive_readback_designs"],8)
        self.assertFalse(r["action_authorized"])

    def test_irrelevance_is_task_relative(self):
        _,models,b,y=world("test-novel",("stimulus","permissive","decoy","readout"),"novel")
        for m in models:
            self.assertEqual(m.event_probability(y,1,{b["other"]:0}),0)
            self.assertEqual(m.event_probability(y,1,{b["other"]:1}),1)
        self.assertEqual(target()[1]["selected"]["tv"],"3/4")

    def test_counterexample_preserved(self):
        p,r=target(True)
        self.assertEqual(r["status"],"TRANSFER_COUNTEREXAMPLE")
        self.assertEqual(r["selected"]["tv"],"0")
        self.assertGreater(r["counts"]["fn"],0)
        self.assertGreater(r["counts"]["fp"],0)
        self.assertEqual(r["oracle"]["tv"],"1")

    def test_budget_abstention(self):
        p,r=target(budget=1)
        self.assertEqual(p["status"],"NO_AFFORDABLE_CONCEPT_INSTANCE")
        self.assertIsNone(r["selected"])

    def test_missing_permission(self):
        c=concept()
        p=propose(c,c["sha256"],"new",{"context":"C","driver":"D","other":"O"},"Y",
                  {"driver":(1,0),"other":(1,0)},cost_budget=3,harm_budget=0)
        self.assertIsNone(p["record"]["selected"])

    def test_ambiguous_rule_not_chosen(self):
        tasks=deepcopy(training()[:2])
        for t in tasks:t["rows"]=[r for r in t["rows"] if r["bits"] in ([0,0,0],[1,1,1])]
        self.assertEqual(induce(tasks)["status"],"AMBIGUOUS_ABSTRACTION")

    def test_conflicting_training_rejected(self):
        tasks=deepcopy(training())
        tasks[0]["rows"][0]["tv"]="1"
        tasks[0]["rows"][0]["discriminates"]=True
        self.assertEqual(induce(tasks)["status"],"NO_SHARED_CONJUNCTION")

    def test_negative_literal_learned(self):
        tasks=deepcopy(training())
        for t in tasks:
            for r in t["rows"]:
                v=r["bits"][0]==0 and r["bits"][1]==1
                r["discriminates"]=v;r["tv"]=str(int(v))
        self.assertEqual(induce(tasks)["concept"]["required_absent"],["context"])

    def test_no_reuse_task_id(self):
        c=concept()
        t,m,b,y=world("train-control",("A","B","C","Y"),"direct")
        with self.assertRaises(ValueError):
            propose(c,c["sha256"],t,b,y,{},cost_budget=2,harm_budget=0)

    def test_frozen_prediction_tamper(self):
        p,_=target();q=deepcopy(p);q["record"]["selected"]["cost"]="0"
        t,m,b,y=world("test-novel",("stimulus","permissive","decoy","readout"),"novel",F(1,8))
        with self.assertRaises(ValueError):evaluate(q,p["sha256"],m)

    def test_concept_tamper(self):
        c=concept();h=c["sha256"];c["concept"]["rule"]=[None,None,None]
        with self.assertRaises(ValueError):
            propose(c,h,"new",{"context":"C","driver":"D","other":"O"},"Y",{},cost_budget=2,harm_budget=0)

    def test_repeatable(self):
        self.assertEqual(concept(),concept());self.assertEqual(target(),target())

if __name__=="__main__":unittest.main()
