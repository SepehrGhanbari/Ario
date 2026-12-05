# Issue #208 v0.8 — paired end-to-end benchmark

RESEARCH_ONLY / SYNTHETIC_ONLY / NOT_RUNTIME_INTEGRATED.

Two protocols are intentionally not conflated.

## Exact population track

The benchmark constructs 36 equally weighted hidden response-type worlds
with identical observed X=Y and different potential outcomes. Each world
is determined by two masses from the fixed grid {0,1/8,1/6,1/4,3/8,1/2}.
The evaluator alone receives the world's response-type table and true ATE;
the policy receives initial evidence and requested intervention laws.
This is API-level answer withholding, not security isolation, an external
holdout, or an unknown-to-author benchmark. Exact population queries are
idealized, not one physical sample.

The policy calls the v0.1 candidate-set check (in the initial control),
v0.2 consistency bounds, v0.4 sensitivity at delta=1, and v0.7 revision,
reserved-evidence evaluation and prior-free test ranking. No candidate
agreement is promoted into certainty: the decision uses consistency-only
outer bounds narrowed by measured interventional means. If the grammar
cannot fit, direct estimand measurements remain possible. Costs and harm
are synthetic: x0 costs 1/32, x1 costs 1/16, each harm 1; total budget
3/32 and harm 2, or 1/16 and harm 1 for a restricted control. Decision
threshold 3/8; strict preference only, equality unresolved.

Compare association-only, one cheap query, two fixed orders, a simple
bounds-only early-stop baseline, and integrated research. Report strict
errors, unresolved cases, coverage failures, cost, harm, experiment count,
net regret, revision, holdout rejection and fallback counts. Abstention
is not free in utility: no action may forgo benefit; report separately.
Do not hide if a simple baseline ties or wins.

## Sampled track

Reuse v0.3 front-door rivals and v0.6 marker/parity/routing controls.
Use v0.3 conditional front-door functional, v0.5 likelihood and greedy
selection/posterior, v0.6 dynamic policy and replay. Enumerate every
positive-probability path under each hidden true model, weighting by
the declared prior. Compare against best fixed sequence and one-step
greedy with identical budgets and terminal utility. The world model is
used only in the evaluator, not to choose experiments. All paths are
checked for cumulative budgets. Report expected utility, cost, harm,
experiment count, and wrong terminal preference. This is not an
independently generated model class; it reuses known authored controls.
Same SCM evaluator, separate scoring traversal. No claim of out-of-class
sampled robustness; v0.7 support-event revision is not a statistical
model rejection test and is not used to fit exact laws from sample data.

## Reproduction

    python -B -m unittest discover -s . -p 'test_*.py' -v
    python -B run_benchmark.py

CI emits full machine-readable metrics and compares repeated runs in
each environment. Tests include predeclared analytic sampled oracles and
exact population coverage/decision checks. No performance threshold is
tuned from the reported metrics. Same-author synthetic evaluation only;
no independent external evidence, actual execution, consent evaluation,
empirical costs, hidden-truth security boundary or runtime integration.
The policy menu and utility assumptions are declared, not discovered.
No memory, signing or main-branch changes.
