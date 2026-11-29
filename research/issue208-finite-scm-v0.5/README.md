# Issue #208 v0.5 — experiment design for causal rivals

RESEARCH_ONLY / SYNTHETIC_ONLY / NOT_RUNTIME_INTEGRATED.

Reuse the two v0.3 SCMs with the same full observed joint law P(X,M,Y)
but different total effects (1/4 and 0). Each candidate design specifies
observed variables, a fixed atomic intervention (or passive observation),
and 1–4 conditionally IID fresh units. The exact model likelihood is the
product of per-unit distributions, not conditioning on an intervention
variable. The finite outcome space is limited to 4096 states per design.

## Objectives

For declared positive model weights p_i, likelihood L_i(o), and terminal
utility difference g_i=ATE_i-threshold:
baseline utility=max(0,sum_i p_i*g_i).
Expected sample information value (EVSI) =
sum_o max(0,sum_i p_i*L_i(o)*g_i) - baseline.
This is the expected improvement for the declared two-action decision,
not generic information gain. Subtract an explicitly commensurate cost.
Total variation (TV) = 1/2 sum_o |L_i(o)-L_j(o)|.
Report minimum pair TV, minimum TV across models with positive versus nonpositive
net effect, and expected improvement in Bayes classification accuracy.
The latter is sum_o max_i p_i L_i(o)-max_i p_i.
Pairwise TV is not a multi-model identification probability.
The posterior is conditional on the supplied model class and prior;
a zero-predictive-mass outcome returns no posterior.

## Constraints and decision

Unknown feasibility/harm, harm over budget, or cost over budget make a
design ineligible. The declared harm index is a synthetic quantity,
not an assessment of real-world harm or consent. Select only eligible
designs with strictly positive net EVSI; rank by net EVSI, then worst
cross-decision TV, then smaller harm and cost, then stable ID.
Report the eligible Pareto frontier in EVSI, worst pair TV, cost and
harm separately. No design is executable or authorized by this ranking.
The no-experiment option has zero incremental cost and value.

The authored example uses equal model weights, threshold 1/8, cost cap
1/32, harm cap 2. Cost/harm are illustrative inputs, not measured values.
Passive observations have zero TV because the two models are
observationally equivalent. The strongest single measurement in the
listed fixture (do(M=1), observe Y) violates the harm budget.
The chosen design is do(X=1), observe Y once, rather than the more
informative but more expensive joint M,Y measurement.
Two IID samples can improve distinction but need not justify their cost.

## Run

    python -B -m unittest discover -s . -p 'test_*.py' -v
    python -B run_design.py

Expected values in results.json are predeclared, not execution receipts.
CI reproduces all five version outputs. The EVSI is checked against
enumeration of every deterministic terminal policy for four designs.
A three-model test distinguishes model-identity separation from
decision-relevant separation. Same-author synthetic tests,
no independent review or external experiment.

## Limits

Fixed designs only, bounded sample size, finite known candidate SCMs,
exact population probabilities, assumed IID and perfect measurement.
No automatic causal discovery, optimality over unlisted experiments,
robustness across priors, adaptive stopping, empirical cost/harm estimation,
consent verification, physical action, Planner, memory or signer changes.
Candidate-set completeness is UNVERIFIED and priors are assumptions.
Model mismatch is not resolved by discarding inconvenient alternatives.

Background: Bayesian experimental design and expected value of sample
information: https://pmc.ncbi.nlm.nih.gov/articles/PMC8409486/
and https://www2.stat.duke.edu/~scs/BayesDesignPeptide.pdf
