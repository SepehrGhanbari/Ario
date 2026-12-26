# Ario Federated Nodes — Existing Implementation Contract Map v0.1

**Inspection date:** 2026-12-26  
**Inspected baseline:** `main` at `a514f3c6e46ef1a68fdcb1b5774e8655eb6805a6`  
**Companion proposal:** [FEDERATED_NODE_ARCHITECTURE_V0.1.md](./FEDERATED_NODE_ARCHITECTURE_V0.1.md)  
**Status:** `READ_ONLY_SOURCE_INSPECTION / RESEARCH_ONLY / DESIGN_ONLY / NO_RUNTIME_CHANGE / NO_NETWORK_EXCHANGE / NO_REAL_KEYS / NO_SIGNING / NO_TRUST_ACTIVATION / NO_PRODUCTION`

> This map records what was found in the inspected source at the pinned baseline. It is not a runtime test report, independent security audit, or claim that every documented behavior has been freshly reproduced. No implementation tests were executed as part of this source inspection.

## خلاصهٔ فارسی

سورس فعلی Ario چند جزء قابل‌استفاده برای معماری چندنودی دارد: موتور حافظه، ledger محلی، snapshot بازیابی، نگاشت محدود AEC و پل واردکردن گزارش‌های اجرا. اما هنوز **Node Gateway، ارتباط شبکه‌ای نودبه‌نود، هویت/احراز هویت نود، مجوز صادرات داده و همگام‌سازی پایدار** در این مسیرها پیاده‌سازی نشده‌اند.

دو نتیجهٔ مهم:

1. snapshot حافظه برای بازیابی محلیِ یک وضعیت کامل مناسب است، نه برای تبادل انتخابی حافظه میان نودها.
2. AEC interchange فعلی فقط ارجاع‌ها و منشأهای اعلام‌شده را نگاشت می‌کند؛ محتوای واقعی حافظه را منتقل نمی‌کند و فرستنده را احراز هویت نمی‌کند.

بنابراین نباید فعلاً snapshot یا ledger را مستقیماً به‌عنوان «پیام اعتمادشدهٔ نود دیگر» وارد کنیم.

---

## 1. Source baseline and inspected files

All hashes below are Git blob SHAs retrieved from the named file at the inspected `main` baseline. They pin the inspected source versions; they are not signatures or proof of publisher identity.

| Source | Inspected blob SHA | Relevant role |
|---|---|---|
| `implementation/ario_agent.py` | `f800d6b286526f38d035d48e146a1d3606c12916` | Bounded local agent runtime and event ledger producer |
| `implementation/core/memory_consolidation.py` | `e6b77ed23496454f676add1cc4e4a65bd920dadf` | In-memory semantic memory graph, event ingestion, retrieval, conflict and lineage operations |
| `implementation/core/ledger_memory_bridge.py` | `781e4fbdd505a8877e3529ad88baf5a730915663` | Local JSONL-to-cognitive-memory bridge |
| `implementation/core/source_monitoring.py` | `ef152d2017b5fc361e4e605d78ccef620ccc2a72` | Source attribution and epistemic source/veracity labels |
| `implementation/core/memory_snapshot.py` | `47be3d7427b27f56634dc2ceef94b87a5ed06c78` | Bounded data-only persistence and recovery |
| `implementation/core/source_monitoring_snapshot.py` | `8135477c548b06de8c249c4af4450c23f08675b3` | Persistence codec for source-attribution history |
| `implementation/aec_interchange.py` | `832ffa363890fa038acc7920cdf5507766cc8674` | Bounded untrusted interchange-envelope mapper |
| `implementation/tests/test_aec_interchange.py` | `10c6d9e900007adf6438a38667ca78ec8dd08725` | Synthetic tests for the AEC mapper |
| `implementation/ledger_observation_adapter.py` | `9f07133a38dead6ee271b207d62f957957e090e4` | Bounded read-only observation of a local execution JSONL |
| `implementation/ario_memory_cli.py` | `966f4bed0a694a5130efbb717a225a5c90f4513d` | Opt-in local memory/ledger diagnostic CLI |
| `implementation/tests/test_ledger_observation_adapter.py` | `cbce44ab80fbb3a0aec0b63bea676d217049298a` | Synthetic tests for read-only ledger observation |

## 2. Current components and exact boundaries

### 2.1 Bounded local agent and execution ledger

**Source:** `implementation/ario_agent.py`; related contract: `implementation/ARIO_BOUNDED_AGENT_RUNTIME_V1.md`.

The runtime has an explicit tool allowlist and task-schema validation. The inspected allowlist includes bounded local operations such as directory inspection, bounded text reads, fingerprints, Git status, Python compilation, tests, guarded text replacement/restoration, and selected research inspections. It does not expose arbitrary shell or general-purpose remote network access as a normal agent tool.

Execution observations are represented in a local JSONL ledger. This ledger records what the runtime reports about tasks and steps. A row saying a task completed is not, by itself, external attestation that the task actually ran.

**Federation implication:** the local event ledger can be an origin artifact for a future export adapter, but should not be treated as a trusted network assertion merely because it came from an Ario-shaped JSONL file.

### 2.2 Cognitive memory engine

**Source:** `implementation/core/memory_consolidation.py`.

The current `ConsolidationEngine` maintains a semantic graph in process memory:

- semantic nodes and causal links;
- explicit epistemic statuses, including `RECORDED` and `CONTESTED`;
- source event hashes and event payload/stable digests;
- bounded event ingestion through `ingest_event_stream`;
- active-context retrieval through `retrieve_active_context`;
- lineage checks through `validate_lineage_integrity`;
- contradiction/contestation reports.

`ingest_event_stream` is an in-memory all-or-nothing batch guarded by a lock. Its own docstring explicitly distinguishes that transaction from a durable filesystem transaction.

**Federation implication:** a node-local memory engine exists and has useful provenance/conflict primitives. The engine is not a distributed database and does not currently synchronize graph changes with another process.

### 2.3 Source monitoring and untrusted report semantics

**Source:** `implementation/core/source_monitoring.py`.

The source taxonomy includes:

- `INTERNAL_HYPOTHESIS`;
- `EMPIRICAL_OBSERVATION`;
- `EXTERNAL_TESTIMONY`;
- `LEDGER_REPORT`.

The current external-testimony constructor records an external assertion as `EXTERNAL_ASSERTION` without empirical provenance. The ledger-report constructor records replayed bytes as `LEDGER_REPORT / REPORTED_UNVERIFIED`; its SHA-256 binds the observed record bytes only and does not attest to tool execution.

The guard's attribution and revision maps are process-local state. The companion snapshot codec can preserve the source-attribution history, but this is separate from authenticating the operator or the remote sender.

**Federation implication:** remote statements and remote execution ledgers must enter as untrusted external testimony or reported-unverified records. They must not be routed into `record_empirical_observation` merely because the remote sender supplies a tool name, exit code, status, digest, or execution-lock-shaped value.

### 2.4 Existing local ledger-to-memory bridge

**Source:** `implementation/core/ledger_memory_bridge.py`.

`EpistemicLedgerBridge.ingest_agent_ledger` reads a bounded local JSONL file and parses the input before applying records to the in-memory engine and guard. It does not write, truncate, or replace the source ledger. It can optionally require an expected SHA-256 for the bytes read; the digest is a byte pin, not publisher authentication or freshness.

For `STEP_OBSERVED` events, the current implementation:

- calls `record_unverified_ledger_report`;
- assigns the semantic projection `RECORDED` unless an explicit conflict requires `CONTESTED`;
- preserves replay and payload-digest checks;
- does not treat a self-reported success status as independent execution evidence.

For `TASK_FINISHED`, the bridge counts the report and does not evaluate a prospective-memory cue that could trigger a pending action.

**Federation implication:** this bridge is a relevant local importer pattern, but it is not a network gateway. Remote import should preserve the same report-only boundary and also record the authenticated transport state separately once a future transport exists.

### 2.5 Memory and source-history snapshots

**Source:** `implementation/core/memory_snapshot.py` and `implementation/core/source_monitoring_snapshot.py`.

The snapshot layer supports bounded, canonical, data-only serialization, validation, atomic local file writing, and explicit restore using a caller-retained expected SHA-256. The combined cognitive-memory snapshot captures the semantic engine state and source-attribution histories under a joint lock-consistent view.

Important limits:

- a SHA-256 digest binds bytes; it does not authenticate source, freshness, custody, or semantic truth;
- recovery returns validated local candidates and does not establish remote peer identity;
- recovered `VERIFIED_EMPIRICAL` source states remain in history but are not restored as active verification authority;
- the restore path clears active verified IDs;
- privileged semantic node states (`ACCEPTED` and `SUPPORTED`) are rejected by the snapshot serialization boundary inspected here;
- a full snapshot is a broad local-state recovery artifact, not a per-record export grant or a minimized peer message.

**Federation implication:** do not copy or restore one node's complete snapshot into another node as the initial sync strategy. Design a narrow record-level export/import contract instead. Snapshot files may later be evaluated for owner-controlled backup or controlled migration, under a separate procedure.

### 2.6 AEC interchange adapter

**Source:** `implementation/aec_interchange.py`; tests: `implementation/tests/test_aec_interchange.py`; contract: `implementation/AEC_INTERCHANGE_ADAPTER_V0_1.md`.

The adapter validates a small external declaration and maps its `source_id/source_type` and declared parent IDs into an Ario `ObservationRecord` with `Reference` entries. It has explicit bounds: 16 KiB encoded message, 16 top-level fields, 128 UTF-8 bytes per identifier, and a bounded flat parent list.

It returns `ACCEPTED_FOR_LOCAL_REVIEW` only when local structural checks pass. The result explicitly keeps source authentication, evidence independence, and claim assessment at `UNKNOWN`, with truth authority `NONE`. Declared sender IDs and parent IDs are labels/declarations, not authenticated identities or verified ancestry.

The replay check is limited to a caller-supplied `seen_message_ids` set. The adapter has no durable replay store, trusted key registry, trusted clock, network transport, independent observation channel, or persistent import queue.

**Crucial schema limitation:** the current AEC envelope carries identifiers, scope, source type, version and optional parent references. It does not carry a memory item's content/payload, nor does it implement a full export-grant, recipient, retention, or delivery-state contract.

The test file defines synthetic checks for malformed/oversized messages, declared-only ancestry, caller-scoped replay, sender non-authentication, and no promotion from message count to truth or independence. **Those tests were inspected, not executed in this task.**

**Federation implication:** AEC is a useful structural starting point, not a complete Node Exchange Protocol. It must not be described as a trusted transport or used alone to replicate memory.

### 2.8 Branch-only follow-up: offline Node Exchange validator

**Sources:** `implementation/node_exchange_validator.py` (blob `f94d62273273d6c581b5377ee6d05dcf9a3c976d`), `implementation/tests/test_node_exchange_validator.py` (blob `64df61fde2e2071699fd37733b81d0d78e399974`), and `implementation/NODE_EXCHANGE_VALIDATOR_V0_1.md` (blob `20102f57f1e1d4c19a22ff0e277de11c745e1fee`).

These files are additions on the federated-node research branch and were not part of the pinned `main` source baseline used for Sections 1–2.7.

The validator consumes caller-provided JSON bytes for one synthetic-only message and a caller-provided grant. It uses the repository's bounded JSON loader and checks:
- exact JSON keys, duplicate-key rejection, UTF-8, nesting, and byte limits;
- exact-record grant scope, destination/origin binding, expiry/revocation state, and no onward sharing;
- record class, content size, references, and canonical record digest;
- explicit unauthenticated message/grant metadata;
- message replay/collision against a caller-supplied in-memory digest map.

A successful result reports `VALIDATED_FOR_QUARANTINE`, while its receipt explicitly reports `storage_status=NOT_STORED` and `transport_status=NOT_APPLICABLE_OFFLINE`. The function does not persist or import the record, and does not authenticate the sender or grant. It always maps memory declarations to local `RECORDED`; execution reports remain `REPORTED_UNVERIFIED`.

**Validation in the local working environment:** `31 passed` for `tests/test_node_exchange_validator.py`, plus `py_compile` completed successfully. These results are local tool execution results, not GitHub Actions evidence. PR CI is still required.

### 2.7 Read-only ledger observation and memory-lineage CLI

**Sources:** `implementation/ledger_observation_adapter.py`, `implementation/ario_memory_cli.py`.

The ledger observation adapter performs bounded read-only inspection of a local JSONL file and returns a manifest with event references, line hashes, byte count, and whole-file SHA-256. Its own output says it is not Evidence, Assessment, or a truth verdict.

The opt-in memory CLI supports local conflict reporting, read-only ledger inspection, untrusted ledger bridging, and memory-lineage inspection from either a local ledger or a combined snapshot with a caller-supplied SHA-256 pin. The lineage path builds disposable candidates; it does not restore them into the live memory instance. It reports `freshness=UNKNOWN`, `source_authentication=UNKNOWN`, and `independent_admission_authority=NONE`.

**Federation implication:** these are diagnostics and local ingestion tools, not peer discovery, remote retrieval, peer authorization, or synchronization endpoints.

## 3. Existing capabilities vs missing federation components

| Capability | Source-inspected state | Federated-node status |
|---|---|---|
| Local execution ledger | Exists in bounded local runtime | Not a peer exchange protocol |
| Local semantic memory graph | Exists in process memory | No cross-node replication |
| Local source attribution | Exists in process memory | No remote peer authentication |
| Conflict/lineage primitives | Exist in local engine | No distributed reconciliation protocol |
| Local combined memory snapshot | Exists with bounded data-only codec | Not selective export; no authenticity/freshness guarantee |
| AEC declaration mapper | Exists as bounded prototype | No payload transport or durable replay protection |
| Read-only ledger manifest | Exists as local diagnostic | Not evidence admission or peer sync |
| Offline Node Exchange validator | Added on this research branch; synthetic fixtures only | No storage, durable replay, peer authentication, or network transport |
| Node identity registry | Not located in inspected paths | Missing |
| Pairing/enrollment protocol | Not located | Missing |
| Per-peer export grants | Not located | Missing |
| Network Node Gateway / API | Not located | Missing |
| Durable inbox/quarantine for remote events | Not located | Missing |
| Authenticated peer transport | Not located | Missing |
| Cross-node conflict/reconciliation | Not located | Missing |
| Revocation/retention protocol for exported copies | Not located | Missing |

“Not located” means absent from the inspected paths and current architecture search scope; it is not a claim that no related concept exists anywhere in every branch, issue, or external system.

## 4. Design consequences for the three nodes

### Node 01 — Desktop

- Keep the existing local execution ledger and memory state local.
- Do not turn the desktop into a required central service.
- Future export should produce a minimized, specifically granted package rather than expose the complete working directory, runtime ledger, or memory snapshot.

### Node 02 — Laptop

- Use an independent local data directory and its own local ledger/memory state.
- Do not treat a copy of Node 01's identifier, snapshot digest, or hostname as authentication.
- Test offline local operation before any peer link is introduced.

### Node 03 — Ping

- Ario must run within Ping's own environment, with the Qwen/Ollama backend available there.
- Ping controls that host's local memory, runtime configuration, and operator-side data releases.
- Node 03 must not require Node 01/02 to be online or reachable.
- The existing local Planner's loopback-only Ollama restriction is a local model boundary, not an Ario node protocol. It must not be “solved” by exposing the founder's Ollama endpoint as Ping's dependency.

## 5. Recommended next design step

The schema-level [Node Exchange Contract v0.1](./NODE_EXCHANGE_CONTRACT_V0.1.md) has been drafted against the actual components above. It remains a proposal and is not a frozen wire contract; the next gate is review of payload minimization, import receipt semantics, and negative controls.

The contract should specify, independently:

1. `NodeDescriptor`: logical node ID and operator-declared metadata, with authentication explicitly `UNKNOWN` until a separately reviewed mechanism exists.
2. `ExportGrant`: exact origin, destination, record allowlist, purpose, scope, expiry, onward-sharing rule, and future-revocation semantics.
3. `ExchangeEnvelope`: message ID, schema version, declared origin/destination, record type, minimized payload, source references, parent references, grant reference, origin/receipt time, byte digest, and explicit unauthenticated state.
4. `ImportReceipt`: local structural parse result and transport receipt state, distinct from epistemic admission.
5. `ConflictRecord`: preserve conflicting origin events and local assessments without last-write-wins or origin mutation.

For the first offline/loopback prototype, use synthetic, non-sensitive fixtures only, keep the inbound content in a quarantine/recorded-only state, and do not create keys, sign messages, or claim trusted federation. The exact existing AEC mapping may be reused only for its declared-reference semantics; a separate payload contract and durable replay store are still required.

Only after the contract and negative controls are reviewed should a small test-only adapter be implemented. Node 01/02 exchange should be tested before Ping onboarding. Ping's machine must remain independently operable throughout.

## 6. Stop conditions

Stop and retain `UNKNOWN` / `HOLD` when:

- sender/operator authentication is required but absent;
- a remote event attempts to claim empirical execution solely through self-reported status, hashes, or tool metadata;
- the export scope exceeds the explicit grant;
- a payload exceeds agreed byte/depth/record limits;
- duplicate/replayed or conflicting content cannot be safely classified;
- a receiver's state or delivery result is ambiguous;
- a proposed implementation requires Genesis, real/synthetic signing, key custody changes, trust activation, privileged memory admission, or production authority.

## 7. Evidence and execution status

- Source reads: **performed** against the listed `main` blob SHAs.
- Architecture proposal: **documented** in the companion file.
- Contract map: **documented** in this file.
- AEC and ledger-observation test files: **inspected only**.
- Tests executed for this map: **NONE**.
- Runtime changes: **NONE**.
- Network messages sent: **NONE**.
- Node 01 / Node 02 connection: **NOT EXECUTED**.
- Node 03 / Ping deployment or connection: **NOT EXECUTED**.
- Keys created or accessed by this work: **NONE**.
- Signing / Genesis / trust activation: **NONE**.
- Production authorization: **NONE**.

### Research-branch validation follow-up

The offline validator and its 31-test local run are branch-only additions, not part of the pinned source baseline. They do not change the map's findings about the absent network gateway, peer enrollment, durable inbox, authenticated transport, or cross-node synchronization. See [Offline Node Exchange Validator v0.1](../implementation/NODE_EXCHANGE_VALIDATOR_V0_1.md) for its exact limits and test command.

The map can become stale as `main` changes. Before implementation, re-pin and re-inspect every cited source at the exact target commit, and preserve any changed or contradictory findings.

---

## References

- [Federated Node Architecture v0.1](./FEDERATED_NODE_ARCHITECTURE_V0.1.md)
- [AEC Interchange Adapter v0.1](../implementation/AEC_INTERCHANGE_ADAPTER_V0_1.md)
- [Offline Node Exchange Validator v0.1](../implementation/NODE_EXCHANGE_VALIDATOR_V0_1.md)
- [Implementation architecture and invariants](../implementation/README.md)
- [Governance](../GOVERNANCE.md)
- [Security](../SECURITY.md)
