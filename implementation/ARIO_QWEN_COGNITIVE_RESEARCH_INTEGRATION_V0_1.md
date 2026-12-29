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

The execution route also uses `EpistemicLedgerBridge`, but only after Ario's Agent has actually emitted its own JSONL execution ledger:
- the bridge reads the ledger under its exact SHA-256 pin and does not mutate the source ledger;
- `TASK_STARTED` goals enter as `EXTERNAL_TESTIMONY`;
- replayed `STEP_OBSERVED` records enter as `LEDGER_REPORT / REPORTED_UNVERIFIED`, not authenticated empirical observations;
- derived semantic nodes remain `RECORDED`; repeated reports do not promote themselves to `SUPPORTED`;
- the combined engine/source-monitoring snapshot is validated and written as a separate run artifact.

GitHub dialogue comments are not tool-execution observations and are never routed through `EpistemicLedgerBridge`.

`ProspectiveMemoryRegistry` remains non-activating in this route. The bridge counts reported task finishes but does not trigger queued intentions; Qwen receives no autonomous scheduler or delayed-action authority. A future user-authorized research-intention feature would need its own explicit source-attributed contract and tests.

This integration therefore wires both the conversational working/episodic-to-semantic memory path and a separate, report-only Agent execution-ledger memory path. It does not claim that prospective intention scheduling or every other cognitive subsystem is active in Qwen chat.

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

The complete comment history is replayed on each run to reconstruct conversational memory. GitHub comments are the durable raw source; this dialogue-memory snapshot is validated and hashed during the run, but it is not a long-lived database deployment. Separately, an explicit `/execute` run writes its Agent JSONL ledger and the SHA-pinned, bridged cognitive-memory snapshot as GitHub Actions artifacts with a 14-day retention period. These are inspectable run artifacts, not a persistent database or background service.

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
8. for an explicit `/execute` request only, validate and run the bounded Planner → Workflow → Agent path, bridge the resulting execution ledger into report-only cognitive memory, and return the actual observations to Qwen for a second-stage review;
9. publish one reply with model/runtime identity, source commit, completion reason, and new dialogue-memory checkpoint.

Recent transcript messages are still supplied as short immediate context, but long and older turns are expected to be recovered from Ario's cognitive memory rather than being silently sliced into a 7,000-character tail. The 12K model context budget remains a hard practical limit: the whole corpus and whole conversation are never concatenated into one prompt.

## 5. Ario Planner, Agent and Workflow integration

Two commands have deliberately different authority:

- `/qwen /plan <goal>` invokes Qwen's structured deliberation and the existing Ario Planner validators, then returns a deterministic read-only workflow proposal. It does not execute.
- `/qwen /execute <goal>` is a separate, explicit owner-authored request. It runs the same Qwen Planner turn, and continues only if Ario validates a `PLANNER_PLAN_READY` result. A Planner STOP, invalid deliberation, missing evidence, or validation error stops before execution.

For the explicit execution route:
- The Planner's bounded `build_observation` supplies the allowlisted implementation/test source context.
- Qwen must return a structured STOP/CONTINUE choice and Ario's deliberation fields (evidence state, inaction cost, target risk, exact evidence references, and reassessment trigger).
- Ario's existing `_deliberative_recommendation`, `prepare_validated_workflow`, path checks and workflow parser validate the model report. Qwen cannot author tools, task IDs, stages, line ranges or executable actions.
- The model-proposed review remains restricted to the approved `implementation/ario_workflow.py` / `implementation/tests/test_workflow_runtime.py` pair. Ario constructs the deterministic `read_text` actions.
- Only after the owner-authored `/execute` command and a validated plan does the adapter call the existing `ario_workflow.run_workflow`, which delegates stages to `ario_agent.run_task`.
- Ario appends one fixed regression stage, conditional on all source-review stages completing. That stage runs eight pre-existing allowlisted modules through the Agent's `run_tests` tool: `test_planner_runtime.py`, `test_agent_runtime.py`, `test_workflow_runtime.py`, `test_ario_qwen_cognitive_memory.py`, `test_cognitive_memory_integration.py`, `test_ledger_memory_bridge.py`, `test_memory_consolidation.py`, and `test_working_memory.py`. These exercise the existing Planner, Agent, Workflow, cognitive-dialogue memory, ledger bridge, consolidation and working-memory contracts. The test module names and actions are added by Ario, not authored by Qwen.
- The JSONL Agent/Workflow event ledger is hashed and replayed through `EpistemicLedgerBridge` with the expected SHA-256 pin. Its source attribution and semantic nodes preserve `EXTERNAL_TESTIMONY`, `LEDGER_REPORT / REPORTED_UNVERIFIED`, and `RECORDED` states; no task-finish report triggers a prospective intention.
- The validated combined cognitive-memory snapshot and raw Agent ledger are uploaded as separate run artifacts with 14-day retention. They remain run-scoped evidence, not a durable service.
- The exact execution result and bridge audit summary are then passed back to the same pinned Qwen 14B CPU process for a second-stage review. The final answer includes the deterministic execution receipt, bridge summary and snapshot hash as well as Qwen's analysis.
- If execution stops, the actual failed stage and step remain visible. A passing test module establishes only that module's test result in that run; it is not proof of the whole Ario architecture.

This is a bounded executable integration slice, not a claim that every Ario subsystem is active. It does not invoke the local opt-in `core.planner_experience.Experience` store because its retained native Planner experience directory is not present as a durable trusted store in GitHub Actions. No fake Planner history is synthesized. The separate SCM planner bridge and prospective-intention scheduling remain outside this route and require their own explicit contracts and tests before inclusion.

The route remains CPU-only and grants no repository-write, repair, merge, secret, key, trust, signer, ruleset or production authority. The owner command authorizes only this named, bounded read-only review workflow and its fixed eight-module regression suite.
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
- owner-only and multiline `/qwen` workflow boundaries;
- separate `/plan` and `/execute` command parsing;
- Planner STOP and deliberation validation before any execution;
- rejection of model-authored non-read-only actions;
- owner-explicit execution gate;
- deterministic handoff into Ario's existing Workflow and Agent runtime;
- fixed eight-module Planner/Agent/Workflow/cognitive-memory regression stage, ledger generation, hashing and execution receipt;
- SHA-pinned EpistemicLedgerBridge ingestion of Agent JSONL events;
- preservation of EXTERNAL_TESTIMONY, LEDGER_REPORT / REPORTED_UNVERIFIED and RECORDED statuses;
- proof that task-finish reports do not trigger prospective intentions;
- combined cognitive-memory snapshot encoding, hashing and artifact retention;
- returning the actual Agent/Workflow observations and bridge audit to Qwen for post-execution analysis;
- no repository writes and no execution from the plan-only route.

The hosted CI result for this branch determines whether these tests pass. No PASS claim is made merely because the files or tests have been added.