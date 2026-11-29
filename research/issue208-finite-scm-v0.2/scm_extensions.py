"""Research-only SCM extensions: latent nodes, adjustment, bounds and policies.

This module intentionally implements a bounded collection of transparent
checks. It is not a general causal-identification (ID) algorithm.
"""
from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
from itertools import product

from causal_scm import FiniteSCM


def _fraction(value):
    if isinstance(value, float):
        raise TypeError("Use exact int/Fraction probabilities; floats are not accepted")
    return Fraction(value)


def _canonical_joint(distribution, variables, domains=None):
    variables = tuple(variables)
    if len(set(variables)) != len(variables):
        raise ValueError("Observed variable names must be unique")
    out, total = {}, Fraction(0, 1)
    for raw_row, raw_p in distribution.items():
        row = tuple(raw_row)
        if len(row) != len(variables):
            raise ValueError("Joint-distribution row width does not match variables")
        if domains is not None:
            for name, value in zip(variables, row):
                if name not in domains or value not in domains[name]:
                    raise ValueError(f"Value {value!r} outside domain for {name}")
        p = _fraction(raw_p)
        if p < 0:
            raise ValueError("Probabilities must be non-negative")
        if p:
            out[row] = out.get(row, Fraction(0, 1)) + p
            total += p
    if total != 1:
        raise ValueError("Joint distribution must sum exactly to 1")
    return out


def binary_ate_bounds(observed_distribution, observed_variables, treatment="X", outcome="Y"):
    """Manski worst-case ATE bounds for binary X,Y under consistency only."""
    variables = tuple(observed_variables)
    if treatment == outcome or treatment not in variables or outcome not in variables:
        raise ValueError("Distinct binary treatment and outcome must be observed")
    dist = _canonical_joint(observed_distribution, variables)
    xi, yi = variables.index(treatment), variables.index(outcome)
    if any(row[xi] not in (0, 1) or row[yi] not in (0, 1) for row in dist):
        raise ValueError("Treatment and outcome must be binary")
    p_x1 = sum((p for row, p in dist.items() if row[xi] == 1), Fraction(0, 1))
    p_x0 = 1 - p_x1
    p_x1_y1 = sum((p for row, p in dist.items() if row[xi] == 1 and row[yi] == 1), Fraction(0, 1))
    p_x0_y1 = sum((p for row, p in dist.items() if row[xi] == 0 and row[yi] == 1), Fraction(0, 1))
    y1_bounds = (p_x1_y1, p_x1_y1 + p_x0)
    y0_bounds = (p_x0_y1, p_x0_y1 + p_x1)
    return {
        "status": "PARTIALLY_IDENTIFIED_FROM_OBSERVED_BINARY_DATA",
        "estimand": "ATE = E[Y(1)] - E[Y(0)]",
        "lower": y1_bounds[0] - y0_bounds[1],
        "upper": y1_bounds[1] - y0_bounds[0],
        "mean_y1_bounds": y1_bounds,
        "mean_y0_bounds": y0_bounds,
        "assumptions": ["binary treatment", "binary outcome", "consistency"],
        "not_assumed": ["exchangeability", "no unmeasured confounding", "monotonicity"],
    }


def stochastic_intervention_distribution(model, query_variables, policies):
    """Exact distribution under independent stochastic do-policies.

    Each policy replaces the named structural equation with an independent draw
    from the supplied finite distribution. Multiple policy draws are independent
    of one another and of the model's exogenous state.
    """
    policies = dict(policies)
    if not policies:
        return model.distribution(tuple(query_variables))
    names, normalized = tuple(policies), {}
    for name, raw_policy in policies.items():
        if name not in model.endogenous_domains:
            raise ValueError(f"Stochastic intervention target must be endogenous: {name}")
        policy = {}
        for value, raw_p in raw_policy.items():
            if value not in model.endogenous_domains[name]:
                raise ValueError(f"Policy value {value!r} outside domain for {name}")
            p = _fraction(raw_p)
            if p < 0:
                raise ValueError("Policy probabilities must be non-negative")
            if p:
                policy[value] = policy.get(value, Fraction(0, 1)) + p
        if sum(policy.values(), Fraction(0, 1)) != 1:
            raise ValueError(f"Policy for {name} must sum exactly to 1")
        normalized[name] = policy
    result = defaultdict(Fraction)
    choices = [tuple(normalized[name].items()) for name in names]
    for selected in product(*choices):
        intervention = {name: value for name, (value, _) in zip(names, selected)}
        weight = Fraction(1, 1)
        for _, p in selected:
            weight *= p
        for row, probability in model.distribution(tuple(query_variables), intervention).items():
            result[row] += weight * probability
    return {row: p for row, p in result.items() if p}


def _graph_parents(model):
    nodes = set(model.endogenous_domains) | set(model.exogenous_domains)
    parents = {node: set() for node in nodes}
    for child, equation in model.equations.items():
        parents[child] = set(equation.parents)
    # An arbitrary joint exogenous law need not factorize over the roots.
    # A single latent common parent is a conservative DAG representation
    # of that joint law. It may lose valid independences, never invent them.
    if any(not _exogenous_subset_independent(model, (u,))
           for u in model.exogenous_order):
        root = "__JOINT_EXOGENOUS_ROOT__"
        while root in parents:
            root += "_"
        parents[root] = set()
        for u in model.exogenous_order:
            parents[u].add(root)
    return parents


def _children(parents):
    children = {node: set() for node in parents}
    for child, ps in parents.items():
        for parent in ps:
            children[parent].add(child)
    return children


def _descendants(parents, node):
    children = _children(parents)
    found, todo = set(), list(children[node])
    while todo:
        current = todo.pop()
        if current not in found:
            found.add(current)
            todo.extend(children[current] - found)
    return found


def _d_separated(x, y, conditioned, parents):
    """D-separation by ancestral moralization for a finite DAG."""
    conditioned = set(conditioned)
    ancestors = {x, y} | conditioned
    todo = list(ancestors)
    while todo:
        node = todo.pop()
        for parent in parents[node]:
            if parent not in ancestors:
                ancestors.add(parent)
                todo.append(parent)
    moral = {node: set() for node in ancestors}
    for child in ancestors:
        ps = parents[child] & ancestors
        for parent in ps:
            moral[parent].add(child)
            moral[child].add(parent)
        for left, right in product(ps, ps):
            if left != right:
                moral[left].add(right)
    if x in conditioned or y in conditioned:
        return False
    seen, todo = {x}, [x]
    while todo:
        node = todo.pop()
        for neighbor in moral[node] - conditioned - seen:
            if neighbor == y:
                return False
            seen.add(neighbor)
            todo.append(neighbor)
    return True


def backdoor_adjustment(model, observed_distribution, observed_variables,
                        treatment, outcome, adjustment=()):
    """Check an adjustment set and compute the exact finite g-formula.

    `NOT_BACKDOOR_IDENTIFIED` means only that this set fails the back-door
    criterion; it does not rule out front-door, IV, or general ID solutions.
    """
    observed_variables, adjustment = tuple(observed_variables), tuple(adjustment)
    if treatment == outcome or treatment not in observed_variables or outcome not in observed_variables:
        raise ValueError("Treatment and outcome must be distinct observed variables")
    if len(set(adjustment)) != len(adjustment) or set(adjustment) & {treatment, outcome}:
        raise ValueError("Adjustment variables must be unique and distinct from treatment/outcome")
    if any(name not in observed_variables for name in adjustment):
        raise ValueError("Every adjustment variable must be observed")
    domains = dict(model.exogenous_domains)
    domains.update(model.endogenous_domains)
    dist = _canonical_joint(observed_distribution, observed_variables, domains)
    parents = _graph_parents(model)
    if treatment not in parents or outcome not in parents:
        raise ValueError("Treatment/outcome absent from model graph")
    if any(name in _descendants(parents, treatment) for name in adjustment):
        return {"status": "INVALID_ADJUSTMENT_SET", "reason": "Adjustment set contains a descendant of treatment"}
    backdoor_graph = {node: set(ps) for node, ps in parents.items()}
    for child in backdoor_graph:
        backdoor_graph[child].discard(treatment)
    if not _d_separated(treatment, outcome, adjustment, backdoor_graph):
        return {
            "status": "NOT_BACKDOOR_IDENTIFIED",
            "reason": "At least one back-door path remains open under the supplied adjustment set",
            "other_identification_methods_not_ruled_out": ["front-door", "instrumental variables", "general ID algorithm"],
        }
    xi, yi = observed_variables.index(treatment), observed_variables.index(outcome)
    li = tuple(observed_variables.index(name) for name in adjustment)
    l_values = list(dict.fromkeys(tuple(row[i] for i in li) for row in dist)) if li else [()]
    x_values, y_values = tuple(model.endogenous_domains[treatment]), tuple(model.endogenous_domains[outcome])
    adjusted = {}
    for x_value in x_values:
        y_distribution = {(y_value,): Fraction(0, 1) for y_value in y_values}
        for l_value in l_values:
            p_l = sum((p for row, p in dist.items() if tuple(row[i] for i in li) == l_value), Fraction(0, 1))
            if p_l == 0:
                continue
            p_x_l = sum((p for row, p in dist.items()
                         if row[xi] == x_value and tuple(row[i] for i in li) == l_value), Fraction(0, 1))
            if p_x_l == 0:
                return {
                    "status": "POSITIVITY_VIOLATION",
                    "reason": "Treatment value has zero probability in a positive-mass adjustment stratum",
                    "treatment_value": x_value,
                    "adjustment_value": l_value,
                }
            for y_value in y_values:
                p_y_x_l = sum((p for row, p in dist.items()
                               if row[yi] == y_value and row[xi] == x_value
                               and tuple(row[i] for i in li) == l_value), Fraction(0, 1))
                y_distribution[(y_value,)] += p_l * p_y_x_l / p_x_l
        adjusted[x_value] = {key: value for key, value in y_distribution.items() if value}
    return {
        "status": "BACKDOOR_ADJUSTMENT_AVAILABLE",
        "distribution_by_treatment": adjusted,
        "adjustment_set": adjustment,
        "assumptions": ["supplied DAG is correct", "back-door criterion", "positivity", "consistency"],
        "assumptions_empirically_verified": False,
    }


def iv_wald_analysis(observed_distribution, observed_variables,
                     instrument="Z", treatment="D", outcome="Y"):
    """Compute the binary Wald ratio; do not label it LATE without IV assumptions."""
    variables = tuple(observed_variables)
    if len({instrument, treatment, outcome}) != 3 or any(v not in variables for v in (instrument, treatment, outcome)):
        raise ValueError("Distinct observed binary instrument, treatment and outcome are required")
    dist = _canonical_joint(observed_distribution, variables)
    zi, di, yi = (variables.index(v) for v in (instrument, treatment, outcome))
    if any(row[i] not in (0, 1) for row in dist for i in (zi, di, yi)):
        raise ValueError("Instrument, treatment and outcome must be binary")
    def conditional_mean(target_index, z_value):
        pz = sum((p for row, p in dist.items() if row[zi] == z_value), Fraction(0, 1))
        if pz == 0:
            raise ValueError(f"Instrument level {z_value} has zero probability")
        numerator = sum((p for row, p in dist.items() if row[zi] == z_value and row[target_index] == 1), Fraction(0, 1))
        return numerator / pz
    first_stage = conditional_mean(di, 1) - conditional_mean(di, 0)
    reduced_form = conditional_mean(yi, 1) - conditional_mean(yi, 0)
    if first_stage == 0:
        return {"status": "NO_RELEVANT_FIRST_STAGE", "first_stage": first_stage, "reduced_form": reduced_form}
    return {
        "status": "WALD_RATIO_COMPUTED_INTERPRETATION_CONDITIONAL",
        "first_stage": first_stage,
        "reduced_form_itt": reduced_form,
        "wald_ratio": reduced_form / first_stage,
        "interpretation": "Equals a complier average causal effect only under the IV assumptions; otherwise it is only a ratio of intention-to-treat contrasts.",
        "assumptions_required": ["instrument independence", "exclusion restriction", "monotonicity", "relevance", "consistency", "no interference"],
    }


def _evaluate_state(model, exogenous_state, intervention=None):
    intervention = dict(intervention or {})
    environment = dict(zip(model.exogenous_order, exogenous_state))
    for variable in model._topological_order():
        if variable in intervention:
            environment[variable] = intervention[variable]
        else:
            equation = model.equations[variable]
            environment[variable] = equation.table[tuple(environment[p] for p in equation.parents)]
    return environment


def _exogenous_subset_independent(model, subset):
    subset = tuple(subset)
    complement = tuple(name for name in model.exogenous_order if name not in subset)
    joint, marginal_a, marginal_b = defaultdict(Fraction), defaultdict(Fraction), defaultdict(Fraction)
    for state, raw_p in model.exogenous_distribution.items():
        p = Fraction(raw_p)
        a = tuple(state[model.exogenous_order.index(name)] for name in subset)
        b = tuple(state[model.exogenous_order.index(name)] for name in complement)
        joint[(a, b)] += p
        marginal_a[a] += p
        marginal_b[b] += p
    for a in product(*(model.exogenous_domains[n] for n in subset)):
        for b in product(*(model.exogenous_domains[n] for n in complement)):
            if joint[(a, b)] != marginal_a[a] * marginal_b[b]:
                return False
    return True


def _directed_path_exists(children, start, target, blocked=()):
    blocked = set(blocked)
    if start in blocked or target in blocked:
        return False
    seen, todo = {start}, [start]
    while todo:
        node = todo.pop()
        if node == target:
            return True
        for child in children[node] - blocked - seen:
            seen.add(child)
            todo.append(child)
    return False


def iv_model_audit(model, instrument="Z", treatment="D", outcome="Y"):
    """Audit IV assumptions inside a fully specified synthetic SCM.

    This is a model-conditional check, not empirical proof of IV assumptions.
    """
    if len({instrument, treatment, outcome}) != 3 or any(name not in model.endogenous_domains for name in (instrument, treatment, outcome)):
        raise ValueError("Distinct instrument, treatment and outcome must be endogenous model variables")
    noise = tuple(model.equations[instrument].parents)
    parents = _graph_parents(model)
    children = _children(parents)
    noise_independent = len(noise) == 1 and noise[0] in model.exogenous_domains and _exogenous_subset_independent(model, noise)
    noise_leak = any(
        _directed_path_exists(children, source, target, blocked={instrument})
        for source in noise if source in children for target in (treatment, outcome)
    )
    independence = noise_independent and not noise_leak
    exclusion = not _directed_path_exists(children, instrument, outcome, blocked={treatment})
    monotonicity = all(
        _evaluate_state(model, state, {instrument: 1})[treatment] >=
        _evaluate_state(model, state, {instrument: 0})[treatment]
        for state in model.exogenous_distribution
    )
    observed = model.distribution((instrument, treatment, outcome))
    wald = iv_wald_analysis(observed, (instrument, treatment, outcome), instrument, treatment, outcome)
    relevance = wald.get("status") != "NO_RELEVANT_FIRST_STAGE" and wald.get("first_stage", 0) != 0
    checks = {
        "instrument_independence_within_model": "PASS" if independence else "FAIL",
        "exclusion_restriction_within_graph": "PASS" if exclusion else "FAIL",
        "monotonicity_for_all_exogenous_states": "PASS" if monotonicity else "FAIL",
        "first_stage_relevance": "PASS" if relevance else "FAIL",
        "consistency": "MODELLED_NOT_EMPIRICALLY_VERIFIED",
        "no_interference": "NOT_REPRESENTED_BY_SINGLE_UNIT_SCM",
    }
    ate, complier_mass, complier_effect_total = Fraction(0, 1), Fraction(0, 1), Fraction(0, 1)
    for state, raw_p in model.exogenous_distribution.items():
        p = Fraction(raw_p)
        y0 = _evaluate_state(model, state, {instrument: 0, treatment: 0})[outcome]
        y1 = _evaluate_state(model, state, {instrument: 0, treatment: 1})[outcome]
        ate += p * (y1 - y0)
        d0 = _evaluate_state(model, state, {instrument: 0})[treatment]
        d1 = _evaluate_state(model, state, {instrument: 1})[treatment]
        if d1 > d0:
            complier_mass += p
            complier_effect_total += p * (y1 - y0)
    late = complier_effect_total / complier_mass if complier_mass else None
    core_pass = all(checks[k] == "PASS" for k in (
        "instrument_independence_within_model", "exclusion_restriction_within_graph",
        "monotonicity_for_all_exogenous_states", "first_stage_relevance"))
    return {
        "status": "IV_ASSUMPTIONS_PASS_WITHIN_DECLARED_SYNTHETIC_MODEL" if core_pass else "IV_ASSUMPTIONS_NOT_ESTABLISHED",
        "checks": checks,
        "wald_analysis": wald,
        "model_oracle_ate": ate,
        "model_oracle_late": late,
        "complier_mass": complier_mass,
        "warning": "The model oracle is available only because this synthetic SCM supplies unit-level structural equations and exogenous states. Real observational data do not reveal these counterfactuals directly.",
    }
