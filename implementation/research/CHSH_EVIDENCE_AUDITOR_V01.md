# CHSH Evidence Auditor v0.2 — Research-only

**Status:** `RESEARCH_ONLY / OFFLINE / READ_ONLY / NOT_INTEGRATED`

## Purpose

The auditor checks the four-setting count CSV for `ARIO–CHSH–001`. It recomputes the correlations and CHSH sum and checks the CSV bytes against a caller-supplied SHA-256 pin.

It answers two narrow questions:

1. Do the counts, declared shot totals, reported correlations and CHSH arithmetic fit together?
2. Are the bytes identical to the exact file represented by the SHA-256 digest supplied by the caller?

It does **not** answer whether those bytes genuinely came from IBM. That needs independent retrieval of the IBM job results and binding every result to the recorded job ID, backend and execution metadata.

## Reference digest for the PR's current raw CSV

The currently committed file `docs/research/ARIO_CHSH_001_COUNTS_2026-12-28.csv` has SHA-256:

```text
ae2b4412fc1bb592716d879295ad2f2caf7adae1f81ee5552b43e70d8daa2c1f
```

This digest is a byte-integrity reference for that exact file version. For meaningful tamper detection, copy the expected digest from a separately retained or independently reviewed reference (for example, a reviewed commit record). Do not calculate a new digest from a file after receiving it and treat that as proof the file was unchanged.

## What it checks

- Caller-supplied SHA-256 pin is present and well-formed.
- Actual file SHA-256 matches the supplied pin exactly; a mismatch returns `HOLD`.
- Exact CSV header and exactly four distinct settings: `A0B0`, `A0B1`, `A1B0`, `A1B1`.
- Unique job IDs and one shared experiment ID/backend.
- All four outcomes are non-negative integer counts and sum to the declared `shots` value.
- Every reported `correlation_E` agrees with a fresh calculation from the counts.
- Job status and raw-count provenance labels match the declared CSV contract.
- Recomputes `S = E_A0B0 + E_A0B1 + E_A1B0 - E_A1B1` with exact fractions before rendering a decimal value.
- Computes a normal-approximation standard error and 95% interval for shot noise only.

## How to run

From repository root:

```bash
python implementation/research/chsh_evidence_auditor.py docs/research/ARIO_CHSH_001_COUNTS_2026-12-28.csv --expected-sha256 ae2b4412fc1bb592716d879295ad2f2caf7adae1f81ee5552b43e70d8daa2c1f
```

Run tests from `implementation/`:

```bash
python -m unittest tests.test_chsh_evidence_auditor -v
```

A matching pin plus internally consistent data returns `PASS_PROCESS`. A missing or mismatched pin, or inconsistent data, returns `HOLD` and a nonzero CLI exit code.

## Interpreting the SHA-256 pin correctly

A matching SHA-256 value proves only that the current file bytes equal the bytes represented by the supplied digest, assuming the digest itself came from a separately trusted/reviewed reference. If a user changes both the file and the digest, the check will match; the program cannot detect that by itself. A digest stored beside a file is not an independent trust root.

Therefore these outputs remain separate:

- `content_integrity=MATCHES_CALLER_SUPPLIED_SHA256_PIN`: byte equality to the caller's pin.
- `source_authentication=NOT_PERFORMED`: no proof that IBM generated the counts.
- `job_status_authentication=NOT_PERFORMED_CSV_ASSERTION_ONLY`: the Job status is a supplied CSV field, not independently fetched.
- `authority=NONE`: the tool cannot authorize an action.

## Explicit boundaries

- The raw counts are operator-transcribed from the IBM UI.
- No IBM API call or external network access is performed.
- Job IDs, backend, status and RU usage are checked for shape/consistency only.
- The experiment is not certified as a loophole-free or device-independent Bell test.
- No inference about Ario cognition, identity, memory, or consciousness is supported.
- The tool does not modify Ario runtime, memory, trust, governance, or production paths.
- A newly altered CSV with a newly supplied digest can still pass arithmetic checks; the digest must be retained independently to detect post-pinning changes.

## Ario relevance

This bounded probe demonstrates five distinct layers:

1. `RAW_OBSERVATION` — supplied counts;
2. `PROVENANCE` — operator-declared source and job metadata;
3. `CONTENT_INTEGRITY` — byte equality against a separately supplied pin;
4. `COMPUTATION` — independent recomputation of correlations and S;
5. `INTERPRETATION_AND_LIMITATION` — a bounded comparison with the CHSH reference bound and explicit non-claims.

It is a standalone research tool, not an Ario engine capability claim.
