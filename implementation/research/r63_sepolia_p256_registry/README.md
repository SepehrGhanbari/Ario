# R63 Sepolia P-256 consume registry — research candidate

**Status:** \`RESEARCH_ONLY / SYNTHETIC_KEYS_ONLY / NOT_DEPLOYED / NO_REAL_KEYS / NO_TRUST_ACTIVATION / PRODUCTION=NO_GO\`.

This isolated prototype tests whether a public non-upgradeable EVM state machine can retain a single-use intent and monotonic consume head outside the publisher's local snapshot. It does not replace the merged Windows signer or GCS WORM mock, and it does not satisfy R63's single exit gate.

## Design companion — StableActionSlot and ProtectedUse

The separate [Stable Action Slot and Protected Key-Use Design](STABLE_ACTION_SLOT_AND_PROTECTED_USE_DESIGN_2026-12-11.md) defines issuer-authenticated semantic identity, external consume acknowledgements, rollback-resistant protected key use, ACK replay and direct-key-bypass tests, and the at-most-once versus exactly-once boundary. It is a reviewable design only; it does not implement or pass these controls. R63 decision gates remain unchanged.

## Why Sepolia can test P-256

EIP-7951 defines P256VERIFY at precompile \`0x100\`. It consumes exactly 160 bytes: SHA-256 digest, r, s, qx and qy, each 32-byte big-endian. Valid signatures return a 32-byte word equal to one; invalid inputs return no output. The specified operation costs 6,900 gas. Fusaka includes EIP-7951 and was activated on Sepolia on 14 October 2025. Sources: [EIP-7951](https://eips.ethereum.org/EIPS/eip-7951), [EIP-7607](https://eips.ethereum.org/EIPS/eip-7607).

The contract enforces low-S as an Ario application policy. EIP-7951 itself accepts ordinary ECDSA verification semantics and does not require low-S.

## Compatibility boundary — not the current Ario governance keys

On main at \`00fbddf289f395a41d219377ffc746f971f6d188\`, \`v5/decision_ballot.py\` generates the disposable Ario vote key with Ed25519, and \`v5/epoch_transition.py\` verifies Founder and Ario governance role proofs with Ed25519. The P-256 precompile does not verify those proofs. The receipt signer is separately P-256, but that does not convert the governance roles.

This candidate pins three **synthetic P-256** public keys (Founder, Ario and receipt signer). The Foundry fixture uses public curve multiples with known scalars 1, 2 and 3. These are test fixtures, not secrets or user/Surface keys. No existing Ario identity is converted, replaced or asserted equivalent. \`CURRENT_GOVERNANCE_KEY_COMPATIBILITY=NOT_ESTABLISHED\`.

The contract's \`signerKeyPin\` is SHA256(\`abi.encode(uint256 qx, uint256 qy)\`), i.e. the two 32-byte ABI-padded coordinates. It is not a DER-SPKI or certificate thumbprint.

## Contract behavior

- Ownerless and non-upgradeable; no owner, key replacement, arbitrary call, transfer, withdrawal or pause method.
- \`submit(APPROVE)\` requires Founder and Ario signatures over the same request digest. \`submit(ARIO_VETO)\` accepts Ario's signed veto alone and never opens a receipt path.
- Either role may veto a pending approval. Expired pending actions can only be abandoned, and remain permanently consumed.
- Only the immutable P-256 receipt signer key can complete a pending action. The exact stored r||s receipt is idempotent on replay; a conflicting signature is rejected.
- Request digest binds chain ID, contract address, scope/deployment IDs, intent ID, epoch label, signer-key pin, payload/policy digests, prior head, expected sequence, expiry, challenge and decision. A global append hash chain serializes state transitions.

**Intent provenance is external.** Reuse of the same intent ID is rejected, but this contract cannot know whether two different IDs represent the same semantic action. A trusted issuer must derive a stable intent ID. This contract does not implement that issuer.

\`epochId\` is a signed label, not a monotonic epoch counter. The global sequence/head does not enforce one operation per epoch and does not close the historical R22.30 epoch-transition gap.

## Test limits

The Foundry profile uses Cancun, so the 0x100 address is replaced by a test mock. The mock validates the 160-byte call frame and fail-closed output handling, but accepts any well-shaped call and does not validate P-256 cryptography. The Foundry state-machine suite passes 18/18 in CI, including independent Founder veto, expiry-before-abandon, one-day validity boundaries, and pending-intent retry rejection. One additional test is an explicitly named expected RED: the same payload and policy can be submitted a second time under a different caller-controlled intentId. This reproduces the known semantic-slot provenance gap; the test's green result means the counterexample was reproduced, not that semantic uniqueness is protected. A separate Python/OpenSSL oracle passes 2/2 tests for generated P-256 signatures and EIP input layout.

A Windows Server 2022 CI job creates an unnamed ephemeral P-256 key through the **Microsoft Software Key Storage Provider** and calls `NCryptSignHash` and `NCryptVerifySignature` directly. The observed output is a 64-byte fixed-width IEEE-P1363 `r||s` signature; the adapter normalizes low-S and constructs the exact 160-byte `digest||r||s||qx||qy` input. Four independent Python/OpenSSL tests verify the *same captured CNG signature*, its high-S twin, the public point and the complete EIP-7951 input frame. This proves the Windows software-KSP path only; TPM KSP and Surface hardware remain untested.

The same captured CNG vector was then sent to the live Sepolia P256VERIFY precompile at `0x100` using read-only JSON-RPC `eth_call` calls to two public providers, PublicNode and Tenderly. Both reported chain ID `11155111`, and both returned the same block hash at common block `12316019`: `0x4ce2360f70e7270485e13354ea599e878475d2abd616eb67b257bd8d0e18b6a9`. At that pinned block both accepted the valid low-S signature and its mathematically equivalent high-S twin, and both returned empty output for a changed-digest negative control. The test sent **zero transactions**, deployed no contract, and used no wallet, private key or test ETH. This is direct live-precompile interoperability evidence; the two RPC responses do not establish cryptographic finality, an independent validator quorum, independent custody or production authorization.

No contract was deployed on Sepolia. No wallet was created, no faucet was used, no test ETH was acquired, and no testnet transaction or key was used. The GitHub workflow performs the Foundry, CNG, independent OpenSSL and read-only Sepolia checks on hosted runners.

## Relationship to the root R63 single-exit gate (#239)

The owner-defined [R63 issue](https://github.com/SepehrGhanbari/Ario/issues/239) records that the G8 native crash/replay work is already retained and that G9 reproduced a **same-administrator rollback RED**: removing both local histories allowed a second native signature. The owner explicitly requested no redundant G8-like local signer loop and identified a public consensus-backed, non-upgradeable consume registry as an alternative worth falsifying ([priority](https://github.com/SepehrGhanbari/Ario/issues/239#issuecomment-7190182280), [registry alternative](https://github.com/SepehrGhanbari/Ario/issues/239#issuecomment-7190238504)). The formal acceptance remains the [R63 independent-custody single exit gate](https://github.com/SepehrGhanbari/Ario/blob/research/r63-g9-custody-rollback-native-20261124/research/r63_g9_custody_ci/R63_INDEPENDENT_CUSTODY_SINGLE_EXIT_GATE_2026-11-24.md).

This PR answers only a narrow interoperability question raised by that alternative: the actual 64-byte output from Windows **Software KSP** `NCryptSignHash` is compatible with EIP-7951 P256VERIFY, and the live Sepolia precompile accepted the same captured sample at a common block observed through two public RPC endpoints. The Solidity state machine itself has only been exercised locally with a mocked precompile. **The contract has not been deployed to Sepolia, and no on-chain registry state transition has been executed.**

A chain-side `PENDING` record means an intent was reserved; it is not proof that native `NCryptSignHash` was called exactly once. The post-sign `complete` receipt is not yet integrated into a protected Windows signer. If the process crashes after CNG returns but before `complete` commits, the registry still shows `PENDING` and does not contain the lost signature. A future adapter must treat an ambiguous retry as `HOLD_UNCERTAIN` and must not invoke CNG again for that pending intent. The new pending-retry test proves only that the contract rejects a second `submit` while the first action remains active; it does not prove the adapter obeys that rule or prevent direct administrator access to CNG.

Therefore this branch does **not** pass R63 trials A–F and does not satisfy independent signer-use custody, separately administered latest-floor retention, custodian rollback protection, or protected native key-use enforcement. PublicNode/Tenderly agreement at one block hash is RPC interoperability corroboration, not an independent validator quorum or an independently administered custodian. Sepolia's testnet validator/reset model is not a production monotonic anchor. G9's existing same-admin RED remains valid and is not superseded.

## External custodian provider feasibility

A separate [read-only provider feasibility note](CUSTODIAN_PROVIDER_FEASIBILITY_2026-12-11.md) compares Google Cloud Storage Bucket Lock, Backblaze B2 Object Lock, Cloudflare R2 Bucket Locks, and Amazon S3 Object Lock. It finds Google Cloud Storage to be the best continuation of the existing GCS conditional-create pilot, subject to a genuinely separate project/account administrator and cost eligibility. GCS Always Free is limited to 5 GB-months, 5,000 Class A and 50,000 Class B operations in three US regions; a billing account is still required. A free trial needs payment-method verification and ends after 90 days unless upgraded. Cloudflare R2's rules are removable by a principal with bucket-configuration rights. Backblaze B2's Compliance mode is promising for immutable objects, but account closure can release an accidental lock and atomic create-if-absent was not established in this review.

No provider account was inspected or provisioned. The current connected tools do not expose GCS/B2/R2 account administration, and no provider write, billing activation, credential creation, object creation, or retention lock was performed. All candidates remain unaccepted pending separate admin/recovery evidence and a distinct latest floor.

## Remaining boundaries

- No adapter maps the existing Ed25519 governance roles to this synthetic P-256 test scheme.
- No proof that the AI itself generated an approval, and no independently held Ario decision key.
- No Surface TPM/AIK attestation or credential activation.
- The contract cannot stop a Windows administrator from bypassing the broker and calling local CNG directly. The native signer must independently require finalized consume evidence before every NCryptSignHash.
- Sepolia is an application testnet with a permissioned validator set. It is not a production custodian or durable global trust anchor.
- Actor-key rotation/recovery, finalized RPC verification, administrative custody, independent readback and R63 trials A–F are not implemented.

A successful submit or state read is not permission to sign. A future adapter must independently pin chain ID, contract address, runtime bytecode, public-key pins and accepted head, then verify finalized status for the exact action. Any duplicate or uncertain result is HOLD, never permission for a new signing call.

\`\`\`text
CONTRACT_SOURCE=RESEARCH_CANDIDATE
FOUNDRY_MOCK_STATE_TESTS=18_PASS_CI_MOCK_PRECOMPILE
PENDING_INTENT_RETRY_GUARD=PASS_ACTIVE_ACTION_EXISTS
SEMANTIC_SLOT_DIFFERENT_INTENT_EXPECTED_RED=REPRODUCED
SEMANTIC_SLOT_PROVENANCE=NOT_ESTABLISHED
PENDING_NATIVE_USE_EXACT_ONCE=NOT_ESTABLISHED
P256_OPENSSL_FORMAT_ORACLE=2_PASS_CI_PYTHON_OPENSSL
WINDOWS_NCRYPT_CNG_FORMAT=PASS_EPHEMERAL_P256
WINDOWS_CNG_PROVIDER=MICROSOFT_SOFTWARE_KEY_STORAGE_PROVIDER
WINDOWS_CNG_OPENSSL_CROSSCHECK=4_PASS
TPM_KSP_SURFACE=NOT_TESTED
LIVE_SEPOLIA_EIP7951=PASS_TWO_RPC_READ_ONLY_ETH_CALL
LIVE_SEPOLIA_RPC_AGREEMENT=PUBLICNODE_TENDERLY
LIVE_SEPOLIA_BLOCK=12316019
LIVE_SEPOLIA_BLOCK_HASH=0x4ce2360f70e7270485e13354ea599e878475d2abd616eb67b257bd8d0e18b6a9
LIVE_SEPOLIA_VALID_LOW_S=PASS
LIVE_SEPOLIA_VALID_HIGH_S_TWIN=PASS
LIVE_SEPOLIA_CHANGED_DIGEST_NEGATIVE=PASS
SEPOLIA_TRANSACTIONS=0
SEPOLIA_DEPLOYMENT=NOT_EXECUTED
CURRENT_GOVERNANCE_KEY_COMPATIBILITY=NOT_ESTABLISHED
INDEPENDENT_CUSTODY=NOT_ESTABLISHED
ARIO_DECISION_KEY_INDEPENDENCE=NOT_ESTABLISHED
AIK_TRUST=NOT_ESTABLISHED
PROTECTED_KEY_USE=NOT_ESTABLISHED
PRODUCTION_AUTHORITY=NONE
\`\`\`
