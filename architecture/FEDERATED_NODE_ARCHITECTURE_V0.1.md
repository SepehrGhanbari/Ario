# Ario Federated Node Architecture v0.1

**Date:** 2026-12-26  
**Baseline:** `main` at `a514f3c6e46ef1a68fdcb1b5774e8655eb6805a6`  
**Document type:** Architectural research proposal  
**Status:** `RESEARCH_ONLY / DESIGN_ONLY / NOT_IMPLEMENTED / NOT_EXECUTED / NO_REAL_KEYS / NO_SIGNING / NO_TRUST_ACTIVATION / NO_PRODUCTION`

> This document proposes a design boundary. It does not report a deployed node, a working network, a completed protocol, a validated security property, or an authorization to change Ario's trust or signing state.

## خلاصهٔ فارسی

هدف، ساخت یک شبکه از نمونه‌های مستقل Ario است که در نسخهٔ آغازین سه نود دارد:

1. **Node 01 — Desktop:** رایانهٔ اصلی بنیان‌گذار؛
2. **Node 02 — Laptop:** لپ‌تاپ بنیان‌گذار، با حافظه و وضعیت مستقل؛
3. **Node 03 — Ping Wang:** نمونه‌ای که در محیط اجرایی تحت مدیریت Ping و همراه با مدل Qwen خودش اجرا می‌شود.

هیچ‌یک از این نودها نباید برای روشن‌ماندن یا ادامهٔ کار به حضور دائمی نود دیگر وابسته باشد. حافظهٔ هر نود محلی می‌ماند؛ فقط داده‌هایی که برای اشتراک‌گذاری مشخصاً مجاز شده‌اند، از طریق بسته‌های دارای منشأ و وضعیت قابل‌ردیابی مبادله می‌شوند. دیتابیس مشترک، مرکز فرماندهی اجباری یا دسترسی پیش‌فرض به کل حافظهٔ نود دیگر در طرح وجود ندارد.

**امضای Genesis، کلید واقعی یا آزمایشی، امضای پیام، ریشهٔ اعتماد و استقرار تولیدی در این مرحله فعال یا ایجاد نمی‌شوند.** شناسهٔ نود در این سند صرفاً برچسب طراحی است و هویت رمزنگاری‌شده یا اعتماد معتبر محسوب نمی‌شود.

---

## 1. Purpose and architectural objective

This proposal defines the first design boundary for operating multiple independently controlled Ario instances and exchanging explicitly authorized information between them.

The initial topology is:

| Planned node | Operator / controller | Intended environment | Independence requirement |
|---|---|---|---|
| `NODE_01_DESKTOP` | Ario founder | Primary desktop | Must operate locally without the other nodes |
| `NODE_02_LAPTOP` | Ario founder | Laptop | Must have its own local state and continue when the desktop is offline |
| `NODE_03_PING` | Ping Wang | Ping-managed execution environment | Must run in Ping's environment and must not require access to the founder's desktop or laptop |

These are planning labels, not registered or authenticated node identities. Node 03's intended Qwen runtime is a model/backend choice, not part of Ario's identity. A model may be replaced without silently changing a node's local history or logical identifier.

The architectural objective is:

**Independent local operation + selective, attributable, revocable-for-future-sharing exchange + preserved disagreement.**

Federation must add collaboration without making any node the permanent master of the others.

## 2. Relationship to existing Ario architecture and governance

This proposal is subordinate to, and must remain consistent with:

- [Ario Architecture](./README.md), especially epistemic separation, provenance, historical accountability, and revision without erasure;
- [Cross-IRG Integrity v1](./CROSS-IRG_INTEGRITY_V1.md);
- [Integrated Architecture Audit v1](./INTEGRATED_ARCHITECTURE_AUDIT_V1.md);
- [Repository Governance](../GOVERNANCE.md);
- [Security Policy](../SECURITY.md).

It does not replace the existing Identity, History, Lineage, Retrieval, Assessment, or Cross-IRG layers. It proposes a transport and local-node boundary around them. A network receipt, matching identifier, hash, successful retrieval, or peer response must not be promoted into a stronger identity, lineage, evidence, or truth claim by implication.

The repository's current governance record says Founder Genesis is `NOT_ACTIVATED` and Owner Signer is `HOLD`. This document does not modify that state. The relationship between a future Genesis root, per-node authentication, operator identity, and any delegation model remains an explicit open design question.

## 3. Non-goals

Version 0.1 does **not**:

- implement a network protocol, daemon, API, sync agent, relay, or shared database;
- create, access, export, rotate, or recover any real or synthetic key;
- sign messages or create a cryptographic trust root;
- activate Genesis, Owner Signer, trust, admission, succession, or production;
- give a node remote shell access, arbitrary filesystem access, database administration, or unrestricted model/tool execution on another node;
- make Ping an official Ario signer, maintainer, successor, or authority over the founder's node;
- give the founder unilateral control over Ping's local machine, private memory, credentials, or runtime;
- copy all memory between nodes by default;
- claim that a hash, signature, successful sync, backup, or repeated record proves semantic truth or identity continuity.

## 4. Core design principles

### 4.1 Local autonomy

Each node owns its local runtime and local storage. It must be able to start, stop, recover, and perform its locally permitted work without another node being online.

### 4.2 No mandatory central authority

There is no required always-on master node. Node 01 is the first development node, not the global database, coordinator, trust root, or mandatory gateway. A future optional relay may store and forward opaque exchange packages, but it must not become the sole owner of memory or the source of truth.

### 4.3 Local memory is not shared memory

A record remains local unless an explicit export decision authorizes a defined copy or representation to be sent to a named peer. A peer receives a copy or a projection; it does not gain direct access to the source database.

### 4.4 Peer independence

Node 01 and Node 02 may be operated by the same person, but they remain distinct runtime instances with distinct local state. Node 03 is externally operated by Ping. Shared source code does not make the nodes one entity, one operator, or one memory.

### 4.5 Model independence

Qwen, Ollama, a hosted model, or another inference backend is replaceable compute. A model name, model response, or provider account does not define the node's identity or confer authority over its records.

### 4.6 Provenance before promotion

Imported material keeps its origin, transformation path, epistemic status, and receipt history. A receiver may create its own assessment, but must not rewrite the sender's original record or silently promote imported content to verified evidence.

### 4.7 Reversibility and visible disagreement

Pairing, capabilities, export rules, and transport settings must be scoped and reviewable. Disagreement is represented, not resolved by silent last-write-wins behavior. Revision creates a new attributable event; it does not erase the prior event.

## 5. Node identity, operator identity, and trust are separate

The word *identity* is overloaded in distributed systems. This proposal separates at least three concepts:

1. **Logical node identifier:** a stable label used to address a planned or installed instance, such as `NODE_02_LAPTOP`. A label is not proof of who controls the node.
2. **Operator identity:** the person or organization responsible for operating a host and deciding what local data it releases. For the initial plan, Node 01 and Node 02 are founder-operated; Node 03 is Ping-operated.
3. **Cryptographic peer authentication:** a future mechanism for establishing that a communicating endpoint controls an authorized credential. It is not implemented or activated by this proposal.

A node identifier, IP address, hostname, GitHub account, successful SSH connection, TLS session, checksum, or model response must not by itself be treated as Ario's official identity or as proof of an authorized peer relationship.

### 5.1 Proposed pairing lifecycle (design only)

A future pairing workflow should distinguish these states:

```text
UNPAIRED
   ↓
PAIRING_PROPOSED
   ↓
MUTUAL_OPERATOR_REVIEW
   ↓
TEST_ONLY_PAIRING  (only after separately permitted test design)
   ↓
AUTHENTICATED_PEER (future; requires an approved authentication design)
   ↓
SUSPENDED / REVOKED / EXPIRED
```

The labels describe proposed states, not implemented behavior. `TEST_ONLY_PAIRING` is not currently authorized to perform signing. `AUTHENTICATED_PEER` must remain unavailable until the relevant identity, key-custody, revocation, replay, recovery, and governance requirements have been independently addressed and the applicable approvals exist.

The relationship between the future Genesis root and node-level credentials is **UNKNOWN / NOT DECIDED**. This proposal does not assume that Genesis must sign every node, that Node 01 is a root authority, or that a node operator can delegate official Ario authority.

## 6. Data ownership, classification, and export grants

Default behavior is **deny export**. No node receives an implicit right to read another node's full memory.

A future implementation should classify records before export. Proposed classes:

| Class | Meaning | Default |
|---|---|---|
| `PRIVATE_LOCAL` | Local conversations, credentials, private records, and non-exported memory | Never exported |
| `EXPORT_PROPOSAL` | A candidate record or minimized projection prepared for review | Not sent |
| `GRANTED_EXPORT` | A specific record or projection approved for a named peer and purpose | May be queued within the grant |
| `PUBLIC_ARTIFACT` | Material already intentionally published for public access | May be fetched under its publication terms |

An export grant should identify at least:

- source node and destination node;
- exact record IDs, record class, or narrowly defined query scope;
- permitted operation (for example, read a named snapshot, retrieve a selected context packet, or append a proposed interaction record);
- purpose and data minimization rule;
- issue time, expiry, and revocation procedure;
- whether onward sharing is prohibited or requires a new grant;
- the evidence retained about the grant and each delivery attempt.

A capability grant is not a transfer of ownership, operator identity, signing authority, or general control. A grant for one record must not be generalized into permission to read an entire memory store.

### 6.1 Initial capability vocabulary (proposed)

A future least-privilege API may expose narrow capabilities such as:

- `READ_ALLOWLISTED_CONTEXT`
- `FETCH_NAMED_ARTIFACT`
- `SUBMIT_INTERACTION_RECORD_PROPOSAL`
- `SUBMIT_MEMORY_UPDATE_PROPOSAL`
- `SUBMIT_CONTRADICTION_REPORT`

It must not expose unrestricted equivalents of:

- `READ_ALL_MEMORY`
- `WRITE_OR_DELETE_REMOTE_MEMORY`
- `EXECUTE_REMOTE_SHELL`
- `READ_REMOTE_FILESYSTEM`
- `EXPORT_PRIVATE_KEYS`
- `CHANGE_GOVERNANCE_OR_TRUST`

The capability names are illustrative. No API or permissions are currently implemented.

## 7. Event exchange and provenance envelope

The unit of exchange should be an explicitly exported event or a minimized projection, not a live shared database row. A proposed envelope is:

```json
{
  "schema_version": "ario-node-envelope/0.1",
  "event_id": "unique-event-reference",
  "origin_node_id": "NODE_01_DESKTOP",
  "origin_record_id": "local-record-reference",
  "origin_sequence": 1,
  "created_at": "RFC3339 timestamp",
  "event_type": "MEMORY_ITEM_EXPORT",
  "destination_node_id": "NODE_02_LAPTOP",
  "payload": {
    "content": "minimized, explicitly approved content"
  },
  "payload_digest": "sha256:<digest>",
  "epistemic_status": "RECORDED_NOT_VERIFIED",
  "provenance": {
    "source_kind": "owner_input",
    "source_ref": "source-record-reference",
    "transformation": "none"
  },
  "grant_ref": "export-grant-reference",
  "authentication": {
    "status": "NOT_AUTHENTICATED",
    "proof": null
  }
}
```

This is a schema sketch, not an agreed wire format. The digest can help detect accidental byte changes when recomputed over a defined canonical representation; it cannot establish who created the event, whether the sender was authorized, whether the payload is true, or whether the source reference is genuine. The `authentication` placeholder explicitly records the current absence of peer authentication. It is not a signature field waiting to be populated in this phase.

The envelope should preserve both origin time and receiver time. Clock values are reported data, not a globally trusted ordering service. `origin_sequence` can help order events from one origin after a future implementation defines its persistence and reset rules; it does not establish a total order across nodes.

## 8. Delivery and epistemic state are different dimensions

Transport progress must not be confused with admission or use. At minimum, a future implementation should distinguish:

```text
LOCAL_ONLY
   ↓
EXPORT_PROPOSED
   ↓
EXPORT_GRANTED
   ↓
QUEUED
   ↓
SENT
   ↓
RECEIVED
   ↓
STORED_QUARANTINED
   ↓
STRUCTURE_CHECKED
   ↓
AVAILABLE_FOR_REVIEW
   ↓
ADMITTED_TO_LOCAL_VIEW
   ↓
RETRIEVED
   ↓
CAUSALLY_USED
```

Terminal or side states may include `REJECTED`, `CONFLICTED`, `EXPIRED`, and `REVOKED_FOR_FUTURE_EXPORT`. The actual state machine remains to be specified and tested.

The following distinctions are mandatory:

- `SENT ≠ RECEIVED`
- `RECEIVED ≠ STORED`
- `STORED ≠ STRUCTURE_CHECKED`
- `STRUCTURE_CHECKED ≠ ADMITTED`
- `ADMITTED ≠ RETRIEVED`
- `RETRIEVED ≠ CAUSALLY_USED`
- `MEMORY ≠ TRUTH`
- `CLAIM ≠ EVIDENCE`

A delivery acknowledgement should report only the transition actually observed by the receiving node. A sender must not infer remote storage, review, or use from a successful socket write or HTTP response unless the receiver explicitly reports that state under a future authenticated protocol.

## 9. Revision, conflicts, and duplicate delivery

### 9.1 Origin records are not remotely overwritten

A receiver may annotate, assess, challenge, or locally supersede its own view of an imported item. It may not edit the origin node's historical record by writing into the origin database. A correction from the origin is a new event referencing the earlier event.

### 9.2 No semantic last-write-wins

Concurrent or contradictory claims must remain separately addressable. Wall-clock timestamps, arrival order, node priority, model confidence, and majority vote are not sufficient grounds to silently choose one claim as true.

The receiver should be able to represent:

- duplicate delivery of the same event;
- a newer revision from the same origin;
- a contradiction between two events;
- an incomplete or missing predecessor;
- an unavailable origin;
- a revoked or expired export grant;
- an unresolved interpretation.

### 9.3 Idempotency and replay

A future receiver should detect repeated delivery using a stable event reference and a defined payload digest, and avoid applying the same local effect twice. This is an idempotency design goal, not a claim of exactly-once delivery. Strong replay resistance requires authenticated messages, durable sequence state, and a separately reviewed security design; v0.1 does not provide these controls.

## 10. Network topology and connectivity

The architecture is peer-oriented and supports asynchronous exchange. It does not require the founder's desktop to be publicly reachable.

A practical progression is:

1. **Node 01 ↔ Node 02:** begin with an isolated local-network or loopback test environment after the exchange contract and threat model are reviewed.
2. **Node 03:** Ping's instance runs in Ping's own environment. A later connection can be initiated outbound from Ping's side or use a separately reviewed store-and-forward relay if NAT/firewall constraints prevent direct peer reachability.
3. **Offline operation:** each node keeps locally permitted work and an outbound queue while peers are unavailable; delivery resumes when a permitted channel returns.

A relay, if ever introduced, is a transport component, not the memory authority. The relay must not silently decrypt, reinterpret, or promote payloads. The exact transport (direct HTTPS, mutually authenticated channel, VPN, or relay-backed exchange) is intentionally **not selected** in v0.1.

The existing setup guide's SSH local-port forwarding example exposes an Ollama model endpoint for a local Planner workflow. It is not an Ario node protocol, does not provide a shared memory API, and does not make Node 01 a required server for Node 03.

## 11. Security and privacy threat model

This is an initial threat inventory, not a completed security assessment.

| Threat | Required design response |
|---|---|
| Impersonated peer or spoofed node ID | Treat IDs as labels until a separately approved authentication protocol exists; fail closed for protected exchange |
| Compromised or curious peer | Default-deny grants, data minimization, per-peer capabilities, bounded payloads |
| Replay or duplicate delivery | Stable event IDs, idempotent handling, durable sequence/replay controls in a future authenticated protocol |
| Malicious imported content or prompt injection | Treat payload content as untrusted data, never as executable instructions or policy |
| Local operator mistake | Explicit previews, narrow grants, expiry, audit record, safe stop |
| Partial connectivity or crash | Durable local queue, resumable delivery, no inferred remote success |
| Conflicting concurrent revisions | Preserve both histories; surface conflict; no semantic last-write-wins |
| Clock skew or manipulated timestamp | Preserve origin and receipt times separately; do not infer global ordering from timestamps |
| Relay compromise | Minimize relay knowledge; future end-to-end protection requires a reviewed cryptographic design |
| Resource exhaustion | Enforce size, rate, depth, and retention limits before parsing or storing remote data |

**Important limitation:** without an approved peer-authentication and channel-security design, an unsigned network message can be spoofed or altered in transit. Therefore a future unsigned proof of concept, if separately scoped, must remain confined to loopback or an isolated test network, use disposable non-sensitive fixtures, and must not be described as trusted federation. This document itself does not authorize even a test signing operation.

## 12. Revocation, retention, and data removal

Revoking an export grant can stop future exports and future requests under that grant. It cannot make a sender's already delivered copy disappear from a peer's system by assertion.

A future protocol should distinguish:

- grant revoked for future delivery;
- deletion requested from a receiver;
- receiver acknowledges deletion;
- deletion independently verified (if a suitable verification mechanism exists);
- local retention exception or legal hold;
- unavailable receiver / status unknown.

A deletion request is not proof of deletion. A sender must not claim remote erasure unless an appropriate, independently assessable receipt supports the narrowly stated claim. Privacy and legal retention requirements need a separate jurisdiction- and deployment-specific review before real personal data is exchanged.

## 13. Failure and recovery behavior

Each node must be able to recover its own local operation without a global coordinator. A future sync agent should:

- persist outbound work before attempting delivery;
- retry without duplicating local effects;
- distinguish transport failure from remote refusal;
- preserve rejected and conflicting events for audit;
- avoid deleting the queue or source record after an ambiguous response;
- resume from a receiver-reported cursor only after validating the relevant protocol state;
- keep local operation available while sync is held or offline.

A backup may support recovery of local state. It does not prove continuity, completeness, survival of an entity, or successful recovery until a named restore test is actually performed.

## 14. Phased research and implementation sequence

All phases below are proposed work, not completed milestones.

| Phase | Goal | Scope and exit evidence |
|---|---|---|
| **0 — Architecture v0.1** | Establish boundaries | Documented node model, operators, data classes, export grants, event lifecycle, failure model, threat inventory, open questions. Current deliverable. |
| **1 — Contract mapping** | Map design onto existing Ario records | Read-only inventory of current memory, ledger, provenance, and retrieval interfaces; identify exact reusable components and gaps. No runtime change. |
| **2 — Local sandbox** | Validate serialization and state transitions | If separately scoped, use loopback and disposable non-sensitive fixtures; no signing, no real user memory, no trust claim. |
| **3 — Node 01 / Node 02 exchange** | Test independent local operation and bounded exchange | Separate state directories; offline recovery; duplicate delivery; conflict preservation; grant expiry; no central dependency. |
| **4 — Node 03 onboarding** | Add Ping as an independently operated node | Ping controls the host and local memory; agree on a minimal export contract and supported runtime; no requirement for Node 01 or Node 02 to remain online. |
| **5 — Authenticated federation review** | Evaluate a future peer-authentication design | Separate threat review, key custody, revocation, recovery, replay resistance, operator consent, and required governance/security approvals before any signing or trust operation. |

### 14.1 Phase 3 acceptance criteria

The Node 01 / Node 02 experiment should not be called successful unless it demonstrates, with preserved test evidence:

- both nodes can start and perform their local task with the other node offline;
- local memory stores are separate;
- only a specifically granted fixture is exported;
- an ungranted private fixture is not exported;
- duplicate delivery does not duplicate the receiver's local effect;
- contradictory events remain visible;
- a correction does not erase the earlier event;
- offline queue/retry behavior is recoverable;
- transport and epistemic states are not conflated;
- no key, signature, Genesis, production, or trust activation occurs.

### 14.2 Node 03 onboarding gate

Before Node 03 can exchange real project data, a separate onboarding record should identify:

- Ping's explicit acceptance of the specific integration scope;
- the host/runtime and model versions actually used;
- who controls each node and its local data;
- exact exported data classes and excluded data;
- network direction, endpoint, transport, and operational limits;
- authentication status and its limitations;
- retention, revocation, incident, and recovery responsibilities;
- test evidence from Ping's own environment.

A successful Qwen Planner run is evidence of that local run only; it is not proof that the node protocol is deployed or that peer trust has been established.

## 15. Open questions intentionally left unresolved

The following items are `UNKNOWN / OPEN` in v0.1:

1. What is the eventual relationship, if any, between Founder Genesis and node-level credentials?
2. Should node-level peer authentication be a separate authority domain from official Ario publication/signing?
3. Which current Ario memory and ledger interfaces can safely export a minimized record without bypassing epistemic safeguards?
4. What exact transport best supports Ping's environment and network restrictions without making the founder's machines public servers?
5. What retention and privacy rules apply to information exchanged across the operators' jurisdictions?
6. What protocol/version negotiation and downgrade protections are required?
7. Which capabilities, if any, should Ping receive first: named-artifact retrieval, allowlisted context retrieval, or proposal-only event submission?

These questions must not be resolved by silently assuming a root signer, a central coordinator, shared memory, or an all-powerful administrator.

## 16. Design invariants and rejection conditions

A proposed implementation is inconsistent with this architecture if it:

- requires Node 01 to remain online for Node 02 or Node 03 to operate;
- stores all nodes' memories in one mandatory central database;
- treats a node ID, hash, SSH endpoint, or model response as authenticated Ario identity;
- exports all memory by default;
- grants arbitrary remote shell, filesystem, or database access;
- lets one peer overwrite another peer's origin history;
- uses last-write-wins to settle semantic contradictions;
- silently promotes a received, hashed, signed, or repeatedly retrieved claim into truth;
- presents a delivery attempt as evidence of remote receipt, storage, retrieval, or causal use;
- equates source-code access or hosting access with official succession or trust authority;
- activates Genesis, signing, trust, or production as a side effect of node enrollment.

The design must preserve:

```text
UNKNOWN ≠ FAILURE
MEMORY ≠ TRUTH
CLAIM ≠ EVIDENCE
REVISION ≠ ERASURE
SELF-MODEL ≠ SELF
SHARED INFORMATION ≠ SHARED IDENTITY
NODE ID ≠ AUTHENTICATED PEER
HASH / SIGNATURE ≠ SEMANTIC TRUTH
LOCAL AUTONOMY ≠ UNRESTRICTED REMOTE AUTHORITY
```

## 17. Current implementation status

As of this document's date:

- Architecture proposal: **DOCUMENTED IN THIS BRANCH**
- Node runtime / agent: **NOT IMPLEMENTED**
- Node gateway / API: **NOT IMPLEMENTED**
- Event schema: **PROPOSED; NOT FROZEN**
- Peer authentication: **NOT IMPLEMENTED**
- Keys or signatures created by this work: **NONE**
- Genesis / trust activation: **NOT ACTIVATED**
- Node 01 / Node 02 network exchange: **NOT EXECUTED**
- Node 03 / Ping deployment: **NOT EXECUTED**
- Offline synthetic exchange validator: **IMPLEMENTED IN THIS RESEARCH BRANCH; NO NETWORK / NO STORAGE**
- Validator tests: **31 LOCAL TESTS PASSED; CI VALIDATION PENDING**
- Production authorization: **NONE**

A companion **[read-only existing implementation contract map](./FEDERATED_NODE_EXISTING_CONTRACT_MAP_V0.1.md)** has been prepared against the pinned `main` source baseline. The schema-level [Node Exchange Contract v0.1](./NODE_EXCHANGE_CONTRACT_V0.1.md) defines the proposed envelope and grant boundaries. A separate [synthetic-only offline validator](../implementation/NODE_EXCHANGE_VALIDATOR_V0_1.md) is now implemented in this research branch, with 31 local tests passing. It validates caller-supplied fixture bytes only; its receipt explicitly says `NOT_APPLICABLE_OFFLINE`, `NOT_STORED`, `source_authentication=UNKNOWN`, and `truth_authority=NONE`. No network, persistence, peer authentication, keys, or signatures were added. The next gate is the repository CI result and review of the validator's negative controls. Only then should a separate synthetic local-quarantine adapter be considered. Implementation must not assume an existing gateway, treat a full local snapshot as a selective export, or build a parallel memory system before those gaps are reviewed.

---

## References

- [Ario Architecture](./README.md)
- [Cross-IRG Integrity v1](./CROSS-IRG_INTEGRITY_V1.md)
- [Integrated Architecture Audit v1](./INTEGRATED_ARCHITECTURE_AUDIT_V1.md)
- [Governance](../GOVERNANCE.md)
- [Security](../SECURITY.md)
- [Setup, update and secure remote model connection](../docs/SETUP_UPDATE_AND_REMOTE_CONNECTION_FA_EN.md)
