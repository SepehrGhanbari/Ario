# Ario Cognitive Research Consolidation & Live Integration
2026-12-05 | **v0.1 — inventory in progress / phase 0 started / RESEARCH_ONLY**
هدف: تجمیع قابلیت‌های موجود در یک مسیر اجرایی، بدون موتور یا حافظه موازی. This is a living coordination document, not a completed audit, runtime release, authority change or assertion of subjective experience.

## 1. Reproducible source baseline / خط پایه
- [main](https://github.com/SepehrGhanbari/Ario/commit/57f1674d790ff21e6d6923409573217739deb5b1) observed via branch API: `57f1674d790ff21e6d6923409573217739deb5b1`; tree `a6c1b26aaeb64b7a2d1d13d92d13d990a1e2d049`. Recursive tree returned 1,012 entries, not truncated (includes directories; not 1,012 files).
- Isolated coordination branch `integration/cognitive-consolidation-20261205` created from exact baseline. No existing PR branch changed. Main is not the latest live package.
- [#451](https://github.com/SepehrGhanbari/Ario/pull/451) OPEN/DRAFT, head `7b19a48c76ba3540c585bf675969472d00f67bde`, 25 changed paths. Archived runtime/P0 patches are NOT automatically executable. Historical exact-head CI for older heads does not establish patch integration. Source: retained experience, local_live_memory, checkpoint manifest.
- [#460](https://github.com/SepehrGhanbari/Ario/pull/460) OPEN, first observed head `617b52b7d8386f3fa6d8da4d968fb9ac00f5d458`, later observed `f93abafe7ff15731a1cb02e2035518a56622ca54` (289 changed files). Concurrent advance confirmed; source readbacks below refer to first pin only. A later-listed v56 path returned 404 at first pin; do not treat it as a source defect or mix the trees. Re-pin and inspect successor changes.
- [#466](https://github.com/SepehrGhanbari/Ario/pull/466) OPEN, stacked on #451 branch, head `f8d3d1143c85d7b0bc5b52dd4f631299537eeea7`, 229 changed paths including shared SCM/Planner/critique/self-audit. Not a clean standalone MCI diff against main; compare common ancestry before import.
- [#495](https://github.com/SepehrGhanbari/Ario/pull/495) OPEN, `dc4cf9ad90b757035d2a7d8664f7debe6c9f2f40`, 17 paths; seven original lab ZIPs plus notes. Reported reproducibility is historical, not rerun here.
- [#498](https://github.com/SepehrGhanbari/Ario/pull/498) OPEN, `f9505edf95c3aa5a08b4133cd9f777de5070b6ba`, 16 paths. Six JS suites and reports, stages 10–28 retained notes, epistemic symmetry, causal affect. Handoff [pinned](https://github.com/SepehrGhanbari/Ario/blob/f9505edf95c3aa5a08b4133cd9f777de5070b6ba/Resources/ARIO_LIVING_ARIO_STAGES_10_28/PROACTIVE_CARE_CONSOLIDATED_HANDOFF_EN_FA_2026-12-05.md) blob 0305f6e84d5bd1dd358536ee53ddbeb26e522a50.
- [#510](https://github.com/SepehrGhanbari/Ario/pull/510) MERGED; PR head `446d461ad077ec2fb2966a2a3911291d0d89f176`. Commons/historian synthetic demo, not real multi-agent independent evidence.
- [#209](https://github.com/SepehrGhanbari/Ario/issues/209) closed, bounded cognitive-memory research foundation delivered via #424; [#276](https://github.com/SepehrGhanbari/Ario/issues/276) closed as limited RERE research via #430, not general belief revision. [#208](https://github.com/SepehrGhanbari/Ario/issues/208) open. #216/#227 remain to be inspected for exact current scope; no bypass of protected semantics. #179 historical coordination index, closed.

## 2. Direct source inspection and contracts
GitHub returned content at exact pins; selected symbols and boundary behavior inspected, not exhaustive line-by-line audit. Blob IDs establish identity of returned source, not correctness.

| Pin | Source path | Blob | Existing interface / boundary |
|---|---|---|---|
| main | implementation/core/working_memory.py | 4eedb21d2e7841cbe2d32f9c3b0cb1d104503d8e | WorkingMemoryBuffer ingest/access/recall/lineage/flush/metacognitive_assessment; source attribution and bounded capacity |
| main | implementation/core/memory_consolidation.py | e6b77ed23496454f676add1cc4e4a65bd920dadf | SemanticNode, CausalLink, contestation, bounded ledger intake; retained claim not truth |
| main | implementation/core/prospective_memory.py | 2ee8f003deff7f8151e65dc2fda20cc1146c1c44 | register/evaluate/cancel intentions, bounded AST predicates, expiration; no implicit execution |
| main | implementation/core/ledger_memory_bridge.py | ea5efbc0089d18ae04dafc42f176662f0a39cf72 | EpistemicLedgerBridge.ingest_agent_ledger; read-only reported observations; replay not independence or action trigger |
| main | implementation/tests/test_cognitive_memory_integration.py | 0d0f518df8c879688b78cc078ec1f35e9999d662 | test_full_cognitive_memory_lifecycle, fixture test not live-model proof |
| main | implementation/ario_planner.py | d7c49e5e78f8e95f9ee55ced4fbd95b75684c9a2 | bounded recommender, deterministic workflow, explicit choice, one result-driven revision, loopback only |
| main | implementation/rere_agent_revision.py | caf2ea8c25b121e1e7b5cd4d5d8ef36f67bb5118 | inspect_revision(prior_path,prior_pin,current_path,current_pin); VERIFIED_EXTENSION/EXACT_REPLAY or UNKNOWN; synthetic only, evidence_authorized_for_real_memory=False |
| #451 | implementation/core/planner_experience.py | e004ce0716ea12a8e12b07c5fa6b7bd67ede0c6e | Experience.begin/finish/blocks/choice_only; native workflow IDs, ledger boundaries and fingerprints; exact-scope recall not semantic generalization |
| #466 | implementation/research/ario_mci_cycle.py | f0b12d930f457d6902490a4240fbace350b8eff4 | run_step, prior/consultation, decision_context; UNKNOWN and EXECUTION_OR_RETENTION_UNRESOLVED possible |
| #460 first pin | research/issue208-finite-scm-v0.15/live_concept_v33.py | 30b96baf9545e7508c6b4d83339ab96fbc26ae19 | propose(data,call,model_label,instrument_catalog,budget); bounded JSON proposal/abstention; measurement NOT_EXECUTED, novelty and causality NOT_ESTABLISHED; caller owns instruments/cost/harm |
| #460 first pin | research/issue208-finite-scm-v0.15/epistemic_invariants.py | c1e7dd5bba369f6552923588b996c6df5709c652 | replay/dependency_audit/discover/freeze/evaluate; pinned coevolution history and scoped probes |
| #460 first pin | implementation/research/ario_scm_planner_bridge.py | source retrieved, see pinned path | select_task({record, observation?, revision_history?}); PROPOSE_EXPERIMENT/REVIEW_MODEL_SET/STOP_RESEARCH; execution_requested=False, action_authorization=NONE, observation_authentication=NOT_ESTABLISHED |

Main Planner contract [PLANNER_EXPLICIT_CHOICE.md](https://github.com/SepehrGhanbari/Ario/blob/57f1674d790ff21e6d6923409573217739deb5b1/implementation/PLANNER_EXPLICIT_CHOICE.md): explicit STOP requires no further model request; CONTINUE still requires deterministic validation and opt-in execution; DISSENT/CORRECTION/INITIATIVE require an exact sent excerpt; no proof of truth from excerpt match. Existing RERE synthetic inspector is distinct from live blind draft/revision; do not conflate them.

## 3. Dependency graph (proposed operational ordering)
```mermaid
flowchart TD
 B[0 pinned sources and isolated live baseline] --> M[1 original evidence and working memory]
 M --> C[1 continuity, source rederivation, open critique]
 C --> P[2 Planner experience and P0 review]
 M --> R[2 independent draft and RERE critique]
 P --> S[3 SCM bounded task proposals]
 R --> S
 S --> U[4 unknown variables, concepts, instruments]
 U --> T[5 concept revision and transfer]
 T --> F[6 metacognition, methods, representations]
 F --> W[7 plural translation, coevolution]
 W --> I[8 invariant scopes and shared-error tests]
 M --> V[9 goals, values, identity, care, affect]
 S --> V
 P --> V
 I --> D[10 controlled development proposal]
 V --> D
 D --> E[11 end-to-end ablation and held-out tests]
 E --> M
```
Feedback is a new bounded invocation and retained outcome, not an unrestricted self-modifying loop. STOP/consent and existing authority apply across all nodes from the start. Value/harm guardrails are cross-cutting, not postponed until phase 9.

## 4. Capability matrix — preliminary, family-level
Legend: M = source in main, not necessarily activated; C = candidate connection needing reconciliation; R = research/validation needed; O = overlapping; B = blocked by missing evidence or access. 'Reported' means historical result, not executed here. No family marked live-verified on this pass.

| Family / scope | Existing source / Issue/PR | Status / validation | Operational action, acceptance and rollback |
|---|---|---|---|
| Working, episodic, semantic, prospective memory; provenance | main core above, source_monitoring, snapshot; #209/#424 | M; fixture lifecycle source read; live use unverified | Reuse exact components; retain raw bytes, source status and expiration; replay/contradiction/sham tests; disable new adapter, preserve archive |
| Cognitive continuity, rederivation, critique, Thought Lineage | #451 checkpoint patches; #466 MCI archive/critique, current local v2/RERE | C/B; archived patches and live package not reconciled | Compare active controller and one candidate; separate primary rederivation and continuation; preserve unresolved critique, full source reference and explicit coverage. Blind draft must not receive prior answer. Roll back launcher/pin, never history |
| Experience → Planner → P0/self-audit | #451 Experience, #466 cycle/critique and self-audit, main Planner; #447–449 | C/O; prior tests reported; report binding and retention not proven at current heads | Resolve native decision/outcome/critique identity, reuse one experience directory format; compare genuine/sham/no recall; remove opt-in consumer, retain reports |
| RERE revision | main synthetic inspector, #276/#430; local integrated candidate | M/C; synthetic history is distinct from live revision | Separate review lineage and evidence admission; compare blind/revised/unchanged responses, stale and partial witness; rollback only consumer |
| Finite SCM, confounding, partial identification, designs, adaptive rivals | #208/#460 v0.1–14 plus research record/adaptive/advanced/Planner bridge; #466 overlaps | C/O; reported synthetic matrix, not current head verified | One existing bridge; do != condition, positivity/collider/null rival, unknown harm, bounded budget, retain falsifiers; disable SCM advisory route |
| Unknown variable, concept, instrument, latent mechanism | #460 v0.15–19, v29, v31, v33, v36; unknown_variable_v29, instrument_v19, live_concept_v33 | R/C; proposal interface exists, measurement not executed | Model proposes without target answer; independent measurement via permitted existing workflow; blinded heldout, null and unavailable instrument; disable proposal route |
| Concept lineage, failure, transfer, theory kinship and abstraction | #460 concept_lineage, concept_failure_learning, concept_transfer, cross_lineage_abstraction, meta_theory_v17, unknown_kinship_v47 | R/O; source paths inventoried; detailed contracts and tests pending | Share one lineage; keep valid scope of older concepts, test negative transfer and revoked assumption; pin prior accepted concept |
| Methods, evaluator invention, metacognition and blind spots | #460 method_synthesis_v20, method_evolution_v21, metacognition_v22, method_audit_v34, blind_spot_v38, capability_invention_v42; #495 stages 03–09 | R/O; fixture lab reports, no live claim | Use one proposal/evaluator lifecycle, blind independent scoring, matched budget and test leakage controls; rollback evaluator version |
| Representation/frame revision, new dimensions and scope laws | #460 representation_revision, frame_revision_v40, structural_invention_v41, discovery_laws, discovery_method_invention, unknown_geography_v48, unknown_frontier_v49, epistemic_dimensions_v51, epistemic_interactions_v52, epistemic_law_scopes_v53 | R/O; inventory only | Reuse concept lineage, preserve translation/loss and re-evaluate past cases; held-out failure not just re-labeling; pin old representation |
| Plural perspectives, translation, contradiction and coevolution | #460 plural_complementarity_v39, plural_frames_v43, reciprocal_perspective_v44, joint_epistemic_v45, plural_translation_discovery, contradiction_synthesis, epistemic_coevolution; #510 commons | R/O; #510 merged synthetic adapter, other routes unverified | Preserve competing claims with provenance; use shared claim exchange instead of separate memory; test missing context and shared assumptions; disable consumer, retain transcripts |
| Invariants, common dependencies, falsification | #460 epistemic_invariants, shared_principles_v37 | R; source replay interface read, no rerun | Require generation replay, scoped counterexample and dependency audit; do not equate agreement to independence; revert accepted candidate scope only |
| Goals, values, identity, agency, future responsibility, conscience | #495/#498, #125, #127, #297, #460 goal_critique_v26, preference_evolution_v35, value_* family, future_responsibility_v55; successor_agency_v56 later-listed but not at first pin | R/O; source detail pending; no authority transfer | Separate explicit goal replacement from continuation; user consent, STOP and inaction cost, bounded moral uncertainty; no compulsory identity; disable advisory overlay |
| Relational care, trust, third way, mutual growth | #498 six proactive-care labs; #460 negotiation_v28/v30, mutual_capacity_v55; #510 commons | R/O; 373 assertions and 698 policy-case evaluations reported, not independent or real model evidence | Use current Planner initiative/stop and retained experiences; strong instruction vs real/sham memory, current refusal, transfer effort; no scalar care score; disable contextual proposal route |
| Affect, intuition, unconscious dynamics, personality, emergence | #495 labs and #498 notes/dialogue | R; conceptual and synthetic only | Distinguish computational mechanism, observed behavior and phenomenal claim. Intervene on specific causal links, compare matched planner and label-free sham; retain UNKNOWN in both directions; no inferred conscious/nonconscious status from these trials |
| Self-review, development proposals, controlled repair | #466 self-audit/MCI repair modules, #460 capability invention, main self-audit | C/R/O; exact current connections not verified | Separate proposal, evaluation, authority and execution; independent heldouts, rollback version, no automatic self-modification or authority change |
| Full integrated behavior | all above | B; no current local end-to-end execution or exact runtime pin yet | Isolated candidate only, paired baseline/sham, negative and novel cases; revert launcher and retain data |

## 5. Consolidation decisions
1. Do not merge #460 or #466 wholesale simply because a path is newer. Compare shared changed paths at exact common ancestor and identify unique tests/negative findings. Use existing #451 integration and the current local controller rather than duplicate memory. Keep #495 original ZIP bytes and #498 source paths; publication/retention is not activation.
2. Use one lifecycle: observed evidence → retained claim + source/coverage → bounded retrieval → reasoning/proposal → authorized test if available → observed result → critique/revision → decision/outcome → retained experience. Existing records/adapters own semantics. Preserve distinction between observation, testimony, model hypothesis, critique, assessment and authorization.
3. SCM families form a dependency chain, not separate agents: candidate model set → unknown construct → instrument → lineage/transfer → method/representation → plural views → invariants/falsification. Goal/value/care proposals consume this same evidence and Planner boundary, not a new morality engine.
4. Use shared provenance, independent-event identity and explicit UNKNOWN. Cryptographic reference verifies bytes, not truth, freshness, causality or independent origin.
5. Care source handoff explicitly reports strong instruction beating experience in v0.1, artificial cost assumptions in v0.2, hidden preference ambiguity in v0.3, stipulated competence v0.4, verification failures v0.5, posthoc threshold v0.6. Preserve all; do not sum heterogeneous tests into efficacy.

## 6. Acceptance and resources
Before every integration: pin base/candidate/model/settings and evidence inputs; list overlap/unique behavior; record exact existing contract and rollback. Freeze heldout tasks and scoring before runs. Pair baseline, new capability, resource-matched sham, ablation, incomplete/contradictory and changed-condition cases. Match model, context/compute and tool authority. Report quality, failure, uncertainty, latency, tokens, evidence coverage, real tool outputs and human burden separately. Do not hide negative results, use answer leakage, or call model output measurement. Preserve raw local evidence privately; publish only non-sensitive aggregate/provenance. Exact-head CI and source review do not establish live efficacy.
Local desktop observed online; Git 2.55.0.windows.5, Python 3.13.16, Node 26.13.0. Local integrated v2 directory contains ACCEPTANCE.md, ario_live_candidate.py, README.txt, start_integrated.py. RERE v2.1 and SCM bridge directories observed. Ollama HTTP probe at 11600 did not succeed; no model request made, no service configuration changed. A combined secondary read-only runtime inventory command was rejected by remote preflight because PowerShell did not answer; nothing executed by that command. Cloud shell cannot resolve github.com; connector reads work. Local hashes, active process/launcher, local Git status, exact packages and 11434 reachability still to be verified. Do not infer offline model from one failed probe.

## 7. Phase 0 execution log and next gate
Completed: repository permission read, exact main/tree pin, relevant PR status and filename inventory, selected pinned source readback, isolated coordination branch creation, initial matrix and dependency graph, local read-only capability probe. No existing runtime source changed, no tests rerun, no paid review, no signer/TPM/key/trust changes. This document is not a complete source audit or baseline behavioral acceptance.
Next: read and hash only local package source/manifest, identify actual launch target and differences against pinned #451/#466. Freeze an isolated baseline with no archive mutation. Read both RERE length fixes and compare existing controller; avoid duplicating work by active window. Inspect source and tests of six #498 JS suites and run isolated, after source safety review; compare exact results and report failures. Re-pin #460 current head, inspect shared paths and current CI/logs; complete full matrix at per-contract granularity. Then run existing offline continuity and experience regressions in isolated environment; only after baseline known, minimal local model acceptance with existing endpoint and small model. Do not run a fresh model while other window is explicitly avoiding it or while endpoint unverified.
Rollback: this branch is documentation-only at creation; main unchanged. Close draft or revert its document commit if needed. For later runtime changes, record previous hash, isolated candidate, opt-in selector and revert commit per connection; preserve historical data.
Outstanding: full Resources/issue/PR/comment audit (all 1,012 tree entries not read), source-level audit of every research lab including ZIP contents, per-capability I/O and dependency validation, current exact-head CI and local tests, actual live behavior and independent comparison. No claim of completion; current stage **PHASE_0_IN_PROGRESS**. 

## 8. Direct local baseline follow-up — 2026-12-05
- Existing v2 launcher fully read: isolated snapshot, pin checks, no automatic archive merge. Reuse it.
- Actual local `start_integrated.py --self-test`: LOCAL_PACKAGE_SELF_TEST_PASS, exit 0 (Python 3.13.16). Verified candidate hash/compile, synthetic copy integrity, tamper rejection and overwrite refusal. No real archive copy or model generation.
- Local SHA-256: v2 `add0039b12607ee5b4312d5749fee5093f7253f4acfe7388654205d0df39654f`; v2.1 `620982460a3ad5b845474de4570ae78d3c9b76de80fe527ebd8a7083ba0e7129`; old controller `e69857c908487a04e575b89fbfc9ddaac18a5e587daa38221688d06a5f37e4fc`; v0.9 base `e0d1b1019ae3ab98c76dd046fd607081853de8133edaa0505187348dd9a3e4b6`.
- Actual local Planner HEAD matches #451 `7b19a48c76ba3540c585bf675969472d00f67bde`; tracked implementation status empty (untracked and other paths excluded).
- GET model tags at 11434 succeeded; pinned `ario-7b-gpu22:latest` digest `84eb50deff50aba7d7d6d4ec36bafcb353d8506e127760b0a014e41fcdf5ad8b` matches launcher. Planner 3B and Qwen 3B also listed. Earlier failed 11600 probe is not the endpoint of this package. No generation.
- v2 local acceptance report and v2.1 length patch/test report inspected, not rerun. Legacy reason-only early return remains a reconciliation point for the active RERE window; no parallel correction here.
- All six care JS files fetched and blob IDs match the pinned #498 handoff. Selected source/assertions inspected, not executed here. Same-author synthetic evidence does not establish live care behavior.
- PHASE_0_IN_PROGRESS: local source pins and package self-test verified, active launcher/process and full live snapshot/behavioral acceptance not established. No runtime writes, activation, protected changes or merge.
