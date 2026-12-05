# v0.39 — complementarity of different declared values and contributions

Replay v0.30's dialogue/solver with fixed revised needs, hard boundaries,
budget and costs. Attribute each newly declared capability to its source
participant. Keep previous capabilities common. Compare the full finite
space with common-only, single-source, and leave-one-source-out controls
by filtering the exact exhaustive solver results; each control can choose
any remaining feasible design, not merely disable a feature in one design.

A witness must use at least two contributors, be nondominated in the
per-participant fulfilled-need-set / cost partial order, and have no
no-worse substitute after any used source is removed. Different satisfied
need IDs remain different even when scores match. No summing or averaging
people's preferences. Separate feasibility complementarity from new
need/cost tradeoffs; redundant contribution is not a witness. Preserve
missing representation and optional v0.37/v0.35 exact-option review,
including dissent, without requiring agreement on underlying values.

Synthetic v0.30 example: confidentiality/collaboration and extended public
access contribute different mechanisms. Both combined satisfy all revised
needs at cost 2; neither alone is feasible at the original threshold.
Lowering declared thresholds permits independent feasible alternatives
while the full-need profile remains unavailable without both. A redundant
contribution control should yield no witness.

Limits: source availability ablation is not an experiment on homogeneous
people, and cannot identify whether diversity itself caused the ideas.
Authored capabilities and declared needs, costs, roster and boundaries;
no real values discovered, no welfare or consent authentication, no
live model or actual negotiation, no runtime/Planner/memory/main/signer
integration. Exact finite design space only. Earlier failures retained.
