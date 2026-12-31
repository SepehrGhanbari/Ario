# Ario Offline Node Exchange Validator v0.1

**Date:** 2026-12-26  
**Status:** `RESEARCH_ONLY / SYNTHETIC_ONLY / OFFLINE_ONLY / NOT_AUTHENTICATED / NOT_PERSISTED / NO_NETWORK / NO_KEYS / NO_SIGNING / NO_TRUST_ACTIVATION / NO_PRODUCTION`  
**Contract:** [Node Exchange Contract v0.1](../architecture/NODE_EXCHANGE_CONTRACT_V0.1.md)

> This component validates caller-supplied fixture bytes. It is not a node agent, network listener, message sender, persistent inbox, authenticated peer protocol, local memory importer, or evidence-admission mechanism.

## 1. Purpose

This is the first executable, narrowly scoped check against the proposed Node Exchange Contract. It exists to exercise the contract's input boundaries and negative controls before any node-to-node transport is considered.

The module is intentionally isolated:

- pure in-memory validation of caller-supplied bytes;
- standard-library hashing and JSON canonicalization;
- reuse of Ario's existing bounded JSON parser;
- no file reads or writes;
- no sockets, HTTP, VPN, SSH, DNS, or network activity;
- no cryptographic keys, signatures, certificates, or secret handling;
- no mutation of Ario memory, source-monitoring history, ledgers, snapshots, or governance state.

## 2. Files

- `node_exchange_validator.py` — validator function and strict parsing helpers.
- `tests/test_node_exchange_validator.py` — synthetic-only positive and negative test fixtures.

Run from the `implementation/` directory:

```powershell
python -m pytest -q tests/test_node_exchange_validator.py
```

The validator is exercised by the repository's existing `implementation-regression.yml` workflow because that workflow runs the complete `implementation/tests` suite. No separate workflow or dependency was added.

## 3. Supported input

The API is:

```python
validate_offline_exchange(
    message_bytes,
    grant_bytes,
    receiver_node_id="NODE_02_LAPTOP",
    validation_time="2026-12-26T20:00:00Z",
    seen_message_digests=None,
)
```

Both the envelope and grant must be UTF-8 JSON byte strings. The validator rejects BOM-prefixed input, duplicate JSON object keys, nonstandard JSON constants, invalid UTF-8, unsupported fields, oversized input, and excessive JSON nesting.

Only two synthetic message kinds are accepted in this first slice:

- `MEMORY_RECORD_EXPORT`
- `EXECUTION_REPORT_EXPORT`

Only records with `data_class = SYNTHETIC_TEST` are accepted. Content is bounded plain UTF-8 text. The grant must be exact-record scoped, name the origin and receiver, permit exactly one `RECEIVE_ONE_EXPORT`, prohibit onward sharing, be within its declared time window, and not be marked revoked.

The validator is intentionally not a general-purpose importer. Other record classes, query-based grants, message kinds, or operations fail closed.

## 4. Result semantics

A valid fixture returns `VALIDATED_FOR_QUARANTINE`, with a receipt that explicitly says:

- `transport_status = NOT_APPLICABLE_OFFLINE`;
- `structural_status = STRUCTURE_CHECKED`;
- `storage_status = NOT_STORED`;
- `source_authentication = UNKNOWN`;
- `grant_authentication = UNKNOWN`;
- `truth_authority = NONE`.

The result is not a claim that a record has actually been quarantined or stored. The function does not persist any state.

A memory fixture always receives local status `RECORDED`, even when the sender declares `SUPPORTED`, `ACCEPTED`, `VERIFIED_EMPIRICAL`, or `EMPIRICAL_OBSERVATION`.  The original declaration remains inside the input bytes; it does not become receiver authority.

An execution report must declare `LEDGER_REPORT / REPORTED_UNVERIFIED` and returns that same report-only local status. It cannot claim empirical execution merely by carrying a tool name, status, hash, or source label.

`DUPLICATE` and `HOLD_MESSAGE_ID_COLLISION` are computed only against the caller-supplied in-memory `seen_message_digests` mapping. This is not a durable replay database and is not replay protection across process restarts.

Two distinct digests are calculated for different purposes:

- `payload_digest`: SHA-256 over canonical record bytes, matching the wire-contract sketch;
- `message_digest`: an internal SHA-256 over the full canonical envelope, used for the caller-supplied duplicate/collision check.

Neither digest authenticates a sender, grant, operator, or peer. Both can be recomputed by anyone who can rewrite the JSON.

`validation_time` is supplied by the caller to make expiry checks deterministic. It is not a trusted global clock or signed time attestation.

## 5. Negative controls

The test set exercises:

- no grant / default deny;
- wrong origin, destination, or exact record ID;
- expired, not-yet-valid, revoked, and invalid grants;
- onward-sharing and query-scope rejection;
- non-synthetic record rejection;
- sender status and source-type non-promotion;
- execution-report boundary;
- payload digest mismatch;
- unknown envelope fields;
- duplicate JSON keys in both message and grant;
- maximum byte size, UTF-8, BOM, nesting depth, and malformed JSON;
- message replay and message-ID collision, including metadata-only alteration;
- timezone-free timestamps;
- signing/key metadata rejected by this phase;
- per-grant payload limit and content UTF-8 byte limit.

A passing test demonstrates only the specific validator behavior exercised by that test. It does not demonstrate peer authentication, network confidentiality, message provenance truth, or production security.

## 6. Explicitly unimplemented

| Capability | State |
|---|---|
| Read/write to local Ario memory | Not implemented |
| Persistent inbox or outbox | Not implemented |
| Durable replay database | Not implemented |
| Network transport or endpoint | Not implemented |
| Peer discovery or enrollment | Not implemented |
| Operator identity verification | Not implemented |
| Cryptographic grant authenticity | Not implemented |
| Message signature or key management | Not implemented |
| Genesis or trust activation | Not implemented |
| Node 01 / Node 02 connection | Not executed |
| Node 03 / Ping onboarding | Not executed |
| Production authorization | None |

The grant is validated as a supplied data object. Because it is not authenticated, this validator cannot establish that an authorized operator actually issued it. It is suitable only for synthetic tests in an isolated/offline development context.

## 7. Next gate

The next stage is review of these test results and the contract's unresolved semantics. Only after that review should a separate local quarantine-storage adapter be considered, still using synthetic fixtures and no network. Node 01/02 transport must remain a later stage; Node 03/Ping must not be onboarded until the exchange contract, peer-authentication boundary, and operator responsibilities have separate approval.

---

**Invariant:** `STRUCTURE_CHECKED ≠ AUTHENTICATED ≠ STORED ≠ ADMITTED ≠ RETRIEVED ≠ CAUSALLY_USED`.
