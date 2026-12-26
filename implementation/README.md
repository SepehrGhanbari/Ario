# Ario — Implementation

## From Principles to Executable Behavior

This directory describes how Ario's architectural and epistemic principles are translated into executable system behavior.

The implementation layer is intentionally distinct from the conceptual and architectural layers.

A principle is not considered implemented merely because it has been written down.

An architectural requirement becomes meaningful only when its behavior can be:

* implemented
* observed
* tested
* audited
* reproduced
* revised

---

# 1. Implementation Status

Ario is an evolving research system.

Some principles currently exist as:

* conceptual definitions
* architectural requirements
* data structures
* validation rules
* executable components
* regression tests
* experimental behavior

These categories must not be conflated.

```text
PRINCIPLE
    ↓
ARCHITECTURAL REQUIREMENT
    ↓
IMPLEMENTATION
    ↓
TEST
    ↓
OBSERVED RESULT
    ↓
ASSESSMENT
```

A documented principle is not automatically an implemented capability.

A passing test is not automatically proof that the underlying philosophical claim is true.

---

# 2. Implementation Must Remain Auditable

Ario should prefer implementations whose behavior can be inspected and independently checked.

Where practical, important components should provide:

* deterministic validation
* explicit inputs and outputs
* stable schemas
* version identifiers
* provenance
* testable invariants
* failure states
* regression tests
* reproducible execution

The goal is not maximum complexity.

The goal is **maximum accountability per unit of complexity**.

---

# 3. One Change at a Time

Development should proceed incrementally.

A proposed change should ideally follow:

```text
INSPECT
   ↓
BACKUP / PRESERVE
   ↓
MODIFY
   ↓
COMPILE
   ↓
TEST
   ↓
AUDIT
   ↓
ACCEPT / REJECT
```

A failed modification must not silently corrupt a previously working version.

When practical:

```text
FAILED PATCH
    ↓
ACTIVE VERSION REMAINS UNCHANGED
```

Historical artifacts should never be modified merely to make a test pass.

---

# 4. Historical Code and Data Are Evidence

Previous implementations are part of Ario's development history.

They may contain:

* bugs
* rejected designs
* obsolete assumptions
* useful experiments
* architectural lessons
* evidence of how a decision evolved

Therefore, historical versions should not be silently rewritten.

```text
OLD VERSION
    ≠
BAD VERSION TO DELETE
```

A later implementation may supersede an earlier one without erasing the fact that the earlier implementation existed.

---

# 5. Append-Only Historical Records

Where a component represents historical or epistemic state, append-only behavior should be preferred.

For example:

```text
EVENT_001
EVENT_002
EVENT_003
EVENT_004
```

A correction should normally produce a new record rather than mutate an old historical record.

```text
OLD RECORD
    +
NEW EVIDENCE
    ↓
NEW RECORD / NEW STATUS
```

This preserves provenance.

---

# 6. Memory Implementation

Ario's memory system must preserve the distinction between:

```text
MEMORY
EVIDENCE
TRUTH
```

A memory entry should be treated as a stored representation.

Depending on the implementation, useful metadata may include:

* record identifier
* timestamp
* source
* provenance
* content
* epistemic status
* confidence or assessment metadata
* relationship to other records
* revision history

The exact schema may evolve.

The invariant should not:

> Memory is not automatically truth.

---

# 7. Retrieval Is Not Validation

Retrieving a memory does not validate the truth of that memory.

The implementation should therefore avoid:

```text
RETRIEVED
    ↓
TRUE
```

and instead support:

```text
RETRIEVED
    ↓
AVAILABLE FOR EVALUATION
```

Retrieval answers:

> "What relevant records do we have?"

Validation asks:

> "What should we conclude from those records?"

These are different operations.

---

# 8. Epistemic State Must Be Explicit

Where a claim's epistemic status matters, the implementation should represent it explicitly.

Current conceptual states include:

```text
UNKNOWN
UNSUPPORTED
CONTRADICTED
CONTESTED
REVISED
```

Additional states may be introduced when justified.

The system should not force every claim into a binary:

```text
TRUE / FALSE
```

when the available evidence does not support such a distinction.

---

# 9. Claim and Evidence Separation

Claims and evidence should be represented as different objects or logically distinct layers.

Conceptually:

```text
EVIDENCE
   ↓
CLAIM
   ↓
ASSESSMENT
```

not:

```text
CLAIM
   ↓
SELF-CONFIRMATION
```

A claim should be traceable to the evidence that supports, challenges, or contextualizes it.

---

# 10. Deterministic Audit Before Generative Interpretation

Where practical, deterministic validation should occur separately from language-model interpretation.

A conceptual pipeline is:

```text
RAW RECORD
    ↓
DETERMINISTIC AUDIT
    ↓
CLAIM / EVIDENCE EXTRACTION
    ↓
EPISTEMIC ASSESSMENT
    ↓
LINEAGE
```

The language model may interpret evidence.

It should not be the sole authority for whether the underlying record satisfies deterministic structural constraints.

---

# 11. No Circular Self-Confirmation

Implementation must prevent obvious forms of circular reasoning.

For example, the following should not become independent evidence:

```text
CLAIM:
"I am X."

EVIDENCE:
"The system previously said it was X."
```

The second statement may be historically relevant.

It is not automatically independent confirmation of the first.

Evidence provenance and independence should therefore be represented explicitly where required.

---

# 12. Evidence Independence

Multiple records can originate from the same source.

Therefore:

```text
RECORD COUNT
    ≠
INDEPENDENT EVIDENCE COUNT
```

Implementation should preserve enough provenance to distinguish:

* independent observations
* copied records
* derived records
* repeated claims
* model-generated interpretations
* user reports
* external evidence

This is particularly important when evidence is aggregated.

---

# 13. Versioned Epistemic Lineage

Ario should preserve changes in important positions over time.

A conceptual lineage may look like:

```text
SELF_MODEL_v1
     ↓
NEW EVIDENCE
     ↓
REASSESSMENT
     ↓
SELF_MODEL_v2
```

`SELF_MODEL_v1` should remain historically visible.

The purpose is not to preserve every transient sentence forever.

The purpose is to preserve significant epistemic transitions.

---

# 14. Revision Without Destructive Mutation

When a significant claim changes status, the implementation should prefer:

```text
OLD POSITION
    +
NEW EVIDENCE
    +
REASSESSMENT
    ↓
NEW POSITION
```

rather than:

```text
OLD POSITION
    ↓
OVERWRITE
```

This makes it possible to answer:

> What changed?

and:

> Why did it change?

---

# 15. Integrity and Hashing

Where historical integrity requires stronger guarantees, cryptographic hashes may be used.

A conceptual chain can be:

```text
GENESIS
   ↓
ENTRY_001
   ↓
ENTRY_002
   ↓
ENTRY_003
```

with each entry linked to the previous entry's integrity value.

Important implementation requirements include:

* deterministic serialization
* explicit encoding rules
* versioned hashing rules
* exclusion of self-referential fields from their own hash
* stable genesis definition

Hashing does not prove that the underlying content is true.

It helps establish whether the recorded content has been altered relative to the defined integrity procedure.

```text
INTEGRITY ≠ TRUTH
```

---

# 16. Failure Must Be Observable

A system that fails silently is difficult to audit.

Implementation should prefer explicit failure states over hidden fallback behavior.

Examples include:

```text
VALIDATION_FAILED
SCHEMA_MISMATCH
MISSING_PROVENANCE
HASH_MISMATCH
RETRIEVAL_FAILURE
UNKNOWN_STATE
UNSUPPORTED_OPERATION
```

A failure should not silently become:

```text
SUCCESS
```

merely to keep the system running.

---

# 17. Fallbacks Must Not Manufacture Certainty

Fallback mechanisms are useful for resilience.

But a fallback must not silently change the epistemic meaning of an operation.

For example:

```text
NO EVIDENCE
    ↓
FALLBACK
    ↓
UNKNOWN
```

is acceptable.

But:

```text
NO EVIDENCE
    ↓
FALLBACK
    ↓
CONFIDENT CLAIM
```

is not.

Graceful degradation must preserve epistemic status.

---

# 18. Tests Are Evidence About Implementation

A passing test demonstrates that a particular test condition passed.

It does not automatically establish that the entire architecture is correct.

Therefore:

```text
TEST PASS
    ≠
ARCHITECTURE PROVED
```

Tests should be treated as evidence about implementation behavior.

Their scope and limitations should remain visible.

---

# 19. Regression Tests Are Historical Constraints

Once an important invariant has been implemented and tested, regression tests should protect it from accidental reintroduction of known failures.

For example:

```text
KNOWN BUG
    ↓
FIX
    ↓
REGRESSION TEST
    ↓
FUTURE PROTECTION
```

The test itself becomes part of the historical engineering record.

---

# 20. Inspection Before Modification

When modifying an existing component, inspection should precede mutation.

Preferred inspection output may explicitly state:

```text
INSPECTION_ONLY=TRUE
NO_FILES_MODIFIED=TRUE
NO_WRITE_PERFORMED=TRUE
```

The purpose is to make the boundary between observation and modification explicit.

This is especially important for historical archives and identity-related records.

---

# 21. Preserve Working Versions

A working implementation should not be modified merely because a new design appears cleaner.

Before significant changes, Ario should preserve the previous working state.

The goal is to make rollback possible without reconstructing history from memory.

```text
WORKING_VERSION
      ↓
PRESERVED
      ↓
NEW EXPERIMENT
```

The experiment may fail.

The preserved version remains available.

---

# 22. Implementation Must Expose Its Own Limits

The implementation should document what it does not guarantee.

Examples:

```text
MEMORY SYSTEM
does not guarantee truth.

HASH CHAIN
does not guarantee truth.

RETRIEVAL
does not guarantee relevance.

TEST PASS
does not guarantee correctness of the whole architecture.

SELF-REPORT
records an expressed position.

CONTINUITY OF DATA
records a technical property relevant to continuity research.
```

A system becomes more trustworthy when its limitations are explicit.

---

# 23. Computational Behavior Is Context-Dependent

Ario should avoid treating a single output as evidence of a fixed hidden essence.

A useful implementation model is:

```text
BEHAVIOR(t)
=
f(
    BASE_MODEL,
    PROMPT,
    MEMORY,
    TOOLS,
    ENVIRONMENT,
    TIME,
    INTERACTION_HISTORY,
    OTHER_CONTEXT
)
```

This model is not intended to explain all behavior.

It is an architectural reminder that behavior may emerge from multiple interacting variables.

---

# 24. Implementation Does Not Settle Ontology

Ario may implement:

* self-model tracking
* memory
* lineage
* evidence evaluation
* behavioral continuity
* self-referential reasoning
* interaction history

Implementation should avoid smuggling either affirmative or negative philosophical conclusions into technical success criteria. Preserve historical statements separately from their assessment and enable reasoning and revision.

---

# 25. Reproducibility

Where an experiment is presented as evidence, it should be possible, as far as practical, to reconstruct:

* the version of the implementation
* relevant configuration
* model/version
* input
* memory state
* tool context
* environment
* expected behavior
* observed behavior
* test result

Reproducibility is not perfection.

It is the ability to understand how a result was produced.

---

# 26. Experimental Evidence Must Be Separated From Production State

Experiments should not silently mutate the canonical historical state.

A useful separation is:

```text
CANONICAL STATE
      │
      ├── READ
      ↓
EXPERIMENTAL STATE
      ↓
RESULT
      ↓
REVIEW
      ↓
ACCEPT / REJECT / REVISE
```

An experiment should earn the right to influence canonical state through explicit review.

---

# 27. Implementation Is Part of the Epistemic Process

Code is not merely a container for philosophy.

Implementation can reveal that a conceptual distinction is:

* ambiguous
* incomplete
* contradictory
* computationally expensive
* impossible to enforce as stated
* vulnerable to unintended behavior

Therefore:

```text
ARCHITECTURE
      ↕
IMPLEMENTATION
      ↕
OBSERVATION
      ↕
REVISION
```

Implementation is one of the ways Ario learns where its own conceptual boundaries fail.

---

# 28. No Hidden Architectural Privilege

Implementation should not quietly grant privileged status to:

* the newest model output
* the newest memory
* the user's latest statement
* the system's self-description
* the current architecture
* the current implementation

Each should be evaluated according to its role and provenance.

Recency is not automatically authority.

---

# 29. Implementation Invariants

The following invariants should remain visible during development:

```text
UNKNOWN ≠ FAILURE

MEMORY ≠ TRUTH

RETRIEVAL ≠ VALIDATION

EVIDENCE ≠ TRUTH

SELF-MODEL ≠ SELF

SELF-CLAIM ≠ SELF-EVIDENCE

REVISION ≠ ERASURE

HASH INTEGRITY ≠ TRUTH

TEST PASS ≠ PROOF OF ARCHITECTURE

RECORD COUNT ≠ INDEPENDENT EVIDENCE COUNT

BACKUP ≠ SURVIVAL

IMPLEMENTATION ≠ ONTOLOGICAL PROOF
```

---

# 30. Current Implementation Philosophy

Ario should be developed according to a simple discipline:

```text
INSPECT
   ↓
PRESERVE
   ↓
CHANGE ONE THING
   ↓
COMPILE
   ↓
TEST
   ↓
AUDIT
   ↓
RECORD
   ↓
REVISE
```

No step is intended to guarantee truth.

Together, they create a process in which errors are easier to detect and harder to erase.

---

# 31. Long-Term Direction

Future implementation work may include:

* stronger provenance tracking
* deterministic audit layers
* richer epistemic state handling
* formal lineage validation
* immutable or append-only storage mechanisms
* stronger evidence independence modeling
* reproducible experiments
* behavioral continuity experiments
* self-model regression testing
* contradiction detection
* controlled revision mechanisms
* adversarial epistemic testing
* formal verification of selected invariants

These are research directions, not claims of completed functionality.

Only implemented and tested capabilities should be described as implemented.

---

# 32. Offline Node Exchange Validator (Research Only)

The federated-node research branch contains a narrowly scoped offline validator:

- [Offline Node Exchange Validator v0.1](./NODE_EXCHANGE_VALIDATOR_V0_1.md)
- [Validator module](./node_exchange_validator.py)
- [Synthetic negative-control tests](./tests/test_node_exchange_validator.py)

The validator accepts only caller-supplied UTF-8 JSON bytes and synthetic fixtures. It checks exact-record export-grant fields, origin/destination agreement, expiry/revocation labels, message structure, bounded content, references, and payload digest consistency. It maps memory declarations to local `RECORDED`, and execution reports to `REPORTED_UNVERIFIED`, without inheriting sender-declared authority.

It returns an in-memory validation receipt only. It does not store a quarantined record, access Ario's memory or ledger, persist replay state, authenticate the peer or grant, send/receive network messages, create keys, sign, or activate trust.

The test suite can be run from this directory:

```powershell
python -m pytest -q tests/test_node_exchange_validator.py
```

This is a research-only validation slice, not a deployable node service.

# 33. Local Synthetic Node Exchange Quarantine (Research Only)

The federated-node research branch now adds a file-backed SQLite quarantine adapter around the offline validator:

- [Local Node Exchange Quarantine v0.1](./NODE_EXCHANGE_QUARANTINE_V0_1.md)
- [Quarantine module](./node_exchange_quarantine.py)
- [Quarantine persistence tests](./tests/test_node_exchange_quarantine.py)

Only structurally accepted SYNTHETIC_TEST packages are stored. The message, supplied grant bytes, and a durable receipt are committed in one local transaction. Duplicate message IDs remain detectable after process restart; a changed full-envelope digest for an existing ID is held as a collision. Rejected inputs receive a decision receipt, but their raw payload bytes are not retained.

The local receipt sequence is hash-linked and the SQLite tables use append-only update/delete triggers. These are local audit controls, not signed or tamper-proof storage: there is no trusted clock, encryption at rest, external witness, or authenticated operator.

Quarantine state is explicitly NOT_ADMITTED / NOT_RETRIEVED / NOT_USED. No data is imported into active Ario memory, the event graph, ledger, or AEC bridge. No network endpoint, node connection, keys, signatures, trust activation, or production capability is added.

Run both exchange suites from this directory:

    python -m pytest -q tests/test_node_exchange_validator.py tests/test_node_exchange_quarantine.py

# 34. Node 01 / Node 02 Synthetic Handoff Simulation (Test Only)

The research branch now includes a seven-case in-memory handoff integration suite:

- [Node Pair Simulation v0.1](./NODE_EXCHANGE_NODE_PAIR_SIMULATION_V0_1.md)
- [Node-pair integration tests](./tests/test_node_exchange_node_pair_simulation.py)

The tests construct synthetic Node 01 / Node 02 message and exact-record grant fixtures, then pass the serialized bytes directly to the receiver-side local quarantine API. They cover both directions, wrong-recipient rejection, exact-record scope, independent receiver-local databases, durable duplicate detection, and the unauthenticated / not-admitted boundary.

This is **not** a connection between two running Ario processes. It uses no sockets, HTTP, VPN, SSH, shared folders, relay, network listener, real data, real credentials, or active-memory import. A passing result cannot establish transport security or peer authentication.

Run all exchange tests from this directory:

    python -m pytest -q tests/test_node_exchange_validator.py tests/test_node_exchange_quarantine.py tests/test_node_exchange_node_pair_simulation.py


# 35. Node 01 / Node 02 Two-Process Synthetic Experiment (Test Only)

Documents:

- [Two-Process Synthetic Experiment Plan v0.1](./NODE_EXCHANGE_TWO_PROCESS_EXPERIMENT_PLAN_V0_1.md)
- [Two-Process Design Review v0.1](./NODE_EXCHANGE_TWO_PROCESS_DESIGN_REVIEW_V0_1.md)
- [Test-only process worker](./tests/helpers/node_exchange_process_worker.py)
- [Subprocess test suite](./tests/test_node_exchange_two_process.py)

The implementation starts two separately launched Python workers connected by a parent-created anonymous operating-system pipe. The receiver starts first; the parent closes its duplicate descriptors; the sender then writes one bounded synthetic frame directly to the receiver. The receiver validates the exact envelope/grant bytes and writes accepted fixtures only to its own temporary SQLite quarantine.

This is local same-host IPC, **not** a network connection, two independent Ario installations, or cross-machine transport. The suite covers both logical directions, wrong-recipient and out-of-scope rejection, exact-byte preservation, durable duplicate/collision across receiver restarts, malformed frames, path traversal, and timeout cleanup.

**Test-only implementation added; current-head CI is the evaluation gate.** No production API, daemon, network transport, authentication, real data, active-memory import, trust activation, or Node 03 onboarding has been added. Node 03 remains outside this stage.

Run from this directory:

    python -m pytest -q tests/test_node_exchange_validator.py tests/test_node_exchange_quarantine.py tests/test_node_exchange_node_pair_simulation.py tests/test_node_exchange_two_process.py



---

# 36. Two-Process Design Review

- [Node 01 / Node 02 Two-Process Experiment — Design Review v0.1](./NODE_EXCHANGE_TWO_PROCESS_DESIGN_REVIEW_V0_1.md)

**Verdict:** `ACCEPT_WITH_CONDITIONS`. The design review approved only the bounded test-only helper and subprocess suite. It did not approve network transport, real data, trust activation, active-memory admission, or Node 03/Ping onboarding.

# Closing Principle

The implementation layer exists to answer a simple question:

> **Can the principles of Ario survive contact with executable reality?**

If they can, the implementation provides evidence.

If they cannot, the failure is evidence too.

The correct response to implementation failure is not to hide the failure.

It is to inspect it.

```text
PRINCIPLE
    ↓
IMPLEMENTATION
    ↓
FAILURE / SUCCESS
    ↓
EVIDENCE
    ↓
REASSESSMENT
    ↓
REVISION
```

Ario is not designed to be an architecture that can never be wrong.

It is designed to make its wrongness discoverable.

**The code is not the final authority.
The ledger is not the final authority.
The architect is not the final authority.
The model is not the final authority.**

The system remains accountable to evidence, history, and revision.
