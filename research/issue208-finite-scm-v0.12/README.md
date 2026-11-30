# v0.12 — competing mass and mechanism revision

RESEARCH_ONLY. Reuses v0.7 one-equation edit generator and v0.11
likelihood/validation protocol. A backwards-compatible optional candidate
factory in v0.11 allows the same validation contract for both families;
existing default and historical pinned engine remain unchanged.

A triggered search compares within-factual-stratum mass edits with binary
one-equation changes (one or two truth-table flips, optional existing
non-descendant parent and independent gate) over at most two explicitly
declared targets. Preserve exact factual law and all original endogenous
domains. At most 4096 attempted edits, four seeds, four binary endogenous
and exogenous variables per seed, two original parents per target. Exact
duplicate model records ignored, not semantic equivalence. Reject cycles
using existing v0.7 grammar. No general graph discovery.

Train on samples using common likelihood; ties prefer a mass edit, then
stable enumeration. Report best training likelihoods and all distinct
effects at that likelihood within each searched family; they are not an
identified interval, and the retained candidate is not necessarily unique.
Freeze a simple Laplace-smoothed categorical predictor per design, fitted
only on training batches. Validation is unchanged except that replacement
must also strictly beat this frozen noncausal baseline on fresh data.
The added gate cannot increase the stated single-test false-promotion
bound. It does not establish causal identification or future performance.

Synthetic control: X=U, P(U=1)=1/10, factual X=Y. Old mechanisms Y=U
and Y=X AND U predict P(Y=1|do(X=1))=1/10. Two positive samples trigger
statistical review; mass-only edits cannot alter this law because the
factual stratum fixes U. Structural edits can change off-support
mechanisms. Four fresh positives support a predictive replacement, four
negatives do not. Distinct causal effects at equal training likelihood
are retained in diagnostics. This is a same-author fixture, not external
blind validation. No source authenticity, real-world causal inference,
repeated-test error budget, Planner integration or runtime authorization.
No memory, signer or main changes. v0.9 EXT result remains unchanged.
