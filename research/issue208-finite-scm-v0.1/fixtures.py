"""Deterministic synthetic SCM fixtures for Issue #208."""
from fractions import Fraction

from causal_scm import FiniteSCM, StructuralEquation


HALF = Fraction(1, 2)


def m1_x_causes_y() -> FiniteSCM:
    # U -> X -> Y
    return FiniteSCM(
        model_id="M1_X_CAUSES_Y",
        endogenous_domains={"X": (0, 1), "Y": (0, 1)},
        exogenous_domains={"U": (0, 1)},
        exogenous_distribution={(0,): HALF, (1,): HALF},
        equations={
            "X": StructuralEquation("X", ("U",), {(0,): 0, (1,): 1}),
            "Y": StructuralEquation("Y", ("X",), {(0,): 0, (1,): 1}),
        },
    )


def m2_shared_cause() -> FiniteSCM:
    # U -> X and U -> Y; no X -> Y edge.
    return FiniteSCM(
        model_id="M2_SHARED_CAUSE",
        endogenous_domains={"X": (0, 1), "Y": (0, 1)},
        exogenous_domains={"U": (0, 1)},
        exogenous_distribution={(0,): HALF, (1,): HALF},
        equations={
            "X": StructuralEquation("X", ("U",), {(0,): 0, (1,): 1}),
            "Y": StructuralEquation("Y", ("U",), {(0,): 0, (1,): 1}),
        },
    )


def m3_reverse_causation() -> FiniteSCM:
    # U -> Y -> X; no X -> Y edge.
    return FiniteSCM(
        model_id="M3_REVERSE_CAUSATION",
        endogenous_domains={"X": (0, 1), "Y": (0, 1)},
        exogenous_domains={"U": (0, 1)},
        exogenous_distribution={(0,): HALF, (1,): HALF},
        equations={
            "Y": StructuralEquation("Y", ("U",), {(0,): 0, (1,): 1}),
            "X": StructuralEquation("X", ("Y",), {(0,): 0, (1,): 1}),
        },
    )


def collider_selection_model() -> FiniteSCM:
    # Independent X and Y become associated after conditioning on their collider C.
    return FiniteSCM(
        model_id="COLLIDER_SELECTION",
        endogenous_domains={"X": (0, 1), "Y": (0, 1), "C": (0, 1)},
        exogenous_domains={"UX": (0, 1), "UY": (0, 1)},
        exogenous_distribution={
            (0, 0): Fraction(1, 4),
            (0, 1): Fraction(1, 4),
            (1, 0): Fraction(1, 4),
            (1, 1): Fraction(1, 4),
        },
        equations={
            "X": StructuralEquation("X", ("UX",), {(0,): 0, (1,): 1}),
            "Y": StructuralEquation("Y", ("UY",), {(0,): 0, (1,): 1}),
            "C": StructuralEquation(
                "C",
                ("X", "Y"),
                {(0, 0): 0, (0, 1): 1, (1, 0): 1, (1, 1): 1},
            ),
        },
    )
