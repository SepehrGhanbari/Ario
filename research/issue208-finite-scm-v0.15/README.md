# v0.15 — symbolic concept induction and task transfer

Research only. Reuses the finite SCM evaluator, v0.5 TV and v0.11 digest.
Given two or more distinct training tasks with explicitly aligned abstract
intervention roles, derive discrimination labels from exact distributions,
not from handwritten concept labels. A role is either intervened to 1 or
left natural. Find the minimum-literal conjunction over present, absent or
unrestricted roles that fits all training examples. No arbitrary selection
among minimal ties; abstain on contradictory or one-class training data.
Bounded grammar (1–4 binary roles, <=16 tasks). Not unrestricted concept
invention or automatic semantic alignment.

Freeze the concept, its training digests, and its scope. For a novel task,
the proposal receives only concrete role mapping, measurement variable,
permitted primitive charges and budgets, NOT the target SCMs or their
responses. Enumerate feasible instances and select cheapest predicted
discriminating one (ties: lower harm, fewer roles, stable order). Freeze
all predictions before evaluating the target laws. Compare against a
cheapest-single-intervention baseline and the exhaustive cheapest actual
discriminating design. The exhaustive oracle is evaluated only in the
readback, so do not claim measured speedup. TV>0 means distinct laws, not
certainty from a single sample. This objective concerns discrimination of
two rival laws, not identification of a particular ATE.

Same-author synthetic training: direct gate, stochastic cascade, noisy
reversal. Rule discovered from exact SCM contrasts, not set as a target
in the induction routine. Held-out different variable names, two latent bits, a new outcome
mechanism and a nuisance role that affects the outcome in both rivals but
not their distinguishability; deliberate XOR counterexample with the same declared roles
must expose failure, not be dropped or refitted. Resource/permission,
ambiguity, contradictory training and integrity controls. A negative
transfer invalidates generalization for that task; no automatic scope
expansion from holdout. Identity labels and hashes do not authenticate
independence, timing or semantics. No empirical/external blind validation,
causal truth, Planner/runtime activation, memory, signer or main changes.
