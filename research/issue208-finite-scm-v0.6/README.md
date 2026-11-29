# Issue #208 v0.6 — bounded adaptive causal experiments

Research only, synthetic only, not runtime integrated. Reuses v0.5 fixed
experiment likelihoods and cost/harm eligibility. Two-step horizon,
2–8 candidate models, up to 8 designs and at most 8 possible measurement
states per design. Fresh units are conditionally independent given a fixed
model; repeated measurements on a single unit are not supported.

For posterior p, remaining cost c, harm h, horizon k, terminal value
T(p)=max(0,sum_i p_i*(ATE_i-threshold)).
Recursively choose the maximum of T(p) and
-c_d + sum_o P(o|p,d)*V(p|o,c-c_d,h-h_d,k-1).
Cost and harm must fit the remaining budgets on every possible path.
Exact ties prefer stopping; otherwise stable design ID breaks ties.
Compare to the best feasible fixed sequence of length 0, 1 or 2,
with terminal decision still conditional on all observations.
Both use identical budgets, priors, utility and likelihoods.
No claim of optimality outside the declared bounded menu.

Analytic synthetic control: two observationally equivalent causal
models (ATE 1 or 0); a deliberately engineered diagnostic reveals
model identity with probability 1/2 or returns an ambiguous symbol.
Cost 1/32 per experiment and threshold 1/2. Two fixed tests yield
3/16 gross expected utility minus 1/16 cost = 1/8.
Adaptive stopping yields the same gross utility minus expected cost
3/64 = 9/64 net. Expected test count 3/2 rather than 2. This does not
claim diagnostic availability in a real causal problem.
A four-model parity control has zero one-step information value for
the terminal decision, but two different measurements jointly identify
the effect. Net utility 3/16. Greedy positive-EVSI-only selection misses it.
A four-model routing control makes the second experiment genuinely
outcome-dependent: a cheap group measurement R selects L or H. Both
branches reveal the effect with total cost 5/64, so adaptive value
is 11/64 versus 1/8 for the best fixed sequence. L='?' after R=0
is globally possible but impossible under the remaining posterior;
this triggers review. These engineered controls do not establish real
availability of diagnostics. v0.3/v0.5 front-door models are reused
as a separate regression control.

The policy can consume well-formed observations in memory. An outcome
outside positive posterior predictive support yields MODEL_SET_REVIEW_REQUIRED
and no posterior, rather than a prior reset or invented model. A malformed
measurement is distinct. The output requests measurement review and new
testable rivals, but does not generate or validate new causal hypotheses.
No actual experiments, consent checks, harm estimates, action authorization,
persistent state, Planner, memory or signer integration. Priors and
likelihoods are supplied assumptions, candidate set completeness unverified.
Same-author synthetic fixtures and tests; no external validation.
Expected results are predeclared, not run receipts.

Run:
    python -B -m unittest discover -s . -p 'test_*.py' -v
    python -B run_adaptive.py

Background: Huan & Marzouk, Sequential Bayesian optimal experimental design
via approximate dynamic programming, https://arxiv.org/abs/1604.08320
and Cheng & Huan, Optimal Stopping for Sequential Bayesian Experimental
Design, https://arxiv.org/abs/2509.21734.
