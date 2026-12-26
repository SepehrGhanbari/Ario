# Node 01 / Node 02 Two-Process Synthetic Experiment Plan v0.1

**Date:** 2026-12-26

**Status:** `RESEARCH_ONLY / TEST_ONLY_IMPLEMENTATION_ADDED / CI_PENDING / SYNTHETIC_ONLY / SAME_HOST_ONLY / LOCAL_ANONYMOUS_PIPE / NO_NETWORK / NO_PEER_AUTHENTICATION / NO_REAL_KEYS / NO_SIGNING / NO_TRUST_ACTIVATION / NO_ACTIVE_MEMORY_IMPORT / NO_PRODUCTION`

## 1. Purpose

This plan defines the next test boundary after the existing in-memory Node 01 / Node 02 handoff suite.

The experiment is intended to answer one narrow question:

> Can two separately launched operating-system processes pass one bounded, entirely synthetic exchange package across a process boundary, while the receiving process validates and writes it only to its own local quarantine database?

The experiment is a **same-host process-isolation test**, not a test of two independent Ario installations, two machines, a live node service, or a network protocol.

The proposed transport is one parent-created **anonymous operating-system pipe**: the sender process writes one framed package to standard output, which is connected directly to the receiver process's standard input. The test harness does not read, rewrite, or relay the package bytes. This is real local inter-process communication (IPC), but it is not TCP/UDP, a network connection, or a remote peer session.

## 2. Scope and non-goals

### Included

- Two distinct child processes with distinct process IDs and address spaces.
- A test-only sender worker that creates a deterministic synthetic envelope and exact-record grant.
- A test-only receiver worker that reads one bounded frame and calls the existing `store_offline_exchange()` API.
- A separate receiver-local SQLite quarantine database under the test's temporary directory.
- Both logical directions, executed as separate one-way process pairs:
  - `NODE_01_DESKTOP → NODE_02_LAPTOP`
  - `NODE_02_LAPTOP → NODE_01_DESKTOP`
- Process exit checks, bounded execution time, malformed-frame handling, durable duplicate checks, and explicit quarantine-state assertions.

### Explicitly excluded

- Node 03 / Ping onboarding or any Ping-operated environment.
- Two independent Ario installations or separate physical/virtual machines.
- TCP, UDP, HTTP(S), WebSocket, VPN, SSH, relay, peer discovery, listeners, ports, shared folders, or network services.
- Live Ario daemons, model runtimes, Ollama/Qwen processes, production CLI modes, or integration with the active memory stack.
- Real user memories, personal data, production records, real credentials, real keys, signatures, certificates, or authenticated identities.
- Active-memory, event-graph, ledger, AEC, or global/shared-database writes.
- Trust activation, authorization upgrades, admission, retrieval, causal use, or production deployment.

The child processes run under the same host operating-system account. The pipe is not a security sandbox and does not establish isolation from a malicious process running with the same permissions.

## 3. Proposed process topology

For each direction, the test harness starts one sender and one receiver:

```text
pytest parent (orchestrator only)
   |
   | starts sender process
   | starts receiver process
   |
   +-- sender worker (PID A)
   |      stdout
   |        |
   |        | anonymous OS pipe; direct file-descriptor/handle connection
   |        v
   +-- receiver worker (PID B)
          stdin
          |
          +-- strict frame reader
          +-- existing offline validator via quarantine adapter
          +-- receiver-owned temporary SQLite database
          +-- one bounded JSON result on stdout
```

Required process assertions:

- The operating system reports distinct sender and receiver PIDs.
- The sender and receiver are independently launched Python processes, not two functions or threads in one interpreter.
- The sender does not receive the receiver database path.
- The receiver does not open, mount, or share the sender's local state.
- The parent orchestrates process creation and collects exit/result metadata; it does not act as a byte relay.
- The sender's standard output is reserved exclusively for the framed package. Diagnostics, if any, go to standard error redirected to a temporary diagnostic file (not a pipe that could fill and deadlock the sender).
- The receiver's standard output is reserved exclusively for one bounded structured result; receiver stdout and both workers' stderr are redirected to temporary files or otherwise drained concurrently. The parent reads only a bounded result size and a bounded diagnostic tail after process exit.

The same worker source may be used for both roles, but each role must run in its own process. The workers belong under test helpers, not under Ario's production runtime or public node-service interface.

## 4. Bounded frame format

The pipe carries exactly one frame per process pair.

### Outer framing

1. A four-byte unsigned big-endian integer declares the number of bytes in the frame body.
2. The body is UTF-8 JSON, encoded deterministically.
3. The receiver reads exactly the declared number of bytes.
4. The receiver then requires end-of-file. A second frame or trailing byte is rejected.

### Frame body

The only permitted fields are:

```json
{
  "frame_version": "ario.synthetic-process-frame/0.1",
  "message_b64": "<base64 of the exact envelope bytes>",
  "grant_b64": "<base64 of the exact grant bytes>"
}
```

The base64 values preserve the original envelope and grant bytes. The receiver must decode them strictly and pass those exact decoded byte strings to `store_offline_exchange()`; it must not reconstruct or normalize the inner JSON before validation.

### Initial bounds

- Maximum envelope bytes: 16,384, matching `MAX_ENVELOPE_BYTES` in the existing validator.
- Maximum grant bytes: 16,384, matching `MAX_GRANT_BYTES`.
- Maximum outer frame body: 49,152 bytes (48 KiB).
- Exactly one frame per invocation.
- No unknown frame fields, duplicate JSON keys, invalid UTF-8, invalid base64, truncated length prefix, truncated body, over-limit body, or trailing bytes.

These limits are framing safeguards for the proposed test harness. They do not replace the validator's existing inner-envelope and grant checks.

## 5. Sender worker

The sender worker must:

1. Accept only the test's explicit logical origin/destination labels and a deterministic fixture selector.
2. Construct a single `SYNTHETIC_TEST` record and a grant limited to that exact record ID and destination.
3. Keep authentication declarations at `NOT_AUTHENTICATED / NONE`.
4. Serialize the envelope and grant once, preserving the exact bytes.
5. Emit one length-prefixed frame to standard output and then exit.
6. Never read from the receiver database, active memory, environment secrets, or user files.
7. Never create keys, signatures, credentials, or network clients.

The sender's process ID is captured by the parent harness from the process handle. It is test metadata only; it must not be inserted into the envelope as proof of node identity.

## 6. Receiver worker

The receiver worker must:

1. Accept one declared receiver label, one test-owned database path, and a fixed test validation time.
2. Read one frame using bounded reads; reject malformed or trailing data before calling the quarantine adapter.
3. Strictly decode the outer frame and recover the exact message/grant byte strings.
4. Call only the existing `store_offline_exchange()` adapter with those bytes.
5. Write one structured result to standard output and exit.
6. Write accepted packages only to the receiver's own temporary SQLite quarantine.
7. Preserve the existing state boundary:
   - `storage_status = QUARANTINED_UNTRUSTED` only for a locally stored accepted fixture;
   - `admission_status = NOT_ADMITTED`;
   - `retrieval_status = NOT_RETRIEVED`;
   - `causal_use_status = NOT_USED`;
   - `source_authentication = UNKNOWN`;
   - `grant_authentication = UNKNOWN`;
   - `truth_authority = NONE`.

A process-pipe handoff must not rewrite the validator's own receipt to imply authenticated or network transport. The existing validator receipt may continue to say `NOT_APPLICABLE_OFFLINE`; the harness separately records `LOCAL_ANONYMOUS_PIPE_TEST_ONLY` as its test transport label.

## 7. Orchestration and lifecycle

The parent test harness should create one anonymous pipe with `os.pipe()` and launch the receiver **first**, passing the read descriptor as its standard input. The parent closes its read-descriptor copy immediately after the receiver starts. It then launches the sender with the write descriptor as standard output and closes the parent's write-descriptor copy immediately after launch. The sender and receiver therefore have distinct `Popen` process handles/PIDs, and the receiver is already waiting on the pipe when the sender starts. The parent never reads, transforms, or forwards package bytes.

The harness must:

- create a parent-owned `os.pipe()` and launch the receiver first, then the sender; close each parent-side descriptor as soon as it has been duplicated into the relevant child's standard stream;
- assert the receiver is still alive and blocked awaiting input before launching the sender, then assert sender and receiver PIDs differ;
- redirect sender/receiver diagnostics away from undrained pipes; the receiver emits exactly one bounded JSON result;
- use a fresh temporary root for each test;
- create separate Node 01 and Node 02 state directories;
- keep the receiver database path inside the test-owned temporary root;
- avoid inheriting unnecessary environment variables; launch the absolute interpreter path in isolated mode (`-I`) and have the test-only helper explicitly add only the repository's `implementation/` directory to its import path; preserve only host-required process variables such as `SystemRoot`/`TEMP` on Windows;
- use an explicit working directory and absolute worker path; pass the receiver a path relative to the pytest-owned temporary root, reject absolute paths and `..` components, resolve and check containment, and reject any symlink component before calling the quarantine adapter;
- apply a bounded process timeout;
- collect both exit codes and bounded diagnostics;
- terminate both child processes on timeout or test failure, wait for a short grace period, then kill any survivor and reap both process handles;
- close all pipe descriptors and temporary files in `finally` cleanup;
- assert neither child remains alive after test completion. The workers must not spawn child processes.

The test must not create a long-running daemon, listener, background service, scheduled task, or persistent process.

## 8. Test matrix

| Case | Process flow | Expected outcome |
|---|---|---|
| P01 | Node 01 sender → Node 02 receiver | One synthetic fixture is quarantined only in Node 02's database |
| P02 | Node 02 sender → Node 01 receiver | Symmetric success; only Node 01's database receives the fixture |
| P03 | Node 01 sender → receiver declaring a deliberately unrelated test-only label (not Node 03) | Rejected; no quarantine record |
| P04 | Sender supplies a record outside the exact-record grant | Rejected; no quarantine record |
| P05 | Same package sent to a fresh receiver process using the same receiver DB | Second delivery is `DUPLICATE`; no second quarantine row |
| P06 | Same message ID, changed envelope digest, new receiver process | `HOLD_MESSAGE_ID_COLLISION`; no overwrite |
| P07 | Truncated prefix or truncated frame body | Frame rejected before quarantine; no record bytes stored |
| P08 | Oversized frame, invalid base64, duplicate frame key, or trailing bytes | Frame rejected before quarantine |
| P09 | Sender exits before emitting a complete frame | Receiver exits cleanly with a bounded frame error; no quarantine record |
| P10 | Sender/receiver timeout or non-zero exit | Harness fails the test, terminates/reaps both processes, and reports the failure without treating it as a successful receipt |

P05 and P06 must launch a new receiver process for the repeat delivery. Reusing the same receiver process would not prove replay state survives process restart.

For P05/P06, the receiver database itself remains the same receiver-local test database across process launches. No database is shared between Node 01 and Node 02.

## 9. Acceptance criteria

The process-boundary experiment may be reported as **passed for this test harness** only if all of the following are evidenced:

1. Sender and receiver have different operating-system PIDs.
2. Both directions complete using separate process pairs.
3. The receiver obtains the original envelope and grant bytes without parent-side mutation.
4. Only the designated receiver-local database contains the accepted package.
5. Wrong-recipient and out-of-scope fixtures are not stored.
6. Duplicate and message-ID collision behavior survives receiver process restart.
7. Malformed, truncated, oversized, or trailing frames do not produce a quarantine record.
8. All worker processes exit and are reaped within the configured timeout.
9. Receipt-chain verification succeeds for each database that received a decision.
10. All accepted packages remain `NOT_ADMITTED / NOT_RETRIEVED / NOT_USED`, with authentication `UNKNOWN` and truth authority `NONE`.
11. The existing in-memory test suite remains unchanged and passes alongside the new process tests.
12. Repository CI is inspected for the exact commit under test; earlier CI results are not silently re-labelled as current-head results.

A pass establishes only that the tested same-host worker processes transferred synthetic fixture bytes through an anonymous pipe and the receiver applied the existing local quarantine behavior.

## 10. Stop conditions

The implementation or experiment must stop and fail closed if:

- any input is not marked `SYNTHETIC_TEST`;
- a frame exceeds its bound, is incomplete, has trailing data, or contains unexpected fields;
- a receiver path resolves outside the test-owned temporary root;
- the wrong receiver or an out-of-scope record is accepted;
- a quarantine database contains unexpected tables or an active-memory/ledger/AEC write is attempted;
- authentication, trust, admission, retrieval, or causal-use fields are promoted;
- a worker hangs, exits unexpectedly, or cannot be reaped;
- any network transport or externally reachable listener appears in the implementation.

No failed test may be converted into an accepted fixture by relaxing the validator or weakening a negative assertion.

## 11. Implementation boundary and review gate

The design review is complete with verdict `ACCEPT_WITH_CONDITIONS`. The bounded test-only implementation has now been added to this research branch:

- `implementation/tests/helpers/node_exchange_process_worker.py` — one test-only sender/receiver worker; it does not run as a daemon or production node service.
- `implementation/tests/test_node_exchange_two_process.py` — a pytest subprocess suite for both directions, wrong recipient, exact-record scope, durable duplicate/collision after receiver restart, malformed frames, path traversal, and timeout cleanup.
- `implementation/tests/helpers/__init__.py` — test-helper package marker.
- `implementation/README.md` — links the plan, review record, worker, and test command.

The implementation uses a parent-created anonymous pipe, starts the receiver first, and then starts the sender. The parent closes its own pipe descriptors and never relays bytes. The receiver validates the bounded frame before invoking the existing quarantine adapter. The helper runs only from the tests and uses a temporary-root-relative database path.

**CI status for the current implementation commit is pending/being evaluated. No local execution result is claimed here.** A passing CI run will establish only this same-host synthetic process test harness.

No production API, daemon, reusable node service, network code, authentication scheme, key, signature, active-memory adapter, or Node 03 support has been added.

The PR must remain Draft and unmerged. After current-head CI and code review, the process-test result must be evaluated as a separate gate before any broader transport design is considered.

## 12. Explicit limitations

```text
TWO_PROCESS_TEST ≠ TWO_ARIO_INSTALLATIONS
SAME_HOST_IPC ≠ CROSS_MACHINE_TRANSPORT
ANONYMOUS_PIPE ≠ NETWORK_SESSION
PROCESS_SEPARATION ≠ SECURITY_SANDBOX
DECLARED_NODE_LABEL ≠ AUTHENTICATED_PEER
VALIDATED_FIXTURE ≠ TRUSTED_MEMORY
QUARANTINED_UNTRUSTED ≠ ADMITTED
ADMITTED ≠ RETRIEVED ≠ CAUSALLY_USED
NODE_01/NODE_02 TEST ≠ NODE_03 ONBOARDING
```

The test cannot establish host-level independence, network confidentiality, availability, peer authentication, operator identity, cryptographic authorization, malicious-peer resistance, semantic truth, evidential independence, or production readiness.

**Node 03 / Ping is explicitly outside this experiment and may enter the roadmap only after a separate assessment of this process-boundary stage.**


## 13. Pre-implementation design review

**Review date:** 2026-12-27  
**Verdict:** `ACCEPT_WITH_CONDITIONS / TEST_ONLY_IMPLEMENTATION_MAY_PROCEED`

The proposed experiment is suitable for the next bounded test stage after the following refinements, now incorporated into this plan:

1. Create the anonymous pipe explicitly with `os.pipe()`, launch the receiver first, then the sender. Close the parent's duplicate descriptors immediately. This makes the topology and EOF ownership explicit and avoids relying on a sender-first process-launch race.
2. Redirect diagnostics to temporary files or drain them concurrently. Never wait on a child while leaving a potentially full stderr pipe unread.
3. Give the receiver exactly one bounded result channel; validate the result length and schema before using it in assertions.
4. Use isolated Python worker launches and an allowlisted host environment. The helper must add only the repository's `implementation/` directory to its own import path.
5. Pass a database path relative to the pytest-owned temporary root. Reject absolute paths, traversal components, resolved paths outside the root, and symlinked path components before invoking the existing quarantine adapter.
6. On timeout, terminate both workers, wait for a bounded grace period, kill any survivor, reap both process handles, and close all pipe/file resources in `finally`.
7. The negative wrong-recipient case must use an unrelated test-only label. It must not use `NODE_03_PING` or simulate any Ping onboarding.
8. Frame parse failures occur before the quarantine adapter is called. Such failures must not create a quarantine record; they may return a test-worker error result, but they do not create a durable quarantine receipt because the adapter was not invoked.

### Review observations and limits

- The four-byte length prefix and 48 KiB maximum frame body are internally consistent with the validator's 16 KiB envelope and grant bounds after base64 expansion.
- The exact-byte base64 frame preserves the inner JSON bytes; the receiver must pass decoded bytes directly to `store_offline_exchange()`.
- Durable duplicate and collision cases correctly require a new receiver process for each delivery while reusing only the same designated receiver-local SQLite database.
- The existing adapter's path guard rejects a symlink database and immediate parent, but does not itself enforce confinement to a test root. The new test helper must enforce that confinement before calling it. This is test-harness hygiene, not a production security boundary or a complete defense against same-account races.
- Same-host process separation and an anonymous pipe do not provide a sandbox, authenticated identity, cross-machine independence, confidentiality against the same OS account, or network reliability.
- The existing negative cases and the new worker are restricted to disposable synthetic fixtures. No Node 03, real memory, credentials, active-memory import, signing, trust activation, or production API is in scope.

### CI context at review time

On head `84731cad5895de7b8ad93c3e4cff21b39b6b529b`, the repository workflow `Implementation Regression` completed with M0 and Python 3.14 jobs successful; the Windows differential advisory job failed. The advisory failure does not change the design verdict, but the regression result must remain explicitly non-green overall. The self-audit and Published TXT Restore Security workflows completed successfully. These runs validate the repository at that head; they do not execute a two-process test, because no process worker exists yet.

The design review authorizes only the test-only helper and subprocess suite described in this document. It does not authorize any network transport, external node, authentication, active-memory admission, or Node 03 onboarding.
