# Future capability invention v0.1

Research-only extension of constructive imagination on #234. Replays
the pinned parent and proceeds only when no existing path (including
conditional paths) was found. Enumerates bounded forward prefixes and
backward suffixes under the original constraints. A gap between the two
frontiers suggests an exact-state transition contract, its required effect,
maximum acceptable cost and collateral, and a conditional witness route.
Preserves existing unknown dependencies. Known exact transitions, including
prohibited/infeasible ones, are excluded rather than renamed. This is not
proof of general non-circumvention or authorization for a different route.

The contract is a functional design brief, not working code for an
invented tool. The assumed effect is not evidence of feasibility.
Its test plan calls for an actual prototype, measurement of all interests,
budget checks, a control without the new capability and suffix replay.
Effect magnitude is an L1 syntactic heuristic over declared model units,
not an ethical score or proof of engineering simplicity. All candidates
are retained within the bounded search; exhaustion returns UNKNOWN with
diagnostics. At most 4096 frontier rows each, 50000 pairs and 512 candidates
plus an explicit overflow diagnostic. A single new bridge is considered;
necessity is relative to model, goal and budgets, not the real world.
Seven synthetic tests; no live Planner, archive or runtime changes.
