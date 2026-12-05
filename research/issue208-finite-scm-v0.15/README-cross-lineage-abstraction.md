# Cross-lineage conceptual kinship and blind transfer

Builds on concept_lineage snapshots and the existing v0.29 event predicates.
Uses a minimal conjunction grammar like v0.15 concept transfer but predicts
observed binary episode outcomes, not SCM intervention discrimination. No
fabricated TV values or causal interpretation. Two distinct root datasets
and their full histories are retained; source IDs and references must not
overlap. The model may propose a semantic alignment between 2–4 event roles
and concrete observed event kinds in each domain, or abstain. The bounded
evaluator learns source-only and pooled rules, retaining ties and failures.
A new shared rule must be unique and different from both unique parent
baselines. Alignment validity is structural, not semantic; alternate
alignments can erase novelty. No claim of automatic uniquely correct
alignment.

Freeze predictions across the entire binary grid in a fresh third task
before receiving its episodes. Compare the shared rule and both source-only
baselines on exactly the same readouts. Require full grid coverage, zero
shared errors and strictly more errors for each parent baseline. Record
per-parent witness cases separately from cases both parents get wrong.
The synthetic AND fixture has different witness cases for each parent;
it does not show a single case both fail. The parents are learned symbolic
baselines, not executable versions of the original semantic theories.
A negative result is retained without refitting.

Eleven synthetic tests, including changed outcome, false alignment,
incomplete coverage, reused identities, tampering and scripted model
alignment. No real model or independent empirical evaluation in this change.
Root datasets are used for induction; later history is model context and
provenance, not automatically converted into binary observations. IDs and
digests do not establish authenticity, independence or chronology. No
main, signer, runtime, Planner or operational memory adoption. Existing
research unittest discovery includes this module; verify exact-head CI.
