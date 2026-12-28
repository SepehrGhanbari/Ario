# CHSH Evidence Auditor v0.1 — Research-only

**Status:** `RESEARCH_ONLY / OFFLINE / READ_ONLY / NOT_INTEGRATED`

## Purpose in plain language

This small tool takes the four-setting count CSV from `ARIO–CHSH–001` and checks whether the supplied numbers agree with one another. It independently recomputes each correlation value, the CHSH sum, and a simple shot-noise standard error estimate.

It answers a narrow question: **"Do the counts, declared shot totals, reported correlations, and CHSH arithmetic fit together under the stated formula?"**

It does **not** answer: **"Are these counts authentic IBM records?"** That would require an independent re-query of IBM's job/result API and binding each returned result to the recorded job ID and backend. The v0.1 tool performs no network access and does not authenticate job IDs, status labels, backend metadata, or RU usage.

## What it checks

- Exact CSV header and exactly four distinct settings: `A0B0`, `A0B1`, `A1B0`, `A1B1`.
- Unique job IDs and one shared experiment ID/backend.
- All four outcomes are non-negative integer counts and sum to the declared `shots` value.
- Every reported `correlation_E` agrees with a fresh calculation from the counts.
- Job status and raw-count provenance labels match the declared CSV contract.
- Recomputes `S = E_A0B0 + E_A0B1 + E_A1B0 - E_A1B1` using exact fractions before rendering a decimal value.
- Computes an approximate standard error and normal 95% interval for shot noise only.

## How to run

From repository root:

```bash
python implementation/research/chsh_evidence_auditor.py docs/research/ARIO_CHSH_001_COUNTS_2026-12-28.csv
```

Run tests from `implementation/`:

```bash
python -m unittest tests.test_chsh_evidence_auditor -v
```

A valid input returns `PASS_PROCESS`, which means **internal consistency only**. Invalid or inconsistent input returns `HOLD` and a nonzero CLI exit code.

## Explicit boundaries

- `authority: NONE` is always returned.
- `source_authentication: NOT_PERFORMED` is always returned, including for a passing file.
- IBM status/job metadata are assertions in the CSV; they are not independently verified by this script.
- It does not certify a loophole-free or device-independent Bell test.
- It does not infer consciousness, cognition, identity, memory, randomness certification, or any property of Ario from the experiment.
- It does not modify Ario runtime, memory, trust, governance, or production paths.
- A caller can alter counts and recompute the correlation field while retaining internal consistency; this tool must still label the source unauthenticated. A test explicitly preserves this limitation.

## Ario relevance

This is a small, concrete exercise of five separate layers:

1. `RAW_OBSERVATION` — supplied counts;
2. `PROVENANCE` — operator-declared source label and job metadata;
3. `COMPUTATION` — independently recomputed values;
4. `INTERPRETATION` — a narrow comparison with the CHSH reference bound;
5. `LIMITATION` — explicit statements about what was not authenticated or tested.

The tool is a standalone research probe, not an Ario engine capability claim.
