# Primitive invention v0.1

Research extension on #234. Replay the pinned capability-composition
report. Do not invent if a pair already works. Otherwise enumerate all
simple known-fragment paths within the remaining state/step/cost/harm
bounds, including reuse of action IDs, same-domain and single fragments.
If any solves the contract, retain it instead of inventing. Search
exhaustion is UNKNOWN, not proof of impossibility.

If no path exists, bridge forward and reverse fragment frontiers with
one hypothesized exact-state primitive; require at least one existing
fragment to avoid simply renaming the whole parent contract. Exclude
known edges and explicitly blocked exact edges, including internal
steps. Preserve original prefix/suffix and reject repeated full-route
states. Replay the hypothetical bridge at its maximum modeled resource
allowance, and replay its ablation. Retain all candidates within budgets
and a coordinatewise minimal effect frontier; this is not a ranking
of moral value or actual engineering simplicity.

The specification is a functional requirement and proposed prototype
test, not a discovered physical mechanism or working tool. The fragment
adaptations, transition model and observations are synthetic assumptions.
The finite grammar excludes multi-new-primitive designs and out-of-model
states. No real memory, Planner, runtime or policy integration. Seven
synthetic tests; consult exact-head CI for results.
