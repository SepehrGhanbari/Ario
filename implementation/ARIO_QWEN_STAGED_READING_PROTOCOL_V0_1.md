# Ario Qwen — staged source-reading protocol v0.1

**Status:** RESEARCH_ONLY · READ_ONLY · NOT A completeness certificate

## Purpose

The repository reader performs query-scoped retrieval. A large request spanning several concepts must not be treated as proof that every relevant source was read. This protocol makes long research work inspectable in small, repeatable steps.

## One-file, one-range requests

Use an exact repository-relative path and a range of at most 40 lines:

```text
/qwen Read only this source range: Resources/ARIO_LIVING_ARIO_STAGES_10_28/LIVE_DIALOGUE_SELFHOOD_SOCIAL_COGNITION_EN_FA_2026-12-05.md LINES 1-40.

For this range only:
1. State the exact source path and returned line range.
2. Extract the author's definition/claims without paraphrasing away key distinctions.
3. Quote up to three short passages with their actual line labels.
4. Explain what this range does and does not establish.
5. List unresolved points for the next range.
Do not synthesize other files or claim to have read the whole document.
```

For the next chunk, repeat the same exact path and request the next non-overlapping range, for example `LINES 41-80`. Supported range size is 1–40 lines inclusive. Persian digits and Persian range wording are supported too.

If the requested range is too large, outside the file, or clipped by the context budget, the reply must say so. It must not silently describe the partial text as complete.

## Multi-concept studies

For a request covering several concepts (for example identity, ego/selfhood, relationship, and society), use separate stages:

1. Build a source map and choose the primary source for one concept.
2. Read the source in bounded line ranges and record its definition and caveats.
3. Read the next concept without merging the definitions prematurely.
4. Compare the concepts only after their individual source readings are complete.
5. Critique the resulting conceptual map, including counterexamples and unresolved questions.

At the end of each stage, keep a short ledger:

- Completed: sources and line ranges actually supplied to the model.
- Pending: identified sources not yet read.
- Unresolved: claims requiring another source, an experiment, or external literature.

## Output and evidence discipline

The model's output budget is finite. If an answer is incomplete, continue in a new turn rather than compressing or pretending it is complete. Every source-backed claim needs the exact retrieved source link. Repository inventory counts, relevance scores, and file matches are not counts of sources fully read. Images are only inventoried by the text-only Qwen runtime; their pixels require a separate vision review. Linked external articles and books are not automatically fetched merely because a URL appears in a repository file.

The protocol grants no repository-write, review, merge, secret, key, trust, or production authority.
