"""Finite, exact, research-only Structural Causal Model reference evaluator.

This module evaluates explicitly declared finite SCMs. It does not discover
causal graphs, estimate models from samples, or authenticate model assumptions.
"""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
from typing import Hashable, Mapping

Value = Hashable
Distribution = dict[tuple[Value, ...], Fraction]


@dataclass(frozen=True)
class StructuralEquation:
    """A deterministic structural function over an explicitly ordered parent set."""

    variable: str
    parents: tuple[str, ...]
    table: Mapping[tuple[Value, ...], Value]


@dataclass(frozen=True)
class FiniteSCM:
    """A finite discrete SCM with an explicit joint distribution over exogenous noise.

    Endogenous equations are deterministic conditional on their parents. All
    exogenous stochasticity (including dependence/shared causes) is represented
    by `exogenous_distribution`.
    """

    model_id: str
    endogenous_domains: Mapping[str, tuple[Value, ...]]
    exogenous_domains: Mapping[str, tuple[Value, ...]]
    exogenous_distribution: Mapping[tuple[Value, ...], Fraction]
    equations: Mapping[str, StructuralEquation]

    def __post_init__(self) -> None:
        self.validate()

    @property
    def exogenous_order(self) -> tuple[str, ...]:
        return tuple(self.exogenous_domains.keys())

    def _domain(self, name: str) -> tuple[Value, ...]:
        if name in self.endogenous_domains:
            return self.endogenous_domains[name]
        if name in self.exogenous_domains:
            return self.exogenous_domains[name]
        raise ValueError(f"Unknown variable: {name}")

    def _topological_order(self) -> tuple[str, ...]:
        indegree = {name: 0 for name in self.endogenous_domains}
        children = {name: [] for name in self.endogenous_domains}

        for child, equation in self.equations.items():
            for parent in equation.parents:
                if parent in indegree:
                    indegree[child] += 1
                    children[parent].append(child)

        ready = deque(sorted(name for name, degree in indegree.items() if degree == 0))
        order: list[str] = []
        while ready:
            node = ready.popleft()
            order.append(node)
            for child in sorted(children[node]):
                indegree[child] -= 1
                if indegree[child] == 0:
                    ready.append(child)

        if len(order) != len(indegree):
            raise ValueError("Causal graph must be acyclic")
        return tuple(order)

    def validate(self) -> None:
        if not self.model_id:
            raise ValueError("model_id must be non-empty")
        if set(self.endogenous_domains) & set(self.exogenous_domains):
            raise ValueError("Endogenous and exogenous variable names must be disjoint")
        if set(self.equations) != set(self.endogenous_domains):
            raise ValueError("Every endogenous variable must have exactly one equation")

        for group_name, domains in (
            ("endogenous", self.endogenous_domains),
            ("exogenous", self.exogenous_domains),
        ):
            for name, values in domains.items():
                if not name or not values:
                    raise ValueError(f"Invalid {group_name} domain for {name!r}")
                try:
                    if len(set(values)) != len(values):
                        raise ValueError(f"Duplicate values in {group_name} domain for {name}")
                except TypeError as exc:
                    raise ValueError(f"Values in {group_name} domains must be hashable") from exc

        expected_states = set(product(*(self.exogenous_domains[name] for name in self.exogenous_order)))
        if set(self.exogenous_distribution) != expected_states:
            raise ValueError("Exogenous distribution must enumerate the full Cartesian state space")

        total = Fraction(0, 1)
        for state, raw_weight in self.exogenous_distribution.items():
            if isinstance(raw_weight, float):
                raise TypeError("Use exact int/Fraction probabilities; floats are not accepted")
            weight = Fraction(raw_weight)
            if weight < 0:
                raise ValueError("Exogenous probabilities must be non-negative")
            total += weight
        if total != 1:
            raise ValueError("Exogenous probabilities must sum exactly to 1")

        for variable, equation in self.equations.items():
            if equation.variable != variable:
                raise ValueError(f"Equation key mismatch for {variable}")
            if len(set(equation.parents)) != len(equation.parents):
                raise ValueError(f"Duplicate parent in equation for {variable}")
            parent_domains = [self._domain(parent) for parent in equation.parents]
            expected_rows = set(product(*parent_domains))
            if set(equation.table) != expected_rows:
                raise ValueError(f"Equation table for {variable} must cover every parent assignment")
            for output in equation.table.values():
                if output not in self.endogenous_domains[variable]:
                    raise ValueError(f"Equation output outside domain for {variable}")

        self._topological_order()

    def distribution(
        self,
        query_vars: tuple[str, ...] | list[str],
        intervention: Mapping[str, Value] | None = None,
    ) -> Distribution:
        """Return an exact marginal distribution, optionally under do()-intervention."""
        query_vars = tuple(query_vars)
        intervention = dict(intervention or {})

        if len(set(query_vars)) != len(query_vars):
            raise ValueError("Query variables must be unique")
        if any(name not in self.endogenous_domains for name in query_vars):
            raise ValueError("Queries must name endogenous variables")

        for name, value in intervention.items():
            if name not in self.endogenous_domains or value not in self.endogenous_domains[name]:
                raise ValueError(f"Invalid intervention {name}={value!r}")

        result: defaultdict[tuple[Value, ...], Fraction] = defaultdict(Fraction)
        order = self._topological_order()

        for exogenous_state, raw_weight in self.exogenous_distribution.items():
            weight = Fraction(raw_weight)
            if weight == 0:
                continue

            environment = dict(zip(self.exogenous_order, exogenous_state))
            for variable in order:
                if variable in intervention:
                    # Surgical intervention: replace this variable's equation.
                    environment[variable] = intervention[variable]
                else:
                    equation = self.equations[variable]
                    parent_values = tuple(environment[parent] for parent in equation.parents)
                    environment[variable] = equation.table[parent_values]

            result[tuple(environment[name] for name in query_vars)] += weight

        return {key: value for key, value in result.items() if value}

    def conditional_distribution(
        self,
        query_vars: tuple[str, ...] | list[str],
        given: Mapping[str, Value],
    ) -> Distribution:
        """Return P(query | given) by conditioning; this does not perform intervention."""
        query_vars = tuple(query_vars)
        given = dict(given)

        if set(query_vars) & set(given):
            raise ValueError("Query and conditioning variables must be disjoint")
        if any(name not in self.endogenous_domains for name in given):
            raise ValueError("Conditioning variables must be endogenous")
        for name, value in given.items():
            if value not in self.endogenous_domains[name]:
                raise ValueError(f"Invalid conditioning value {name}={value!r}")

        joint_vars = query_vars + tuple(given)
        joint = self.distribution(joint_vars)
        selected: defaultdict[tuple[Value, ...], Fraction] = defaultdict(Fraction)

        for row, probability in joint.items():
            query_row = row[: len(query_vars)]
            given_row = row[len(query_vars) :]
            if given_row == tuple(given.values()):
                selected[query_row] += probability

        mass = sum(selected.values(), Fraction(0, 1))
        if mass == 0:
            raise ValueError("Conditioning event has zero probability")
        return {key: value / mass for key, value in selected.items() if value}

    def event_probability(
        self,
        variable: str,
        value: Value,
        intervention: Mapping[str, Value] | None = None,
    ) -> Fraction:
        if variable not in self.endogenous_domains or value not in self.endogenous_domains[variable]:
            raise ValueError(f"Invalid event {variable}={value!r}")
        return self.distribution((variable,), intervention=intervention).get((value,), Fraction(0, 1))

    def risk_difference(
        self,
        treatment: str,
        outcome: str,
        treatment_values: tuple[Value, Value] = (0, 1),
        outcome_value: Value = 1,
    ) -> Fraction:
        """Compute P(Y=y | do(X=high)) - P(Y=y | do(X=low)) exactly."""
        if treatment == outcome:
            raise ValueError("Treatment and outcome must be different variables")
        if treatment not in self.endogenous_domains or outcome not in self.endogenous_domains:
            raise ValueError("Treatment and outcome must be endogenous variables")
        low, high = treatment_values
        if low not in self.endogenous_domains[treatment] or high not in self.endogenous_domains[treatment]:
            raise ValueError("Treatment values must belong to the treatment domain")
        if outcome_value not in self.endogenous_domains[outcome]:
            raise ValueError("Outcome value must belong to the outcome domain")

        p_high = self.event_probability(outcome, outcome_value, {treatment: high})
        p_low = self.event_probability(outcome, outcome_value, {treatment: low})
        return p_high - p_low


@dataclass(frozen=True)
class IdentifiabilityResult:
    status: str
    matching_model_ids: tuple[str, ...]
    effects_by_model: Mapping[str, Fraction]
    effect_values: tuple[Fraction, ...]
    candidate_set_completeness: str = "UNVERIFIED"

    def as_dict(self) -> dict:
        return {
            "status": self.status,
            "matching_model_ids": list(self.matching_model_ids),
            "effects_by_model": {key: str(value) for key, value in self.effects_by_model.items()},
            "effect_values": [str(value) for value in self.effect_values],
            "candidate_set_completeness": self.candidate_set_completeness,
        }


def _canonical_distribution(distribution: Mapping[tuple[Value, ...], Fraction]) -> Distribution:
    canonical: Distribution = {}
    total = Fraction(0, 1)
    for key, raw_weight in distribution.items():
        if isinstance(raw_weight, float):
            raise TypeError("Use exact int/Fraction probabilities; floats are not accepted")
        weight = Fraction(raw_weight)
        if weight < 0:
            raise ValueError("Distribution probabilities must be non-negative")
        if weight:
            canonical[tuple(key)] = weight
            total += weight
    if total != 1:
        raise ValueError("Observed population distribution must sum exactly to 1")
    return canonical


def assess_effect_identifiability(
    candidate_models: tuple[FiniteSCM, ...] | list[FiniteSCM],
    observed_variables: tuple[str, ...] | list[str],
    observed_population_distribution: Mapping[tuple[Value, ...], Fraction],
    treatment: str,
    outcome: str,
    treatment_values: tuple[Value, Value] = (0, 1),
    outcome_value: Value = 1,
) -> IdentifiabilityResult:
    """Assess effect uniqueness only within an explicitly declared finite model set.

    This is not a general identification algorithm and cannot establish that the
    declared candidate set contains every model compatible with the real process.
    """
    models = tuple(candidate_models)
    if not models:
        raise ValueError("At least one candidate model is required")
    ids = [model.model_id for model in models]
    if len(set(ids)) != len(ids):
        raise ValueError("Candidate model IDs must be unique")

    observed_variables = tuple(observed_variables)
    observed = _canonical_distribution(observed_population_distribution)

    matching: list[FiniteSCM] = []
    for model in models:
        predicted = model.distribution(observed_variables)
        if predicted == observed:
            matching.append(model)

    if not matching:
        return IdentifiabilityResult(
            status="MODEL_SET_INCOMPATIBLE",
            matching_model_ids=(),
            effects_by_model={},
            effect_values=(),
        )

    effects = {
        model.model_id: model.risk_difference(
            treatment=treatment,
            outcome=outcome,
            treatment_values=treatment_values,
            outcome_value=outcome_value,
        )
        for model in matching
    }
    unique_effects = tuple(sorted(set(effects.values())))

    if len(unique_effects) == 1:
        status = "IDENTIFIED_WITHIN_DECLARED_MODEL_SET"
    else:
        status = "NOT_IDENTIFIABLE_WITHIN_DECLARED_MODEL_SET"

    return IdentifiabilityResult(
        status=status,
        matching_model_ids=tuple(model.model_id for model in matching),
        effects_by_model=effects,
        effect_values=unique_effects,
    )
