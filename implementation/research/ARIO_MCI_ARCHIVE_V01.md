# ARIO-MCI archive v0.1 — design and synthetic prototype

Status: RESEARCH_ONLY / NOT_RUNTIME_INTEGRATED. Based on #451 exact reviewed head
88a995154161511a7a15900e29d37d06d99f7afc and the fourth Greptile review
(https://github.com/SepehrGhanbari/Ario/pull/451#issuecomment-7260813044).
The contract is at https://github.com/SepehrGhanbari/Ario/pull/451#issuecomment-7261272690.
PR #460 remains independent. No modification to the live archive, current
Planner or execution path; tests use disposable synthetic directories.

## Stage 1: immutable byte batches and stable references

The existing retained experience binds native ledger byte prefixes using SHA-256.
Do not replace those historical identities with new hashes. For a legacy LF
JSONL source, the proposed compatibility adapter partitions the exact bytes
at LF boundaries; no decoding/re-encoding, normalization or rewriting.
The prototype accepts complete batches of original bytes (max 16 MiB each).
It preserves blank lines, CRLF, invalid UTF-8 and malformed records as bytes.
It does not claim to parse arbitrary archive formats or ingest a live file.
Existing ledger_streaming.py serves a different interface (text logical lines);
this prototype needs raw byte offsets and literal LF boundaries, so it reuses
the existing bounded regular-file reader rather than the text splitter.

- SourceRef = source_id, manifest generation digest, segment content SHA-256,
  global byte start/end, exact physical-record SHA-256. The same bytes in two
  logical positions retain two distinct references, even when deduplicated on disk.
- Manifest node = version, source identity, parent digest, sequence, global start,
  byte count, LF count, segment digest. Hash of deterministic canonical JSON
  identifies each immutable generation. Every generation adds one segment.
- The caller pins an explicit head. No automatic latest selection, and a head
  must not be inferred from the presence of files. Snapshot verification checks
  source identity, continuity and the manifest hash chain. Segment bytes are
  verified on read. An older pin remains readable after new commits.
- verify_legacy_prefix hashes the concatenated original bytes up to the old
  length; missing data raises an error, not a false claim of absence. The
  old native prefix digests can therefore be checked without rewriting records.
  This is a compatibility primitive, not yet the legacy Experience adapter.

## Publication and interruption

1. Construct a complete original-byte batch, bound it, and reject an unfinished
   suffix without touching the input. A later ingestion adapter must retain and
   report the original unfinished suffix; no truncation or automatic execution.
2. Write a same-directory temporary segment, sync, publish with no-replace
   hard link. Publish the immutable manifest node in the same manner only after
   the segment is published. Existing identical bytes are idempotent.
3. Return the newly pinned head. If the process fails before publication,
   the old head remains unchanged. An orphan segment or manifest is not
   automatically included. Explicit retry with identical parent/bytes produces
   the same identity. Head adoption is a separate future responsibility.
4. Temporary files are ignored by readers. No automatic removal of committed
   history, orphan artifacts, or interrupted execution locks.

Supported scope: cooperative single publisher, local regular files,
filesystem support for no-replace hard links, no hostile concurrent directory
modification. No directory fsync durability guarantee, no independent
anti-rollback, no multi-writer authority, and no automatic recovery of a
partially written native execution ledger. An explicit stale head can fork;
the prototype refuses to pick a winner. Do not confuse content identity with
authenticity, freshness or proof of execution.

## Read API and coverage

open_snapshot(head) returns a verified metadata catalog. Missing or malformed
manifest causes explicit failure. scan_original(snapshot, cursor, max_segments)
reads up to 1–4 bounded segments (default 256, max 1,024 records and 16 MiB returned bytes per page) with no derived/index input and returns exact
SourceRef/bytes pairs, per-segment coverage, continuation bound to source/head,
and before/after byte counts outside this page. Cursors can resume inside a segment; they are positions, not proof of earlier coverage. A missing or corrupt
segment is an explicit coverage gap, not a negative search result; other
segments remain readable. Completion applies to the page only. The consumer
must accumulate coverage across pages. read_original checks exact record
boundaries and digest, not an arbitrary byte slice. The same snapshot can be
used for fresh derivation without consulting earlier conclusions.

This is a finite prototype, not unlimited memory: max 10,000 manifest nodes,
max 16 MiB per segment, max four segments per page. Metadata traversal is O(N)
and repeated per call. A segment is verified as a bounded byte image before records are extracted; repeated pages within it reverify the segment. Record and returned-byte budgets bound the output. A future measured implementation should checkpoint metadata traversal and use a disposable index for fast lookups. No aggregate data-byte ceiling comparable to the old 16 MiB whole
ledger reader is imposed, within the catalog bound. The archive code has no
model calls, SQLite index, semantic parser or query-driven retrieval.

## Next stages (not implemented)

- Stable legacy import with streaming verification, explicit tail receipt,
  external head pin, and a format-aware adapter for old retained
  DECISION/OUTCOME records. Preserve old path-based scope IDs and prefix hashes;
  do not remap scope silently.
- Transaction-like single-writer journal / adoption state machine, generation
  checkpointing and before/after source-sync fault injection. Whole workflows
  in a segment where feasible; if reservation won't fit, rotate before starting.
  Keep outcome and native finish separate and explicitly unresolved when absent.
- Rebuildable SQLite index (not authority) keyed by original references, scope,
  pair, conditions, outcome. Verify snapshot identity and coverage before using
  a negative gate answer. Differential tests against complete original scan.
- Planner selection: DERIVED / COMPARE / ORIGINAL_SEARCH / ORIGINAL_SCAN;
  optional consultation with causal engine. Distinguish source bytes, attributed
  report and typed causal evidence; never promote logs to exact population laws.
  Fresh scan must bypass derived selection AND prior summaries. Keep prior and
  new derivations append-only; compare after fresh derivation is frozen.

## Synthetic tests

Run from implementation:
    python -m pytest -q tests/test_ario_mci_archive_v01.py

Tests cover stable offsets across segments, byte preservation including CRLF
and Unicode separator, legacy prefix digest, pinned pagination, explicit gaps,
tampered references and manifests, duplicate byte batches at distinct logical
positions, simulated fsync and publication failure, orphan retry, fork semantics,
incomplete batch refusal, scaled segment-limit crossing, byte/record budgets and intra-segment continuation. Fault injection
is not a physical power-loss test. CI must be verified at the exact head;
the previous #451 review does not certify this new prototype.
