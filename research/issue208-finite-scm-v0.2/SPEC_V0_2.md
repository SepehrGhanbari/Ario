# Ario Issue #208 — finite SCM research lab v0.2

**Status:** `RESEARCH_ONLY / SYNTHETIC_ONLY / NOT_RUNTIME_INTEGRATED`  
**Depends on:** v0.1 exact finite SCM evaluator  
**Scope:** latent-variable counterexamples, bounded back-door adjustment, binary ATE bounds, stochastic interventions, and an encouragement/noncompliance example.

## 1. Why this increment

The v0.1 lab demonstrated observational equivalence in a supplied finite candidate set. v0.2 adds four distinct research checks without claiming to implement general causal identification:

1. Explicit hidden endogenous common causes and observed-variable projections.
2. A graph-based back-door adjustment check, including hidden nodes and positivity.
3. Worst-case partial-identification bounds for binary treatment and outcome.
4. Stochastic policy interventions and a randomized encouragement design with imperfect treatment compliance.

## 2. Hidden variables and observed projections

The hidden-common-cause fixture has `U -> H -> X` and `H -> Y`, with `H` unobserved. The direct-cause fixture has `U -> X -> Y`. Both induce the same observed law:

`P(X=0,Y=0)=1/2`, `P(X=1,Y=1)=1/2`.

But the direct-cause model has risk difference 1, while intervening on `X` in the hidden-common-cause model has risk difference 0. Omitting `H` from the observed projection does not erase its structural role. This is a synthetic non-identification counterexample, not a claim that an unknown real confounder has been found.

## 3. Back-door adjustment: a deliberately limited identification method

The implementation builds the supplied DAG including exogenous and hidden endogenous nodes. It checks a candidate adjustment set using the back-door graph (outgoing edges from treatment removed) and d-separation by ancestral moralization. It rejects adjustment variables that are descendants of treatment and then checks positivity in each positive-mass adjustment stratum.

If the check passes, it computes the exact finite g-formula:

`P(Y=y | do(X=x)) = sum_l P(Y=y | X=x, L=l) P(L=l)`.

If a path remains open, the status is `NOT_BACKDOOR_IDENTIFIED`, not `NOT_IDENTIFIABLE`. Front-door, instrumental-variable, and general ID strategies are not ruled out. The DAG is a supplied assumption; graph correctness cannot be empirically established by this program.

The measured-confounder fixture has `C -> X`, `C -> Y`, and `X -> Y`, with overlap in both treatment levels within both `C` strata. Adjustment for `C` recovers the exact interventional distribution in the synthetic oracle. Omitting `C` leaves an open back-door path. A separate collider fixture verifies that conditioning on `C` when `X <- A -> C <- B -> Y` can open a path that was otherwise blocked; the adjustment checker rejects that set.

## 4. Binary ATE bounds without exchangeability

For binary treatment `X` and outcome `Y`, under consistency only, the implementation returns worst-case bounds:

- `E[Y(1)]` in `[P(X=1,Y=1), P(X=1,Y=1)+P(X=0)]`
- `E[Y(0)]` in `[P(X=0,Y=1), P(X=0,Y=1)+P(X=1)]`
- ATE bounds are the lower bound for `E[Y(1)]` minus the upper bound for `E[Y(0)]`, and vice versa for the upper endpoint.

For the perfect positive observed association in the hidden-confounder fixture, the bounds are `[0,1]`. This contains both synthetic model effects, 0 and 1, and does not pretend to point-identify either. These are population-distribution bounds, not finite-sample confidence intervals.

## 5. Stochastic policy intervention

A stochastic policy replaces a structural equation with an independent draw from a supplied finite probability distribution. The evaluator computes the resulting exact outcome distribution by mixing atomic interventions. The test requires this to equal the corresponding weighted mixture of `do(X=x)` distributions.

This is closer to policies that change the probability of receiving a service than an unrealistic instruction that deterministically forces every unit into one treatment state. Policy interpretation still depends on a well-defined treatment and the supplied structural model.

## 6. Encouragement and noncompliance

The synthetic design contains a randomized encouragement `Z`, actual treatment receipt `D`, and outcome `Y`. Latent compliance types are never-takers, compliers, and always-takers. The instrument changes treatment receipt for compliers only; only compliers benefit in the fixture.

Expected synthetic oracle values:

- First stage `E[D|Z=1]-E[D|Z=0] = 1/2`.
- Reduced-form ITT `E[Y|Z=1]-E[Y|Z=0] = 1/2`.
- Wald ratio `= 1`.
- Population ATE `= 1/2`.
- Complier average causal effect `= 1`.

The implementation reports the Wald ratio without automatically calling it LATE. It separately checks instrument independence, exclusion, monotonicity, and relevance inside the fully specified synthetic SCM. Consistency is only modelled, and no-interference is not represented by the single-unit SCM. In real data these assumptions require substantive justification; they are not proven by a nonzero first stage.

## 7. Acceptance results and stop conditions

The local synthetic suite currently contains 19 tests and the experiment runner emits a deterministic JSON result. Repository CI reruns v0.1 and v0.2 across Linux/Windows and Python 3.11–3.14 against the exact committed v0.1 evaluator.

This increment does not implement the general Shpitser–Pearl ID algorithm, do-calculus, front-door adjustment, causal discovery, statistical estimation, confidence intervals, sensitivity analysis, continuous variables, time-varying confounding, transportability, mediation, or Ario runtime integration. It does not infer hidden variables from provenance, hashes, signatures, or correlations.

Stop this slice when the exact tests pass and the expected synthetic results are reproduced. A later general-ID implementation must be a separate reviewed project with independent benchmark oracles and explicit assumptions.
