import sys
from pathlib import Path
from fractions import Fraction as F
from dataclasses import replace
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/("issue208-finite-scm-v"+v)) for v in ("0.1","0.2","0.5"))
from hypothesis import Evidence,revise,mismatches,rank_tests,validate_holdout
from revision_fixtures import case,run


class RevisionTests(unittest.TestCase):
    def setUp(self):
        self.seeds,self.train,self.holdout,self.designs=case()
        self.r,self.rank,self.h=run()
        self.models=[x["model"] for x in self.r["survivors"]]

    def test_all_seeds_fail_new_population_not_original(self):
        self.assertEqual(set(tuple(v) for v in self.r["seed_failures"].values()),{("new_population",)})

    def test_generate_four_rivals(self):
        self.assertEqual(self.r["status"],"NEW_HYPOTHESES_COMPATIBLE")
        self.assertEqual(len(self.models),4)
        self.assertGreater(self.r["tested"],4)

    def test_all_training_evidence_retained(self):
        for m in self.models:
            self.assertEqual(mismatches(m,self.train),[])
            self.assertEqual(m.event_probability("Y",1,{"X":0}),F(1,4))

    def test_distinct_causal_effects(self):
        self.assertEqual({m.risk_difference("X","Y") for m in self.models},{F(1,4),F(1,2),F(3,4)})

    def test_edit_provenance_and_latent_gate(self):
        for r in self.r["survivors"]:
            e=r["edit"]
            self.assertEqual(e["target"],"Y")
            self.assertEqual(e["latent_gate_probability"],F(1,2))
            self.assertIn(e["seed"],{s.model_id for s in self.seeds})
            self.assertEqual(len(r["model"].exogenous_domains),2)

    def test_seed_not_mutated(self):
        for s in self.seeds:
            self.assertEqual(len(s.exogenous_domains),1)
            self.assertEqual(len(s.equations["Y"].parents),1)

    def test_holdout_filters_without_refit(self):
        before=[m.model_id for m in self.models]
        passing=[m for m in self.models if not self.h[m.model_id]]
        self.assertEqual(len(passing),2)
        self.assertEqual({m.risk_difference("X","Y") for m in passing},{F(1,2)})
        self.assertEqual(before,[m.model_id for m in self.models])

    def test_fresh_discriminator_selected(self):
        self.assertEqual(self.rank["selected"],"x1")
        row=next(r for r in self.rank["rows"] if r["id"]=="x1")
        self.assertEqual((row["min_tv"],row["max_tv"]),(F(1,4),F(1,2)))

    def test_repeat_and_harm_excluded(self):
        rows={r["id"]:r for r in self.rank["rows"]}
        self.assertIn("POPULATION_LAW_ALREADY_GIVEN",rows["repeat"]["reasons"])
        self.assertIn("HARM_BUDGET_EXCEEDED",rows["x1_high_harm"]["reasons"])

    def test_no_eligible_discriminator(self):
        self.assertIsNone(rank_tests(self.r,self.designs,self.train,0,0)["selected"])

    def test_unknown_harm_excluded(self):
        r=rank_tests(self.r,[replace(self.designs[2],harm=None)],self.train,1,1)
        self.assertIsNone(r["selected"])
        self.assertIn("HARM_UNKNOWN",r["rows"][0]["reasons"])

    def test_existing_survivor_no_search(self):
        r=revise(self.seeds,self.train[:1])
        self.assertEqual(r["status"],"EXISTING_MODELS_COMPATIBLE")
        self.assertEqual(r["tested"],0)

    def test_single_event_does_not_imply_population_probability(self):
        event=Evidence("event",("Y",),(("X",0),),event=(1,))
        r=revise(self.seeds,(self.train[0],event))
        self.assertEqual(r["status"],"EXISTING_MODELS_COMPATIBLE")
        self.assertEqual(len(r["survivors"]),1)
        self.assertEqual(r["survivors"][0]["model"].event_probability("Y",1,{"X":0}),F(1,2))

    def test_contradictory_evidence_not_discarded(self):
        conflict=Evidence("conflict",("Y",),(("X",0),),{(1,):F(1)})
        r=revise(self.seeds,self.train+(conflict,))
        self.assertEqual(r["status"],"NO_COMPATIBLE_HYPOTHESIS_IN_GRAMMAR")
        self.assertEqual(r["survivors"],[])

    def test_bad_evidence_not_treated_as_model_failure(self):
        for e in (Evidence("bad",("Y",),(),{(0,):F(1,2)}),
                  Evidence("bad",("Y",),(),event=(2,)),
                  Evidence("bad",("Y",),(),{(0,):1},(0,)),
                  Evidence("bad",("Y",),(("X",0),("X",1)),event=(0,))):
            with self.assertRaises(ValueError):
                revise(self.seeds,(e,))

    def test_order_invariance(self):
        r=revise(tuple(reversed(self.seeds)),self.train)
        self.assertEqual([x["edit"] for x in r["survivors"]],[x["edit"] for x in self.r["survivors"]])

    def test_holdout_renaming_or_marginalizing_training_does_not_make_it_new(self):
        for e in (self.train[0],replace(self.train[0],evidence_id="renamed"),
                  Evidence("marginal",("Y",),(),{(0,):F(1,2),(1,):F(1,2)})):
            with self.assertRaises(ValueError):
                validate_holdout(self.r,(e,))

    def test_rank_cannot_drop_training_coverage(self):
        with self.assertRaises(ValueError):
            rank_tests(self.r,self.designs,self.train[:1],1,1)

    def test_ranking_budget_does_not_silently_truncate(self):
        r={**self.r,"survivors":self.r["survivors"]*33}
        self.assertEqual(rank_tests(r,self.designs,self.train,1,1)["status"],
                         "RANKING_BUDGET_EXHAUSTED")

    def test_no_authority(self):
        self.assertFalse(self.r["action_authorized"])
        self.assertFalse(self.rank["action_authorized"])
        self.assertEqual(self.r["candidate_set_completeness"],"UNVERIFIED")

if __name__=="__main__":
    unittest.main()
