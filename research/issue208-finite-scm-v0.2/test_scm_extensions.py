import sys
from pathlib import Path
from fractions import Fraction
import unittest

V1 = Path(__file__).resolve().parents[1] / "issue208-finite-scm-v0.1"
sys.path.insert(0, str(V1))

from causal_scm import FiniteSCM, StructuralEquation, assess_effect_identifiability
from scm_extensions import (
    backdoor_adjustment,
    binary_ate_bounds,
    iv_model_audit,
    iv_wald_analysis,
    stochastic_intervention_distribution,
)
from fixtures import direct_cause, hidden_common_cause, measured_confounder, encouragement_noncompliance, collider_selection


class SCMExtensionTests(unittest.TestCase):
    def test_hidden_common_cause_matches_direct_cause_observationally(self):
        hidden, direct = hidden_common_cause(), direct_cause()
        self.assertEqual(hidden.distribution(("X", "Y")), direct.distribution(("X", "Y")))
        self.assertEqual(hidden.risk_difference("X", "Y"), 0)
        self.assertEqual(direct.risk_difference("X", "Y"), 1)

    def test_observed_projection_is_not_point_identified_across_hidden_and_direct_models(self):
        hidden, direct = hidden_common_cause(), direct_cause()
        observed = direct.distribution(("X", "Y"))
        result = assess_effect_identifiability([direct, hidden], ("X", "Y"), observed, "X", "Y")
        self.assertEqual(result.status, "NOT_IDENTIFIABLE_WITHIN_DECLARED_MODEL_SET")
        self.assertEqual(set(result.effect_values), {Fraction(0), Fraction(1)})

    def test_hidden_common_cause_blocks_backdoor_adjustment(self):
        model = hidden_common_cause()
        result = backdoor_adjustment(model, model.distribution(("X", "Y")), ("X", "Y"), "X", "Y")
        self.assertEqual(result["status"], "NOT_BACKDOOR_IDENTIFIED")
        self.assertIn("general ID algorithm", result["other_identification_methods_not_ruled_out"])

    def test_measured_confounder_adjustment_matches_scm_intervention(self):
        model = measured_confounder()
        observed_vars = ("C", "X", "Y")
        observed = model.distribution(observed_vars)
        result = backdoor_adjustment(model, observed, observed_vars, "X", "Y", ("C",))
        self.assertEqual(result["status"], "BACKDOOR_ADJUSTMENT_AVAILABLE")
        for x in (0, 1):
            self.assertEqual(result["distribution_by_treatment"][x], model.distribution(("Y",), {"X": x}))

    def test_conditioning_on_collider_is_not_a_valid_backdoor_adjustment(self):
        model = collider_selection()
        observed_vars = ("X", "Y", "C")
        observed = model.distribution(observed_vars)
        unadjusted = backdoor_adjustment(model, observed, observed_vars, "X", "Y", ())
        conditioned = backdoor_adjustment(model, observed, observed_vars, "X", "Y", ("C",))
        self.assertEqual(unadjusted["status"], "BACKDOOR_ADJUSTMENT_AVAILABLE")
        self.assertEqual(conditioned["status"], "NOT_BACKDOOR_IDENTIFIED")
        for x in (0, 1):
            self.assertEqual(unadjusted["distribution_by_treatment"][x], model.distribution(("Y",), {"X": x}))

    def test_unadjusted_measured_confounder_does_not_pass_backdoor(self):
        model = measured_confounder()
        observed_vars = ("C", "X", "Y")
        result = backdoor_adjustment(model, model.distribution(observed_vars), observed_vars, "X", "Y", ())
        self.assertEqual(result["status"], "NOT_BACKDOOR_IDENTIFIED")

    def test_outcome_cannot_be_used_as_an_adjustment_variable(self):
        model = measured_confounder()
        observed_vars = ("C", "X", "Y", "W")
        with self.assertRaisesRegex(ValueError, "distinct from treatment/outcome"):
            backdoor_adjustment(model, model.distribution(observed_vars), observed_vars, "X", "Y", ("Y",))

    def test_post_treatment_descendant_cannot_be_adjusted_for(self):
        model = measured_confounder()
        observed_vars = ("C", "X", "Y", "W")
        result = backdoor_adjustment(model, model.distribution(observed_vars), observed_vars, "X", "Y", ("W",))
        self.assertEqual(result["status"], "INVALID_ADJUSTMENT_SET")

    def test_manski_bounds_contain_both_observationally_equivalent_effects(self):
        model = hidden_common_cause()
        observed = model.distribution(("X", "Y"))
        bounds = binary_ate_bounds(observed, ("X", "Y"), "X", "Y")
        self.assertEqual((bounds["lower"], bounds["upper"]), (Fraction(0), Fraction(1)))

    def test_bounds_reject_non_binary_variables(self):
        with self.assertRaisesRegex(ValueError, "binary"):
            binary_ate_bounds({("a", 0): Fraction(1, 2), ("b", 1): Fraction(1, 2)}, ("X", "Y"))

    def test_stochastic_policy_is_exact_mixture_of_atomic_interventions(self):
        model = encouragement_noncompliance()
        q = Fraction(3, 4)
        actual = stochastic_intervention_distribution(model, ("Y",), {"Z": {0: 1-q, 1: q}})
        y0 = model.distribution(("Y",), {"Z": 0})
        y1 = model.distribution(("Y",), {"Z": 1})
        expected = {k: (1-q)*y0.get(k, 0) + q*y1.get(k, 0) for k in set(y0)|set(y1)}
        expected = {k:v for k,v in expected.items() if v}
        self.assertEqual(actual, expected)
        self.assertEqual(actual[(1,)], Fraction(3, 8))

    def test_stochastic_policy_requires_exact_normalization(self):
        model = encouragement_noncompliance()
        with self.assertRaisesRegex(ValueError, "sum exactly to 1"):
            stochastic_intervention_distribution(model, ("Y",), {"Z": {0: Fraction(1, 3), 1: Fraction(1, 3)}})

    def test_wald_ratio_is_not_automatically_called_late(self):
        model = encouragement_noncompliance()
        observed = model.distribution(("Z", "D", "Y"))
        result = iv_wald_analysis(observed, ("Z", "D", "Y"))
        self.assertEqual(result["status"], "WALD_RATIO_COMPUTED_INTERPRETATION_CONDITIONAL")
        self.assertEqual(result["first_stage"], Fraction(1, 2))
        self.assertEqual(result["reduced_form_itt"], Fraction(1, 2))
        self.assertEqual(result["wald_ratio"], Fraction(1))
        self.assertIn("only a ratio", result["interpretation"])

    def test_iv_model_audit_separates_ate_from_late(self):
        model = encouragement_noncompliance()
        result = iv_model_audit(model)
        self.assertEqual(result["status"], "IV_ASSUMPTIONS_PASS_WITHIN_DECLARED_SYNTHETIC_MODEL")
        self.assertEqual(result["model_oracle_ate"], Fraction(1, 2))
        self.assertEqual(result["model_oracle_late"], Fraction(1))
        self.assertEqual(result["complier_mass"], Fraction(1, 2))
        self.assertEqual(result["checks"]["no_interference"], "NOT_REPRESENTED_BY_SINGLE_UNIT_SCM")

    def test_iv_monotonicity_failure_is_detected(self):
        model = encouragement_noncompliance()
        eqs = dict(model.equations)
        eqs["D"] = StructuralEquation("D", ("Z", "C"), {
            (0, "never"): 0, (1, "never"): 0,
            (0, "complier"): 1, (1, "complier"): 0,
            (0, "always"): 1, (1, "always"): 1,
        })
        defier = FiniteSCM("WITH_DEFIER", model.endogenous_domains, model.exogenous_domains,
                           model.exogenous_distribution, eqs)
        result = iv_model_audit(defier)
        self.assertEqual(result["checks"]["monotonicity_for_all_exogenous_states"], "FAIL")
        self.assertEqual(result["status"], "IV_ASSUMPTIONS_NOT_ESTABLISHED")

    def test_iv_exclusion_failure_is_detected(self):
        model = encouragement_noncompliance()
        eqs = dict(model.equations)
        eqs["Y"] = StructuralEquation("Y", ("D", "C", "Z"), {
            (d, c, z): int((c == "complier" and d == 1) or z == 1)
            for d in (0, 1) for c in ("never", "complier", "always") for z in (0, 1)
        })
        direct = FiniteSCM("DIRECT_Z_EFFECT", model.endogenous_domains, model.exogenous_domains,
                           model.exogenous_distribution, eqs)
        result = iv_model_audit(direct)
        self.assertEqual(result["checks"]["exclusion_restriction_within_graph"], "FAIL")

    def test_iv_assignment_noise_cannot_directly_affect_outcome(self):
        model = encouragement_noncompliance()
        eqs = dict(model.equations)
        eqs["Y"] = StructuralEquation("Y", ("D", "C", "UZ"), {
            (d, c, uz): int((c == "complier" and d == 1) or uz == 1)
            for d in (0, 1) for c in ("never", "complier", "always") for uz in (0, 1)
        })
        leaked = FiniteSCM("ASSIGNMENT_NOISE_LEAK", model.endogenous_domains, model.exogenous_domains,
                           model.exogenous_distribution, eqs)
        result = iv_model_audit(leaked)
        self.assertEqual(result["checks"]["instrument_independence_within_model"], "FAIL")

    def test_iv_independence_failure_is_detected(self):
        model = encouragement_noncompliance()
        correlated = {}
        for c in ("never", "complier", "always"):
            for uz in (0, 1):
                pc = {"never": Fraction(1,4), "complier": Fraction(1,2), "always": Fraction(1,4)}[c]
                pu1 = {"never": Fraction(1,4), "complier": Fraction(3,4), "always": Fraction(1,4)}[c]
                correlated[(c, uz)] = pc * (pu1 if uz else 1-pu1)
        biased = FiniteSCM("CORRELATED_INSTRUMENT", model.endogenous_domains, model.exogenous_domains,
                           correlated, model.equations)
        result = iv_model_audit(biased)
        self.assertEqual(result["checks"]["instrument_independence_within_model"], "FAIL")

    def test_backdoor_adjustment_detects_positivity_violation(self):
        half = Fraction(1, 2)
        model = FiniteSCM(
            "NO_OVERLAP",
            {"C": (0,1), "X": (0,1), "Y": (0,1)},
            {"U": (0,1)},
            {(0,): half, (1,): half},
            {
                "C": StructuralEquation("C", ("U",), {(0,):0, (1,):1}),
                "X": StructuralEquation("X", ("C",), {(0,):0, (1,):1}),
                "Y": StructuralEquation("Y", ("X","C"), {(0,0):0,(0,1):1,(1,0):1,(1,1):1}),
            },
        )
        obs_vars = ("C","X","Y")
        result = backdoor_adjustment(model, model.distribution(obs_vars), obs_vars, "X", "Y", ("C",))
        self.assertEqual(result["status"], "POSITIVITY_VIOLATION")


if __name__ == "__main__":
    unittest.main()
