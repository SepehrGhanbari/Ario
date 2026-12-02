# v0.42 — missing capability specification and cross-domain composition

Uses the v0.30 solver and v0.41 resource-partition engine. From an explicitly
nominated capacity conflict, enumerate fully satisfying counterfactual rows
with that rule removed for diagnosis only. For each proper demand partition
derive nondominated required capacity / existing cost pairs and remaining
activation budget. This happens even with no inventory or knowledge primitives.
No goal, party predicate, boundary or budget is altered.

A bounded knowledge library declares supply and separation primitives, their
domains, compatible interface, throughput, supported features, cost and source.
Compose only different-domain, matching-interface pairs; capacity is the
bottleneck minimum, cost is additive, compatibility is intersection. Filter
by inferred specs, then replay the v0.41 engine. A known sufficient resource
or feasible baseline stops invention. Each new design records provenance,
qualification criteria, and unused capacity as a hypothetical opportunity
for further inquiry. Qualification binds declared observations to the frozen
candidate and checks original allocation under the new resource contract.
A failed independence, cost, capacity or compatibility test can reject it.

Limits: single nominated replaceable shared capacity rule, proper partition,
one synthesized bank at a time, bounded declared primitive grammar; no free
semantic invention or proof that a physical mechanism exists. Cross-domain
labels and independence are supplied assumptions. Headroom is not proof of
new functionality. Qualification is caller-declared, unauthenticated, not
a real experiment. No execution, consent, main/Planner/memory/signer changes.
