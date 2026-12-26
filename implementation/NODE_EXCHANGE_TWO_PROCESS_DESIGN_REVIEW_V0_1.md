# Node 01 / Node 02 Two-Process Experiment — Design Review v0.1

**Date:** 2026-12-27  
**Reviewed plan:** [Two-Process Synthetic Experiment Plan v0.1](./NODE_EXCHANGE_TWO_PROCESS_EXPERIMENT_PLAN_V0_1.md)  
**Status:** `RESEARCH_ONLY / DESIGN_REVIEW_COMPLETE / ACCEPT_WITH_CONDITIONS / TEST_ONLY_IMPLEMENTATION_MAY_PROCEED / NO_NETWORK / NO_TRUST_ACTIVATION / NODE_03_EXCLUDED`

## Review question

Can the proposed same-host anonymous-pipe experiment safely test a bounded synthetic handoff between two independently launched operating-system processes without implying a network connection, authenticated peer, real memory exchange, or active-memory admission?

## Verdict

**ACCEPT WITH CONDITIONS.** The design is narrow enough to proceed to a test-only implementation after its process lifecycle, output handling, and temporary-path confinement requirements are made explicit. Those refinements are incorporated into the plan.

## Required design refinements

1. **Pipe ownership and launch order:** the parent creates one pipe with `os.pipe()`, launches the receiver first with the read descriptor as stdin, then launches the sender with the write descriptor as stdout. The parent closes its own copies immediately. The parent does not relay bytes.
2. **Deadlock control:** sender and receiver diagnostics are redirected to temporary files or drained concurrently. The receiver writes one bounded structured result. The harness must not call `wait()` while a child can block on an unread output pipe.
3. **Process lifecycle:** the harness asserts distinct PIDs, applies one overall deadline, terminates both children on timeout, escalates to kill after a grace period, reaps both, and closes every descriptor/resource in a `finally` path.
4. **Interpreter isolation:** launch the absolute Python interpreter with isolated mode; the helper adds only the known implementation directory needed for imports. Do not inherit `PYTHONPATH`, `PYTHONHOME`, or user site configuration.
5. **Temporary database confinement:** use a path relative to the pytest-created temporary root; reject absolute/traversal paths and symlinked components, then resolve and verify containment before invoking the existing adapter.
6. **Replay evidence:** duplicate and collision deliveries use separate receiver processes while retaining the designated receiver-local database. This distinguishes durable persistence across process restart from in-memory state.
7. **Node 03 separation:** the wrong-recipient test uses a neutral test-only label, not `NODE_03_PING`. No Ping environment or instance is represented in the experiment.
8. **Outer-frame rejection:** malformed/truncated/oversized frame failures are rejected before the quarantine adapter. They must not create quarantine rows. Since the adapter is not called, no adapter receipt is expected for a framing failure.

## Technical consistency checks

- Four-byte big-endian frame length with a 48 KiB body cap is sufficient for two base64-encoded inputs each capped at 16 KiB, including the small JSON wrapper.
- Exact inner bytes survive base64 transport and are passed unchanged to the quarantine adapter.
- Existing quarantine states remain unchanged: accepted records are `QUARANTINED_UNTRUSTED`, `NOT_ADMITTED`, `NOT_RETRIEVED`, and `NOT_USED`; source/grant authentication remains `UNKNOWN`; truth authority remains `NONE`.
- Existing adapter path checks are not a complete temp-root sandbox. The new helper performs its own root-confinement check for this test, while explicitly avoiding claims of security against same-account malicious processes or filesystem races.

## CI snapshot reviewed

Head: `84731cad5895de7b8ad93c3e4cff21b39b6b529b`

- M0 regression: success.
- Python 3.14 differential: success.
- Windows differential advisory: failure (the workflow's informational Windows job); overall Implementation Regression workflow: failure.
- Ario Repo Self Audit Research: success.
- Published TXT Restore Security: success.

This snapshot does not contain a two-process worker. Therefore it cannot be described as a process-pair test result.

## Authorization boundary

This review authorizes only:
- one test-only worker/helper;
- one pytest subprocess suite;
- minimal README and test-plan updates.

It does not authorize network transport, listening ports, cross-machine exchange, two independent Ario installations, peer authentication, real keys or signatures, real data, active-memory import, trust activation, production deployment, or Node 03/Ping onboarding.

```text
DESIGN_REVIEW = COMPLETE
VERDICT = ACCEPT_WITH_CONDITIONS
TEST_ONLY_IMPLEMENTATION = MAY_PROCEED
NETWORK = NOT_AUTHORIZED
TRUST = NOT_ACTIVATED
REAL_MEMORY = OUT_OF_SCOPE
NODE_03 = OUT_OF_SCOPE
```
