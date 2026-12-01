"""Declared synthetic measurements and scripted model doubles."""
import copy
import json
import unittest
from test_concept_proposal_v31 import dataset, plan, proposal, reading
from concept_failure_learning import revise_after_failure, evaluate_fresh_revision
from unknown_variable_v29 import digest

def failed():
    return [reading("debt", "OTHER"), reading("pressure", "LOW")]

def model_response(changed=True):
    p = proposal()
    p.pop("origin")
    if changed:
        p["concept"]["definition"] = "Age-weighted unfinished recovery work"
        p["concept"]["measurement"] = "Measure elapsed waiting time per pending unit"
        p["experiments"][0]["protocol"] = "Measure age-weighted work in a fresh fixed window."
    else:
        p["concept"]["name"] = "Renamed recovery debt"
    for e in p["experiments"]:
        for k in ("cost", "harm", "feasibility"):
            e.pop(k)
    return json.dumps({"decision": "PROPOSE", "proposal": p})

CATALOG = {n: {"cost": 1, "harm": 0, "feasibility": "DECLARED_FEASIBLE"}
           for n in ("debt", "pressure")}

def revise(call=None, rows=None, **kw):
    p = plan()
    return revise_after_failure(dataset(), p, p["sha256"],
        failed() if rows is None else rows,
        (lambda s,o: model_response()) if call is None else call,
        **dict({"model_label": "scripted-double", "instrument_catalog": CATALOG,
                "budget": 2}, **kw))

def fresh(outcome):
    return [reading("debt", outcome, evidence_id="fresh-debt", source_ref="fresh:debt"),
            reading("pressure", "LOW", evidence_id="fresh-pressure", source_ref="fresh:pressure")]

class ConceptFailureLearningTests(unittest.TestCase):
    def test_feedback_and_fresh_test(self):
        calls = []
        def call(s, o):
            calls.append(o)
            return model_response()
        r = revise(call)
        self.assertEqual(len(calls), 1)
        self.assertEqual(r["record"]["status"], "REVISED_CONJECTURE_AWAITS_FRESH_TEST")
        self.assertEqual(calls[0]["falsification_experience"]["failed_predictions"][0]
                         ["reading"]["outcome"], "OTHER")
        self.assertNotIn("fresh-debt", json.dumps(calls))
        result = evaluate_fresh_revision(r, r["sha256"], fresh("HIGH"))
        self.assertEqual(result["result"]["survivors"], ["DEBT"])
        self.assertFalse(result["action_authorized"])
        self.assertEqual(result["scientific_improvement"], "NOT_ESTABLISHED")

    def test_incomplete_falsification_does_not_call_model(self):
        with self.assertRaises(ValueError):
            revise(lambda *_: self.fail("unexpected call"), failed()[:1])

    def test_unusable_measurement_does_not_call_model(self):
        rows = failed()
        rows[1]["calibration"] = "UNKNOWN"
        with self.assertRaises(ValueError):
            revise(lambda *_: self.fail("unexpected call"), rows)

    def test_surviving_rival_does_not_call_model(self):
        with self.assertRaises(ValueError):
            revise(lambda *_: self.fail("unexpected call"),
                   [reading("debt", "HIGH"), reading("pressure", "LOW")])

    def test_cosmetic_change_not_progress(self):
        r = revise(lambda *_: model_response(False))
        self.assertEqual(r["record"]["status"], "NO_OPERATIONAL_CHANGE_DEMONSTRATED")

    def test_abstention_retains_experience(self):
        r = revise(lambda *_: '{"decision":"ABSTAIN","reason":"Need additional data"}')
        self.assertEqual(r["record"]["status"], "MODEL_ABSTAINED")
        self.assertEqual(len(r["record"]["experience"]["readings"]), 2)

    def test_bad_model_output_retained(self):
        r = revise(lambda *_: 'not JSON')
        self.assertEqual(r["record"]["status"], "MODEL_PROPOSAL_INVALID")
        self.assertEqual(r["record"]["child"]["raw_response"], "not JSON")

    def test_no_instrument_permission(self):
        r = revise(instrument_catalog={})
        self.assertEqual(r["record"]["status"], "REVISED_CONJECTURE_NO_ELIGIBLE_TEST")

    def test_no_reuse_id_or_source(self):
        r = revise()
        for row in [reading("debt", "HIGH", source_ref="fresh:debt"),
                    reading("debt", "HIGH", evidence_id="fresh-debt")]:
            with self.assertRaises(ValueError):
                evaluate_fresh_revision(r, r["sha256"], [row])

    def test_parent_replay_and_tampering(self):
        p = copy.deepcopy(plan())
        p["record"]["selected"] = ["debt"]
        p["sha256"] = digest(p["record"])
        with self.assertRaises(ValueError):
            revise_after_failure(dataset(), p, p["sha256"], failed(),
                                 lambda *_: self.fail("unexpected call"), model_label="double")
        r = revise()
        old = r["sha256"]
        r["record"]["used_evidence_ids"] = []
        with self.assertRaises(ValueError):
            evaluate_fresh_revision(r, old, [])

    def test_second_failure_retained(self):
        r = revise()
        result = evaluate_fresh_revision(r, r["sha256"], fresh("OTHER"))
        self.assertEqual(result["result"]["status"], "ALL_DECLARED_RIVALS_CONTRADICTED")
        self.assertEqual(result["prior_falsification_sha256"], r["record"]["experience_sha256"])
