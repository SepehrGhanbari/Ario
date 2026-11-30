# Issue #208 v0.4 — causal sensitivity and decision stability

RESEARCH_ONLY / SYNTHETIC_ONLY / NOT_RUNTIME_INTEGRATED.

Two distinct, conditional sensitivity models extend the v0.3 experiment.
Neither parameter is measured or learned from the observed data.

## 1. Selection-bias budget

For binary X,Y and consistency Y=Y(X), assume both differences
|E[Y(t)|X=1]-E[Y(t)|X=0]| <= delta for t=0,1.
Both observed treatment groups must have positive population mass.
For r_x=E[Y|X=x], the missing mean E[Y(t)|X=1-t] lies in
[max(0,r_t-delta),min(1,r_t+delta)]. By total expectation,
E[Y(t)]=P(X=t)r_t+P(X=1-t)E[Y(t)|X=1-t].
Subtract the two intervals at opposite endpoints. These bounds are sharp
under only the stated assumptions: construct the missing binary potential
outcome independently of the factual binary outcome within each treatment
group, with its mean at the appropriate endpoint. The code emits both
constructive witnesses, and tests reconstruct the factual distribution and
check all constraints. Delta=0 fixes the marginal means but does not prove
randomization; delta=1 recovers consistency-only Manski bounds.

## 2. Structural model mixture budget

Reuse the exact v0.3 front-door model and no-effect counterexample.
Require the entire supplied observed joint law to agree across every
declared model. The nominal model has mixture weight >=1-epsilon; the
remaining nonnegative mass is divided among alternatives. ATE is linear
in the mixture weights (a latent class is drawn before intervention).
The extreme effects are at the nominal model or at the allowed maximum
weight on a single alternative. An explicit latent-class SCM is tested
against the algebraic envelope. This is not a posterior probability that
a graph is wrong or a general bound over all compatible SCMs.
Candidate-set completeness is UNVERIFIED.

## 3. Decision stress test

A deliberately chosen synthetic utility threshold of 1/8 is used:
a strictly positive net effect across all allowed models is robust-above,
a strictly negative net effect across all is robust-below, otherwise
threshold-not-robust. Equality is not a strict preference. Neither result
is an action authorization. The tipping budget is calculated exactly,
not by rounding a grid.

Predicted tipping budgets: selection 3/8; mixture 1/2.
These use different baselines (observed association vs. declared causal
model) and are not comparable numerical measures of confounding.
The parameters are user-supplied assumptions, not empirical estimates.

## 4. Verification

Run from this folder:
    python -B -m unittest discover -s . -p 'test_*.py' -v
    python -B run_sensitivity.py

The CI matrix reruns v0.1-v0.4 and compares v0.4 output with the
predeclared expected results.json. No local execution is claimed.
The bounded exhaustive response-type check uses all integer compositions
of four units over eight possible (X,Y0,Y1) types, excluding single-group
populations. The code and fixtures are same-author, not independent review.

## Limits

Population distributions, binary treatment and outcome, no sampling
uncertainty, no estimation of sensitivity budgets, no general sensitivity
algorithm for front-door violations, no causal discovery, no arbitrary
utility model, no Planner/runtime integration. The earlier front-door
wrong-graph falsifier remains preserved. This is a conditional envelope,
not proof that any bound or decision describes the real world.

Background: Blackwell, A Selection Bias Approach to Sensitivity Analysis
for Causal Effects (2014), https://www.mattblackwell.org/files/papers/sens.pdf
and VanderWeele & Arah (2011), Unmeasured Confounding for General Outcomes,
Treatments, and Confounders: Bias Formulas for Sensitivity Analysis,
https://pmc.ncbi.nlm.nih.gov/articles/PMC3073860/.
The finite binary bound and latent-class envelope are derived above;
they are not claimed as new causal inference theorems.
