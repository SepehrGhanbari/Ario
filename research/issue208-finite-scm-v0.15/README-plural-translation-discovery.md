# Discovery from plural-frame translation ambiguity

Extends, rather than duplicates, the existing v0.43 plural_frames evaluator.
Replay the existing parent, training and diagnostic evaluation. Preserve its
common-query conflicts, translations and subset scores. For every ordered
source/target/third-view triple, compare the direct observed target set with
a narrower target set conditional on the third view. Generate a question
only for an observed diagnostic context with at least two source training
cases and a strict set reduction. Retain diagnostic contradictions, including
cases where neither translation admits the observed target. Prioritize
contradicted conditional translations for scrutiny; no unique cause inferred.

Freeze a chosen question and declared cost, feasibility and zero harm before
fresh observations. Compare both target sets on identical matching contexts,
require at least four complete cases for conditional compatibility, and
retain refutations, missing target values, all fresh evidence and identities.
Set reduction is not semantic equivalence, causal identification, or proof
of improved outcome prediction. No truth by consensus, no automatic adoption.
This is a bounded question generator and prospective translation test,
not unrestricted frame invention. The old plural evaluator continues to
test predictive complementarity separately. Future observations can refute
either set. A separate question may be needed for unobserved contexts.

Ten same-author synthetic tests; existing research unittest discovery
should run them. No independent evidence, live model, new persistent store,
Planner, signer, main or runtime changes. Verify exact-head CI.
