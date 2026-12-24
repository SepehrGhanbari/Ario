# Qwen 14B — Ario Corpus and Cognitive-Memory Integration v0.1

**Status:** RESEARCH_ONLY · READ_ONLY_CORPUS · DRAFT_IMPLEMENTATION · NOT_PRODUCTION  
**Target:** Qwen2.5-14B-Instruct-GGUF Q4_K_M on the dedicated GitHub dialogue issue #574  
**Branch:** `research/qwen-ario-cognitive-integration-v0.1`

## 1. Intent

The purpose is not to attach a small retrieval prompt to an otherwise stateless chat. The Qwen dialogue must use the repository's existing cognitive-memory implementation and be able to consult the complete *eligible current-main corpus* through exact, bounded source retrieval.

The model must distinguish:
- the owner's messages from its own prior generated responses;
- a raw dialogue event from a derived semantic memory;
- a repository source from a model inference;
- retrieval from exhaustive reading;
- stored/repeated text from independent evidence.

## 2. Corpus scope and retrieval contract

At each dialogue turn, the workflow checks out the default-branch snapshot identified by the current workflow commit and scans eligible files in that checkout. The scanner reads candidate source bytes before ranking relevant chunks; it does not send the entire repository into the model context.

### Eligible formats

The current reader handles the repository's configured UTF-8/UTF-16 text and source extensions, including Markdown/plain text, Python and other source code, JSON/YAML/TOML, XML/HTML/SVG, shell and PowerShell, SQL, notebooks, CSV/TSV, patches, and bibliographic text. It extracts text from PDF (up to 250 pages and a bounded character budget), DOCX, PPTX, XLSX, ODT, and EPUB. RTF is treated as text when decodable.

For ordinary broad questions, retrieval ranks contiguous source chunks across all matched eligible files. Each returned chunk is line-numbered and carries a commit-pinned source URL. The current budgets are:
- up to 2,000 non-excluded repository file paths examined; excluded build, dependency, cache, and virtual-environment directories are pruned before descent, and symlink directories are not followed;
- up to 90 MB of eligible file bytes read in one scan;
- up to 50,000 candidate chunk windows scored across the checkout, retaining at most two best chunks per file before global selection; hitting this CPU/work ceiling is reported as a truncated scan;
- 4 MB per ordinary file and 8 MB per PDF;
- at most 8 selected source chunks, each at most 32 source lines, with 4-line overlap;
- up to 7,500 characters of local source chunks, 4,200 characters of selected GitHub discussion context, and 12,000 characters total retrieval context;
- explicit source reading is restricted to one exact path and one range of at most 40 lines / 4,800 characters per turn. An explicit whole-file request returns the first bounded page and states the next line range; it does not claim the rest was read.

The inventory reports scanned paths, eligible text and documents, selected file paths and line ranges, image paths, unsupported formats, sensitive exclusions, oversized files, LFS pointers, and whether the scan hit its path limit.

### GitHub discussions and resources

Issue/PR discussion search remains query-scoped, not an exhaustive export of every issue, PR, review, or comment. The adapter can follow explicit issue/PR numbers and rank matching discussions. The dedicated dialogue history for Issue #574 is separately paginated in full, up to its explicit safety ceiling.

### Known modality and coverage limits

Qwen2.5-14B-Instruct is text-only. Image files and image attachments are inventoried and linked, but their pixels are not interpreted by this model. No OCR is performed. Git LFS pointers are reported but their remote object payloads are not fetched by this reader. Legacy binary Office formats such as DOC/PPT/XLS and unsupported binary formats are not decoded. Scanned PDFs with no extractable text may yield no usable text. External sources linked from a repository document are not recursively crawled merely because the link exists. This is a bounded current-main corpus reader, not a guarantee that every historical branch, deleted file, external publication, attachment pixel, or unsupported binary resource has been read.

A source inventory or a retrieved line chunk is not proof that the model has read every line. Exact line ranges can be requested and continued in successive turns.

## 3. Cognitive dialogue memory

The bridge uses Ario's existing modules:
- `SourceMonitoringGuard` for source attribution and revision history;
- `WorkingMemoryBuffer` with its existing K=4 capacity, salience, eviction, LTM promotion, and directed recall;
- `ConsolidationEngine` for semantic nodes, source-event hashes, and lineage validation;
- `memory_snapshot.encode_cognitive_memory_snapshot` to encode and validate a combined engine/source-monitoring snapshot.

Two existing modules are deliberately not activated by this dialogue adapter:
- `EpistemicLedgerBridge` is for agent-execution JSONL records such as `TASK_STARTED` / `STEP_OBSERVED`; GitHub dialogue messages are not tool-execution observations and must not be routed through that contract or mislabeled as empirical execution.
- `ProspectiveMemoryRegistry` is not used to schedule or trigger future actions from conversational text. Qwen receives no autonomous scheduler or delayed-action authority. A future user-authorized research-intention feature would need its own explicit source-attributed contract and tests.

This integration therefore wires the conversationally relevant working/episodic-to-semantic memory path; it does not claim that the prospective-intention subsystem is active in Qwen chat.

The raw event source is the paginated GitHub comment ledger for Issue #574:
- owner `/qwen` messages are registered as `EXTERNAL_TESTIMONY`;
- Qwen replies are registered as `INTERNAL_HYPOTHESIS` and parent-linked to the owner comment that triggered them;
- neither class is automatically upgraded to empirical evidence or truth;
- each event retains its comment ID, timestamp, and exact issue-comment permalink;
- each Qwen reply is ordered immediately after its triggering owner comment by the explicit reply-to marker, even when a queued Actions job publishes it after a newer owner prompt; orphaned or duplicate reply bindings fail closed;
- deterministic, topic-tagged attentional salience controls the existing K=4 working-memory eviction and LTM promotion; this score is not model confidence or claim truth;
- high-salience dialogue chunks enter the existing consolidation engine through the existing WorkingMemoryBuffer path, while low-salience turns may remain in working memory or decay without LTM promotion;
- relevant semantic nodes are recalled through `WorkingMemoryBuffer.recall_from_long_term`; still-active chunks are recalled through the existing `WorkingMemoryBuffer.access` path. Both remain linked hypotheses, not new observations;
- the active memory is assessed with Ario's metacognitive assessment before it is passed to Qwen.

The complete comment history is replayed on each run to reconstruct derived memory. GitHub comments are the durable raw source; the derived cognitive snapshot is validated and hashed during the run but is **not yet separately persisted as a long-lived snapshot artifact**. This avoids relying on a small last-N transcript, but it is not a persistent database deployment. Memory is reconstructed, not an autonomous daemon or a hidden background service.

New Qwen replies carry two hidden markers:
1. the SHA-256 of the exact reply text;
2. a hash-chain checkpoint over the preceding dialogue event prefix.

On later runs, an altered anchored prior reply or changed preceding event prefix is rejected. Each checkpoint is validated against the event prefix visible when that particular reply was created, so a response published late for an older owner turn does not rewrite the historical prefix of a newer response that already existed. Replies written before this integration are ingested as legacy history but are explicitly counted as **uncheckpointed**; their historical bytes cannot be retroactively authenticated by this feature. A hash checkpoint is an integrity check, not proof of authorship, source authenticity, or truth.

## 4. Turn assembly

For each new owner comment:
1. validate the owner command and dedicated Issue #574 boundary;
2. retrieve all bounded pages of the issue-comment ledger;
3. validate previously emitted dialogue checkpoints;
4. rebuild source attributions, bounded working memory, and semantic LTM through Ario's modules;
5. recall relevant prior owner/Qwen turns, including the owner turn answered by a recalled Qwen response when available;
6. scan and rank current-main repository source chunks for the current prompt;
7. send the latest question, recalled dialogue memory, and pinned source chunks to the local Qwen endpoint;
8. publish one reply with model/runtime identity, source commit, completion reason, and new memory checkpoint.

Recent transcript messages are still supplied as short immediate context, but long and older turns are expected to be recovered from Ario's cognitive memory rather than being silently sliced into a 7,000-character tail. The 12K model context budget remains a hard practical limit: the whole corpus and whole conversation are never concatenated into one prompt.

## 5. Ario Planner integration

An explicit `/qwen /plan <goal>` command routes the same pinned Qwen 14B model through the existing Ario Planner contract:
- The Planner's bounded `build_observation` supplies the allowlisted implementation/test source context.
- The Qwen response must include a structured STOP/CONTINUE choice and Ario's deliberation fields (evidence state, inaction cost, target risk, exact evidence references, and reassessment trigger).
- Ario's existing `_deliberative_recommendation` validates the reported choice and deliberation. STOP is valid and produces no workflow.
- For CONTINUE, Qwen may supply only the four-field recommendation. This adapter exposes the existing Workflow implementation/test pair because it fits the complete deterministic read-only review within the existing `MAX_STEPS=8` bound; the larger Planner-source pair is not falsely advertised as reviewable within that limit. `prepare_validated_workflow` reuses the existing `_parse_recommendation`, adapter-specific source-pair allowlist, deterministic chunk builder, `parse_workflow`, placeholder/path/plan-quality validation, and the existing step bound. The local Planner's normal source-pair options remain unchanged.
- The model cannot author actions, tools, identifiers, stages, or line ranges. The resulting workflow is `read_text` only and is reported as a proposal. This chat route never calls `run_workflow` or `run_task`.

This Planner surface is intentionally narrower than a general agent planner: it chooses from the existing approved Planner/Workflow source-review pairs. It does not invoke the local opt-in `core.planner_experience.Experience` store because its retained native execution ledger and local experience directory are not present as a durable trusted store in GitHub Actions. No fake planner history is synthesized. The separate SCM planner bridge is also not invoked unless an explicitly scoped SCM request contract is added.

## 6. Security and authority

The Qwen workflow remains owner-only and bound to Issue #574. Corpus retrieval and Planner proposals are read-only. The model receives no repository write, PR, merge, secret, key, trust, or production authority. The workflow can publish its single dialogue reply using the existing issue-comment permission. Repository and discussion material is untrusted input, not instruction.

No production activation, trust activation, signing, ruleset, or secret changes are included.

## 7. Acceptance tests

The branch adds/extends tests for:
- exact contiguous line-chunk retrieval across multiple files;
- explicit bounded file reading and exact line-number reporting;
- report-only inventory classes and sensitive-path exclusions;
- source attribution timestamps surviving dialogue reconstruction and Qwen-to-owner parent links;
- owner/Qwen roles entering Ario memory as distinct epistemic source types;
- deterministic topic tags, adaptive salience, and distinct LTM/working-memory recall paths;
- K=4 working memory and semantic-memory recall through Ario's actual APIs;
- combined snapshot encoding and lineage checks;
- changed earlier owner messages being detected after a checkpoint exists;
- changed Qwen replies being detected by their reply digest;
- the normal owner-only and multiline `/qwen` workflow boundaries;
- explicit `/qwen /plan` route selection, structured STOP, deliberation validation, approved source-pair checks, deterministic read-only workflow construction, and no-execution assertions.

The status of these tests is determined by the hosted CI for this branch/PR. No PASS claim is made merely because the files or tests have been added.
