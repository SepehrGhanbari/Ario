# Advanced SCM research-record interface

Extends the existing v0.1 bridge in #460 without changing its schema or solver.
Use original base.assess/replay for candidate-set comparison; advanced.selection
and advanced.mixture for distinct sensitivity budgets; advanced.fixed_design
for v0.5 net-EVSI selection; advanced.revision for v0.7 constructive revision,
prior-free discriminating-test ranking and reserved holdout check without refit.
Each operation returns exact rational values, full inputs/model equations, source
version and normalized digest, assumptions and evidence references, with complete
record recomputation. Local caller supplies trusted modules; Git blob pins verify
normalized module source bytes, not loaded process integrity. No new causal
algorithm, model discovery beyond existing bounded grammar, experiment execution,
or action permission. A fixed-design recommendation is not an authorized action.
Training/holdout separation is logical, not independent collection proof.

This is a separate additive record profile; the base v0.1 record remains valid.
Replay accepts only locally retained bounded research records, not arbitrary
external input; original engine validation and bounds remain. v0.6 adaptive
planning and v0.8/v0.9 benchmark/external protocol are not exposed here. No runtime
Planner or memory changes, no production evidence admission. #460 remains research
only and its external-review disposition remains unchanged. The tests reuse
existing public v0.3-v0.7 fixtures and the existing v0.7 test-discovery job.
