# Ethical evaluation invention v0.1

## Purpose

This companion layer extends recursive creativity from inventing capabilities
to inventing and improving methods for testing capabilities. It is a bounded,
research-only prototype, not a production evaluator or authorization system.

The generic method engine consumes a declared evaluator contract, finite cases
with explicit expected outcomes, a caller-declared target-artifact digest, and
semantic fault injections plus benign controls. It does not execute arbitrary
candidate code. A separate real-target adapter test now invokes the actual
recursive-creativity promotion function, computes its source-file SHA-256, and
compiles in-memory AST mutants that remove reviewer-separation and
validation-data-disjointness guards. It verifies that the method synthesizer
discovers probes that catch both mutated functions. The repository source file
is never modified by these mutations.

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

The real-target adapter separately exercises the current
ethical_recursive_creativity promotion gate. The original function rejects
both an evidence record whose reviewer is the creator and a record that reuses
synthesis data as validation data, while accepting a valid control. In-memory
AST mutants remove those guards; the improved method detects both faults
(2/2) while preserving the valid control (0/1 false alarms).

These results are bounded to the authored cases and mutations. They are not
an independent benchmark result, not an audit of every evaluator in Ario, and
not evidence of real-world accuracy. The synthetic table and real-target
adapter are separate experiments and must not be conflated.

## Evidence and authority boundaries

- The generic engine accepts normalized observations supplied by its caller.
  The real-target adapter obtains its baseline and mutated outcomes by running
  the current promotion function in the test process.
- The adapter hashes the checked-out source file, but this is not a signed
  build attestation and does not prove that a deployed runtime runs those bytes.
- Contracts, cases, expected outcomes, fault injections, benign controls, and
  validation references are supplied. Their correctness and independence are
  not authenticated here.
- PROMOTED_ATTESTED means the supplied evidence has the required structure
  and declared separation. It does not mean signatures, reviewer identity,
  external execution, or empirical independence were verified.
- A perfect score on a finite mutation inventory does not prove that all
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
- python -m pytest -q tests/test_ethical_evaluation_invention_real_adapter.py
- python -m compileall -q research/ethical_evaluation_invention.py

The focused suite contains eight tests across the synthetic and real-target
adapter files. It covers survivor-guided invention, metamorphic relations,
UNKNOWN preservation, benign controls, mutation of the test method itself,
target-digest binding, disjoint validation evidence, method composition,
determinism, unresolved-oracle handling, and actual AST mutation of the
recursive-creativity promotion gate. Serialized methods can be reloaded
through load_method, which replays their digest and structure before reuse.

State: RESEARCH_ONLY / REAL_PROMOTION_GATE_TESTED_IN_CI / NOT_INTEGRATED_WITH_RUNTIME.
