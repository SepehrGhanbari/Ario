# v0.10 — noisy measurement and finite-class predictive review

Research-only. Builds on v0.5/v0.6 and leaves the frozen v0.9 engine and EXT
results unchanged. This is not a new Planner integration; the existing
adaptive bridge remains unchanged. Prior EXT tie with bounds-only is retained.

* Explicit independent binary misclassification and missingness channel
  as an SCM leaf, leaving the underlying causal effect unchanged. Known
  channel probabilities only, missing not dropped. Does not estimate noise,
  handle informative missingness, or certify assumptions.
* Reuse the v0.6 exact policy and best fixed plan. Select adaptive only if its
  expected utility minus declared additional computation overhead strictly
  exceeds fixed. Equal value prefers simpler fixed policy. This is an
  in-class comparison with prior and synthetic utility, not a universal
  selection rule nor replacement of the v0.9 bounds-only default.
* Sequential model-class review beyond zero predictive support: for each
  fixed model, compare likelihood of the observed history with a uniform
  predictive alternative on the full measurement domain. Under each fixed
  null and predictable choice of fresh IID measurements the ratio is a
  nonnegative supermartingale; Ville's inequality controls the probability
  of ever crossing 1/alpha. All null members must be excluded before class
  review. This is an intersection-union test; the class guarantee does not
  assert simultaneous individual-model inference. No post-hoc selection of
  start, alpha, model class, channels or alternative, nor reset. Persisted
  history and design choices must be supplied truthfully; code does not
  authenticate them. Exclusion is monotone in the replayed history. Lack of
  rejection is not evidence of completeness or correct causal structure.
* Scope: <=8 models, designs and history steps, bounded v0.5 measurement
  space, exact arithmetic, hard cumulative cost/harm budgets. No new
  hypothesis automatically fitted or posterior invented on rejection.
  Review task may be routed to the already implemented constructive
  revision bridge in a later change, using properly separated data.

Controls: noisy/clean routing, parity tie, overhead reversal, rare events
with nonzero probability under all models, exact finite enumeration of
null false-class rejection including adaptive measurement selection.
Same-author synthetic controls; not independent blind validation. No
empirical results, real-world authorization or main runtime activation.

Run python -B -m unittest discover -s . -p 'test_*.py' -v
and python -B run_noisy.py from this directory.
