# Synthetic decision, permission and destination receipt

Base main `134f6cdffe621f432cafb1c83c8737532e3013f5`. The integration adds one offline effect type, an existing SQLite view row. Unit fixtures generate all keys and policy inputs locally. The entry points are prepare, execute and recover in decision_execution.py.

| Stage | Input and owner | Durable output / failure |
|---|---|---|
| Choice | A15 v0.5 validates bounded bytes, recomputes policy and checks the caller claim. | The broker persists its own decision and compares its retained floor. #382 can independently read the SQLite snapshot and recompute the chain. An inert choice is insufficient for execution. |
| Conditions | R10 validates the two pinned R08 fixture observations and local DB/floor. R9C compares the destination and witness heads. | Decision commits to the precise raw request, broker event, R10 sequence/hash and R9C epoch/hash. First provisioning is explicit. |
| Permit | Separate test issuer signs the domain-separated commitment with an ephemeral Ed25519 key. The harness supplies the verifier key outside the request. | A missing/mismatched authorization fails before dispatch. Role separation is logical; both are controlled by the test. |
| Effect | Coordinator rechecks choice and R10, then sends original epoch/hash, operation identity, fixed scope and commitment to R9C. | The destination transaction serializes CAS, deduplication, effect and receipt. Only epoch changes are checked atomically with the effect. R10 and the broker do not share that transaction. |
| Witness | Separate local process verifies the R9C receipt and its predecessor. | Destination proof plus witness index. Both services share the synthetic receipt MAC secret and the administrator. |
| Recovery | Authenticated destination lookup by operation ID, then check exact decision binding and submit proof to witness. | A lost ACK leaves the effect unknown until lookup. Recovery never sends DEST_APPLY. Missing intermediate checkpoints and older receipts behind a newer witness can remain unresolved. |

**Reproduced integration failure.** On the original #236 Gate and coordinator, using disposable databases, a decision at epoch 1 followed by an advance to 2 and ordinary apply returned SIMULATED_EFFECT_CHECKPOINTED_NOT_INDEPENDENT with a stored effect receipt at epoch 2. That API samples the current epoch. The adapter passes the decision's original epoch to the existing CAS. The regression checks for denial and zero destination rows. The historical API remains intact for callers choosing the current epoch.

**Expected negative.** Restoring only the destination disagrees with the surviving witness. Restoring both to a consistent earlier point loses knowledge of a previously committed row. With the earlier permit still valid, the chain can apply it again. The test counts the first execution before restore and verifies the second afterwards. There is no independent custody, global exactly-once effect, remote origin authentication or production authority. A15's journal checkpoint is distinct from the authenticated readback of a committed synthetic destination row.

## Reproduce

From implementation run `python -m pytest -q tests/test_decision_execution_posix.py tests/test_a15_custodian_broker_v0_5.py tests/test_a15_r22_readonly_adapter_v1.py tests/test_r10_durable_monitor.py`. The Linux bridge launches two real local Unix-socket services, runs the integrated scenarios and the original R9C regressions. Requires the repository research test dependencies. Node permits the frozen-policy differential check.

## Historical branches and disposition

Source refs below are immutable. Reuse is selective. Preserve the predecessor-specific measurements at their original refs when retiring the old PRs after integration. The temporal-nonce branch and principal-isolation probes have distinct contracts, so their archival disposition does not certify equivalent runtime enforcement.

### #212

R9-A local atomic fence, separate checkpoint and out-of-band epoch/joint-restore negatives. Retain the baseline; use destination CAS in the chain. [Source](https://github.com/SepehrGhanbari/Ario/tree/09ac7d3274a9602a90e0ab418d15bb35776effa7) · [PR and execution records](https://github.com/SepehrGhanbari/Ario/pull/212)

Reported comparison base `2e7f83c6c7518012bed7fedfb12103ce9b7222ea`.

| Changed path | Blob | Disposition |
|---|---|---|
| `experiments/r9-atomic-fence-2026-11-15/R9A_EXECUTION_RECORD_2026-11-15.md` | `0e31cdec203e889bd27e64a26d84c334993d6e60` | Pinned at source |
| `experiments/r9-atomic-fence-2026-11-15/README.md` | `3ffcccc3f10e42163d9b02c312421181fd567897` | Pinned at source |
| `experiments/r9-atomic-fence-2026-11-15/r9a_atomic_fence.py` | `b4eb83e756f9261aff1b78ed14b165d7ba24bda7` | Pinned at source |
| `experiments/r9-atomic-fence-2026-11-15/test_r9a_atomic_fence.py` | `a55d410a652e6d98ebf967ce18ab37a05f778a54` | Pinned at source |

### #213

R9-B observer-side reservation moves the boundary but leaves a cooperating sink and uncertainty. Archive the distinct reservation results. [Source](https://github.com/SepehrGhanbari/Ario/tree/0ba62eb044bacf071d0f87be1a6fe316997c9db1) · [PR and execution records](https://github.com/SepehrGhanbari/Ario/pull/213)

Reported comparison base `2e7f83c6c7518012bed7fedfb12103ce9b7222ea`.

| Changed path | Blob | Disposition |
|---|---|---|
| `experiments/r9b-observer-fence-2026-11-15/R9B_EXECUTION_RECORD_2026-11-15.md` | `0f1b098e83ea24eb54ff6c7b6b2022b6b41c9d1f` | Pinned at source |
| `experiments/r9b-observer-fence-2026-11-15/README.md` | `a1b2991d15b605b2d481fc14a157894ab5c6b38e` | Pinned at source |
| `experiments/r9b-observer-fence-2026-11-15/r9b_fenced_sink.py` | `da3b481678ad5570b727c5b13ccbf98cb72a3a8a` | Pinned at source |
| `experiments/r9b-observer-fence-2026-11-15/test_r9b_fenced_sink.py` | `096e6d94f4bf548a2fddb0db2a1e81ceb7a73f58` | Pinned at source |

### #236

R9-C conditional destination, two services, SQLite CAS, event proofs and recovery. Reuse the original four files and bounded local transport. [Source](https://github.com/SepehrGhanbari/Ario/tree/709ed2eace327eee20196118ab6bda2687c7f60e) · [PR and execution records](https://github.com/SepehrGhanbari/Ario/pull/236)

Reported comparison base `2e7f83c6c7518012bed7fedfb12103ce9b7222ea`.

| Changed path | Blob | Disposition |
|---|---|---|
| `experiments/r9c-conditional-destination-2026-11-15/R9C_EXECUTION_RECORD_2026-11-15.md` | `0890a8b7d05c6aec76a8e53a349c181a7bb3fe43` | Retained byte-for-byte |
| `experiments/r9c-conditional-destination-2026-11-15/README.md` | `0a4736f2f321d0724dfaeefb0e850f81e702f6d1` | Retained byte-for-byte |
| `experiments/r9c-conditional-destination-2026-11-15/r9c_conditional_destination.py` | `8cfaa04e948c12fbc7a7c0d64d219d4a2146ab7f` | Retained byte-for-byte |
| `experiments/r9c-conditional-destination-2026-11-15/test_r9c_conditional_destination.py` | `dea48d90e5cf6c043011d6dadae5281096c192ae` | Retained byte-for-byte |

### #304

R10 restarts, retained fixture floor, gap, outage and interrupted-write diagnostics. Reuse the monitor and original suite. The memory handoff stays at source. [Source](https://github.com/SepehrGhanbari/Ario/tree/fae07e8e3453d946a2e7928d2e67de0e8663cdd5) · [PR and execution records](https://github.com/SepehrGhanbari/Ario/pull/304)

Reported comparison base `4ffc649af47270fc6ff87d5c8216b17162ce325c`.

| Changed path | Blob | Disposition |
|---|---|---|
| `implementation/research/r10_durable_monitor/MEMORY_WORKSTREAM_REVIEW_FA.md` | `f80c738e6681bfe02361ea899db37e23805ad022` | Pinned at source |
| `implementation/research/r10_durable_monitor/README_FA.md` | `912ba12fa908a1fb0f2e7ebc6fadca87a019456c` | Retained byte-for-byte |
| `implementation/research/r10_durable_monitor/monitor.py` | `61e649ec0bb6adfa3c0dc2a95bbf8675edd69dec` | Retained byte-for-byte |
| `implementation/tests/test_r10_durable_monitor.py` | `972e8a513119cbfee44df0424a2689699bf5251e` | Retained byte-for-byte |

### #328

A15 v0.1 choice and frozen G0/G1 evidence. Reuse frozen choice JS for differential tests. Archive GUI evidence, text allocation limits and prompt records. [Source](https://github.com/SepehrGhanbari/Ario/tree/f7798cf116869fddbb8aaa069b7666293a5a8202) · [PR and execution records](https://github.com/SepehrGhanbari/Ario/pull/328)

Reported comparison base `9dd4dda2784fe90e8dda0bb5142ea81167a64869`.

| Changed path | Blob | Disposition |
|---|---|---|
| `.github/workflows/a15-research-evidence.yml` | `616fb10131f62f7703443eae214a13306d5de872` | Pinned at source |
| `ENGINEERING_LOG.md` | `735fa0a7fbbcb029111713434ba18cbabc4cf12b` | Pinned at source |
| `implementation/research/A15_README_FA.md` | `46781256b7eb924bdc14a9150ddd0f31c09c7986` | Pinned at source |
| `implementation/research/a15_g0_frozen.js` | `e5a9174a274f2df598b743cb9142c70340e00010` | Pinned at source |
| `implementation/research/a15_gui_evidence_gate_v0_1.js` | `80968015891cd958ce8a366c4483b6955721ca6b` | Pinned at source |
| `implementation/research/a15_procedural_choice_v0_1.js` | `e2ca2f9d910997e0f64faf04beb005c5b2a93db6` | Retained byte-for-byte |
| `implementation/tests/test_a15_research.js` | `755145330a87647ee65f849f4321a962720b4f0a` | Pinned at source |

### #334

A15 v0.2/v0.3 dual-process observation, bounded supervisor and envelope hardening. Preserve original JS gates, tests and adverse observations. The Python broker re-evaluates the bounded choice in the integrated chain. [Source](https://github.com/SepehrGhanbari/Ario/tree/91e2bb45f9cc19d57465bab3414ed210286688c4) · [PR and execution records](https://github.com/SepehrGhanbari/Ario/pull/334)

Reported comparison base `f7798cf116869fddbb8aaa069b7666293a5a8202`.

| Changed path | Blob | Disposition |
|---|---|---|
| `.github/workflows/a15-stage2-lab.yml` | `d938454059118c36c3e7846966d4e63a8d8f58f0` | Pinned at source |
| `.github/workflows/a15-stage2-v03-lab.yml` | `b6c0b28ed489922b4d7bb4f35b27b416f3e00dbd` | Pinned at source |
| `ENGINEERING_LOG.md` | `17fce6829d8f413e6cdc67e447092b1ccd8a4c6d` | Pinned at source |
| `implementation/research/A15_STAGE2_FA.md` | `b253753f136cf7fd1935a1fcff8b3906ff128fc9` | Pinned at source |
| `implementation/research/A15_STAGE2_V03.md` | `1c3cbdd42f9ae5bf60cb92e9e7759eeac7ff9d78` | Pinned at source |
| `implementation/research/a15_child_supervisor_v0_3.js` | `3910be6466e518ed15384d7b21aaa8193d341e57` | Pinned at source |
| `implementation/research/a15_choice_transport_lab_v0_2.js` | `6e0226368d433abea3e484e62888fe0a62f2392e` | Pinned at source |
| `implementation/research/a15_choice_transport_lab_v0_3.js` | `b2465404447c925a5ae7bf301b576fc44a64e7eb` | Pinned at source |
| `implementation/research/a15_generate_lab_evidence_v0_2.js` | `bfc0193070a51bf356d97fbf1e9cba20d0a69785` | Pinned at source |
| `implementation/research/a15_generate_lab_evidence_v0_3.js` | `e8237f12d43b2a5d7e5586152c21a22ef07ff3a1` | Pinned at source |
| `implementation/research/a15_inert_recorder_v0_2.js` | `f3a048f0fe10e4b243d2c103fbb0e8105d5af267` | Pinned at source |
| `implementation/research/a15_inert_recorder_v0_3.js` | `c9b14eaf53ac1a0e8dabbad43b9c86a6d0441862` | Pinned at source |
| `implementation/research/a15_lab_runner_v0_2.js` | `9af32ef8f629b27201c47ebb890022e5f20ef3d2` | Pinned at source |
| `implementation/research/a15_lab_runner_v0_3.js` | `d895d017d124492d6cda5486510d718909b9a8f7` | Pinned at source |
| `implementation/research/a15_observation_gate_v0_2.js` | `1871ac78cdf27e719653ae1a9d56ce6d8278f233` | Pinned at source |
| `implementation/research/a15_observation_gate_v0_3.js` | `a31c81f6745496de2e57805e8009b7f16531c5d3` | Pinned at source |
| `implementation/tests/test_a15_claude_delta_v0_3.js` | `a179815eabaf9c091ae2b5904817f4712a106f13` | Pinned at source |
| `implementation/tests/test_a15_lab_v0_2.js` | `7df05f11df84f8ff24ace529eff4b0fd065c9dd0` | Pinned at source |
| `implementation/tests/test_a15_lab_v0_3.js` | `9330906ffefc96170bdc547f5c7d3d21c16287cc` | Pinned at source |

### #338

A15 S9 v0.4 OS-principal isolation and residual custody gap. Keep both platform probes and their distinct evidence pinned. This integration asserts logical role separation only. [Source](https://github.com/SepehrGhanbari/Ario/tree/9a12f5ee872a210cee22f492f754e986da26fdbb) · [PR and execution records](https://github.com/SepehrGhanbari/Ario/pull/338)

Reported comparison base `35f9171b751033ab20a491a1f90c6b1b2334f7a4`.

| Changed path | Blob | Disposition |
|---|---|---|
| `.github/workflows/a15-s9-principal-isolation-v04.yml` | `b0c6800b6171f60da0b26833399840f8c2041085` | Pinned at source |
| `ENGINEERING_LOG.md` | `8ff6285cb3457ee927f3d00f761428ef325dc63f` | Pinned at source |
| `implementation/research/A15_S9_PRINCIPAL_ISOLATION_V04.md` | `08671e59e9097c9e08c65fbaf3831ef01abb88dd` | Pinned at source |
| `implementation/research/A15_S9_PRINCIPAL_ISOLATION_V04_FA.md` | `2529028f87141e5c99431a1660ef9062de21d234` | Pinned at source |
| `implementation/research/a15_s9_principal_probe_v0_4.ps1` | `de6da7e19e2dbc4a6757e0169e12ab44b240a04b` | Pinned at source |
| `implementation/research/a15_s9_principal_probe_v0_4.sh` | `17861469af4b6d14d383cad611159f9d8dccafe5` | Pinned at source |
| `implementation/tests/test_a15_custody_gap_v0_4.js` | `32060ede2276659df1891c9ab6acdb1994df1c76` | Pinned at source |
| `implementation/tests/test_a15_s9_v0_4.js` | `89465a77a05d0865e2120a16c070548026f6e2cd` | Pinned at source |

### #346

A15 Python v0.5 broker and journal corrections, replay of historical receipt versus latest floor, explicit provisioning and uncertain commit. Exact source required by #382. [Source](https://github.com/SepehrGhanbari/Ario/tree/bfe66cbba60a25086773d1790284eb97e3a6202a) · [PR and execution records](https://github.com/SepehrGhanbari/Ario/pull/346)

Reported comparison base `9a12f5ee872a210cee22f492f754e986da26fdbb`.

| Changed path | Blob | Disposition |
|---|---|---|
| `.github/workflows/a15-stage2-v03-lab.yml` | `b6c0b28ed489922b4d7bb4f35b27b416f3e00dbd` | Pinned at source |
| `.github/workflows/a15-v05-custodian-combined.yml` | `63a2e464a4e90ae3a865fef735ef66c438b04200` | Pinned at source |
| `implementation/research/A15_CUSTODIAN_BROKER_V05.md` | `476267a617747ff30f4e2ededf4f760d53678cb2` | Pinned at source |
| `implementation/research/a15_custodian_broker_v0_5.py` | `612fa44e6eb2cb1078561bca85bb0f69f984bff9` | Retained byte-for-byte |
| `implementation/research/a15_generate_lab_evidence_v0_3.js` | `e8237f12d43b2a5d7e5586152c21a22ef07ff3a1` | Pinned at source |
| `implementation/research/a15_v05_linux_separated_broker_lab.sh` | `7bcd3711a1cc53d0fa1f2578f4785fc37e34af62` | Pinned at source |
| `implementation/tests/test_a15_claude_delta_v0_3.js` | `a179815eabaf9c091ae2b5904817f4712a106f13` | Pinned at source |
| `implementation/tests/test_a15_custodian_broker_v0_5.py` | `6d36a301725b755b138dec79b27701d23ee5a5e7` | Retained byte-for-byte |

### #354

Parallel JS v0.1 custodian and v0.4 temporal/nonce branch. Preserve independently scoped admission-time, replay, restart, permission and same-admin controls; these semantics are not equivalent to #346. Keep separately revisit-able for temporal grants. [Source](https://github.com/SepehrGhanbari/Ario/tree/fca3ba513a762969340564310a20e2a562dfc35f) · [PR and execution records](https://github.com/SepehrGhanbari/Ario/pull/354)

Reported comparison base `9a12f5ee872a210cee22f492f754e986da26fdbb`.

| Changed path | Blob | Disposition |
|---|---|---|
| `.github/workflows/a15-custodian-broker-v01.yml` | `743dd1fad44042eb1e55544f1d18dc0690380c64` | Pinned at source |
| `.github/workflows/a15-v04-temporal-nonce.yml` | `c317ca68ed9448193d7391db1f9aa214dbe9331f` | Pinned at source |
| `ENGINEERING_LOG.md` | `ff7b90b21ae6dac0e80300ca9486fc07d7e6ab1a` | Pinned at source |
| `implementation/research/A15_CUSTODIAN_BROKER_V01.md` | `9fb2e5f92220380745524e3d7c1f7bc772fcd36e` | Pinned at source |
| `implementation/research/A15_CUSTODIAN_BROKER_V01_FA.md` | `f27d800ccbecb557fd2da924ee0d9d91a58e1698` | Pinned at source |
| `implementation/research/A15_V04_TEMPORAL_NONCE_RESEARCH_2026-11-24.md` | `dc0ed4d5b1f252a945cb79c7c40945e217536519` | Pinned at source |
| `implementation/research/a15_custodian_broker_v0_1.js` | `2f933fd6526a6d90dea894f066933bdf01ec2856` | Pinned at source |
| `implementation/research/a15_custodian_receipt_verifier_v0_1.js` | `2955c7ac4312aba3455df81d26ea9dc8fb7ac5bb` | Pinned at source |
| `implementation/research/a15_external_floor_simulator_v0_1.js` | `852d3c231ed297852412e5b05b9b703425f0c36a` | Pinned at source |
| `implementation/research/a15_external_floor_simulator_v0_4.js` | `7565b16f851e8b55b0317bd5d9910b46c09ef779` | Pinned at source |
| `implementation/research/a15_outside_minimum_custodian_v0_4.js` | `7faebb6d2d0b1cabdfb53e944a84542dc974e0eb` | Pinned at source |
| `implementation/tests/fixtures/a15_v04_floor_worker.js` | `38793ee8084694788eba5cd44c1a37ebb2658272` | Pinned at source |
| `implementation/tests/test_a15_custodian_broker_v0_1.js` | `ffb3a98f5f6bd00b1070a358d8cbe60450633bd3` | Pinned at source |
| `implementation/tests/test_a15_v0_4_temporal_nonce.js` | `1b752e60991e1185039737fc063f06e50b81ed01` | Pinned at source |

### #382

A15 R22 v1 read-only snapshot, exact broker blob pin, floor and continuity check. Reuse adapter/tests. Main already contains the archived A15 checkpoint verifier and fixed ZIP fixtures, used for a different public-proof contract. [Source](https://github.com/SepehrGhanbari/Ario/tree/835dd9e131a63e08f8b41964114a49ea25288aa9) · [PR and execution records](https://github.com/SepehrGhanbari/Ario/pull/382)

Reported comparison base `bfe66cbba60a25086773d1790284eb97e3a6202a`.

| Changed path | Blob | Disposition |
|---|---|---|
| `.github/workflows/a15-v05-custodian-combined.yml` | `4a0a6eebff7b5aaf04f7924013138f6de4ec65f1` | Pinned at source |
| `implementation/research/A15_R22_READONLY_ADAPTER_V1.md` | `9a79c82ded55d366c86b61ca6c50c8a4e41ca96c` | Retained byte-for-byte |
| `implementation/research/a15_r22_readonly_adapter_v1.py` | `4ada57ce833f1194bfccb64ad008eaf2be430bd2` | Retained byte-for-byte |
| `implementation/tests/test_a15_r22_readonly_adapter_v1.py` | `c84a85970986e8faf0050e47ecca53d214ec3b45` | Retained byte-for-byte |

Main also retains the R63 external-floor continuity guard and R22.25 keeper model. Neither supplies a separately administered checkpoint for these runs. No new publisher, keeper or protocol was installed.
