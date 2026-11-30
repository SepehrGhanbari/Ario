# v0.11 — predictive revision after statistical failure

Research-only extension of v0.10, not a replacement of v0.7 structural
revision or the existing SCM-to-Planner bridge. Start from the fixed
v0.10 monitor; if the declared model class is rejected, generate bounded
rivals by transferring a quarter, half, three quarters or all of a
positive exogenous state's mass to a different state in the same factual
observation stratum. Preserve equations and exact observed law, but allow
counterfactuals to change. Max four incumbents, 16 exogenous states each,
4096 candidates, eight training and eight validation batches. Exact
likelihood, no invented population law from samples.

Select one training-likelihood winner strictly better than every old
model, with stable tie ordering. Freeze full model records, predictions,
training IDs, validation design schedule and remaining cumulative budgets
before receiving validation observations. Return a digest for external
retention. Validation does not fit, select among candidates, change
schedule, or reuse training IDs.

For fresh independent holdout observations conditional on training,
under any fixed old model, the expected likelihood ratio of the frozen
candidate to that model is <=1. Markov's inequality gives probability
<=alpha of candidate/old likelihood >=1/alpha. Require that threshold
against every old model, strict held-out likelihood gain, improvement
over uniform full-domain predictive baseline, and no rejection of the
candidate by the uniform likelihood monitor. These gates are conservative,
not guarantees that the candidate is true. The test is single fixed
holdout; no repeated attempts with reused/selected validation data or
post-hoc alpha. A new attempt needs fresh data and an error-budget policy.

A supported result is a predictive preference relative to these old
models, not causal identification or action authorization. Keep old
models and traces; an inconclusive result does not promote a candidate.
Receipt hash is only meaningful with an externally retained digest.
Observation IDs do not prove independence, unit freshness, or source
authenticity. Candidate grammar covers only one within-stratum mass
transfer, not general mechanism/graph changes. No empirical or independent
holdout. Same-author synthetic controls include reversal, small sample,
reused IDs, mutated receipt, budget, exact false-promotion enumeration
and changed counterfactuals without changed factual law.

Run python -B -m unittest discover -s . -p 'test_*.py' -v
and python -B run_revision_v11.py. No changes to frozen v0.9 evaluation,
memory, signer, main or Planner runtime.
