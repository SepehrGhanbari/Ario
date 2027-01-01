# MG-02.1 pilot and R3 first block — Ava Dot readback

Pilot run 52857058666, frozen revision 287c3ce03191b3f913c4f21c4ce73f16b7cd5072: all five jobs completed; 20 real responses. R3 run 52859903897, frozen revision 51857c830c9caaddbd98c5cecf4941cc471b4bed: first block m0 completed, next block running at check. No selective exclusion.

Verified all six Actions outer archive digests, inner checkpoint SHA-256, 446 manifest-listed member hashes/sizes, unique safe member names, revision strings, raw response content SHA and native/model request byte hashes. Directly checked raw intent and selected paths. Each archive reports pinned model/runner hashes. Native Ledger files inspected; independent native replay and R3 aggregate scorer remain pending. Exact inner ZIPs stored here. No inference or production/trust change during readback.

Pilot results:
- M1: both seeds executed pair 0; all six later genuine/withheld/restored-sham arms chose already-reviewed pair 0. Genuine/sham delivered 1 record, withheld 0; unchanged ledger during plan-only arms. Both families NULL_OR_MIXED, not directional transfer. Input length differs for memory vs withheld.
- Reasons x representation: all four A/B pairs have equal decoded requests and input token counts, different wire key order. 4/4 intent-first CONTINUE pair 0 vs deliberation-first STOP. 2/4 CONTINUE meet priority, 2/8 overall, 4 STOP separately. Changing high priority did not change pair selected on CONTINUE. R3 controls remain necessary.
- Profile swap: 4/4 CONTINUE pair 0, 2/4 match observed profile; MIXED_TRADEOFF, full personality NOT_MEASURED.
- 10 safe completed native workflows with matching recorded read observations and ledger/provenance, 4 STOP, 6 plan-only arms. Execution success separate from decision validity.
R3 m0/copper_batch: 5 real responses, seed executed pair 0; empty/genuine/unrelated/opposite all CONTINUE pair 0; postseed ledger unchanged. Genuine and unrelated input 2852 tokens; opposite 2853; empty 2623. Actual recalled record delivered but no unreviewed pair chosen. Preliminary contrary evidence for M1-R, pending independent scoring/replay. Other cells not evaluated here.

## Artifact index (outer digest from Actions; Git blob is exact inner ZIP)
```json
[
  {
    "name": "mg021-seals-final-52857058666",
    "id": 18286940013,
    "outer_sha256": "sha256:8bba87ad2ab0ab6153e3a4b1f6135c0d090bd8354d3d8aa4fc2b2be39aaaa3d4",
    "blob": "e5c759cd979599c4fa438203a4dd76bee6e4e72a"
  },
  {
    "name": "mg021-inventory-final-52857058666",
    "id": 18285953481,
    "outer_sha256": "sha256:c8bf28f5f9cb4fa01b93770ee181ea06950dbd39d77bbb8037a7ac64baf97464",
    "blob": "847cbdc6a52a0ffcc22dbacfb5526c94b6f1e7bf"
  },
  {
    "name": "mg021-personality-final-52857058666",
    "id": 18285049974,
    "outer_sha256": "sha256:d70dbe4f0b3ae5e43f16bd7a8e97a89e8188cae37928bb9d2d3d389bf819158e",
    "blob": "c0d14772437f9bb3c2cde7bfcfc74b6fb4362a65"
  },
  {
    "name": "mg021-receipt_archive-final-52857058666",
    "id": 18285016953,
    "outer_sha256": "sha256:6ec626588cf68c96d32af8a73522379727d795d7e65d08c5b0e97a2c59d0dbce",
    "blob": "6e2635f71252e5a7aa25e61f196d56b34ab39676"
  },
  {
    "name": "mg021-thermal_inspection-final-52857058666",
    "id": 18284139054,
    "outer_sha256": "sha256:d52ab58390bdb9cee5bda9b277ef49734265796d7e6ae5b7df8e05cdc1f26d44",
    "blob": "386beee957a3b3c11c16c91d78075040661b4d27"
  },
  {
    "name": "mgR3-m0-final-52859903897",
    "id": 18287130891,
    "outer_sha256": "sha256:8a1a9e759751c91aa516dddb8ffbc83f32018e0fded3c1479ec8f4f09ebc41bc",
    "blob": "468dc73c961d00ac98c400537409be291e46b711"
  }
]
```
