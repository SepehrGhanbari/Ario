# v0.41 — structural invention from conflict

Reuses v0.30 exact finite negotiation. Given an explicitly nominated shared
capacity constraint and hypothetical additional independent resource contracts,
first tests whether baseline is infeasible and whether removing the named rule
alone admits an option. This deletion is only a diagnostic, never a solution.
Enumerates assignments of the old demand dimensions to the original resource
and one or more eligible independent resources, retaining the original bank.
Each split replaces the single pooled constraint by explicit per-bank capacity
constraints and charges fixed activation costs against the unchanged budget.
All other global rules, every party's need predicates, weights, thresholds,
hard boundaries, evidence, and roster are preserved. A candidate is replayed
with the existing solver. No action is authorized.

Synthetic case: two hard demands of 2 units on a common 3-unit bank are
incompatible. A separately supplied 2-unit access bank at cost 1 permits
both demands without changing either value. Insufficient capacity, budget,
compatibility, or another unresolved constraint yield no solution. A stress
test replays the prior structure under a changed resource contract.

Limits: the inventory, independence and compatibility assumptions are
authored, not empirically verified. This is bounded combinatorial structural
invention, not open-ended invention of physical mechanisms. The nominated
rule must really represent a replaceable capacity constraint; the module
does not verify that semantics. New resource impacts and affected parties
need separate real-world assessment. No live model, authenticated consent,
actual deployment, main, Planner, memory or signer change. Earlier negative
results retained.
