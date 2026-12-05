# Experience-derived defeasible principles v0.1

Extends the replay and outcome labels already implemented by
recurrence_prevention. Learn bounded, advisory predictions about declared
residual harm criteria from multiple contrasting correction experiences.
Enumerate positive disjunctions of at most two terms, each up to three
feature equalities, excluding terms matching known healthy controls.
Keep every minimal exact rule; disagreements, unseen feature values and
unknown training contexts abstain. No arbitrary lexical selection.
Freeze on training; require fresh validation of both classes and retain
all errors. Criteria-met is not a guarantee of safety.

Revision replays the pinned parent, identifies new actual counterexamples,
promotes the original validation set explicitly into successor training,
learns a replacement, and tests on a fresh separate holdout. Record old
false positives as exception cases and old false negatives as scope
expansion cases only if the replacement predicts them correctly.
Keep the complete parent record even if revision fails. No revision
trigger based solely on missing outcomes or unfamiliar contexts.

Seven synthetic tests, including a learned exception, ambiguity,
disjunction, failed holdout and evidence reuse. Existing principles and
runtime gates are unchanged. Declared feature chronology, evidence
independence, causal validity, and moral validity are not established.
No real archive data or Planner integration. This is a research successor,
not a second memory or SCM/metacognitive engine.
