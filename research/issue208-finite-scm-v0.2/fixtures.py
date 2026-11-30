"""Synthetic SCM fixtures for the bounded v0.2 experiments."""
from fractions import Fraction
from causal_scm import FiniteSCM, StructuralEquation


def direct_cause():
    half = Fraction(1, 2)
    return FiniteSCM(
        model_id="DIRECT_CAUSE",
        endogenous_domains={"X": (0, 1), "Y": (0, 1)},
        exogenous_domains={"U": (0, 1)},
        exogenous_distribution={(0,): half, (1,): half},
        equations={
            "X": StructuralEquation("X", ("U",), {(0,): 0, (1,): 1}),
            "Y": StructuralEquation("Y", ("X",), {(0,): 0, (1,): 1}),
        },
    )


def hidden_common_cause():
    half = Fraction(1, 2)
    return FiniteSCM(
        model_id="HIDDEN_COMMON_CAUSE",
        endogenous_domains={"H": (0, 1), "X": (0, 1), "Y": (0, 1)},
        exogenous_domains={"U": (0, 1)},
        exogenous_distribution={(0,): half, (1,): half},
        equations={
            "H": StructuralEquation("H", ("U",), {(0,): 0, (1,): 1}),
            "X": StructuralEquation("X", ("H",), {(0,): 0, (1,): 1}),
            "Y": StructuralEquation("Y", ("H",), {(0,): 0, (1,): 1}),
        },
    )


def measured_confounder():
    # C ~ Bernoulli(1/2), UX ~ Bernoulli(1/5), independent.
    # X = C xor UX; Y = X or C. Both treatment levels occur in each C stratum.
    return FiniteSCM(
        model_id="MEASURED_CONFOUNDER_WITH_OVERLAP",
        endogenous_domains={"C": (0, 1), "X": (0, 1), "Y": (0, 1), "W": (0, 1)},
        exogenous_domains={"UC": (0, 1), "UX": (0, 1)},
        exogenous_distribution={
            (0, 0): Fraction(2, 5),
            (0, 1): Fraction(1, 10),
            (1, 0): Fraction(2, 5),
            (1, 1): Fraction(1, 10),
        },
        equations={
            "C": StructuralEquation("C", ("UC",), {(0,): 0, (1,): 1}),
            "X": StructuralEquation("X", ("C", "UX"), {
                (0, 0): 0, (0, 1): 1, (1, 0): 1, (1, 1): 0,
            }),
            "Y": StructuralEquation("Y", ("X", "C"), {
                (0, 0): 0, (0, 1): 1, (1, 0): 1, (1, 1): 1,
            }),
            "W": StructuralEquation("W", ("X",), {(0,): 0, (1,): 1}),
        },
    )


def encouragement_noncompliance():
    # Random encouragement Z; latent compliance type C.
    # Never-takers: 0->0; compliers: 0->1; always-takers: 1->1.
    # Only compliers benefit, so ATE=1/2 and LATE=1.
    exo = {}
    c_probs = {"never": Fraction(1, 4), "complier": Fraction(1, 2), "always": Fraction(1, 4)}
    for c, pc in c_probs.items():
        for uz in (0, 1):
            exo[(c, uz)] = pc * Fraction(1, 2)
    return FiniteSCM(
        model_id="RANDOM_ENCOURAGEMENT_NONCOMPLIANCE",
        endogenous_domains={"Z": (0, 1), "D": (0, 1), "Y": (0, 1)},
        exogenous_domains={"C": ("never", "complier", "always"), "UZ": (0, 1)},
        exogenous_distribution=exo,
        equations={
            "Z": StructuralEquation("Z", ("UZ",), {(0,): 0, (1,): 1}),
            "D": StructuralEquation("D", ("Z", "C"), {
                (0, "never"): 0, (1, "never"): 0,
                (0, "complier"): 0, (1, "complier"): 1,
                (0, "always"): 1, (1, "always"): 1,
            }),
            "Y": StructuralEquation("Y", ("D", "C"), {
                (0, "never"): 0, (1, "never"): 0,
                (0, "complier"): 0, (1, "complier"): 1,
                (0, "always"): 0, (1, "always"): 0,
            }),
        },
    )


def collider_selection():
    # A and B are hidden common causes of X and Y respectively; both also
    # cause collider C. Conditioning on C opens X <- A -> C <- B -> Y.
    quarter = Fraction(1, 4)
    return FiniteSCM(
        model_id="COLLIDER_SELECTION_BACKDOOR",
        endogenous_domains={"A": (0, 1), "B": (0, 1), "X": (0, 1), "Y": (0, 1), "C": (0, 1)},
        exogenous_domains={"UA": (0, 1), "UB": (0, 1)},
        exogenous_distribution={(0, 0): quarter, (0, 1): quarter, (1, 0): quarter, (1, 1): quarter},
        equations={
            "A": StructuralEquation("A", ("UA",), {(0,): 0, (1,): 1}),
            "B": StructuralEquation("B", ("UB",), {(0,): 0, (1,): 1}),
            "X": StructuralEquation("X", ("A",), {(0,): 0, (1,): 1}),
            "Y": StructuralEquation("Y", ("B",), {(0,): 0, (1,): 1}),
            "C": StructuralEquation("C", ("A", "B"), {
                (0, 0): 0, (0, 1): 1, (1, 0): 1, (1, 1): 1,
            }),
        },
    )
