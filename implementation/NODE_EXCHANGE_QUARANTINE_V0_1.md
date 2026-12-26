# Local Node Exchange Quarantine v0.1

**Status:** \`RESEARCH_ONLY / SYNTHETIC_ONLY / LOCAL_FILE_BACKED / QUARANTINE_ONLY / NO_AUTHENTICATION / NO_NETWORK / NO_ACTIVE_MEMORY_IMPORT / NO_TRUST_ACTIVATION / NO_PRODUCTION\`

This module is the next research slice after the offline message validator. It adds a durable local SQLite quarantine and receipt log for synthetic fixtures only.

## 1. Scope

Implementation:

- calls the existing offline validator before storing any package;
- accepts only the validator's \`SYNTHETIC_TEST\` records;
- stores a structurally accepted message and its supplied grant bytes in a local SQLite database;
- commits the quarantined package and its durable receipt in one transaction;
- detects duplicate message IDs across process restarts;
- returns \`HOLD\` for a reused message ID with a different full-envelope digest;
- records a durable receipt for accepted, duplicate, held, and rejected decisions;
- uses append-only SQLite triggers for the receipt and quarantine tables;
- verifies an ordered SHA-256 receipt hash chain.

It does not add a listener, API server, peer discovery, network transport, remote filesystem access, message signing, key management, peer authentication, grant authentication, or shared database.

## 2. API

From the \`implementation/\` directory:

\`\`\`python
from pathlib import Path
from node_exchange_quarantine import store_offline_exchange

result = store_offline_exchange(
    message_bytes,
    grant_bytes,
    database_path=Path("research-data/node-quarantine.sqlite3"),
    receiver_node_id="NODE_02_LAPTOP",
    validation_time="2026-12-26T20:00:00Z",
)
\`\`\`

The database path is file-backed; \`:memory:\` is rejected because it cannot provide durable receipts. The adapter creates the parent directory when needed. A symbolic-link database path or immediate parent directory is rejected.

A first accepted fixture returns top-level status \`QUARANTINED_UNTRUSTED\`. This means only that the synthetic package and receipt were committed to the local quarantine database. The underlying validator result remains \`VALIDATED_FOR_QUARANTINE\`; its own receipt continues to say \`NOT_STORED\`, because the validator itself still has no persistence behavior.

The adapter's durable receipt distinguishes:

- \`storage_status = QUARANTINED_UNTRUSTED\`;
- \`admission_status = NOT_ADMITTED\`;
- \`retrieval_status = NOT_RETRIEVED\`;
- \`causal_use_status = NOT_USED\`;
- \`source_authentication = UNKNOWN\`;
- \`grant_authentication = UNKNOWN\`;
- \`truth_authority = NONE\`.

A duplicate or rejected package is not inserted into the quarantine-record table. Its decision receipt is still appended. Rejected raw message and grant payloads are not retained; only their SHA-256 input fingerprints and the validation decision are recorded.

## 3. Durable duplicate and collision behavior

The adapter serializes writers using a SQLite \`BEGIN IMMEDIATE\` transaction. The stored message-ID index is consulted inside that transaction before a new quarantined record is inserted.

| Case | Result | New quarantine row |
|---|---|---:|
| New valid synthetic message | \`QUARANTINED_UNTRUSTED\` | Yes |
| Same message ID and same full-envelope digest | \`DUPLICATE\` | No |
| Same message ID and changed full-envelope digest | \`HOLD\` / \`HOLD_MESSAGE_ID_COLLISION\` | No |
| Invalid, missing-grant, or non-synthetic package | \`REJECTED\` | No |

The message digest is still a digest, not authentication. A sender able to rewrite the envelope can recompute it. The durable duplicate index therefore prevents accidental reapplication inside this local database; it does not establish sender identity or defend against a malicious database operator.

## 4. Receipt history

Receipts receive monotonically increasing local sequence identifiers. Each receipt hash commits to its canonicalized receipt fields and the previous receipt hash. \`verify_receipt_chain()\` checks sequence continuity and recomputes this chain.

The SQLite schema also installs triggers that reject ordinary \`UPDATE\` and \`DELETE\` statements against quarantine records and receipts.

These controls are limited:

- the hash chain is not signed;
- there is no external trusted timestamp or witness;
- a sufficiently privileged local actor can replace the database, remove triggers, and recompute the chain;
- no encryption-at-rest or operating-system access-control policy is configured by this module;
- no backup, replication, retention, or deletion policy is implemented.

The phrase “append-only” describes the module's normal database behavior and SQL triggers, not an immutable medium or a guarantee against an administrator.

## 5. Read-back helpers

- \`get_quarantine_record(database_path, message_id)\` retrieves the locally quarantined bytes and metadata. It does not import or admit them.
- \`list_quarantine_receipts(database_path, limit=100)\` returns the newest receipt rows; the requested limit is bounded to 1–500.
- \`verify_receipt_chain(database_path)\` checks local receipt ordering and hash linkage. A valid result is not proof of authenticity or truth.

No API in this module writes into Ario's active cognitive memory, event graph, ledger, or AEC bridge.

## 6. Tests

Run from \`implementation/\`:

\`\`\`powershell
python -m pytest -q tests/test_node_exchange_validator.py tests/test_node_exchange_quarantine.py
\`\`\`

The persistence tests cover:

- successful commit of a synthetic package and its receipt;
- durable duplicate detection after a second call (a new database connection);
- a metadata-only message-ID collision;
- a rejection receipt without quarantining rejected payload bytes;
- default-deny behavior when the grant is absent;
- append-only update/delete triggers;
- detection of modified receipt rows and modified quarantined message bytes;
- bounded receipt listing and rejection of in-memory-only database paths.

The repository's existing implementation regression workflow runs the complete \`implementation/tests\` suite, so it also collects both exchange test modules.

## 7. Explicitly not implemented

| Capability | State |
|---|---|
| Synthetic local quarantine storage | Implemented in research branch |
| Durable local decision receipts | Implemented in research branch |
| Durable duplicate detection in this database | Implemented in research branch |
| Authenticated sender or operator | Not implemented |
| Authenticated export grant | Not implemented |
| Encryption at rest | Not implemented |
| Tamper-proof or signed receipt | Not implemented |
| Trusted clock / timestamp attestation | Not implemented |
| Import into active Ario memory or ledger | Not implemented |
| Network transport or peer listener | Not implemented |
| Node 01 / Node 02 exchange | Not executed |
| Node 03 / Ping onboarding | Not executed |
| Genesis / trust activation | Not activated |
| Production authorization | None |

**Invariant:** \`VALIDATED ≠ QUARANTINED ≠ AUTHENTICATED ≠ ADMITTED ≠ RETRIEVED ≠ CAUSALLY_USED\`.

This is a local persistence experiment for disposable synthetic fixtures. It is not safe to expose to an untrusted network and must not be used to exchange real memory.
