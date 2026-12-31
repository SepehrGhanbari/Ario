# Node 01 / Node 02 Synthetic Handoff Simulation v0.1

**Status:** \`RESEARCH_ONLY / TEST_HARNESS_ONLY / SYNTHETIC_FIXTURES_ONLY / IN_MEMORY_HANDOFF / RECEIVER_LOCAL_QUARANTINE / NO_NETWORK / NO_PEER_AUTHENTICATION / NO_ACTIVE_MEMORY_IMPORT / NO_TRUST_ACTIVATION / NO_PRODUCTION\`

## Purpose

This test slice checks whether the v0.1 envelope and local quarantine adapter can carry one synthetic record from a logical Node 01 origin to a logical Node 02 receiver, and symmetrically from Node 02 to Node 01.

It is an integration test of the serializer/validator/quarantine boundary. It is **not** a connection between two running Ario installations.

## What the tests actually do

The test fixture constructs a synthetic envelope and its exact-record grant as UTF-8 JSON bytes. The bytes are passed directly in-process to the receiver-side \`store_offline_exchange()\` API. The receiver writes the accepted package and durable receipt to its own file-backed SQLite database.

No actual sender service, sender outbox, receiver daemon, TCP/UDP socket, HTTP client/server, VPN, SSH, relay, shared folder, or network listener is used.

The seven tests cover:

1. Node 01 Desktop → Node 02 Laptop: accepted synthetic fixture is stored only in the receiver's local quarantine.
2. Node 02 Laptop → Node 01 Desktop: the same boundary works in the reverse direction.
3. Wrong receiver: an unrelated synthetic receiver label cannot receive a grant addressed to Node 02. Node 03 / Ping is not instantiated or used as a test participant.
4. Exact-record scope: a grant for one fixture cannot authorize a second record ID.
5. Local-state separation: no shared global database or active-memory/ledger table is introduced.
6. Durable duplicate: a repeated delivery becomes \`DUPLICATE\` and does not create another quarantine row.
7. Epistemic/transport boundary: source and grant authentication remain \`UNKNOWN\`, truth authority remains \`NONE\`, and the package remains \`NOT_ADMITTED / NOT_RETRIEVED / NOT_USED\`.

## Reproduce

From the \`implementation/\` directory:

\`\`\`powershell
python -m pytest -q tests/test_node_exchange_validator.py tests/test_node_exchange_quarantine.py tests/test_node_exchange_node_pair_simulation.py
\`\`\`

The repository regression workflow also collects the complete \`implementation/tests\` directory.

## What this establishes

A passing suite establishes only that these particular synthetic fixture bytes passed the tested local validation and quarantine sequence. It provides evidence for:

- exact destination and record-scope enforcement in the tested path;
- receiver-local persistence;
- duplicate handling in the receiver's local database;
- no automatic admission to active memory;
- symmetric handling of the two logical node labels.

It does not establish:

- two independently running Ario processes;
- a real sender export implementation or durable sender outbox;
- transport reliability, confidentiality, or availability;
- operator, node, or grant authentication;
- key custody, signatures, or replay protection against a hostile peer;
- semantic truth or evidential independence;
- any production deployment.

## Next gate

After the latest CI run and test review, a separate transport design may be considered. It must begin with a disposable synthetic fixture and separately approve endpoint exposure, mutual authentication, operator consent, confidentiality, key lifecycle, replay handling, and failure recovery. Passing this in-memory simulation does not authorize a network connection or real-memory exchange.

**Invariant:** \`SIMULATED_HANDOFF ≠ NETWORK_TRANSPORT ≠ AUTHENTICATED_PEER ≠ ADMITTED_MEMORY\`.
