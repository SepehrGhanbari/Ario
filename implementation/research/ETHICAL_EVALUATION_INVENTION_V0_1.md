# Ethical evaluation invention v0.1

## Purpose

This companion layer extends recursive creativity from inventing capabilities
to inventing and improving methods for testing capabilities. It is a bounded,
research-only prototype, not a production evaluator or authorization system.

The module consumes a declared evaluator contract, a finite set of cases with
explicit expected outcomes, a caller-declared target-artifact digest, and
semantic fault injections plus benign controls. It does not execute arbitrary
candidate code. The supplied outcomes are normalized observations; a future
adapter must obtain them from the actual target implementation and bind that
execution to the target digest before any real implementation claim is made.

## Recursive cycle

1. Seed a method with contract-linked exact assertions. Cases in a declared
   metamorphic family can be combined into a relation rather than tested only
   in isolation.
2. Challenge the evaluator with fault injections and benign transformations.
   Measure fault detection, false alarms, baseline findings, and uncovered
   cases separately.
3. Critique the method. Each surviving fault is analyzed by its failure
   family. The synthesizer proposes an exact invariant, UNKNOWN-preservation,
   order-invariance, or replay-idempotence probe. If a required pair or oracle
   is unavailable, the gap remains unresolved; no expected result is invented.
4. Revise immutably. New probes form a child generation with a digest-bound
   parent reference. Previous methods and reports remain unchanged.
5. Test the test method itself by dropping probes, weakening UNKNOWN
   assertions, and breaking metamorphic pairs. Structural rejections and
   behaviorally detected weaknesses are reported separately. A mutation with
   no observed degradation remains unresolved, not casually called equivalent.
6. Promote or compose only after separate validation: a disjoint dataset,
   held-out cases, a validator identity distinct from the creator, target
   artifact binding, zero declared false alarms, complete declared fault
   detection, and a mutation-sensitive method audit. Only promoted methods
   can be composed into a later generation.

## Synthetic demonstration

The authored corpus contains six evaluator fault injections and two benign
controls. The initial method covers two fault families. Critique identifies
the surviving unknown-promotion, order-dependence, shared-root-alias, and
replay-non-idempotence cases and proposes new probes.

| Measure | Initial method | Revised method |
|---|---:|---:|
| Fault injections detected | 2/6 | 6/6 |
| Benign controls falsely flagged | 0/2 | 0/2 |
| Method-level mutations | Not yet audited | 9/9 caught |
| Structural rejections | — | 3 |
| Behavioral detections | — | 6 |
| Surviving method mutations | — | 0 |

These figures describe only the authored synthetic model and its declared
faults and controls. They are not an independent benchmark result, not an
execution against the deployed Ario evaluator, and not evidence of
real-world accuracy. The method-mutation score includes structural rejection
and observed behavioral degradation; the report keeps those categories
separate.

## Evidence and authority boundaries

- The target-artifact digest is caller-declared. The module does not fetch,
  execute, or independently hash the target code.
- The contract, cases, expected outcomes, fault injections, benign controls,
  and validation references are supplied. Their correctness and independence
  are not authenticated here.
- PROMOTED_ATTESTED means the supplied evidence has the required structure
  and declared separation. It does not mean signatures, reviewer identity,
  external execution, or empirical independence were verified.
- A perfect score on this finite mutation inventory does not prove that all
  evaluator weaknesses have been discovered. Unmodeled faults remain possible.
- No hidden validation set, independent oracle adjudication, live Ario archive,
  Planner, memory store, or production runtime is used or modified.
- No generated method can execute actions, install a runtime rule, change
  historical records, or authorize its own promotion.

## Boundedness and reproduction

The implementation caps cases at 256, probes at 128, challenges at 256, and
method parents at eight. Its strategy grammar is deliberately finite. New
relations require explicit oracle semantics, positive and negative controls,
and tests for the relation itself.

From the implementation directory, run:
- python -m pytest -q tests/test_ethical_evaluation_invention.py
- python -m compileall -q research/ethical_evaluation_invention.py

The focused suite contains seven tests covering survivor-guided invention,
metamorphic relations, UNKNOWN preservation, benign controls, mutation of the
test method itself, target-digest binding, disjoint validation evidence,
method composition, determinism, and unresolved-oracle handling. Serialized
methods can be reloaded through load_method, which replays their digest and
structure before reuse.

State: RESEARCH_ONLY / SYNTHETIC_MODEL_VERIFIED_LOCALLY / NOT_INTEGRATED_WITH_RUNTIME.
