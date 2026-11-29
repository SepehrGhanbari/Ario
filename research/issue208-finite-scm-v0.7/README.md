# Issue #208 v0.7 — bounded constructive causal hypothesis revision

RESEARCH_ONLY / SYNTHETIC_ONLY / NOT_RUNTIME_INTEGRATED.

The engine accepts up to four supplied binary SCM seeds and sixteen
explicit evidence constraints. A population law must be exact and
normalized; a single observation only requires positive predictive
support, never equality to a population frequency. Malformed evidence
raises an error. Original evidence is retained when testing all revisions.
If any seed survives, no model revision is triggered.

When all seeds fail, enumerate a bounded edit grammar for a declared
target equation: keep its parents or add one existing binary variable
(no cycles), flip one or two truth-table rows, either deterministically
or gated by a fresh independent Bernoulli latent variable with probability
1/4, 1/2 or 3/4. At most four endogenous and four exogenous variables
per seed, at most two original target parents, at most 4096 attempted
edits. A budget stop does not return a partial set as exhaustive.
Every survivor carries its source seed, added parent, changed rows and
latent gate probability. No prior weights inferred from counts; distinct
syntactic revisions may be interventionally equivalent.

The authored fixture reuses v0.1 direct and shared-cause models, both
with X=Y observationally. A new exact law P(Y=1|do(X=0))=1/4 falsifies
both seeds (which predict 0 and 1/2). Four generated rivals retain the
old law and fit the new one. Their ATEs are 1/4, 1/2 and 3/4.
The reserved synthetic law P(Y=1|do(X=1))=3/4 is not used in fitting;
it eliminates two of the four candidates, leaving ATE=1/2 within the
remaining declared set. This is a same-author control, not an independent
holdout or real discovery. Holdout IDs cannot reuse training IDs, and
queries already covered by a training population law (including its
marginals) are rejected. This is a basic leakage check, not proof of
independent collection.

Test selection is prior-free: maximize minimum pairwise total variation
across different ATEs, then maximum pairwise TV, then smaller harm/cost
and stable ID. Hard feasibility, cost, harm gates; exclude already
supplied exact population queries and their marginals. Ranking is
limited to 128 survivors; larger sets report a budget stop. Positive TV is statistical separation,
not certain identification in one draw. If only some pairs separate,
report partial separation. This is not EVSI or a globally optimal design.
The candidate query do(X=1), measure Y has min TV 1/4 and max TV 1/2.
Unknown harm or feasibility is excluded; no action authorization.

Limits: single target, bounded truth-table grammar, supplied variables,
exact population laws or support events only, no finite-sample likelihood
rejection, no real-world latent-variable discovery, graph completeness
UNVERIFIED, no independent validation, no automatic execution or
runtime integration. A failure to find a revision is not an impossibility
theorem. No memory, signer or production changes.

Run:
    python -B -m unittest discover -s . -p 'test_*.py' -v
    python -B run_revision.py

Expected results are predeclared. Background: Peters, Janzing, Schölkopf,
Elements of Causal Inference (2017), sections on causal model equivalence
and falsifiability; https://mitpress.mit.edu/9780262037310/elements-of-causal-inference/
