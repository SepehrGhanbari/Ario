# Ario Node Exchange Contract v0.1

**Date:** 2026-12-26  
**Status:** `RESEARCH_ONLY / DESIGN_ONLY / SCHEMA_PROPOSAL / OFFLINE_VALIDATOR_EXISTS_SYNTHETIC_ONLY / LOCAL_SYNTHETIC_QUARANTINE_EXISTS / NO_NETWORK / NO_REAL_KEYS / NO_SIGNING / NO_TRUST_ACTIVATION / NO_ACTIVE_MEMORY_IMPORT / NO_PRODUCTION`  
**Depends on:** [Federated Node Architecture v0.1](./FEDERATED_NODE_ARCHITECTURE_V0.1.md) and [Existing Implementation Contract Map v0.1](./FEDERATED_NODE_EXISTING_CONTRACT_MAP_V0.1.md)

> This remains a proposed wire/data contract, not an executable JSON Schema, network protocol, authentication scheme, cryptographic design, or authorization to exchange real memory. A separate synthetic-only offline validator now exists; it validates caller-supplied fixture bytes without storage or transport. It must not be used on an untrusted network. No keys, signatures, endpoints, or network listeners are created by either document.

## خلاصهٔ فارسی

این سند قرارداد اولیهٔ پیام میان سه نود را مشخص می‌کند. هر پیام باید مشخص کند از کدام نود آمده، برای کدام نود است، دقیقاً به چه مجوزی تکیه می‌کند، چه داده‌ای حمل می‌کند، منشأ آن چیست و وضعیت معرفتی آن چیست.

اما تا زمانی که احراز هویت نودها و کانال ارتباطی جداگانه طراحی و تأیید نشده‌اند، تمام هویت‌ها و مجوزهای داخل پیام فقط **اظهارهای اعلام‌شده و احراز‌نشده** هستند. بنابراین این قرارداد در این مرحله فقط برای داده‌های ساختگی و آزمایش‌های محدود آفلاین/loopback تعریف شده است.

## 1. Contract goals

The first exchange contract must:

1. move explicitly selected records, not entire memory databases;
2. identify origin and destination as declared node labels without pretending those labels authenticate a peer;
3. carry record content and provenance separately;
4. preserve sender-reported epistemic status without inheriting its authority;
5. distinguish transport receipt from local storage, review, retrieval, and causal use;
6. support duplicate detection and explicit conflict handling;
7. allow each node to operate while other nodes are offline;
8. retain a default-deny export posture and a bounded payload budget.

It must not create a global truth authority, master node, shared writable memory database, or hidden delegation of operator rights.

## 2. Protocol vocabulary

| Term | Meaning | Does not imply |
|---|---|---|
| Node ID | Logical label for a runtime instance | Operator authentication or official Ario identity |
| Operator declaration | Sender-declared responsible operator | Proof of operator control |
| Export grant | A local record authorizing a proposed scope of release | Cryptographically authenticated permission in this version |
| Exchange envelope | One bounded, versioned record package | Trusted sender or admitted evidence |
| Import receipt | Receiver's local report about handling one message | Sender signature or semantic truth |
| Payload digest | Hash over specified payload bytes | Authenticity, freshness, custody, or truth |
| Origin record | The local record from which a package was derived | Authority over receiver's interpretation |

Normative words such as MUST / MUST NOT / SHOULD in this proposal describe requirements for a future implementation, not current runtime behavior.

## 3. NodeDescriptor v0.1

A future node descriptor may use this shape:

```json
{
  "descriptor_version": "ario.node-descriptor/0.1",
  "node_id": "NODE_01_DESKTOP",
  "operator_label": "FOUNDER_OPERATOR",
  "runtime": {
    "product": "Ario",
    "version": "declared-runtime-version"
  },
  "model_backend": {
    "provider": "Ollama",
    "model": "declared-model-name"
  },
  "declared_capabilities": [
    "RECEIVE_SYNTHETIC_FIXTURES",
    "EXPORT_ALLOWLISTED_RECORDS"
  ],
  "authentication": {
    "status": "NOT_AUTHENTICATED",
    "method": "NONE"
  }
}
```

Rules:

- `node_id` is an opaque logical label. It may be locally assigned; it is not a public key, certificate, hardware identity, or Genesis identity.
- `operator_label` and runtime/model details are declarations.
- Do not include IP addresses, hostnames, filesystem paths, local usernames, tokens, or private memory in the descriptor by default.
- `declared_capabilities` are informational until a separately authenticated and authorized session exists.
- Model/provider replacement MUST NOT silently create a new node identity or erase node history.

The initial three planned labels are `NODE_01_DESKTOP`, `NODE_02_LAPTOP`, and `NODE_03_PING`. These remain planning labels until a future enrollment procedure is approved.

## 4. ExportGrant v0.1

A future local export grant should bind a narrowly described release to a named destination:

```json
{
  "grant_version": "ario.export-grant/0.1",
  "grant_id": "GRANT-N01-TO-N02-0001",
  "grantor_node_id": "NODE_01_DESKTOP",
  "grantee_node_id": "NODE_02_LAPTOP",
  "purpose": "SYNTHETIC_INTERCHANGE_TEST",
  "record_scope": {
    "mode": "EXACT_RECORD_IDS",
    "record_ids": ["FIXTURE-RECORD-001"]
  },
  "allowed_operations": ["RECEIVE_ONE_EXPORT"],
  "allow_onward_sharing": false,
  "max_payload_bytes": 16384,
  "issued_at": "RFC3339 timestamp",
  "expires_at": "RFC3339 timestamp",
  "revocation": {
    "status": "NOT_REVOKED",
    "future_exports_only": true
  },
  "authentication": {
    "status": "NOT_AUTHENTICATED",
    "method": "NONE"
  }
}
```

Required constraints:

- Default is **no grant** and no export.
- Prefer exact record IDs for the first prototype. Query-based grants are deferred because query semantics and result boundaries need their own review.
- Destination, purpose, allowed operation, byte limit, and expiry MUST be explicit.
- Onward sharing is false unless a separate, narrower grant explicitly permits it.
- A grant MUST NOT authorize remote shell, remote filesystem access, arbitrary local reads, deletion, key export, governance changes, or general model execution.
- A grant for one export MUST NOT be inferred as a standing grant for later records.
- Revocation stops future exports under that grant. It cannot prove deletion of a previously delivered copy.
- In v0.1 the grant itself is unauthenticated metadata. It cannot protect a real exchange from forgery; therefore it is not a security control on a network.

## 5. ExchangeEnvelope v0.1

The proposed envelope carries one record projection:

```json
{
  "protocol": "ario.node-exchange",
  "schema_version": "0.1",
  "message_id": "MSG-N01-00000001",
  "message_kind": "MEMORY_RECORD_EXPORT",
  "origin": {
    "node_id": "NODE_01_DESKTOP",
    "operator_label": "FOUNDER_OPERATOR"
  },
  "destination": {
    "node_id": "NODE_02_LAPTOP"
  },
  "origin_created_at": "RFC3339 timestamp",
  "export_grant_ref": "GRANT-N01-TO-N02-0001",
  "record": {
    "origin_record_id": "FIXTURE-RECORD-001",
    "record_kind": "MEMORY_ASSERTION",
    "data_class": "SYNTHETIC_TEST",
    "content_type": "text/plain; charset=utf-8",
    "content": "Synthetic test record only.",
    "origin_source_type": "EXTERNAL_TESTIMONY",
    "origin_reported_status": "EXTERNAL_ASSERTION",
    "source_refs": [],
    "parent_refs": []
  },
  "integrity": {
    "algorithm": "SHA-256",
    "payload_digest": "sha256:<digest>"
  },
  "authentication": {
    "status": "NOT_AUTHENTICATED",
    "method": "NONE",
    "key_reference": null,
    "signature": null
  }
}
```

### 5.1 Required message kinds

The first contract allows only these proposed kinds:

- `MEMORY_RECORD_EXPORT` — one explicitly approved memory record or minimized projection;
- `INTERACTION_RECORD_EXPORT` — one interaction record, with original speaker/source labels retained as declarations;
- `EXECUTION_REPORT_EXPORT` — a report about a local execution, always imported as `REPORTED_UNVERIFIED`;
- `ARTIFACT_REFERENCE_EXPORT` — a reference to a separately retrievable artifact, not an instruction to fetch arbitrary URLs or files.

Unknown message kinds and unknown fields MUST be rejected in schema version 0.1. Message kind does not authorize a capability by itself; the exact export grant and any future authenticated session must independently permit it.

### 5.2 Record content and epistemic status

- `origin_reported_status` preserves what the sender says the record's status is. It is not copied into receiver-side authority.
- The receiver records its own `import_epistemic_status`. For unverified external content this begins at `RECORDED` or the appropriate external-testimony/report state.
- A remote claim of `SUPPORTED`, `ACCEPTED`, `VERIFIED_EMPIRICAL`, or any equivalent status MUST NOT be imported as local active authority.
- A remote execution report MUST remain `LEDGER_REPORT / REPORTED_UNVERIFIED` unless separately corroborated through a local, independently authorized observation path.
- The payload's `source_refs` and `parent_refs` are declarations. Missing references mean ancestry `UNKNOWN`; supplied references mean `DECLARED_ONLY` until independently traversed and checked.
- A message cannot manufacture an Ario `Claim`, `Evidence`, or `Assessment` merely by naming those types.

### 5.3 Canonical bytes and digest

The future implementation must define one deterministic serialization before computing a payload digest. The digest MUST cover exactly the canonical UTF-8 payload representation, with field ordering and Unicode handling specified by the implementation.

The digest can detect an accidental byte mismatch only when the expected digest is obtained through an independently trusted path. Since v0.1 has no authenticated sender or channel, an attacker could replace both payload and digest. Therefore digest validation is not peer authentication or transport security.

No signature field may be populated in this phase. The `authentication` object above explicitly reports `NOT_AUTHENTICATED`.

## 6. ImportReceipt v0.1

The receipt is created by the receiving node and is not part of the sender-controlled envelope:

```json
{
  "receipt_version": "ario.import-receipt/0.1",
  "receipt_id": "RCPT-N02-00000001",
  "message_id": "MSG-N01-00000001",
  "receiver_node_id": "NODE_02_LAPTOP",
  "received_at": "RFC3339 timestamp",
  "transport_status": "LOCAL_FIXTURE_RECEIVED",
  "structural_status": "STRUCTURE_CHECKED",
  "storage_status": "QUARANTINED",
  "import_epistemic_status": "RECORDED",
  "source_authentication": "UNKNOWN",
  "truth_authority": "NONE",
  "receiver_record_ref": "LOCAL-QUARANTINE-0001"
}
```

Transport, structure, storage, and epistemic state are separate dimensions:

| Dimension | Proposed states |
|---|---|
| Sender-side delivery | `EXPORT_PROPOSED`, `GRANTED`, `QUEUED`, `SEND_ATTEMPTED`, `SENT`, `ACKNOWLEDGED`, `FAILED` |
| Receiver transport | `NOT_RECEIVED`, `RECEIVED`, `RECEIPT_RETURNED`, `UNKNOWN` |
| Structural handling | `NOT_CHECKED`, `STRUCTURE_CHECKED`, `REJECTED`, `HOLD` |
| Local storage | `NOT_STORED`, `QUARANTINED`, `STORED_LOCAL`, `DUPLICATE`, `CONFLICTED` |
| Epistemic status | `RECORDED`, `EXTERNAL_ASSERTION`, `REPORTED_UNVERIFIED`, `CONTESTED`, `UNKNOWN` |
| Later use | `NOT_RETRIEVED`, `RETRIEVED`, `CAUSALLY_USED` |

A successful sender-side socket write or file copy MUST NOT be presented as receiver receipt. A receiver receipt MUST NOT be presented as storage. Storage MUST NOT be presented as retrieval or causal use.

## 7. Duplicate, replay, revision, and conflict rules

The future local inbox must persist deduplication state independently of caller memory. The current AEC adapter's caller-supplied `seen_message_ids` set is not a durable replay defense.

Proposed handling:

| Condition | Receiver behavior |
|---|---|
| Same origin + same message ID + same canonical digest | Treat as duplicate delivery; do not apply the local effect twice |
| Same origin + same message ID + different digest | `HOLD_MESSAGE_ID_COLLISION`; preserve both byte observations for review |
| New message ID referencing a prior origin record | Treat as a new revision/event; retain the prior version |
| Contradictory assertions about one concept | Preserve both and mark local conflict/contestation; no semantic last-write-wins |
| Unknown parent reference | Retain ancestry as `UNKNOWN` or `DECLARED_ONLY`; do not invent a root |
| Expired/revoked grant | Reject or hold the new export; do not delete an already received copy by assumption |
| Missing, malformed, or oversized payload | Reject fail-closed and retain a bounded diagnostic receipt |

A receiver must never overwrite the source node's historical record. It may create a local annotation, assessment, or conflict record. A correction from the origin is a new event that references the earlier event.

## 8. Default data classification and minimization

Proposed classifications:

| Data class | Meaning | v0.1 default |
|---|---|---|
| `PRIVATE_LOCAL` | Personal/private memory, credentials, local runtime details | Never export |
| `SYNTHETIC_TEST` | Non-sensitive disposable fixture data | Allowed only in isolated test scope |
| `PROJECT_INTERNAL` | Selected project records not already public | No export unless explicitly granted |
| `PUBLIC_ARTIFACT` | Material intentionally made public | May exchange a reference under the artifact's public terms |

The envelope must not include local credentials, private keys, environment variables, home-directory paths, full local ledgers, full cognitive-memory snapshots, or unrelated records.

The first test should use one small synthetic record with no personal or project-confidential content.

## 9. Offline queue and recovery requirements

A future implementation should persist outbound messages before attempting delivery, and keep a durable receiver inbox before acknowledging storage. Retry behavior must be idempotent and bounded.

A node must be able to:
- continue local operation while peers are offline;
- record a local export decision and queued package without a network;
- retry after a permitted channel returns without applying duplicate effects;
- distinguish peer refusal from transport failure and ambiguous outcomes;
- retain rejected/held/conflicting packages for audit;
- recover its own local state without another node or relay.

No central always-on coordinator is required. An optional relay, if later evaluated, is transport only and must not become the owner of memory or grant itself authority to inspect plaintext.

## 10. Transport and authentication boundary

Transport selection is deliberately unresolved in this contract. Direct HTTPS, a VPN tunnel, or a store-and-forward relay are possible future options; none is approved or implemented here.

A future trusted exchange requires separate review of:
- mutual peer authentication and operator consent;
- confidentiality and integrity in transit;
- key custody, rotation, revocation, backup, and recovery;
- replay resistance and durable sequence handling;
- endpoint discovery and network exposure;
- authorization enforcement at both export and import;
- incident and compromised-peer procedures.

Node identity, Genesis identity, operator identity, and signing authority must not be collapsed into one key or one label by assumption.

**No keys, synthetic keys, certificates, signatures, signed grants, or trusted channels are created by this contract.** Until a separate approved authentication design exists, v0.1 envelopes remain unauthenticated and may only be used with disposable synthetic fixtures in an isolated local/loopback environment. No real memory may be exchanged over a network under this document.

## 11. Offline validator and acceptance tests

The repository now contains a first synthetic-only offline validator:

- [Validator implementation](../implementation/node_exchange_validator.py)
- [Validator contract and limits](../implementation/NODE_EXCHANGE_VALIDATOR_V0_1.md)
- [Synthetic negative-control suite](../implementation/tests/test_node_exchange_validator.py)

The current validator checks caller-supplied message/grant JSON bytes and returns an in-memory result. It does **not** write a quarantined record; its receipt states `storage_status = NOT_STORED`. It does not persist replay state, authenticate the supplied grant or sender, or open a network endpoint.

Its local test suite covers:

1. default-deny when no grant is supplied;
2. origin/destination and exact record-ID grant binding;
3. expired, not-yet-valid, revoked, and invalid grants;
4. onward-sharing and query-scope rejection;
5. non-synthetic data rejection;
6. sender-declared `SUPPORTED`, `ACCEPTED`, `VERIFIED_EMPIRICAL`, and `EMPIRICAL_OBSERVATION` remaining non-authoritative at the receiver;
7. execution reports remaining `LEDGER_REPORT / REPORTED_UNVERIFIED`;
8. payload-digest mismatch;
9. unknown fields and duplicate JSON keys;
10. invalid UTF-8, BOM, malformed JSON, non-standard JSON constants, depth and byte limits;
11. duplicate message IDs, including a message whose metadata changes while its record payload remains identical;
12. timezone, grant expiry, authentication-field, and per-grant content-size limits.

A successful validator result means only that the particular synthetic bytes passed those local structural and policy checks. It does not demonstrate authenticated federation, security against a hostile network, or production readiness.

A separate local persistence adapter now exists in the research branch:

- [Local quarantine contract and limits](../implementation/NODE_EXCHANGE_QUARANTINE_V0_1.md)
- [SQLite quarantine adapter](../implementation/node_exchange_quarantine.py)
- [Quarantine persistence tests](../implementation/tests/test_node_exchange_quarantine.py)

The adapter stores only packages accepted by the synthetic-only validator. It commits the bytes and a durable decision receipt in one local SQLite transaction; duplicate detection survives process restarts, and a changed full-envelope digest for an existing message ID is held. Rejected payload bytes are not retained. The receipt and quarantine tables reject ordinary SQL updates/deletes and receipts are hash-linked.

This is a local file-backed experiment, not a network inbox or authenticated custody system. Hash chaining and SQL triggers are not signed or tamper-proof. The adapter does not import anything into active memory, the event graph, or the ledger. Its stored items remain NOT_ADMITTED / NOT_RETRIEVED / NOT_USED. The original validator receipt still says NOT_STORED; the wrapper's receipt separately reports local quarantine storage.

The next review must assess both suites and the database behavior before any transport work. Node 01/02 exchange remains unexecuted; Node 03/Ping remains a later independent onboarding stage.

A synthetic Node 01 / Node 02 handoff test harness has also been added:
- [Node-pair simulation scope and limits](../implementation/NODE_EXCHANGE_NODE_PAIR_SIMULATION_V0_1.md)
- [Node-pair integration tests](../implementation/tests/test_node_exchange_node_pair_simulation.py)

The tests pass fixture bytes directly in-process to the receiver's local quarantine API. They do not connect running Ario processes or exercise a transport. Both logical directions are tested, with separate receiver-local databases.

## 12. Deferred decisions

`UNKNOWN / NOT DECIDED`:

- whether an eventual Genesis root has any role in node-level peer authentication;
- whether AEC's current schema is extended or a separate node-envelope schema is adopted;
- the exact record content projection and permitted exportable memory classes;
- exact canonical JSON rules and size/depth limits after implementation threat modelling;
- transport and endpoint discovery;
- durable inbox format and replay retention period;
- retention and privacy requirements for exchanges between independent operators;
- whether bilateral consent or a more structured grant approval process is required.

These decisions must not be made implicitly by coding convenience.

## 13. Status ledger

- NodeDescriptor: **PROPOSED ONLY**
- ExportGrant: **PROPOSED ONLY**
- ExchangeEnvelope: **PROPOSED ONLY**
- ImportReceipt: **PROPOSED ONLY**
- Durable local synthetic quarantine/replay index: **IMPLEMENTED IN RESEARCH BRANCH ONLY; NO NETWORK INBOX**
- Network transport: **NOT IMPLEMENTED**
- Peer authentication: **NOT IMPLEMENTED**
- Node 01 / Node 02: **SYNTHETIC IN-MEMORY HANDOFF TESTS ADDED; NO PROCESS-TO-PROCESS OR NETWORK EXCHANGE**
- Node 03 / Ping exchange: **NOT EXECUTED**
- Offline synthetic validator: **IMPLEMENTED IN RESEARCH BRANCH ONLY; NO NETWORK / NO STORAGE**
- Local synthetic SQLite quarantine and durable receipts: **IMPLEMENTED IN RESEARCH BRANCH ONLY; NO AUTHENTICATION / NO ACTIVE-MEMORY IMPORT**
- Validator and quarantine persistence tests: **RESEARCH BRANCH TESTS; CHECK CURRENT CI RUNS FOR OBSERVED RESULTS**
- Real or synthetic keys created: **NONE**
- Signing / Genesis / trust activation: **NONE**
- Production authorization: **NONE**

---

## References

- [Federated Node Architecture v0.1](./FEDERATED_NODE_ARCHITECTURE_V0.1.md)
- [Existing Implementation Contract Map v0.1](./FEDERATED_NODE_EXISTING_CONTRACT_MAP_V0.1.md)
- [AEC Interchange Adapter v0.1](../implementation/AEC_INTERCHANGE_ADAPTER_V0_1.md)
- [Offline Node Exchange Validator v0.1](../implementation/NODE_EXCHANGE_VALIDATOR_V0_1.md)
- [Ario governance](../GOVERNANCE.md)
- [Ario security policy](../SECURITY.md)
