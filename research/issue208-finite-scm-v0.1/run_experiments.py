"""Run the bounded Issue #208 v0.1 synthetic experiment suite."""
from __future__ import annotations

import json
from fractions import Fraction

from causal_scm import assess_effect_identifiability
from fixtures import (
    collider_selection_model,
    m1_x_causes_y,
    m2_shared_cause,
    m3_reverse_causation,
)


def encode_distribution(distribution):
    return [
        {"values": list(values), "probability": str(probability)}
        for values, probability in sorted(distribution.items())
    ]


def main():
    m1 = m1_x_causes_y()
    m2 = m2_shared_cause()
    m3 = m3_reverse_causation()
    observed = m1.distribution(("X", "Y"))

    candidate_set_result = assess_effect_identifiability(
        [m1, m2, m3],
        ("X", "Y"),
        observed,
        treatment="X",
        outcome="Y",
    )
    restricted_positive_control = assess_effect_identifiability(
        [m1],
        ("X", "Y"),
        observed,
        treatment="X",
        outcome="Y",
    )

    collider = collider_selection_model()
    result = {
        "experiment": "ARIO_ISSUE_208_FINITE_SCM_V0_1",
        "status": "RESEARCH_ONLY_SYNTHETIC",
        "observational_distribution_XY": encode_distribution(observed),
        "candidate_models": [
            {
                "model_id": model.model_id,
                "risk_difference": str(model.risk_difference("X", "Y")),
                "p_y1_do_x0": str(model.event_probability("Y", 1, {"X": 0})),
                "p_y1_do_x1": str(model.event_probability("Y", 1, {"X": 1})),
            }
            for model in (m1, m2, m3)
        ],
        "candidate_set_assessment": candidate_set_result.as_dict(),
        "restricted_positive_control": restricted_positive_control.as_dict(),
        "conditioning_vs_intervention": {
            "m2_p_y1_given_x0": str(m2.conditional_distribution(("Y",), {"X": 0}).get((1,), Fraction(0))),
            "m2_p_y1_do_x0": str(m2.event_probability("Y", 1, {"X": 0})),
        },
        "collider_selection": {
            "unconditional_xy": encode_distribution(collider.distribution(("X", "Y"))),
            "conditioned_on_c1_xy": encode_distribution(collider.conditional_distribution(("X", "Y"), {"C": 1})),
        },
        "limitations": [
            "Finite discrete models only",
            "Candidate SCMs are supplied, not discovered",
            "Identification is assessed only within the declared finite candidate set",
            "Candidate-set completeness is unverified",
            "No raw-sample estimation, confidence intervals, continuous variables, or general do-calculus",
            "No claim about real-world causal truth or Ario runtime integration",
        ],
    }
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
