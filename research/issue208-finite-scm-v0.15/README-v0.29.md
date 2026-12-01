# v0.29 — bounded unknown-variable discovery

Research-only continuation of Issue #208. It reuses the latent-regime, instrument-synthesis and bounded-curiosity work from earlier versions, but addresses a narrower remaining gap: searching permitted raw traces for an omitted measurable feature after the known context leaves outcome heterogeneity unexplained.

## Method

1. Freeze training episodes, declared known variables, trace schema, trace-coverage status, permissions, measurement-cost budget and minimum within-stratum support.
2. Measure residual outcome heterogeneity after conditioning on known variables.
3. Generate candidates from a bounded grammar: event presence/count, peak concurrency, overlap between event kinds, and same-resource contention.
4. Score each candidate using exact conditional Gini reduction within known-context strata. Retain co-best candidates rather than treating a score tie as unique discovery.
5. If timestamps are unavailable, return `NEW_INSTRUMENT_REQUIRED` with the missing fields; do not impute an unmeasured variable.
6. Freeze the candidate and prospective holdout protocol before collecting fresh episodes. Holdout evaluation rejects training-ID reuse and never reselects or refits.
7. A replicated pattern is predictive association only. Causal status remains `NOT_ESTABLISHED`; a separate permitted randomized intervention is required to test causality where manipulation is feasible and harm-reviewed.

## Synthetic falsifiers

The fixture holds route and payload constant while success/failure varies with overlapping operation intervals. The bounded grammar proposes peak concurrency (and may retain an overlap predicate with the same score). A fresh complete holdout with the same direction replicates the predictive pattern; a reversed holdout refutes it; incomplete coverage cannot claim full replication. Without timestamps, the result is `NEW_INSTRUMENT_REQUIRED`.

## Limits

- Same-author synthetic episodes; no external or live Ario observations.
- Bounded event vocabulary and feature grammar; no unrestricted semantic invention and no proof that all possible variables were searched.
- Finite-sample Gini scores are descriptive selection criteria, not statistical significance, confidence intervals or causal identification.
- Trace completeness, event semantics, clocks and source authenticity are declared, not independently authenticated.
- Candidate equivalence and confounding remain possible; workload, environment/version and resource pressure are follow-up checks, not established causes.
- No experiment is executed, no production data is accessed, no action is authorized, and no Planner/live-memory/main/signer integration is claimed.
- Failure to find a candidate in this grammar does not establish that no omitted variable exists.
