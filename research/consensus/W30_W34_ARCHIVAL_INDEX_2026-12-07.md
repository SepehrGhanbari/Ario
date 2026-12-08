# W30–W34 historical evidence archive — 2026-12-07

**ARCHIVAL ONLY / RESEARCH_ONLY / NO RUNTIME INTEGRATION / NO TRUST ACTIVATION.**

Selective preservation from [PR #242](https://github.com/SepehrGhanbari/Ario/pull/242), exact source commit `33f193cdb68efdd7deff35b65db8c360378f87b5`, onto main baseline `72d3e796793010813fa78efbb7f6df61efb70f42`. This archive retains 24 W30–W34 artifacts and three direct dependencies (W20/W22 fixtures and W23 verifier), with original blob bytes and paths. No historical result or source code has been changed. This archival disposition does not lift historical NO_MERGE/HOLD on operational use, grant independent-review approval, or close the wider PR #242.

## What is retained

- W30: custom offline custodian capsule and verification tests (historical 60/60 per OS); not C2SP cosignatures, not independently verified operator custody. #284 is deferred, not resolved by archive publication.
- W31: original public synthetic preimage, pending calendar replies, detached proofs, parser and historical opt-in probe. Do not run the submission mode merely to reproduce archival evidence.
- W32: actual upgraded proof bytes and two-explorer header corroboration; no independent full-node validation.
- W33: five-header bounded linkage and retained raw explorer evidence, not full Bitcoin consensus.
- W34: latest pinned offline/read-only gate and test suite (historical 44/44 per OS; the original report describes earlier 40/40). Actual Bitcoin Core verification was not executed; #293 remains deferred. Do not install/sync a node or run network/RPC modes for archival validation.

All data is historical public synthetic research, not private memory or operational secrets. The existing Markovian witness work remains separate (#428, #171). No production code, workflow, signer, governance, or dependencies are changed. Historical reports may mention links or earlier source versions; those are preserved rather than silently rewritten. This selection is not a fresh test execution or a claim of complete independent review. Offline reproduction requires an isolated clone, cryptography and opentimestamps==0.5.0; Git blob reads preserve original fixture bytes.

## Exact source inventory (Git blob SHA-1)

| File | Blob |
|---|---|
| `W20_SYNTHETIC_LOG_CHECKPOINTS_AND_PROOFS_2026-11-17.json` | `13779afb7d953846424047bb16f0018b677131c8` |
| `W22_PUBLIC_SYNTHETIC_SIGNED_NOTES_2026-11-17.json` | `6aaf4b53e4f1e3e88556fcfbbbfddaef3445da8e` |
| `W30_KEEPER_CAPSULE_RESULTS_AND_REVIEW_GATES_2026-11-18.md` | `19ef5b94c6dba82dcd377a1515846ae2a2df4bb8` |
| `W31_EXTERNAL_OTS_PILOT_FA_AND_TECHNICAL_RESULTS_2026-11-19.md` | `f45f657a3b8d690fe9afdb1a3fa208932abec068` |
| `W31_OTS_OFFLINE_VALIDATED_DETACHED_PROOFS_2026-11-19.json` | `2b57c35b61535a84c7bcef067c454c61d8562f4a` |
| `W31_OTS_TWO_CALENDAR_PENDING_RECEIPTS_2026-11-19.json` | `1a0522095e45aed0a6828a76a1772d8b7fea8fb2` |
| `W31_PUBLIC_SYNTHETIC_TIMESTAMP_PREIMAGE_2026-11-19.json` | `138c8b056dd3387f31f5a0facedf43b0f221b742` |
| `W32_TWO_EXPLORER_HEADER_CORROBORATION_2026-11-19.json` | `dab717f48a9483a7909f70f86b174cadce0ca171` |
| `W32_TWO_READONLY_UPGRADED_OTS_RECEIPTS_2026-11-19.json` | `5d0a7edc1eb8c80cfc52a6d9f0ed9bc1c5fb9b1c` |
| `W32_UPGRADED_OTS_BITCOIN_HEADER_RESULTS_FA_2026-11-19.md` | `b3ae2cccb6092546af7ffe66123b70e0aec621d5` |
| `W33_FIVE_HEADER_BITCOIN_LINK_AND_CORE_GATE_RESULTS_FA_2026-11-19.md` | `2a05d877c26bf6e89b2aee2b2d46d1710231f620` |
| `W33_FIVE_HEADER_FINAL_PINNED_RETEST_EVIDENCE_2026-11-19.json` | `9c85e958b9d0242ce7edb8548f76694da4099d2c` |
| `W33_FIVE_HEADER_TWO_EXPLORER_READBACK_EVIDENCE_2026-11-19.json` | `40f3e4c1dbe74395b72d4b167bc249a7973e1a01` |
| `W34_BITCOIN_CORE_READONLY_GATE_AND_RESULTS_FA_2026-11-19.md` | `340d0cadbd2b0b04b25fac7ada26962535a7a99e` |
| `test_w30_offline_custodian_capsules.py` | `32d03095bf1a73d4ef4d4d8ddecdeb47c1e6a554` |
| `test_w32_public_bitcoin_header_corrob.py` | `91545990d59de64a1fd9a148ef7fb4a67cf6025b` |
| `test_w32_read_only_ots_upgrade.py` | `683193a3e5ecf13827e6a064f336d378df21397d` |
| `test_w33_five_header_chain_and_core_gate.py` | `b1190c5fef44ff8025e2fbac925adfabdf29958a` |
| `test_w34_local_bitcoin_core_receipt_gate.py` | `ce00790c7b121b58f2d2ffed39697b1e08cd76de` |
| `w23_checkpoint_gossip.py` | `653b01a44f15e14ee877d295f30d16d52e481394` |
| `w30_offline_custodian_capsules.py` | `a81bbd9d69e84cbd1989cb0e5ddd5405da7ed05b` |
| `w31_public_ots_calendar_probe.py` | `243a93ccccabc76970d448b896bcb4c59bac18a2` |
| `w31_verify_ots_pending_receipts.py` | `9f7b345f552500886ad93bde0dda74105cc81995` |
| `w32_public_bitcoin_header_corrob.py` | `4d3ec3c41431b54b3dfd5167ef47ac43a3bd90a1` |
| `w32_read_only_ots_upgrade.py` | `bf7d2ba02a3e072e5934402000d2dd7faf8fe1d3` |
| `w33_five_header_chain_and_core_gate.py` | `ed149aed45e552077a6e0ed5cf24c3f6e6642a37` |
| `w34_local_bitcoin_core_receipt_gate.py` | `2fd30ff67d226502776115ae179bfdd598d6edde` |
