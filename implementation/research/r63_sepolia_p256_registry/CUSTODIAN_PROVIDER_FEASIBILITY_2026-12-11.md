# R63 external custodian provider feasibility — 2026-12-11

**Status:** \`RESEARCH_ONLY / PUBLIC_DOCS_ONLY / READ_ONLY_DISCOVERY / NO_PROVIDER_ACCESS / NO_PROVISIONING / NO_CREDENTIALS / NO_COSTS / NO_TRUST_ACTIVATION / PRODUCTION=NO_GO\`.

## Scope and decision rule

This is a read-only comparison of provider capabilities relevant to the R63 independent-custody single exit gate. It does not provision an account, bucket, project, API token, billing method, retention rule, object, webhook, or deployment. No provider account state was inspected.

A provider is not accepted merely because it offers immutable objects. The R63 custodian must have a genuinely separate administrative and recovery domain; the publisher/broker principal \`B\` must lack permission to delete, overwrite, re-enroll, change retention, rotate credentials, alter the pin, or restore the custodian's latest floor. Trial E also requires a separately retained floor that can expose rollback or loss of the custodian's own state. A WORM object is evidence storage, not automatically an atomic consume ledger or an independently verified latest oracle.

## Candidate comparison

### 1. Google Cloud Storage Bucket Lock — best fit for the existing GCS pilot, not provisioned

Google documents that a bucket retention policy can prevent objects from being deleted or replaced until their retention period ends. Once the retention policy is locked, it cannot be removed or shortened, and the bucket cannot be deleted until all objects have met retention. Locking the policy creates a project lien that blocks project deletion. Google also says the person responsible for removing that lien should be outside the IT accountability chain.

This maps well to the existing R63 GCS conditional-create pilot, which already models \`ifGenerationMatch=0\` and generation-bound readback. The registry still needs a stable semantic slot, signed custodian acknowledgement, fresh ReadLatest, publisher-only restore denial, and an independent floor; Bucket Lock alone does not supply those properties.

**Cost boundary:** Cloud Storage Always Free currently includes 5 GB-months of standard storage, 5,000 Class A operations, 50,000 Class B operations, and 100 GB of eligible outbound data transfer from North America each month. The storage allowance applies only in \`us-east1\`, \`us-west1\`, and \`us-central1\`; it is not a global or Turkey-region free allowance. Usage over the limits is billed on a paid billing account. A billing account is required even for the Free Tier. New users can obtain a 90-day Free Trial with $300 credit, but signup requires a valid payment method for verification; Google says no billing occurs during the trial unless the customer upgrades. If the trial ends without an upgrade, its projects/resources are stopped. Therefore this is **not a guaranteed permanent zero-cost deployment**. Cost-free operation is conditional on an eligible active billing account, region choice, and strict adherence to free quotas. No existing account eligibility, payment method, or billing state was checked.

**Administrative caveat:** a project owner or organization administrator can remove a project lien. R63 separation therefore requires that \`B\` cannot exercise those credentials or recover/impersonate the custodian administrator. The lien is a control, not proof of a separate operator.

Disposition: \`BEST_FIT_CANDIDATE / EXISTING_ADAPTER_PRECEDENT / OPERATOR_AND_BILLING_ACCESS_NOT_ESTABLISHED\`.

Official references:
- [Bucket Lock](https://docs.cloud.google.com/storage/docs/bucket-lock)
- [Use and lock retention policies](https://docs.cloud.google.com/storage/docs/using-bucket-lock)
- [Cloud Storage pricing and Always Free limits](https://cloud.google.com/storage/pricing)
- [Google Cloud Free Trial and Free Tier](https://docs.cloud.google.com/free/docs/free-cloud-features)

### 2. Backblaze B2 Object Lock — promising immutable object layer; atomic slot unresolved

Backblaze documents an Object Lock Compliance mode in which object retention cannot be removed or shortened by users before the retention date. It states that Object Lock has no extra feature charge, and its pricing page advertises the first 10 GB of storage as free. It supports S3-compatible and native APIs.

Two material boundaries remain:

1. Backblaze's Object Lock FAQ says that if a file is accidentally locked for too long, the way to remove the lock early is to close the B2 account. The account administrator is therefore a recovery/destruction authority and must be outside \`B\`'s administrative credential domain. An independent floor is still needed to detect loss or reset of the custodian account itself.
2. The reviewed B2 S3-compatible API reference lists Put Object and Object Lock calls, but this research pass did **not** establish support for an atomic create-if-absent precondition equivalent to GCS \`ifGenerationMatch=0\`. Do not assume that repeated writes to one object name are single-use: B2 supports file versions. This must be demonstrated from an authoritative API contract or an adversarial concurrent-write trial before B2 is considered for a consume slot.

Disposition: \`SECONDARY_CANDIDATE / COMPLIANCE_OBJECT_LOCK_DOCUMENTED / ACCOUNT_CLOSE_BYPASS / ATOMIC_CREATE_NOT_ESTABLISHED\`.

Official references:
- [B2 Object Lock](https://www.backblaze.com/docs/cloud-storage-object-lock)
- [B2 pricing](https://www.backblaze.com/cloud-storage/pricing)
- [B2 S3-compatible API operations](https://www.backblaze.com/docs/cloud-storage-call-the-s3-compatible-api)

### 3. Cloudflare R2 Bucket Locks — not sufficient as the sole custodian

Cloudflare advertises a free monthly allowance of 10 GB-month Standard storage, one million Class A requests, ten million Class B requests, and free egress. However, R2 requires an R2 subscription checkout and usage is billed monthly.

More importantly, the documented bucket-lock rules can be removed from the dashboard, CLI, or API; the configuration can be replaced with a new rule set. A principal with bucket-configuration permission can remove the retention rule before attempting deletion. Therefore R2 Bucket Lock does not provide the irreversible retention-policy boundary required for this R63 custodian when the same administrative principal can change the rules.

Disposition: \`REJECT_AS_SOLE_CUSTODIAN / MUTABLE_LOCK_CONFIGURATION\`.

Official references:
- [R2 Bucket Locks](https://developers.cloudflare.com/r2/buckets/bucket-locks/)
- [R2 pricing](https://developers.cloudflare.com/r2/pricing/)
- [R2 getting started and subscription checkout](https://developers.cloudflare.com/r2/get-started/)

### 4. Amazon S3 Object Lock — strong per-version compliance semantics; no cost/access proof here

AWS documents that in Compliance mode a protected object version cannot be overwritten or deleted by any user, including the account root, for the retention period. Object Lock requires S3 Versioning. The protection applies to the specific object version and does not prevent a new version or delete marker from being added, so a consumer must resolve the exact pinned version and maintain a separate latest floor. This pass did not establish a no-cost account path or independent operator access for Ario.

Disposition: \`TECHNICALLY_RELEVANT / PER_VERSION_ONLY / COST_AND_ACCESS_NOT_ESTABLISHED\`.

Official references:
- [S3 Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html)
- [S3 Object Lock considerations](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock-managing.html)

## R63 implications

- The existing GCS pilot remains the most direct technical continuation because it already models conditional create and generation-bound readback. No live GCS call or write is available in the current connected tool set, and no independent GCP project/operator was identified in this turn.
- Backblaze B2 may be a low-cost alternative for immutable receipt objects, but only after proving conditional single-use creation, account-level recovery boundaries, and an out-of-band independent latest floor.
- Cloudflare R2 Bucket Lock must not be graded as immutable custody if the publisher retains bucket-configuration permissions.
- Even a compliant WORM provider does not automatically solve the stable semantic intent problem, signed consume ACK, fresh ReadLatest, exact-once native CNG enforcement, or recovery from custodian-side rollback.
- Public blockchain read-only \`eth_call\` interoperability is not a substitute for a deployed, independently pinned consume registry and finalized state readback.

## Exact next prerequisites — no action performed

Before any provider write, obtain non-secret evidence for one selected external domain:

1. Provider/project/account identifier and independent custodian public-key fingerprint, pinned out-of-band.
2. Proof that \`B\`'s actual credentials cannot change IAM, retention, bucket configuration, credentials, account recovery, or the independently pinned verifier.
3. Proof of the custodian's own recovery/restore path and the separate floor that detects rollback or account loss.
4. An explicit cost boundary: existing always-free eligibility or trial terms, hard API-request caps where available, monitoring, region and storage quota; no paid upgrade without explicit approval.
5. An owner-authorized, synthetic-only Trial A–F plan. No real signer key, no new voting actor, no third-party approval role.

If any of these is missing, keep \`INDEPENDENT_CUSTODY=NOT_ESTABLISHED\` and \`HOLD\`. Do not repeat G8/G9-style local signer loops or mark a provider mock as a live custody pass.

## Observation provenance

- Research date: 2026-12-11.
- Source set: public vendor documentation linked above.
- Connected provider account state: \`NOT_INSPECTED\`.
- Provider provisioning, billing activation, credential creation, bucket/object writes, retention locks, and deletion tests: \`NOT_PERFORMED\`.
- GCS and Backblaze atomic consume-slot behavior in a real independent administrative domain: \`NOT_TESTED\`.
- Decision: \`HOLD / RESEARCH_ONLY / NO_REAL_KEYS / NO_TRUST_ACTIVATION / PRODUCTION=NO_GO\`.
