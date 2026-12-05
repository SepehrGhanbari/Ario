# v0.48-geography — architecture of unknowns

Replay v0.47 transfer before accepting the exact higher question as a
node in a declared map. Other questions, answer alphabets, concept
availability, cost, harm, feasibility, dependency rules and provenance
are supplied hypotheses. Up to 256 questions and 1024 dependency rules.
Rules specify alternative pathways: all answer gates and concept gates
within one pathway must hold. Only declared-supported rules enter the
readiness calculation; hypothetical and contradicted edges are retained.
Unknown coverage or absence of a rule is not evidence of impossibility.

Enumerate feasible single-question and two-question portfolios and
all possible answers under the same budget. Rank by worst-case direct
researchability gain, then best-case gain, then cost and IDs. Count
distinct newly researchable questions once. No probabilities or utility
weights are assumed. A newly researchable question is NOT automatically
answered; chains are reported as structural reach hints only. Cycles,
missing concepts, unresolved prerequisites and incompatible answers
remain visible. Missing concepts on one pathway do not block other
sufficient pathways. No implicit acquisition of new concepts.

Replay a chosen frozen answer branch against separately declared readiness
observations, retaining contradictions and incomplete evidence. This is
not independent confirmation or an actual research execution.

Synthetic fixture: two initial questions, one answer-dependent unlock,
one jointly gated question, one missing-concept question, a downstream
chain, an ungrounded cycle, and a hypothetical edge. The two-question
portfolio conditionally unlocks one or two additional questions; no
automatic chain resolution. Eleven unittest methods cover conditional
and joint gates, concepts, cycles, alternatives, cost and harm, incomplete
readouts, falsification, and tampering.

Earlier exact v0.47 research workflow was cancelled. On concurrent
head f5b3425033e66981a26af94cad52d451d7f1689d, run 47111812937, Ubuntu
Python 3.13 recorded 518 passing v0.15-directory tests including all ten
v0.47-kinship tests. Six of eight matrix environments had succeeded at
readback; others and live inference were still in progress.
Exact-head CI for v0.48 must be checked separately.

Limits: authored question map, declared evidence and feasibility, bounded
single/pair research portfolios and direct conditional gains. Structural
reach ignores answer and concept gates and is not a forecast. No
automatic extraction of real-world dependencies, independent evidence,
causal identification, concept invention, execution, main, Planner,
memory, signer or runtime change. No action authority.
