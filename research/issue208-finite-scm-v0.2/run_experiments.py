"""Run the bounded synthetic SCM v0.2 experiments."""
from __future__ import annotations
import json
import sys
from fractions import Fraction
from pathlib import Path

V1 = Path(__file__).resolve().parents[1] / "issue208-finite-scm-v0.1"
sys.path.insert(0, str(V1))

from causal_scm import assess_effect_identifiability
from scm_extensions import backdoor_adjustment, binary_ate_bounds, iv_model_audit, stochastic_intervention_distribution
from fixtures import direct_cause, hidden_common_cause, measured_confounder, encouragement_noncompliance, collider_selection


def encode(value):
    if isinstance(value, Fraction):
        return str(value)
    if isinstance(value, dict):
        return {str(k): encode(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [encode(v) for v in value]
    return value


def main():
    hidden = hidden_common_cause()
    direct = direct_cause()
    hidden_obs = hidden.distribution(("X", "Y"))
    hidden_backdoor = backdoor_adjustment(hidden, hidden_obs, ("X", "Y"), "X", "Y")
    bounds = binary_ate_bounds(hidden_obs, ("X", "Y"))
    candidate_assessment = assess_effect_identifiability(
        [direct, hidden], ("X", "Y"), direct.distribution(("X", "Y")), "X", "Y"
    ).as_dict()

    measured = measured_confounder()
    measured_vars = ("C", "X", "Y", "W")
    measured_obs = measured.distribution(measured_vars)
    adjusted = backdoor_adjustment(measured, measured_obs, measured_vars, "X", "Y", ("C",))

    collider = collider_selection()
    collider_vars = ("X", "Y", "C")
    collider_obs = collider.distribution(collider_vars)
    collider_no_adjustment = backdoor_adjustment(collider, collider_obs, collider_vars, "X", "Y", ())
    collider_adjusted = backdoor_adjustment(collider, collider_obs, collider_vars, "X", "Y", ("C",))

    iv_model = encouragement_noncompliance()
    iv = iv_model_audit(iv_model)
    policy = stochastic_intervention_distribution(iv_model, ("Y",), {"Z": {0: Fraction(1,4), 1: Fraction(3,4)}})

    output = {
        "experiment": "ARIO_ISSUE_208_SCM_V0_2",
        "status": "RESEARCH_ONLY_SYNTHETIC",
        "hidden_confounder": {
            "observed_xy": encode(hidden_obs),
            "candidate_set_assessment": encode(candidate_assessment),
            "direct_model_risk_difference": encode(direct.risk_difference("X", "Y")),
            "hidden_model_risk_difference": encode(hidden.risk_difference("X", "Y")),
            "p_y1_do_x0": encode(hidden.event_probability("Y", 1, {"X": 0})),
            "p_y1_do_x1": encode(hidden.event_probability("Y", 1, {"X": 1})),
            "backdoor_check": encode(hidden_backdoor),
            "binary_ate_bounds": encode(bounds),
        },
        "measured_confounder": {
            "observed_cxyw": encode(measured_obs),
            "adjusted_distribution": encode(adjusted),
            "oracle_do_x0": encode(measured.distribution(("Y",), {"X": 0})),
            "oracle_do_x1": encode(measured.distribution(("Y",), {"X": 1})),
        },
        "collider_selection": {
            "observed_xyc": encode(collider_obs),
            "without_adjustment": encode(collider_no_adjustment),
            "adjusting_for_collider": encode(collider_adjusted),
        },
        "random_encouragement_noncompliance": {
            "observed_zdy": encode(iv_model.distribution(("Z", "D", "Y"))),
            "iv_audit": encode(iv),
            "stochastic_policy_p_z1_3_4": encode(policy),
        },
        "limitations": [
            "Finite discrete deterministic SCMs only",
            "Back-door adjustment only; not a general ID or do-calculus implementation",
            "DAGs, structural equations, and candidate models are supplied assumptions",
            "Latent-variable examples are synthetic and do not identify real-world latent states",
            "Manski bounds require binary treatment/outcome and consistency",
            "IV assumptions are checked only inside the declared synthetic model; no-interference is not represented",
            "Stochastic policy draws are independent of exogenous noise and each other",
            "No raw-sample estimation, confidence intervals, continuous variables, longitudinal treatment, or runtime integration",
        ],
    }
    print(json.dumps(output, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
