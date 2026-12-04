# Surface TPM attestation: proportionate research closure

Date: 2026-12-02. Scope: TEST_ONLY / RESEARCH_ONLY / AUTHORITY_NONE.
Disposition: BOUNDED_RESULTS_ACCEPTED / CREDENTIAL_ACTIVATION_DEFERRED_WINDOWS_PCP.
This closes the current diagnostic cycle, not the outstanding external trust requirement or the entire integrated signer PR.

## Evidence accepted within its tested boundary

| Result | Evidence | Boundary |
|---|---|---|
| Physical CNG epoch transition | [Physical readback](https://github.com/SepehrGhanbari/Ario/pull/415#issuecomment-7344789789) | Disposable lab keys; not hardware attestation or production authority |
| External witness | [Sigsum test receipt](https://github.com/SepehrGhanbari/Ario/pull/415#issuecomment-7345276657) | 3 pinned test witnesses; retrospective blinded commitment to earlier observation only; not witness coverage of the new AIK |
| Manufacturer EK certificate | [Chain and CRL verification](https://github.com/SepehrGhanbari/Ario/pull/415#issuecomment-7346170473) | RSA EK public match, chain and CRLs checked at observation time; manufacturer HTTPS-derived root pins, not independently approved |
| SHA-256 certification | [Existing earlier AIK result](https://github.com/SepehrGhanbari/Ario/pull/415#issuecomment-7346436316) | 7/7 local checks; not credential activation |
| Original evidence recovery | [Recovery disposition](https://github.com/SepehrGhanbari/Ario/pull/415#issuecomment-7348032474) | Original creation evidence not recovered; no reconstruction accepted |
| Atomic creation capture | [New AIK capture](https://github.com/SepehrGhanbari/Ario/pull/415#issuecomment-7348201588) | 13/13 process-exit and validation tests; exact TPM response body retained; not a hardware/disk joint transaction |
| New AIK CertifyCreation | [Physical proof](https://github.com/SepehrGhanbari/Ario/pull/415#issuecomment-7348270564) | Genuine ticket accepted and self-attestation verified, 9/9 local checks; no independent EK/AIK trust |
| Credential activation | [Final trial](https://github.com/SepehrGhanbari/Ario/pull/415#issuecomment-7348399676) | No recovered credential; PCP size error 0x80280095; exact cause not proven |

## State and nonclaims

- AIK_TRUST = NOT_ESTABLISHED
- CREDENTIAL_ACTIVATION = NOT_ESTABLISHED
- INDEPENDENT_CHALLENGE_CUSTODY = NOT_ESTABLISHED
- PRODUCTION_AUTHORITY = NONE
- NEW_AIK_WITNESS_COVERAGE = NOT_ESTABLISHED
- WINDOWS_PCP_COMPATIBILITY = BLOCKED_IN_TESTED_PATH
- Hardware service observed Stopped at last readback. Existing lab AIKs and their local evidence remain preserved. No persistent handle was created for the new AIK.
- Raw device identity, key material, challenge data and local evidence database are not published.
- At tested source head fe6ace6c7492cc6be4a9fa0ab9992f1a913ead26, combined status returned Vercel success only; PR-filtered workflow list was empty. Full CI is not established. Parent/base divergence and mergeability remain separate PR concerns.

## Reopening condition

Do not repeat the already rejected challenge lengths, recreate keys merely to retest the same path, forge provider metadata, relax hashes, or bypass Windows command restrictions. Reopen only when a supported platform/provider path can legitimately perform credential activation for a documented enrollment, with a fresh verifier challenge and verified credential response. Preserve the distinction between accepted local creation proof and external trust. No production use or automatic merge is authorized by this disposition.

Research evidence is useful now; lack of external AIK trust does not erase the valid bounded results. The blocker is deferred, not passed or waived.
