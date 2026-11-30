import unittest
from fractions import Fraction

from causal_scm import (
    FiniteSCM,
    StructuralEquation,
    assess_effect_identifiability,
)
from fixtures import (
    collider_selection_model,
    m1_x_causes_y,
    m2_shared_cause,
    m3_reverse_causation,
)


class FiniteSCMTests(unittest.TestCase):
    def setUp(self):
        self.m1 = m1_x_causes_y()
        self.m2 = m2_shared_cause()
        self.m3 = m3_reverse_causation()
        self.observed = self.m1.distribution(("X", "Y"))

    def test_three_models_have_exactly_same_observational_distribution(self):
        self.assertEqual(self.m1.distribution(("X", "Y")), self.m2.distribution(("X", "Y")))
        self.assertEqual(self.m1.distribution(("X", "Y")), self.m3.distribution(("X", "Y")))
        self.assertEqual(self.observed, {(0, 0): Fraction(1, 2), (1, 1): Fraction(1, 2)})

    def test_same_observations_have_different_interventional_effects(self):
        self.assertEqual(self.m1.risk_difference("X", "Y"), Fraction(1, 1))
        self.assertEqual(self.m2.risk_difference("X", "Y"), Fraction(0, 1))
        self.assertEqual(self.m3.risk_difference("X", "Y"), Fraction(0, 1))

    def test_primary_counterexample_is_not_identifiable_within_candidate_set(self):
        result = assess_effect_identifiability(
            [self.m1, self.m2, self.m3],
            ("X", "Y"),
            self.observed,
            "X",
            "Y",
        )
        self.assertEqual(result.status, "NOT_IDENTIFIABLE_WITHIN_DECLARED_MODEL_SET")
        self.assertEqual(set(result.effect_values), {Fraction(0), Fraction(1)})
        self.assertEqual(len(result.matching_model_ids), 3)
        self.assertEqual(result.candidate_set_completeness, "UNVERIFIED")

    def test_positive_control_can_return_scoped_identification(self):
        result = assess_effect_identifiability(
            [self.m1],
            ("X", "Y"),
            self.observed,
            "X",
            "Y",
        )
        self.assertEqual(result.status, "IDENTIFIED_WITHIN_DECLARED_MODEL_SET")
        self.assertEqual(result.effect_values, (Fraction(1),))
        self.assertEqual(result.candidate_set_completeness, "UNVERIFIED")

    def test_shared_cause_creates_association_without_interventional_effect(self):
        self.assertEqual(
            self.m2.conditional_distribution(("Y",), {"X": 1}).get((1,)),
            Fraction(1, 1),
        )
        self.assertEqual(self.m2.risk_difference("X", "Y"), Fraction(0, 1))

    def test_conditioning_is_not_intervention(self):
        observational_conditional = self.m2.conditional_distribution(("Y",), {"X": 0}).get((1,), Fraction(0))
        interventional = self.m2.event_probability("Y", 1, {"X": 0})
        self.assertEqual(observational_conditional, Fraction(0, 1))
        self.assertEqual(interventional, Fraction(1, 2))
        self.assertNotEqual(observational_conditional, interventional)

    def test_reverse_causation_is_observationally_equivalent(self):
        self.assertEqual(self.m3.distribution(("X", "Y")), self.observed)
        self.assertEqual(self.m3.event_probability("Y", 1, {"X": 0}), Fraction(1, 2))

    def test_collider_conditioning_induces_dependence(self):
        model = collider_selection_model()
        unconditional = model.distribution(("X", "Y"))
        conditioned = model.conditional_distribution(("X", "Y"), {"C": 1})
        self.assertEqual(unconditional[(1, 1)], Fraction(1, 4))
        self.assertEqual(conditioned[(1, 1)], Fraction(1, 3))
        self.assertEqual(conditioned[(1, 0)], Fraction(1, 3))
        self.assertEqual(conditioned[(0, 1)], Fraction(1, 3))
        self.assertNotEqual(conditioned[(1, 1)], Fraction(4, 9))

    def test_incompatible_candidate_set_is_not_misreported_as_identified(self):
        impossible_observation = {(0, 0): Fraction(1, 1)}
        result = assess_effect_identifiability(
            [self.m1, self.m2],
            ("X", "Y"),
            impossible_observation,
            "X",
            "Y",
        )
        self.assertEqual(result.status, "MODEL_SET_INCOMPATIBLE")
        self.assertEqual(result.matching_model_ids, ())

    def test_intervention_rejects_unknown_variable_or_value(self):
        with self.assertRaises(ValueError):
            self.m1.distribution(("Y",), {"Z": 0})
        with self.assertRaises(ValueError):
            self.m1.distribution(("Y",), {"X": 2})

    def test_conditioning_on_zero_probability_event_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "zero probability"):
            self.m1.conditional_distribution((), {"X": 0, "Y": 1})

    def test_cycle_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "acyclic"):
            FiniteSCM(
                model_id="CYCLIC",
                endogenous_domains={"X": (0, 1), "Y": (0, 1)},
                exogenous_domains={"U": (0, 1)},
                exogenous_distribution={(0,): Fraction(1, 2), (1,): Fraction(1, 2)},
                equations={
                    "X": StructuralEquation("X", ("Y",), {(0,): 0, (1,): 1}),
                    "Y": StructuralEquation("Y", ("X",), {(0,): 0, (1,): 1}),
                },
            )

    def test_probability_mass_must_be_exactly_normalized(self):
        with self.assertRaisesRegex(ValueError, "sum exactly to 1"):
            FiniteSCM(
                model_id="BAD_MASS",
                endogenous_domains={"X": (0, 1)},
                exogenous_domains={"U": (0, 1)},
                exogenous_distribution={(0,): Fraction(1, 3), (1,): Fraction(1, 3)},
                equations={"X": StructuralEquation("X", ("U",), {(0,): 0, (1,): 1})},
            )

    def test_equation_table_must_cover_parent_state_space(self):
        with self.assertRaisesRegex(ValueError, "cover every parent assignment"):
            FiniteSCM(
                model_id="INCOMPLETE_TABLE",
                endogenous_domains={"X": (0, 1)},
                exogenous_domains={"U": (0, 1)},
                exogenous_distribution={(0,): Fraction(1, 2), (1,): Fraction(1, 2)},
                equations={"X": StructuralEquation("X", ("U",), {(0,): 0})},
            )

    def test_candidate_model_ids_must_be_unique(self):
        duplicate = FiniteSCM(
            model_id=self.m1.model_id,
            endogenous_domains=self.m1.endogenous_domains,
            exogenous_domains=self.m1.exogenous_domains,
            exogenous_distribution=self.m1.exogenous_distribution,
            equations=self.m1.equations,
        )
        with self.assertRaisesRegex(ValueError, "unique"):
            assess_effect_identifiability(
                [self.m1, duplicate], ("X", "Y"), self.observed, "X", "Y"
            )


if __name__ == "__main__":
    unittest.main()
