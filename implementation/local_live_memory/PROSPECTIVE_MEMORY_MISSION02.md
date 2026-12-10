# Prospective memory — Mission 02 (Issue #512)

Bounded source correction on the existing #451 integration branch, not archive migration or production activation.

- Keep v1 journal format and legacy automatic ID derivation. Registration is a new occurrence, not an upsert. Reusing an ID, including exact retries or terminal IDs, is rejected. A new occurrence with the same description/predicate requires a fresh explicit ID. #451/#466 ChatProspective callers already use UUIDs and enforce separate 200-record and byte limits.
- Count must be an exact integer matching the records; duplicate IDs and pending counts exceeding either saved or explicitly requested capacity are refused. Valid old journals remain readable; malformed snapshots are not silently repaired or pruned.
- Derived ordered pending-only index is rebuilt from original records on load. Registration, cue evaluation, expiration and pending queries no longer traverse terminal history. Terminal records remain available by ID with origin in the existing snapshot. Explicit historical queries, snapshot load/save and resident history still scale with history; mutable payload aliasing, lifecycle event history, authenticity and rollback resistance are not addressed.

## Evidence

Baseline core blob 2ee8f003deff7f8151e65dc2fda20cc1146c1c44 and test blob 57ae2f995cdbb548be749e533ba574a42112ba4e match examined #451/#466/main versions. Executed on separate Windows copy of #466 V3 export, no active session changes or model calls.

- RED: 16 failed, 11 passed (3.59 s).
- GREEN: 27 passed (2.53 s).
- Compatibility: 116 passed, 1 failed (12.60 s); symlink test fixture creation failed with WinError 1314, reproduced on unchanged export. Not full regression pass.
- Tested core blob 5e547d9e94f8fd082000adb6eac9b92304d7309a; tests 7fe68a7880bdf059172e70a78feba4a831a43474; LF patch SHA-256 84bbfb28088e1060c59a429bad327686572d89a855de031ee30c2881b1013f25.

## Remaining archive seam (F1)

Reuse #466 pinned original-file, adoption and retrieval interfaces, not a second archive engine. V1 is a rewritten snapshot, not a complete append-only lifecycle history. Future offline migration must pin exact original snapshots, retain opaque bytes and origin, and verify a nominated immutable receipt before active-history compaction. A derived lookup should map intention ID to pinned original file/record and verify positives; an index miss is not proof of absence. Registration must reject IDs in retained history before admitting a new occurrence. Pending state and bounded derived lookup must reconstruct from validated originals; stale/incomplete coverage must refuse compaction/admission rather than erase or invent. Preserve explicit history lookup, terminal status and provenance; never replay old cues as new authority. #466 lacks a validated prospective-journal migration/consumer, so disk/resident-history reduction and live activation are NOT ESTABLISHED. No deletion/migration performed.

Keep #512 open for review, exact-head CI and remaining archive seam. No claim of cognitive learning or live migration.
