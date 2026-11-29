# Source manifest — Ario memory connection checkpoint

Created: 2026-11-29  
Status: DRAFT / RESEARCH_ONLY / NOT MERGED

## GitHub heads observed

- main: 786c38bd0c8eb1ab312f58e2654f60f7373df950
- Previous PR #450 head: 2a095d99b91a9357f37cb1b49a51324eef49cc73
- Primary PR #451 head before consolidation: 4800a953fedc6274ad1a3eef6734218143f1f374
- Local P0 commit: 08761f9b25014a077e1e50624b6ccf6cef60e76a
- Local P0 parent: caf4756522a07e704cf022f88295c13a06177d9f

## Preserved local source packages

| Package | Bytes | SHA-256 |
|---|---:|---|
| Ario Live Memory v0.10 Lineage | 17,261 | 594172f524c22c6f27bdb3037bf9bf713749b5e88c729988f33fdb54c4f32eb1 |
| Planner v0.11 Predecision Lineage | 9,482 | e3ca7c007876e870bc1fe366b63aa3b2ac32c1ba3931dbd4405bf13527eb52f8 |
| Planner v0.12 Self-Assessment | 8,391 | 3c6f9236a1a61fecf9a355077bee934d9983cd1a7f1e127ab04d589e6007cdff |
| Planner v0.12.1 Fix | 6,397 | 67a0d518497d437c74cc1166a66482c2d856990bc1db791f7326a4cf9c9ce0ea |
| Planner v0.12.2 Generation Fix | 5,345 | f3f8a5c54ef841bc958ff27a6fd09ec21ecb29ba3259b3d5662884425a73b8b9 |
| Planner v0.13 Assessment Memory | 10,244 | 55e5d6d2496451ac34208853f884167ef9f3400389f39987cef057a20336a076 |
| Planner v0.14 Retrospective Critique | 6,192 | 24e32b9a14b1ab21834f9282d3df7f56d5dad66d0ab3e2d9407d3f4a9821a947 |
| Ario v0.15 Grounded Initiative | 7,592 | bf6d9fa36a983924d6282b72b30e30d4a3f36e2fa1ed78e0f26b7236f133731d |
| Ario v0.15.1 Source Reference Fix | 8,485 | 0053fd49c792b8d12a39c0182902958e937f54b08fbb384924cd996f9604d74b |
| Planner v0.16 Validator Fixes | 6,762 | 5e662fc2505a6b138434e771b39683d7381a722f6dbde6b6b1cd3edcc4e2156b |
| Ario v0.17 Independent Discovery | 9,664 | f47c86e1010b4571b9990186380695997d2d299d31fb3d0e46725d5ba24e32b9 |
| Ario v0.17.1 Discovery Boundary Fix | 8,866 | 7520c9048871ae5b47d4679c4944800a4704df70ffea280271742a2e440c708d |
| Ario Live v0.18 Unified Conversation | 11,413 | 0e7c468b56b17e80b5abb867feabb25593d8ed990396b5d07a34d0d2bec3376e |
| Ario Live v0.18.1 Startup Fix | 8,706 | 4e622adda9b788c0ed6363dc4330e16103c03481eb51a904bd0f5b5482ca758f |
| Ario Live v0.18.2 Memory Compatibility | 10,216 | 774a93fa34eb0699a69a478355c3f96087813c5d9a5ee1a5baefea84a5d36727 |
| Thought Lineage source collection | 20,825 | 619b76b9a580270ae0ea1476ef6a472cfae0b24ad8baa6c80e635099cb498e85 |
| P0 Live Intake package | 851,365 | 746d9013d5e5565e4a6fcdb680d34706b46ddea79e4bed2e2733fd55bf6ad3f1 |
| P0 Decision Feedback package | 9,883 | e29ec74a5e03b40b866bfc8c7edfc33062b1f0a15f460453f270423d68681070 |
| P0 integrated pilot package | 599,376 | c45e7028d0224d09e28d120c02c8f0d6fccdd50eeb5ebe934b54266daa1e7976 |
| F6 independent verifier lab | 13,863 | ad29bb739a9bddf1ed4de02bd6cfaaa8f611201df17953e4cbd270bb6587b7ef |

## Patch artifacts generated from the recovered source

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| local-memory-runtime.patch | 486,380 | ba2bd0558336029a6051edc689da2159fe23ff0e31e130f6e6f2b0ad0f04462c |
| p0-live-feedback-f6.patch | 84,453 | 3b48f5b0f3fda68c2ea62857d025937666dd33a04d0d1121828cc014d891aefc |
| p0-four-track-integration-from-08761f9.patch | 1,005,923 | 5a1f005c4b3de75b874431a015faaddb42f643b6770f3bd169a50a3002c5a27d |
| Complete preservation ZIP | 310,571 | 5843d451d08eb0ad7257b74a7aa6fc652cba256a70aefc0aca8889c61237b892 |

The source patches are checksum-pinned preservation artifacts and are now committed verbatim as archival patch files in this PR under implementation/research/live_memory_connection_checkpoint/. They are **not yet applied as executable source files in this PR**. Git blob SHA-1 values: local-memory-runtime.patch = 01875520a73ceb99b0d32ab4a5e59e7248111e09; p0-live-feedback-f6.patch = e6c7563d692df40df62cafeb45268bcc9c471ae1; p0-four-track-integration-from-08761f9.patch = 8977deb4a945e7a735b16cedf67f5f591a9be49d. The P0 four-track patch is based on the older caf475... parent and must be reconciled against current main before application. The complete ZIP is available in the originating ChatGPT conversation as a downloadable artifact.

## Privacy exclusions

Excluded: full conversation archives, CONVERSATION_FULL.txt, ARIO_ARCHIVE_V15_3.jsonl, local P0 observation captures, private journals, credentials, live signing keys, TPM material, and the separately packaged signing-authority artifacts. Synthetic research fixtures remain explicitly research-only.
