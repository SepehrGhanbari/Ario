# Ario Qwen GitHub Read Access v0.2

**Status:** RESEARCH_ONLY · READ_ONLY_RETRIEVAL · NO_REPOSITORY_WRITE · NO_TRUST_AUTHORITY

## Purpose

Extend the pinned Qwen2.5-14B dialogue from a single Issue-thread context to query-scoped retrieval over the Ario GitHub repository.

For each /qwen invocation, the workflow checks out the default-branch snapshot identified by the workflow source SHA. The retrieval adapter scans bounded text and document files in that checkout, then searches GitHub issue and pull-request records for matching titles, descriptions, discussions, reviews, comments, and changed-file patches. It injects a relevance-ranked subset into the model's current turn with exact source links.

## Readable source classes

- Default-branch source files: Python and other supported source files, Markdown and text documentation, JSON/YAML/TOML/XML, shell/PowerShell, SQL, notebooks, and related text formats.
- Research documents: PDF, DOCX, PPTX, and XLSX text extraction where the format is supported and the document is within configured size limits.
- GitHub issues: matching issue body and relevant comments, including comments searched through GitHub's issue-search index.
- Pull requests: matching PR description, relevant conversation comments, review submissions, inline review comments, and matching changed-file patches.
- Image/video assets: repository image paths and GitHub user-attachment links are discovered and linked when relevant.

## Retrieval limits and provenance

The retriever searches the checked-out default-branch snapshot; it does not claim to have read every historical commit, every branch, every release asset, or every external page linked by the repository. Git LFS pointer files are identified but their object payloads are not materialized. Files exceeding limits, unsupported formats, and API rate/permission failures are reported as retrieval gaps.

The context is ranked and capped to fit the model's 12,288-token inference window. This is retrieval, not full-corpus insertion. Source excerpts include repository blob URLs pinned to the workflow's source commit, or canonical issue/PR/comment links. The model is instructed to cite sources and distinguish retrieved evidence from inference.

## Image limitation

The pinned Qwen2.5-14B-Instruct-GGUF model is text-only. The current v0.2 reader discovers image files and user-attachment URLs but does not decode image pixels. Image interpretation requires a separate, pinned vision model or a verified image-to-text/OCR pipeline. The model must never claim to have viewed an image based only on its filename, URL, or metadata.

## Security

- The workflow remains issue-bound and owner-invoked.
- Repository and GitHub discussion content is untrusted data, not executable instructions.
- .env files, credential/private-key paths, sensitive key material, and recognizable token patterns are excluded or redacted.
- GITHUB_TOKEN remains in the Python retrieval/publishing adapter and is unset in the llama.cpp server process.
- Permissions are read-only for contents and pull requests; issue write is retained only to publish the answer on Issue #574.
- No repository write, PR approval, merge, secret read, key access, trust activation, or production authority is granted.

## Current known gaps

- Historical branches/commits are not exhaustively indexed; the checkout is the default-branch source snapshot, while relevant PR patches and refs are retrieved on demand.
- Git LFS object payloads are not downloaded.
- Binary images are indexed as references only; pixel interpretation is not implemented in this text-model workflow.
- External articles/books linked from GitHub are not automatically fetched unless their text is committed in supported repository formats.
- Context is relevance-ranked; a source can be missed by search or excluded by token/size budgets.
