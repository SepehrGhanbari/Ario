# Node 03 / Ping — Independent Readiness Assessment v0.1

**Date:** 2026-12-27  
**Parent research:** Federated Node Architecture v0.1 / PR #598  
**Assessment type:** `DESIGN_ONLY / EVIDENCE_GAP_ANALYSIS / NO_ONBOARDING`  
**Current disposition:** `NOT_ASSESSED / NO_CONNECTION / NO_INSTALLATION / NO_TRUST_ACTIVATION`

## 1. Purpose

This document defines a separate assessment gate for a possible future `NODE_03_PING`. It does **not** onboard Ping, connect to Ping's computer, install Ario, exchange data, or authorize a live test.

The purpose is to decide what would need to be evidenced before a later, separately approved onboarding proposal could even be considered.

Node 03 must be an independently operated Ario instance in an execution environment controlled by Ping, using a local Qwen runtime selected and maintained by Ping. It must not depend on Node 01 (founder desktop), Node 02 (founder laptop), either machine being online, or a founder-operated always-on service.

## 2. Governing constraints

The following are non-negotiable:

1. **Independent operation:** Node 03 starts, stops, recovers, and performs its locally authorized work without Node 01 or Node 02 being online.
2. **Independent control:** Ping controls his host, operating system, local storage, runtime, model choice, updates, backups, and local shutdown.
3. **No founder remote control:** this assessment does not request or authorize remote shell, remote desktop, administrator access, credentials, private keys, or unrestricted filesystem access to Ping's environment.
4. **No central master:** Node 01 is not a mandatory coordinator, memory authority, gateway, or trust root.
5. **Local-first memory:** Ping's local memory and private records remain under Ping's control. No default synchronization or shared database exists.
6. **Explicit export only:** any future outbound data must be a minimized, named, purpose-limited export covered by an independently reviewed grant.
7. **Quarantine on receipt:** any future inbound package remains untrusted and quarantined until a separate admission design and approval exist.
8. **No trust activation:** no Genesis, Owner Signer, peer authentication, real keys, signatures, or trust state may be activated by this assessment.
9. **No production:** no production endpoint, live data, real memory, or user-facing service is included.
10. **Separate consent:** Ping's participation, local installation, and any later connection each require Ping's own informed and explicit agreement.

## 3. Evidence already available — narrow interpretation

An email from Ping dated 2026-12-27 reports a successful Windows retest of the bounded Planner workflow using the local model tag `qwen2.5-coder:7b-instruct-q4_K_M` and public-main commit `7b490684612b5277e24cd46426e58afab97a4956`.

Ping reports:
- plan-only returned `PLAN_READY`;
- the selected pair was `implementation/ario_planner.py` and `implementation/tests/test_planner_runtime.py`;
- Stage 1 planned and completed seven `read_text` actions;
- Stage 2 planned and completed two `read_text` actions, only after Stage 1 was `COMPLETED`;
- plan-only created no execution ledger;
- a separate read-only execution completed;
- his earlier extracted source folder was left unchanged, and he tested an updated source copy separately.

**What this evidence supports:** an operator-reported, machine-local retest of one bounded Planner read-only workflow on Ping's Windows environment and specified local model tag.

**What it does not support:** successful Ario node installation, durable independent node state, process isolation for a node service, storage ownership tests, secure update/rollback, peer authentication, transport, network reachability, data exchange, active-memory integration, or Node 03 readiness. The Planner retest is not a federation test.

## 4. Readiness dimensions and evidence requirements

All dimensions begin as `UNKNOWN / NOT_ASSESSED`. A claim must be supported by an inspectable artifact or a bounded test result; an email assertion alone does not establish a security property.

| Dimension | Required evidence before a later onboarding proposal | Current status |
|---|---|---|
| Operator consent and control | Ping explicitly chooses whether to participate and confirms that he retains full local control and shutdown authority | `UNKNOWN` |
| Host/runtime baseline | OS/runtime versions, install method, available resources, and a reproducible local launch procedure; no secrets or personal files required | `UNKNOWN` |
| Local Qwen boundary | Exact local model/backend configuration and evidence that Ario can use it without a founder-hosted inference endpoint | `PARTIAL` — Planner retest only |
| Independent lifecycle | Start/stop/restart while Node 01 and Node 02 are offline; no dependency on their IPs, credentials, machines, or services | `UNKNOWN` |
| Independent persistence | Node 03 state stored locally under Ping's control; restart/recovery test; no shared database or founder-controlled storage | `UNKNOWN` |
| Model replaceability | Replacing the local inference backend does not silently rewrite node identity, memory provenance, or historical records | `UNKNOWN` |
| Update and rollback | Reproducible update path, integrity checks, rollback procedure, and explicit separation between source update and local state migration | `UNKNOWN` |
| Backup and recovery | Ping-controlled backup/restore procedure, with clear treatment of private memory and encryption responsibility | `UNKNOWN` |
| Data minimization | Demonstrable default-deny export; preview of exact records/projections; named recipient, purpose, scope, expiry, and revocation semantics | `UNKNOWN` |
| Inbound quarantine | Synthetic-only package can be rejected or quarantined without active-memory, event-graph, ledger, or AEC import | `PARTIAL` — receiver adapter tested locally in the research branch, not on Ping's host |
| Provenance and epistemic status | Origin, transformation, receipt, and status preserved; no promotion from sender declaration to truth or authority | `PARTIAL` — contract/validator design only |
| Transport independence | A future channel can be initiated without Node 01/02 being publicly reachable; transport choice remains undecided | `UNKNOWN` |
| Security and recovery | Threat model for host compromise, malicious payloads, replay, resource exhaustion, clock skew, and operator error; safe stop and recovery evidence | `UNKNOWN` |
| Governance boundary | No remote operator gains unilateral control over Ping's local memory, compute, identity, or exit | `DESIGN_CONSTRAINT` — not runtime-tested |

## 5. Required staged gates

### Gate A — paper assessment only

Permitted now:
- review the architecture and exchange contract;
- identify missing evidence and unresolved design decisions;
- prepare a minimal evidence checklist for Ping to inspect voluntarily;
- compare the Planner retest against the narrow capability it actually exercised.

Not permitted:
- remote inspection of Ping's host;
- requesting credentials, keys, private memory, or personal files;
- installing or launching Node 03;
- establishing a VPN, tunnel, SSH session, listener, relay, or peer connection.

Exit condition: a written readiness gap analysis with all unknowns explicit. This document is the initial paper assessment, not proof that Gate A has been fully satisfied.

### Gate B — operator-controlled local readiness (future; separate approval required)

If Ping independently opts in, he may run a locally controlled, synthetic-only checklist and share only the outputs he chooses. The checklist should avoid private memory and secrets.

Possible checks:
- local Ario process can start and stop without Node 01/02;
- local Qwen endpoint is local to Ping's environment, not borrowed from founder infrastructure;
- local database and temporary directories remain local;
- restarting the host/process does not require founder services;
- source update and local state are separable;
- an offline synthetic quarantine test passes locally.

Gate B is not authorized by this document.

### Gate C — isolated synthetic transport design (future; separate approval required)

Only after Gate B review could a transport experiment be proposed. It must first have a separate threat model, protocol review, explicit operator consent, and narrowly bounded test plan.

Any first transport experiment must:
- use synthetic fixtures only;
- use a disposable test database;
- avoid active memory and production APIs;
- have an explicit maximum payload size and timeout;
- preserve receipt and provenance states;
- demonstrate rejection, replay/collision, interruption, and recovery behavior;
- have a safe stop and cleanup procedure.

No transport protocol is selected here. No direct HTTPS, VPN, SSH, or relay is preferred or authorized.

### Gate D — trust/authentication review (not authorized)

Peer authentication, signing, Genesis, Owner Signer, trust activation, and real-memory exchange are outside this readiness assessment. They require a distinct governance and security review, independent evidence, and explicit approval. Passing any earlier gate does not automatically unlock Gate D.

## 6. Decision matrix

| Question | Acceptance criterion | Current decision |
|---|---|---|
| Can Node 03 be assumed ready from Ping's Planner retest? | No; the evidence must match the capability claimed | `NO` |
| Can Node 03 rely on founder machines? | No; local lifecycle must work when both are offline | `NO` |
| Can Node 01 become the global master? | No; no mandatory master or unilateral memory authority | `NO` |
| Can Node 03 be installed now? | Requires separate explicit consent and completion of prior gates | `NOT_AUTHORIZED` |
| Can real data or memory be exchanged? | Requires a separate reviewed protocol and explicit approval | `NOT_AUTHORIZED` |
| Can trust or peer authentication be activated? | Requires a separate security/governance decision | `NOT_AUTHORIZED` |

## 7. Open questions — deliberately unresolved

- Which host and operating-system environment would Ping choose to operate Node 03?
- Which local Qwen model and inference runtime would Ping choose for the node service, distinct from the Planner retest?
- What local storage location, backup, retention, and recovery policy would Ping choose?
- What update cadence and rollback authority would Ping retain?
- Would a future exchange be outbound-only from Ping's environment, direct peer-to-peer, or relay-assisted? No option is selected.
- What exact data projection, if any, would Ping voluntarily choose to export?
- How should revocation affect future delivery while preserving already received historical receipts?
- What independent security review is required before any authentication mechanism is considered?

These are questions for a future, consent-based assessment. No answer is inferred from Ping's email or from the existing Node 01/02 tests.

## 8. Current status ledger

```text
NODE_03_READINESS = NOT_ASSESSED
PING_OPERATOR_CONSENT_FOR_ONBOARDING = NOT_REQUESTED / UNKNOWN
PLANNER_WINDOWS_RETEST = OPERATOR_REPORTED / NARROW_SCOPE
LOCAL_QWEN_NODE_RUNTIME = UNKNOWN
INDEPENDENT_LIFECYCLE = NOT_TESTED
INDEPENDENT_PERSISTENCE = NOT_TESTED
BACKUP_RECOVERY = NOT_TESTED
NODE_03_INSTALLATION = NOT_AUTHORIZED
REMOTE_ACCESS_TO_PING_HOST = NOT_REQUESTED / NOT_AUTHORIZED
NETWORK_TRANSPORT = NOT_SELECTED / NOT_AUTHORIZED
REAL_MEMORY_EXCHANGE = NOT_AUTHORIZED
PEER_AUTHENTICATION = NOT_IMPLEMENTED
TRUST_ACTIVATION = NOT_AUTHORIZED
PRODUCTION = NOT_AUTHORIZED
```

**Conclusion:** Ping's reported Windows Planner retest is a useful, bounded compatibility observation. It does not establish Node 03 readiness. The correct next artifact is a separate evidence-gap assessment, not an installation or connection. Node 03 remains outside the completed Node 01/02 synthetic experiment.
