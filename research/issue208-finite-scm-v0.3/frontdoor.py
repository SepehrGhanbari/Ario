"""Single observed mediator front-door functional, finite exact SCM lab."""
from fractions import Fraction
from collections import defaultdict
from itertools import product
from scm_extensions import (_canonical_joint, _graph_parents, _children,
                            _directed_path_exists, _d_separated)


def _remove_outgoing(parents, node):
    return {child: ps - {node} for child, ps in parents.items()}


def frontdoor_adjustment(model, observed_distribution, observed_variables,
                         treatment="X", mediator="M", outcome="Y"):
    """Identify total effect only under the declared graph and full X,M support.

    No structural equation or intervention oracle is used for the functional.
    The model supplies domains, graph and its joint-noise representation.
    A failed criterion is not a general nonidentification proof.
    """
    model.validate()
    variables = tuple(observed_variables)
    names = (treatment, mediator, outcome)
    if len(set(names)) != 3 or not set(names) <= set(variables):
        raise ValueError("Distinct treatment, mediator and outcome must be observed")
    if not set(variables) <= set(model.endogenous_domains):
        raise ValueError("Observed variables must be endogenous")
    dist = _canonical_joint(observed_distribution, variables, model.endogenous_domains)
    parents = _graph_parents(model)
    children = _children(parents)
    checks = {
        "mediated_directed_path_exists": (
            _directed_path_exists(children, treatment, mediator)
            and _directed_path_exists(children, mediator, outcome)),
        "all_directed_paths_intercepted": not _directed_path_exists(
            children, treatment, outcome, blocked=(mediator,)),
        "treatment_mediator_backdoor_blocked": _d_separated(
            treatment, mediator, (), _remove_outgoing(parents, treatment)),
        "mediator_outcome_backdoor_blocked_by_treatment": _d_separated(
            mediator, outcome, (treatment,), _remove_outgoing(parents, mediator)),
    }
    if not all(checks.values()):
        return {"status": "FRONTDOOR_CRITERION_NOT_MET", "checks": checks,
                "failed_checks": [k for k, v in checks.items() if not v],
                "general_identification": "NOT_ASSESSED"}
    xi, mi, yi = (variables.index(n) for n in names)
    xs, ms, ys = (model.endogenous_domains[n] for n in names)
    px, pxm, pxmy = defaultdict(Fraction), defaultdict(Fraction), defaultdict(Fraction)
    for row, p in dist.items():
        x, m, y = row[xi], row[mi], row[yi]
        px[x] += p
        pxm[x, m] += p
        pxmy[x, m, y] += p
    missing = [(x, m) for x, m in product(xs, ms) if not pxm[x, m]]
    if missing:
        return {"status": "POSITIVITY_VIOLATION", "checks": checks,
                "missing_treatment_mediator_cells": missing,
                "general_identification": "NOT_ASSESSED"}
    # P(y|do(x)) = sum_m P(m|x) sum_x' P(y|m,x') P(x').
    inner = {(m, y): sum((pxmy[a, m, y] / pxm[a, m] * px[a]
                         for a in xs), Fraction(0))
             for m, y in product(ms, ys)}
    result = {x: {(y,): sum((pxm[x, m] / px[x] * inner[m, y]
                             for m in ms), Fraction(0))
                  for y in ys} for x in xs}
    result = {x: {k: p for k, p in row.items() if p} for x, row in result.items()}
    return {"status": "FRONTDOOR_ADJUSTMENT_AVAILABLE",
            "checks": checks, "distribution_by_treatment": result,
            "assumptions": ["correct causal DAG", "consistency", "full X-M positivity"],
            "assumptions_empirically_verified": False,
            "general_identification": "NOT_ASSESSED"}
