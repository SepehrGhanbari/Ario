# Issue #208 — finite SCM v0.3: single-mediator front-door

Research only; synthetic exact population probabilities, no runtime integration.

The declared graph includes U -> X, U -> Y, X -> M -> Y. U is hidden.
Back-door with no adjustment fails. Front-door identifies the total effect
conditional on the supplied graph, consistency and full X-M positivity.
The three graphical conditions are tested separately. This deliberately
requires an actual mediated directed path, and supports one mediator only.

The functional uses observed probabilities, not the intervention oracle:
P(y|do(x)) = sum_m P(m|x) sum_a P(y|m,a) P(a).
An independent analytic calculation for the authored fixture gives
P(Y=1|do(X=0))=5/8 and P(Y=1|do(X=1))=7/8.
The observed risk difference is 1/2, causal risk difference 1/4;
consistency-only bounds are [-1/4,3/4]. All expected values are
predeclared in results.json; they are not run receipts.

## Material v0.2 correction

The v0.1 evaluator permits an arbitrary joint distribution of exogenous
variables. The v0.2 graph builder previously treated distinct exogenous
roots as independent even when their joint law did not factorize.
For dependent noise, the corrected graph conservatively adds a single
latent common parent of all exogenous roots. This represents any joint
law, but can hide valid independences and reject valid adjustments.
It does not discover the true latent structure. A pairwise-independent
XOR law is included to rule out a pairwise-only independence test.
Prior v0.2 run receipts refer to their historical commits, not this patch.

## Material falsifier: the wrong graph can pass

A second SCM with no endogenous causal edges and an arbitrary joint
exogenous law reproduces the complete observed P(X,M,Y) of the clean
fixture. Its true X-to-Y causal effect is zero. Supplying the clean
graph with these identical observations still returns a front-door
effect of 1/4. Supplying the actual alternative graph rejects the
front-door criterion. This is not an implementation failure under the
theorem's assumptions; it falsifies any claim that the graph or causal
effect can be certified by observational agreement alone.
The alternative model and expected outcome are same-author synthetic.

## Reproduce

From this directory:
    python -B -m unittest discover -s . -p 'test_*.py' -v
    python -B run_frontdoor.py

The existing research CI matrix executes all three versions and compares
the v0.3 result to the predeclared expectations.

## Limits

Same-author synthetic controls, not independent peer validation.
Graph correctness, consistency and population data quality are assumed;
no finite-sample estimator, hidden-variable discovery, general ID,
multi-mediator front-door, natural direct/indirect effects or production
authority. Failure of a criterion does not imply general nonidentification.
No other Ario subsystem is modified.

## Source

Pearl (1995), Causal diagrams for empirical research, Theorem 3.5:
https://doi.org/10.1093/biomet/82.4.669
Pearl, Glymour, Jewell, Causal Inference in Statistics: A Primer,
Theorem 3.4.1: https://bayes.cs.ucla.edu/PRIMER/pearl-etal-2016-primer-errata-pages-oct.pdf
