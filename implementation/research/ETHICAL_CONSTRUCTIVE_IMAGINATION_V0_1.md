# Constructive imagination v0.1

Research successor on #234. Reuse the existing replayed principle-conflict
report and its per-interest best bounds, rather than create a second
operational Planner (#466). Invent a bounded goal region by combining the
best declared residual-harm bounds of both original options, with strict
improvement over each. The exact future state is not supplied.
Regress declared additive effects to predecessor states, enforce source
preconditions, then replay each path forward from the declared present.
Retain multidimensional terminal and accumulated collateral bounds, step
and cost budgets, and an intermediate state ceiling. No scalar moral
ranking; retain a Pareto frontier with identical uncertainty dependencies.
Explicitly prohibited or infeasible transitions are excluded. Unknown
feasibility/permission yields conditional hypotheses with dependencies,
never authorization. Already-achieved goals admit zero-step paths.
No-path means only within this declared finite grammar and budgets;
search exhaustion retains partial diagnostics with UNKNOWN status.
At most 4096 states, 16 transitions, 5 steps and 50000 reverse expansions.
Seven synthetic tests. State coordinates and action effects are caller
assumptions, not independently observed or discovered. No arbitrary
natural-language goal invention, stochastic planning, live execution,
archive mutation, real-world prediction, or Planner integration.
