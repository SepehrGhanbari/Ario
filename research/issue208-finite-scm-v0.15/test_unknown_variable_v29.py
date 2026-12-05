import unittest
from copy import deepcopy

from unknown_variable_v29 import SCHEMA, prepare, evaluate


def dataset(task, start_id, overlap_outcome=True, *, with_time=True, coverage="COMPLETE", n=12):
    fields = ["kind"] + (["start", "end"] if with_time else [])
    episodes = []
    for i in range(n):
        high = i % 2 == 1
        outcome = (0 if high else 1) if overlap_outcome else (1 if high else 0)
        if with_time:
            if high:
                events = [{"kind": "REQUEST", "start": 0, "end": 3},
                          {"kind": "WRITE", "start": 1, "end": 4}]
            else:
                events = [{"kind": "REQUEST", "start": 0, "end": 2},
                          {"kind": "WRITE", "start": 2, "end": 4}]
        else:
            events = [{"kind": "REQUEST"}, {"kind": "WRITE"}]
        episodes.append({"id": f"{start_id}-{i}", "outcome": outcome,
                         "known": {"route": "direct", "payload": "full"}, "events": events})
    return {"schema": SCHEMA, "task_id": task, "known_variables": ["route", "payload"],
            "trace_fields": fields, "trace_coverage": coverage, "episodes": episodes}


class UnknownVariableTests(unittest.TestCase):
    def test_discovers_unmodelled_concurrency_from_residual(self):
        plan = prepare(dataset("train", "tr"))
        r = plan["record"]
        self.assertIn(plan["status"], ("AMBIGUOUS_CO_BEST_CANDIDATES", "MEASUREMENT_EXPERIMENT_READY"))
        self.assertEqual(r["residual_impurity"], "1/2")
        self.assertNotIn("MAX_CONCURRENCY_GE2", r["known_variables"])
        self.assertIn("MAX_CONCURRENCY_GE2", [x["id"] for x in r["candidates"]])
        self.assertEqual(r["causal_status"], "NOT_ESTABLISHED")
        self.assertFalse(plan["action_authorized"])

    def test_freezes_prospective_measurement_protocol(self):
        p = prepare(dataset("train", "tr"))
        e = p["record"]["experiment"]
        self.assertEqual(e["kind"], "PROSPECTIVE_HOLDOUT_MEASUREMENT_ONLY")
        self.assertTrue(e["predictions_frozen_before_readout"])
        self.assertTrue(e["holdout_ids_must_be_new"])
        self.assertTrue(e["do_not_refit_before_evaluation"])
        self.assertIn("monotonic start/end timestamps", e["protocol"])

    def test_fresh_holdout_replicates_predictive_pattern(self):
        p = prepare(dataset("train", "tr"))
        r = evaluate(p, p["sha256"], dataset("holdout", "ho"))
        self.assertEqual(r["status"], "PREDICTIVE_PATTERN_REPLICATED")
        self.assertEqual(r["interpretation"], "PREDICTIVE_ASSOCIATION_ONLY_NOT_CAUSAL")
        self.assertFalse(r["action_authorized"])

    def test_reversed_holdout_refutes_candidate_without_refitting(self):
        p = prepare(dataset("train", "tr"))
        before = deepcopy(p)
        r = evaluate(p, p["sha256"], dataset("holdout", "ho", overlap_outcome=False))
        self.assertEqual(r["status"], "CANDIDATE_REFUTED")
        self.assertEqual(p, before)

    def test_training_id_reuse_is_rejected(self):
        p = prepare(dataset("train", "tr"))
        h = dataset("holdout", "ho")
        h["episodes"][0]["id"] = "tr-0"
        with self.assertRaises(ValueError):
            evaluate(p, p["sha256"], h)

    def test_missing_timestamps_requests_new_instrument(self):
        p = prepare(dataset("train", "tr", with_time=False))
        self.assertEqual(p["status"], "NEW_INSTRUMENT_REQUIRED")
        requirement = p["record"]["instrument_requirements"][0]
        self.assertEqual(requirement["required"], ["kind", "start", "end"])
        self.assertEqual(requirement["status"], "NEW_INSTRUMENT_REQUIRED")
        pilot = p["record"]["instrument_experiment"]
        self.assertEqual(pilot["kind"], "PROSPECTIVE_INSTRUMENTATION_PILOT")
        self.assertIn("monotonic start/end timestamps", pilot["protocol"])
        self.assertTrue(pilot["no_intervention"])
        self.assertFalse(pilot["action_authorized"])

    def test_incomplete_holdout_cannot_claim_replication(self):
        p = prepare(dataset("train", "tr"))
        h = dataset("holdout", "ho", coverage="BOUNDED")
        r = evaluate(p, p["sha256"], h)
        self.assertEqual(r["status"], "PATTERN_OBSERVED_IN_INCOMPLETE_HOLDOUT")
        self.assertEqual(r["holdout_trace_coverage"], "BOUNDED")

    def test_no_residual_does_not_invent_variable(self):
        d = dataset("train", "tr")
        for row in d["episodes"]:
            row["outcome"] = 1
        p = prepare(d)
        self.assertEqual(p["status"], "NO_RESIDUAL_AFTER_KNOWN_CONTEXT")
        self.assertEqual(p["record"]["candidates"], [])

    def test_budget_and_field_permissions_block_candidate(self):
        d = dataset("train", "tr")
        p = prepare(d, cost_budget=0)
        self.assertEqual(p["status"], "NO_SUPPORTED_CANDIDATE_IN_BOUNDED_GRAMMAR")
        self.assertTrue(p["record"]["blocked"])
        q = prepare(d, permitted_fields=["kind"])
        self.assertNotEqual(q["status"], "MEASUREMENT_EXPERIMENT_READY")

    def test_incomplete_trace_never_claims_complete_discovery(self):
        p = prepare(dataset("train", "tr", coverage="BOUNDED"))
        self.assertEqual(p["record"]["completeness"], "WITHIN_DECLARED_TRACE_GRAMMAR_ONLY")
        self.assertEqual(p["record"]["trace_coverage"], "BOUNDED")

    def test_holdout_without_enough_support_is_inconclusive(self):
        p = prepare(dataset("train", "tr"))
        h = dataset("holdout", "ho", n=4)
        for row in h["episodes"]:
            row["events"] = [{"kind": "REQUEST", "start": 0, "end": 3},
                             {"kind": "WRITE", "start": 1, "end": 4}]
        r = evaluate(p, p["sha256"], h)
        self.assertEqual(r["status"], "INSUFFICIENT_HOLDOUT_SUPPORT")

    def test_tampered_plan_is_rejected(self):
        p = prepare(dataset("train", "tr"))
        bad = deepcopy(p)
        bad["record"]["selected_candidate_id"] = "EVENT_PRESENT:REQUEST"
        with self.assertRaises(ValueError):
            evaluate(bad, p["sha256"], dataset("holdout", "ho"))

    def test_bad_interval_is_rejected(self):
        d = dataset("train", "tr")
        d["episodes"][0]["events"][0]["end"] = -1
        with self.assertRaises(ValueError):
            prepare(d)

    def test_deterministic_and_negative_result_retained(self):
        d = dataset("train", "tr")
        self.assertEqual(prepare(d), prepare(d))
        p = prepare(d)
        r = evaluate(p, p["sha256"], dataset("holdout", "ho", overlap_outcome=False))
        self.assertEqual(r["status"], "CANDIDATE_REFUTED")
        self.assertIn("training_dataset_sha256", r)
        self.assertIn("holdout_dataset_sha256", r)

    def test_candidate_must_explain_residual_within_known_strata(self):
        d = dataset("train", "strata")
        for i, row in enumerate(d["episodes"]):
            row["known"]["route"] = "a" if i < 6 else "b"
            row["outcome"] = 1 if i < 6 else 0
            # Candidate concurrency is deliberately aligned only with route,
            # so it adds no information after conditioning on the known route.
            high = i >= 6
            row["events"] = ([{"kind": "REQUEST", "start": 0, "end": 3},
                              {"kind": "WRITE", "start": 1, "end": 4}] if high else
                             [{"kind": "REQUEST", "start": 0, "end": 2},
                              {"kind": "WRITE", "start": 2, "end": 4}])
        p = prepare(d)
        self.assertEqual(p["status"], "NO_RESIDUAL_AFTER_KNOWN_CONTEXT")

    def test_candidate_grammar_budget_never_silently_truncates(self):
        d = dataset("train", "many-kinds")
        for row in d["episodes"]:
            row["events"] = [{"kind": f"K{i}", "start": i * 2, "end": i * 2 + 1}
                             for i in range(10)]
        with self.assertRaisesRegex(ValueError, "no silent truncation"):
            prepare(d)


if __name__ == "__main__":
    unittest.main()