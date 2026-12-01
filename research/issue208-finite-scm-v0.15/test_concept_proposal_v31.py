"""Synthetic controls for v0.31; no live model or external measurements."""
import copy
import unittest
from concept_proposal_v31 import freeze, evaluate
from unknown_variable_v29 import SCHEMA

def dataset():
    return {"schema": SCHEMA, "task_id": "training", "known_variables": ["route"],
            "trace_fields": ["kind"], "trace_coverage": "COMPLETE",
            "episodes": [{"id": "train" + str(i), "outcome": i % 2,
                          "known": {"route": "same"}, "events": [{"kind": "operation"}]}
                         for i in range(8)]}

def proposal():
    def experiment(id, predictions, **kw):
        return dict({"id": id, "protocol": "Observe a new matched episode in a fixed window.",
                     "instrument": id, "calibration": "Check against known synthetic reference.",
                     "cost": 1, "harm": 0, "feasibility": "DECLARED_FEASIBLE",
                     "outcomes": ["HIGH", "LOW", "OTHER"], "predictions": predictions}, **kw)
    return {"origin": "same-author synthetic proposal",
            "concept": {"name": "Recovery debt", "definition": "Pending recovery work carried across operation boundaries",
                        "rationale": "Outcome variation persists under identical known route and event kinds.",
                        "unit": "pending work units", "measurement": "Count unfinished recovery work before the next episode.",
                        "limitations": "Construct and sensor are hypothetical; resource pressure may confound."},
            "rivals": [{"id": "DEBT", "explanation": "Unfinished recovery work predicts failures."},
                       {"id": "PRESSURE", "explanation": "Resource pressure predicts failures."},
                       {"id": "NULL", "explanation": "Neither proposed construct explains the residual."}],
            "experiments": [
                experiment("debt", {"DEBT": ["HIGH"], "PRESSURE": ["LOW"], "NULL": ["LOW"]}),
                experiment("pressure", {"DEBT": ["LOW"], "PRESSURE": ["HIGH"], "NULL": ["LOW"]})]}

def plan(p=None, **kw):
    return freeze(dataset(), proposal() if p is None else p, **dict({"budget": 2, "permitted_instruments": ["debt", "pressure"]}, **kw))

def reading(experiment, outcome, **kw):
    return dict({"experiment_id": experiment, "outcome": outcome, "evidence_id": "new-" + experiment,
                 "source_ref": "synthetic:" + experiment, "calibration": "DECLARED_PASS",
                 "coverage": "COMPLETE"}, **kw)

class ConceptProposalTests(unittest.TestCase):
    def test_new_concept_without_trace_grammar(self):
        p = plan()
        self.assertEqual(p["record"]["selected"], ["debt", "pressure"])
        self.assertEqual(p["record"]["prior_v29"]["status"], "NEW_INSTRUMENT_REQUIRED")
        self.assertEqual(p["record"]["unseparated_pairs"], [])
        self.assertFalse(p["record"]["action_authorized"])

    def test_select_budgeted_pair_coverage(self):
        p = plan(budget=1)
        self.assertEqual(p["record"]["selected"], ["debt"])
        self.assertEqual(p["record"]["unseparated_pairs"], [["NULL", "PRESSURE"]])

    def test_no_permission(self):
        p = plan(permitted_instruments=[])
        self.assertEqual(p["record"]["selected"], [])
        self.assertEqual(p["record"]["status"], "NO_ELIGIBLE_DISCRIMINATING_TEST")

    def test_unknown_feasibility_and_harm_block(self):
        x = proposal()
        x["experiments"][0]["harm"] = None
        x["experiments"][1]["feasibility"] = "UNKNOWN"
        self.assertEqual(plan(x)["record"]["selected"], [])

    def test_overlapping_support_does_not_discriminate(self):
        x = proposal()
        for e in x["experiments"]:
            e["predictions"] = {r["id"]: ["HIGH", "LOW"] for r in x["rivals"]}
        self.assertEqual(plan(x)["record"]["selected"], [])

    def test_no_null_rival(self):
        x = proposal()
        x["rivals"].pop()
        with self.assertRaises(ValueError): plan(x)

    def test_known_variable_rebranding_rejected(self):
        x = proposal()
        x["concept"]["name"] = " ROUTE "
        with self.assertRaises(ValueError): plan(x)

    def test_frozen_copy_and_tampering(self):
        x = proposal()
        p = plan(x)
        x["concept"]["name"] = "changed"
        self.assertEqual(p["record"]["proposal"]["concept"]["name"], "Recovery debt")
        bad = copy.deepcopy(p)
        bad["record"]["selected"] = []
        with self.assertRaises(ValueError): evaluate(bad, p["sha256"], [])

    def test_one_declared_rival_remains(self):
        p = plan()
        r = evaluate(p, p["sha256"], [reading("debt", "HIGH"), reading("pressure", "LOW")])
        self.assertEqual(r["status"], "ONE_DECLARED_RIVAL_REMAINS")
        self.assertEqual(r["survivors"], ["DEBT"])
        self.assertEqual(r["causal_status"], "NOT_ESTABLISHED")

    def test_counterevidence_retained(self):
        p = plan()
        r = evaluate(p, p["sha256"], [reading("debt", "LOW"), reading("pressure", "HIGH")])
        self.assertEqual(r["survivors"], ["PRESSURE"])
        self.assertIn("DEBT", r["contradicted_rivals"])
        self.assertEqual(len(r["retained_readings"]), 2)

    def test_open_world_failure(self):
        p = plan()
        r = evaluate(p, p["sha256"], [reading("debt", "OTHER"), reading("pressure", "LOW")])
        self.assertEqual(r["status"], "ALL_DECLARED_RIVALS_CONTRADICTED")
        self.assertEqual(r["survivors"], [])

    def test_incomplete_readout(self):
        p = plan()
        r = evaluate(p, p["sha256"], [reading("debt", "HIGH", calibration="UNKNOWN")])
        self.assertEqual(r["status"], "INCOMPLETE_READOUT")
        self.assertEqual(r["contradicted_rivals"], [])
        self.assertEqual(len(r["unusable_readings"]), 1)

    def test_training_id_reuse(self):
        p = plan()
        with self.assertRaises(ValueError):
            evaluate(p, p["sha256"], [reading("debt", "HIGH", evidence_id="train0")])

    def test_repeat_experiment_rejected(self):
        p = plan()
        with self.assertRaises(ValueError):
            evaluate(p, p["sha256"], [reading("debt", "HIGH"), reading("debt", "LOW")])

    def test_unselected_experiment_rejected(self):
        p = plan(budget=1)
        with self.assertRaises(ValueError):
            evaluate(p, p["sha256"], [reading("pressure", "HIGH")])

if __name__ == "__main__":
    unittest.main()
