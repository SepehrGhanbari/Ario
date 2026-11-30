# Compositional intuition v0.1

Research-only continuation of relational intuition on PR #234. Reuse the
existing replay and exact role-mapping path; retain successful and failed
single transfers. Recombine a non-simultaneous single-channel timing
fragment and a simultaneous two-channel isolation fragment from distinct
declared domains. Evaluate the new schedule in the existing target simulator
against all supplied contexts, resource constraints and per-dimension harms.
A supported composition must be absent from all enumerated full donor
transfers, compatible in all target contexts, and both ablations must yield
a target counterexample. Unrepresentable predictions do not count as
counterexamples by themselves. Preserve provenance and negative results.

The synthetic fixture isolates two partial mechanisms: time separation
alone fails under increased duration, spatial separation alone fails under
channel coupling, and their combination can survive those separate probes.
A joint perturbation can refute it. This is novelty relative to enumerated
transfers, not global novelty, subjective intuition or independent empirical
evidence; the target exhaustive grammar can already contain the hybrid.
Distinct domain labels do not establish independent evidence. No production
runtime, Planner, archive, policy, or authorization change. Six synthetic
tests are supplied; execution status must be taken from exact-head CI.
