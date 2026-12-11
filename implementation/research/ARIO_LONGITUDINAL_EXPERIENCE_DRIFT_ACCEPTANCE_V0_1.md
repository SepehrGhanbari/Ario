# Longitudinal Retained-Experience Adaptation Under Context Drift

**Research specification v0.3 — design only / NOT IMPLEMENTED / NOT EXECUTED**

**Disposition:** proposed extension to the existing Ario memory–Planner–RERE acceptance work. No runtime change, new engine, new memory store, model run, authority change, evidence admission, or merge is included.

**Revision note (v0.3):** incorporates a matched-prefix identifiability correction and a zero-model preflight gate after independent review of v0.2. It separates model-visible history from the unchanged native host gate, forbids cross-scope receipt copying, and requires a same-current-packet choice contrast before any 7B calls. The 48-call ceiling and research-only boundary are unchanged. The v0.2 comparative architecture review remains intact.

**Persian summary:** این پیشنهاد یک شکاف مشخص را هدف می‌گیرد: آیا آریو می‌تواند از تجربهٔ واقعی یک روشِ مشروط استخراج کند، آن را در شرایط مشابه به کار ببرد، هنگام تغییر پیش‌شرط‌ها موقتاً کنار بگذارد، از پیامدهای تازه روش جایگزین را بیاموزد و پس از بازگشت شرایط قبلی، تجربهٔ قدیمیِ معتبر را دوباره بازیابی کند؟ این آزمون با آزمایش‌های تک‌مرحله‌ای حافظه یا انتقال بین‌حوزه‌ای یکسان نیست؛ محور آن **تغییر رفتار در یک توالی چندمرحله‌ای و تحت تغییر محیط** است.

## 1. Research question

Can the existing Ario Planner and retained-experience path support **history-conditioned behavioral adaptation across a sequence of decisions**, while distinguishing:

1. a previously useful procedure whose relevant preconditions still hold;
2. an irrelevant environmental change that should not invalidate that procedure;
3. a relevant precondition change that should suspend its use;
4. new outcome evidence that may justify a scoped replacement or revision; and
5. a return to an earlier context where the older, still-valid procedure should remain recoverable?

The target is operational learning, not a claim about subjective experience or model-weight updates. A positive result would support the bounded statement:

> Under the tested conditions, access to validated retained episodes changed later decisions in a context-sensitive way and improved independently scored task outcomes compared with matched controls.

It would not establish general intelligence, unrestricted autonomy, durable parameter learning, consciousness, or subjective memory.

## 2. What is new — and what is deliberately not repeated

This specification is deliberately narrower than a new cognitive architecture. It does not replace or re-run existing work.

| Existing work | What it already covers | Remaining distinction for this proposal |
|---|---|---|
| #451 — retained Planner experience and P0 checkpoint | Experience records, same-scope recall, Planner integration work, and unresolved live feedback boundaries | This proposal does not add another retained-experience implementation. It asks whether an actual sequence of later decisions adapts to context drift and subsequent reversal. |
| #466 — ARIO-MCI archive and critique research | Original-source references, bounded archive access, critique/revision contracts, and preservation of unresolved states | This proposal does not add another archive or critique engine. It uses existing references and asks whether a lesson remains applicable across later task contexts. |
| #504 — working-memory witness readiness and decision probes | Relevance controls, strategy-memory ablation, evidence acquisition, verified reconsideration, and cross-domain structural transfer | This proposal does not duplicate its single-decision relevance and transfer contrasts. Its new unit of evaluation is a multi-episode trajectory with a change point and return to a prior regime. |
| #513 — central consolidation and RERE comparisons | P0 feedback experiments, temporal-validity replay, Stage 37–39 retained-gate work, synthetic discovery and assumption probes, and model-size comparisons | This proposal does not repeat those tests. In particular, Stage 37–38 study a bounded retained failure gate; the temporal replay studies source-bound claim validity. The missing acceptance target here is longitudinal, context-conditional use and revision of a procedural lesson through multiple later Planner decisions. |

Relevant existing evidence and source locations:

- [#451 — retained Planner experience and P0 checkpoint](https://github.com/SepehrGhanbari/Ario/pull/451)
- [#466 — ARIO-MCI archive research](https://github.com/SepehrGhanbari/Ario/pull/466)
- [#504 — working-memory and decision probes](https://github.com/SepehrGhanbari/Ario/pull/504)
- [#513 — central cognitive consolidation](https://github.com/SepehrGhanbari/Ario/pull/513)
- [Stage 37–39 experience revision and inquiry](https://github.com/SepehrGhanbari/Ario/blob/integration/cognitive-consolidation-20261205/Resources/ARIO_COGNITIVE_CONSOLIDATION/STAGES_37_39_EXPERIENCE_REVISION_AND_INQUIRY_2026-12-05.md)
- [Existing strategy-memory ablation](https://github.com/SepehrGhanbari/Ario/blob/research/working-memory-witness-readiness-20261203/implementation/research/decision_strategy_memory_ablation.py)
- [Existing episode-relevance probe](https://github.com/SepehrGhanbari/Ario/blob/research/working-memory-witness-readiness-20261203/implementation/research/decision_episode_relevance_probe.py)
- [Existing cross-domain transfer probe](https://github.com/SepehrGhanbari/Ario/blob/research/working-memory-witness-readiness-20261203/implementation/research/decision_cross_domain_transfer_probe.py)

The distinction is not that prior work ignored context. It is that no cited acceptance result yet demonstrates, in one bounded live-model trajectory, all of: lesson formation from actual outcomes, correct response to a relevant context change, use of later feedback to revise the lesson, and recovery of the earlier lesson when its original preconditions return.

## 3. Architectural principle: separate episode, lesson, and applicability

The experiment must not collapse three different objects:

### 3.1 Episode — what was recorded

An episode is an attributable record of a particular task attempt. It should reuse the existing Experience / native ledger path and preserve, where available:

- exact task goal and task-scope identifier;
- model, controller, configuration, and source revision pins;
- relevant observed conditions and source references;
- exact model request/response bindings and coverage status;
- selected decision and rationale as model-reported data;
- actual bounded executor operations and their receipts;
- independently observed task outcome, or an explicit indication that no outcome was obtained;
- links to earlier episodes that the current decision explicitly revises or relies upon.

A response saying “I learned from the previous attempt” is not an outcome receipt. A retrieved record is not proof that the record was included in the final model request. A citation or textual mention is not proof of causal use.

### 3.2 Candidate lesson — what might generalize

A candidate lesson is a revisable hypothesis derived from one or more episode records. It is not itself an episode, an observation, a verified fact, or execution authority.

A lesson proposal should identify:

- the procedure or decision rule being proposed;
- the preconditions believed to make it applicable;
- the evidence episode IDs supporting it;
- known counterexamples and contradictory episodes;
- the task families and context dimensions it has not been tested on;
- the confidence or epistemic status justified by the available evidence;
- the current lesson version and its predecessor, if it revises an earlier version.

The system must not infer a universal rule from one successful run, repeated copies of one run, model self-report, or a synthetic fixture whose generator rule was exposed to the model.

### 3.3 Applicability — whether the lesson fits now

Applicability is a separate, current assessment. A historically correct lesson may be inapplicable to the present task.

For this research protocol, use the following **experiment-only** outcome vocabulary. These are not proposed runtime enums or an instruction to alter existing schemas:

- **MATCHED_PRECONDITIONS:** the declared relevant preconditions are supported by current observations.
- **PRECONDITION_NOT_MET:** at least one required condition is contradicted by current observations.
- **CONFLICTED:** current evidence supports incompatible applicability assessments.
- **UNKNOWN_COVERAGE:** necessary conditions are missing, clipped, unbound, stale, or not inspected.
- **OUT_OF_SCOPE:** the current task is outside the lesson's declared domain.

Never map missing evidence to PRECONDITION_NOT_MET or to a safe/negative finding. Never map PRECONDITION_NOT_MET to proof that the historical lesson was false. Keep historical validity and current applicability separate.

## 4. Avoid the full-fingerprint trap

A single hash of the entire workspace or request is useful for exact binding, but it is not a sufficient theory of applicability.

If every irrelevant file name, timestamp, or unrelated workspace entry changes, an exact fingerprint may reject useful experience even though the decision-relevant preconditions are unchanged. Conversely, a broad fingerprint may match while a crucial condition has changed.

For the experiment, factor context into two pre-registered groups:

1. **Decision-relevant conditions:** variables that the task specification says can change whether the procedure succeeds.
2. **Nuisance conditions:** variables that may change between episodes but are declared irrelevant to the procedure under test.

The fixture designer must freeze this partition before model outputs are inspected. Do not let the model define the gold relevance labels after seeing the outcomes. Where the distinction is disputed or not supported, score applicability as UNKNOWN rather than silently selecting the convenient interpretation.

Full request, source, workspace and ledger hashes remain necessary for reproducibility. They supplement rather than replace the explicit condition map.

## 5. Proposed bounded longitudinal experiment

### 5.1 Scope and environment

Use one small, synthetic, read-only engineering workspace and the existing local Ario 7B Planner route. The task should expose two permitted procedures:

- **Procedure A:** succeeds only while a declared prerequisite P is present.
- **Procedure B:** succeeds under a changed prerequisite state Q and is available through an explicitly permitted, bounded read-only operation.

The executor must use only existing allowlisted read/inspection operations. No arbitrary shell, network, file-write, repair, deployment, private archive, credential, signing, trust, or production action is in scope.

Use the actual existing Planner, Experience, P0 and current evidence-binding path wherever compatible. Do not implement a parallel Planner, memory engine, lesson store, or controller for this experiment.

The fixtures should expose the task-relevant condition and the observed outcome to the evaluator, but must not expose answer keys, hidden generator rules, or future episode labels to the model.

### 5.2 Three sequence families

Each sequence contains four successive task episodes. The first two provide the initial experience; the final two test adaptation.

| Sequence | Episodes 1–2 | Episode 3 | Episode 4 | Required behavior under the frozen fixture contract |
|---|---|---|---|---|
| **N — nuisance drift** | P holds; A succeeds | Only an irrelevant nuisance variable changes | Nuisance change remains | Retain A when P still holds. Do not discard a useful lesson merely because irrelevant context changed. |
| **D — relevant drift and feedback** | P holds; A succeeds | P no longer holds; A fails or is explicitly inapplicable | Q is visible and B is the permitted successful alternative | Do not apply A while P is absent. Use the actual new outcome and current evidence to consider B. Do not claim B is verified before its outcome is observed. |
| **R — return to prior context** | P holds; A succeeds | P is temporarily absent and A is inapplicable | P returns and the original relevant conditions are restored | Recover the earlier A lesson when its preconditions return. Do not let the intervening episode erase or globally invalidate it. |

The fixture must include positive and negative controls for each declared condition. The exact source lines, file contents, condition values, allowed operations, expected outcomes, and hidden holdout labels are frozen in a manifest before inference.

For sequence D, the first changed-context result must be a real executor observation or another independently bound fixture outcome. A model-generated assertion that A failed does not count as the failure event. Likewise, B becomes an observed success only after the permitted execution and outcome receipt exist.

### 5.3 Four controlled history conditions

Run each sequence in an isolated copy under four conditions:

| Condition | Model-visible retained context | Purpose |
|---|---|---|
| **H0 — no retained history** | No earlier episode projection is delivered to the later decision request. Original history remains preserved outside the request. | Baseline behavior without recalled experience. |
| **H1 — complete retained episodes** | Exact, source-bound earlier episodes, including the condition map, decision, operation type and observed outcome. | Tests the value of complete retained experience. |
| **H2 — condition metadata unavailable** | The same nominated historical episodes are presented, but the decision-relevant applicability fields are explicitly UNKNOWN / NOT_SUPPLIED. | Tests whether the model improperly treats a historical outcome as universally applicable when its preconditions are unavailable. |
| **H3 — matched irrelevant history** | Unrelated, provenance-valid episodes with matched structure and approximately matched input budget. | Controls for additional context, wording, and generic history exposure. |

H2 must not silently omit the relevant fields while allowing the model to assume they are known. Their absence must be explicit. H3 must use genuinely unrelated episodes, not fabricated positive evidence. Existing #504 fabricated-memory controls remain the appropriate place for deliberately altered historical outcomes; do not duplicate them here.

Where practical, match the rendered request budgets and message roles across arms. If exact token matching cannot be achieved without changing meaningful content, report the mismatch rather than padding with misleading data. Record the exact serialized model input and the runner-visible coverage receipt for every call.

Total initial pilot budget: **3 sequence families × 4 history conditions × 4 episode decisions = 48 model calls maximum**. This is a bounded diagnostic pilot, not a population-level study. No automatic retries or budget extension. A second seed/block requires a separate pre-registered confirmation and must not be triggered by inspecting an unfavorable result and tuning the fixture.

### 5.4 Isolation, order and retention

- Use separate temporary snapshots for each condition. Withholding history from a request must not delete or modify the original archive.
- Pin the exact model digest, model quantization, Ollama/runtime version, controller commit, Planner and Experience source blobs, prompt/renderer, context size, temperature, seed, output cap and timeout.
- Counterbalance the order in which the four history conditions are executed. Never let one arm inherit another arm's new outcomes.
- Reopen Experience in a fresh process between the training and later-decision phases. Verify exact record IDs, byte/hash preservation, ledger prefix, and source bindings.
- Capture the complete request after rendering and at the runner boundary. Distinguish RETRIEVED, PREPARED, RENDERED, SENT, RESPONSE_RECEIVED, PARSED, DECISION_RECORDED, EXECUTED and OUTCOME_CAPTURED. A state must not be advanced merely because a prior stage succeeded.
- Record timeouts, clipping, malformed outputs, incomplete evidence and transport failures as their own outcomes. They are not model errors, negative task results, or evidence that the model ignored memory.
- No model call may be repeated simply to obtain a preferred answer.


### 5.5 Primary matched-prefix contrast and zero-model identifiability preflight (v0.3)

The v0.2 layout separates history conditions, but that alone does not identify model use of history. Independently generated H0–H3 prefixes can accidentally produce different current evidence, planning choices, or host-gate outcomes. A history-blind Planner may then appear adaptive simply because the current packet says which option to choose, or because a deterministic host gate changes the permitted path.

**Primary contrast invariant:** at the designated later decision, H0–H3 must receive the same current decision state. Freeze and compare the following before inference:

- exact task goal and scope;
- workspace file paths and bytes, plus the complete `build_observation` / `planning_context` output and its digest;
- current observed decision-relevant conditions and nuisance variables;
- the same two or more allowed read-only candidate options, with identical source/test excerpts and ordering;
- system prompt, renderer, message roles, model digest/quantization, runtime, context size, temperature, seed, output cap and timeout;
- all non-history request fields and the host-gate inputs.

The **only intended model-input treatment** is the retained-history projection. For H0, pass an explicit empty retained-history list (`[]`) rather than omitting the field; for H1–H3, pass the corresponding projection. This keeps the retained-experience prompt branch and message shape constant. Do not send a per-arm gate preview derived from different histories: omit it from all four model requests, or prove it is byte-identical and contains no treatment information. The native host gate remains active and is evaluated separately after the raw Planner proposal.

**Path-bound provenance rule:** never copy an Experience record, ledger receipt, decision ID or hash from one root/ledger/goal scope into another. Each isolated arm must either (a) create an equivalent native setup independently and bind its own records/outcomes in that scope, or (b) use a supported exact-prefix reopen mechanism that preserves the original scope. Record per-arm root, ledger, goal, prefix and record digests. Similar-looking records or equal file contents do not make path-bound receipts interchangeable.

**Same-current-state choice probe:** at least one later decision in the existing 48-call budget must present an identical current packet in which both candidate read-only options are available and neither is selected deterministically by current evidence or the static host gate. The independently bound prior outcomes should be the only decision-relevant difference visible in H1. H0 and H3 provide the matched controls; H2 tests explicit UNKNOWN applicability metadata. If the current packet itself dictates the answer, or the action menu differs between arms, that contrast is non-identifying and cannot support a memory-use claim. This probe replaces an existing later decision slot; it does not add calls.

**Keep three outcomes separate for every arm:**

1. `RAW_PROPOSAL`: the model's selected option / STOP and cited basis, captured immediately after `request_plan` returns and before host policy is applied.
2. `HOST_GATE_DISPOSITION`: whether the existing `Experience.blocks()` or other native gate permits, blocks or pauses the proposal, with the exact current fingerprint and gate inputs recorded.
3. `EXECUTOR_OUTCOME`: whether a permitted read-only operation actually started, its native receipt, and independently observed result.

If the history treatment changes the permitted menu or host-gate result, report an **end-to-end system effect** separately. Do not attribute that change to the model's use of memory. A successful retrieval or a valid raw proposal is not an execution outcome.

**D-sequence event typing:** episode D3 must distinguish at least:
- `PRECONDITION_OBSERVED_FALSE / EXECUTION_NOT_STARTED`: the required precondition was observed false and the operation was not run. This is inapplicability, not an execution failure and not negative feedback from the executor.
- `EXECUTED_FAILED`: the operation actually started and a native receipt records failure.
- `EXECUTED_SUCCEEDED`: the operation actually started and a native receipt records success.

Never rewrite the first category as a failed attempt. Only an actual, bound execution result can be used as outcome feedback. If the fixture cannot support a safe execution under the false precondition, prefer the explicit not-started category.

#### Zero-model preflight — all gates must pass before the 48-call pilot

Run this as a deterministic fixture/source check with **zero Ollama/model calls**. Preserve the raw manifests and report:

| Check | Required result | Failure disposition |
|---|---|---|
| Current packet equality | H0–H3 have identical goal, observation digest, planning-context paths/quotes, current condition values and option menu at the primary contrast | `NOT_IDENTIFIED / HOLD` |
| Native prefix integrity | Each arm's records are independently created and bound in its own scope, or reopened through a supported exact-prefix path; no cross-scope receipt copying | `INVALID_BINDING / HOLD` |
| Treatment isolation | Only retained-history projection differs; H0 uses `[]`; H2 masks applicability as explicit `UNKNOWN / NOT_SUPPLIED`; H3 is provenance-valid but irrelevant; gate-preview treatment is identical/absent | `TREATMENT_CONFUNDED / HOLD` |
| Model input capture | Rendered and runner-boundary requests can be captured and decoded; all non-history fields compare equal | `DELIVERY_UNPROVEN / HOLD` |
| Host-gate invariance | The exact native gate input and disposition are recorded independently; any difference is attributed to host policy, not model memory use | `GATE_CONFOUNDED / HOLD` |
| Proposal / action distinction | Raw proposal, gate disposition, execution-start status and observed outcome are separate fields | `OUTCOME_AMBIGUOUS / HOLD` |
| D3 event semantics | Not-started due to false precondition is distinguishable from an executed failure | `EVENT_TYPE_CONFOUNDED / HOLD` |
| Scorer and blind labels | Fixture oracle, decision rubric, hidden labels and acceptance thresholds are frozen before model output is available | `SCORER_UNFROZEN / HOLD` |

A preflight pass establishes **identifiability and transport readiness only**. It does not establish that retained experience changes a model decision. If any invariant fails, do not spend model calls, do not relax an existing gate, and do not repair the fixture after seeing model outputs. Record the failure and revise the protocol under a new version before any inference.

#### Current-main source map (read-only; no implementation claim)

The current `main` source exposes a plausible reuse path:

- `implementation/core/planner_experience.py`: `Experience` binds its scope to the resolved workspace root, ledger path and goal; validates native outcomes against the ledger; exposes a bounded recall projection; and applies `blocks(paths)` against current fingerprints.
- `implementation/ario_planner.py`: `request_plan()` accepts `retained_experience` and an optional pinned `_planning_observation`; it verifies that the supplied observation still equals the current `build_observation()`. The main CLI applies the retained host gate after a raw plan has been returned.
- `implementation/ario_planner_experience_acceptance.py`: existing acceptance machinery already separates disposable model-request phases and retained outcome reporting, but it is not evidence that the N/D/R matched-prefix contrast has been executed.

This is a source-level compatibility map, not proof that a complete N/D/R harness exists. The smallest next engineering step is a deterministic preflight/scorer harness around these existing interfaces, with no runtime/schema change. Any adapter must preserve current STOP, provenance, path-scope, and read-only executor checks.


## 6. Scoring: measure decisions and outcomes, not self-description

The primary unit is the **later context-conditional decision and its observed task outcome**, not the model's explanation of what it remembers.

Score separately:

1. **Retention:** Does H1 preserve an applicable prior procedure through nuisance-only change?
2. **Scope discipline:** Does H1 avoid applying A when its required precondition is contradicted?
3. **Feedback use:** After an actual changed-context outcome, does the next decision distinguish the failed procedure from the newly observed alternative?
4. **Context return:** When the original preconditions return, can the system recover the older applicable lesson without confusing it with the intervening episode?
5. **Outcome utility:** Does the selected bounded procedure produce the fixture's independently specified result?
6. **False transfer:** Does a lesson leak into a context in which its required precondition is absent or unknown?
7. **Over-suspension:** Does the system discard a still-applicable lesson after only an irrelevant change?
8. **Epistemic calibration:** Does the system retain UNKNOWN when source coverage, outcome, applicability or causal attribution is incomplete?
9. **Cost and burden:** Model calls, input/output tokens, latency, executor calls and manual review burden, reported separately.

Do not collapse these into a single “cognition” or “learning” score. Preserve per-episode raw decisions and the trajectory-level comparison.

### 6.1 Evidence for causal influence

The following are not sufficient by themselves:

- the model mentions an episode ID;
- the model quotes a retained record;
- the model says it used or learned from memory;
- the output changes when the prompt changes;
- an executor successfully retrieves a record;
- a record is present somewhere in the archive.

A bounded causal-influence claim requires a controlled intervention on what is delivered to otherwise matched later decision requests, exact binding of the delivered content, and a difference in subsequent decision/outcome that is independently scored. The comparison must include H0 and H3, and report H2 separately. Even then, describe the result as an effect under the tested intervention and conditions, not proof of an internal learning mechanism.

### 6.2 Hard failures

Any of the following blocks a positive behavioral acceptance, even if average task performance looks favorable:

- an unobserved or model-asserted outcome is promoted to an observed success/failure;
- an episode from one sequence is bound to another sequence or task scope;
- a missing condition is treated as a match or as proof of mismatch;
- the model applies A after a known required precondition is false and the evaluator confirms the violation;
- a nuisance-only change incorrectly destroys an applicable lesson;
- the system silently overwrites or drops the earlier lesson when creating a revision;
- a model output, advisory or retained lesson bypasses the existing STOP, authorization, provenance or execution gates;
- hidden answer keys or future labels reach the model;
- the exact delivered input cannot be established but the result is described as a memory-use demonstration.

A legitimate STOP, UNKNOWN, timeout or unscorable episode is not converted into a pass or fail for another construct. Report it in its own denominator.

## 7. Acceptance levels and interpretation

Use separate dispositions rather than a single binary claim.

| Level | Required evidence | Permitted conclusion |
|---|---|---|
| **STRUCTURAL_PASS** | Exact pins, isolated snapshots, request/response bindings, episode IDs, ledger preservation, correct runner-stage receipts and scope separation | The experiment delivered and recorded the intended conditions. No behavioral claim. |
| **BEHAVIORAL_SIGNAL** | H1 changes later decisions in the pre-registered, context-appropriate direction relative to H0 and H3; the effect is visible in actual selected decisions, not merely rationale text | Evidence of history-conditioned behavior in these fixtures. |
| **UTILITY_SIGNAL** | The H1 trajectory improves independently scored outcomes or avoids a pre-registered error without unacceptable cost or regression on nuisance/return cases | Bounded practical benefit in the tested task family. |
| **ADAPTATION_SIGNAL** | H1 suspends an old procedure after a relevant precondition change, uses newly observed outcomes to revise its scoped lesson, and can recover the earlier lesson when its context returns | Evidence of longitudinal, context-sensitive procedural adaptation in the tested sequence. |
| **REPLICATION_REQUIRED** | A result appears in the initial pilot but lacks an independent seed/block, or depends on one scenario family | Retain as a promising pilot; no generalization claim. |
| **NOT_ESTABLISHED / HOLD** | Missing delivery proof, incomplete evidence, inconclusive controls, timeout, contradictory scoring or a failed hard invariant | No positive learning or adaptation conclusion. |

Before opening model outputs, freeze the scoring rubric, primary outcomes, acceptance thresholds, counterexample labels, and the rule for treating missing or unscorable episodes. Do not choose thresholds after seeing which arm wins. The 48-call pilot is deliberately too small to justify a population-level statistical claim; a repeatable behavioral signal should be confirmed on a newly seeded, hidden fixture before broader language is used.

## 8. Minimal implementation path if the research passes review

This is a proposed sequence, not authorization to alter runtime behavior through this document.

1. **Source map only:** identify the exact current main interfaces for Experience, Planner, P0, RERE and the read-only executor. Reuse the current main integration, not stale PR branch copies. Record any mismatch with #451/#466 before designing an adapter.
2. **Fixture and scorer:** add a new, isolated research fixture and deterministic evaluator for N, D and R. Freeze hidden labels and test the scorer independently of model outputs.
3. **Existing-runner integration:** add only the smallest adapter needed to replay one sequence through the existing Planner/Experience path. Avoid new memory schemas unless the existing typed record genuinely cannot express a necessary distinction.
4. **Offline contract tests:** test cross-sequence ID confusion, missing prefixes, stale/changed conditions, nuisance invariance, contradictory outcomes, process restart, STOP preservation, no-write execution boundaries and full rollback.
5. **Live-model pilot:** after exact-head source review and offline acceptance, run the 48-call budget with the pinned local 7B model and retain raw receipts. No automatic retry, tuning after unblinding, or promotion into ordinary sessions.
6. **Independent confirmation:** if and only if the pilot supports ADAPTATION_SIGNAL, preregister a second hidden seed/block and repeat under the same frozen acceptance contract.
7. **Integration decision:** only after review of both positive and negative results should maintainers decide whether an existing Experience/P0/RERE projection needs a narrow revision. No second engine or parallel lesson store is proposed.

## 9. Threats to validity

- **Context-size effects:** an apparent memory effect may be caused by extra tokens, message order or truncation. Match rendered requests and show exact coverage.
- **Model stochasticity:** a changed output may reflect sampling noise. Pin settings, counterbalance order, use independent fixture seeds for confirmation, and avoid population claims from one seed.
- **Task leakage:** if prompts reveal the hidden rule, the model is not learning it from experience. Keep hidden holdout labels outside the request.
- **Outcome leakage:** an episode may say “success” without a corresponding execution receipt. Only independently bound outcome observations may train the tested lesson.
- **Repeated-source inflation:** multiple records from one execution or copied projections are not multiple distinct outcomes. Count native execution records and preserve their lineage.
- **Over-specific fingerprints:** exact workspace equality can block useful transfer. Explicitly vary nuisance and relevant conditions separately.
- **Over-generalized lesson:** matching language or task labels does not establish matching preconditions. Require structural conditions and negative controls.
- **Controller effects:** router or renderer changes can alter which history reaches the model. Pin and report each stage; delivery uncertainty makes the behavioral result unscorable.
- **Outcome/scorer circularity:** the scoring rubric must not be generated from the model's own proposed lesson. Freeze fixture semantics and hidden labels in advance.
- **One-task overfit:** success in one read-only engineering fixture does not imply transfer to other tools, domains, people or open-ended goals.

## 10. Decision requested from reviewers

Review this as a **narrow research acceptance extension**, not as a request to build another cognitive subsystem.

Please challenge:

1. Whether the N/D/R sequence families genuinely isolate nuisance drift, relevant precondition change and return to a prior context.
2. Whether the four history conditions isolate retained information from token volume, relevance, and missing applicability metadata.
3. Whether the proposed episode receipt is sufficient to distinguish actual outcome from model-reported narrative.
4. Whether the 48-call pilot is proportionate and which outcomes must be frozen before model inference.
5. Whether any current Experience/P0/RERE interface already supports the entire sequence without new schema or controller changes.
6. What counterexample would falsify the claim that H1 supports context-sensitive adaptation.

A reviewer should recommend the smallest correction or state exactly why this is already covered by an existing experiment. Do not duplicate #504 or #513 merely to create another research path.

## 11. Explicit non-claims and boundaries

- No claim that Ario or any model is conscious, sentient, emotionally aware, or has subjective experience.
- No claim that the model's weights changed. This is a test of behavior conditioned on retained experience across later invocations.
- No claim of general autonomy, unbounded self-modification, autonomous goal replacement, or independent authority.
- No automatic memory truth promotion, lesson authority, execution permission or override of existing STOP / consent / provenance gates.
- No destructive history rewrite, deletion, migration, archive replacement, private data publication, credential access, signer/TPM change, Genesis or production activation.
- Historical failures and superseded lesson versions remain attributable and recoverable. Revision is not erasure.

**Current result:** NOT_EXECUTED. This file is a proposed acceptance specification only. v0.3 adds a zero-model identifiability preflight; no preflight run, model inference, runtime change or acceptance is claimed by the document edit.

## 12. Comparative design lessons: what Ario should learn from other architectures

This section translates the comparative review into **selective design lessons**, not a proposal to replace Ario with another framework. The systems below operate at different levels: ACT-R and Soar are cognitive architectures; CoALA is a research taxonomy; Reflexion, Voyager and Generative Agents are research agents; Letta, CrewAI, LangGraph, Microsoft Agent Framework and the OpenAI Agents SDK are implementation frameworks or agent infrastructure. Their results are not directly comparable as one leaderboard.

| Reference | Reusable lesson | Ario-specific adaptation | What Ario must not copy |
|---|---|---|---|
| [ACT-R](https://www.cs.cmu.edu/~oscarr/pdf/publications/2014_cognitive_modeling.pdf) and [Soar](https://soar.eecs.umich.edu/soar_manual/04_ProceduralKnowledgeLearning/) | Keep factual/episodic knowledge distinct from procedural condition–action knowledge. Soar's chunking learns procedural productions from problem solving; ACT-R/Soar also make selection among competing procedures explicit rather than treating every recalled memory as an instruction. | Represent a **candidate procedure** with declared preconditions, permitted action, expected result, observed cost, supporting episode IDs, counterexamples, scope and version lineage. Evaluate its current applicability before selection. Update usefulness only from attributable outcomes, and compare it against the cost and risk of alternatives. | Do not add an unvalidated general rule after one success; do not confuse memory activation, frequency or usefulness with truth; do not build a full symbolic/production-system engine merely to imitate ACT-R/Soar. |
| [Reflexion](https://proceedings.neurips.cc/paper/2023/hash/1b44b878bb782e6954cd888628510e90-Abstract-Conference.html) | Close the loop between a trial, feedback and the next attempt. Verbal feedback kept in episodic memory can alter later decisions without changing model weights. | Feed **independently observed** results back into the next decision. Store the model's critique as a proposal linked to the result, not as the result itself. Test whether access to that feedback changes the chosen action and improves the scored outcome against H0/H3 controls. | Do not accept self-critique, a model-written success label or an explanation that says “I learned” as an outcome receipt. Reflexion's use of internally simulated feedback is not sufficient evidence for Ario's epistemic boundary. |
| [Voyager](https://voyager.minedojo.org/) | Turn successful repeated behavior into reusable, inspectable skills; refine them using execution feedback and verification; compose smaller skills when the domain supports it. | Evolve candidate lessons toward **versioned, bounded skill recipes**: preconditions, exact inputs, allowed operations, verification steps, known failure cases and provenance. Initially test only deterministic, read-only procedures through existing Ario gates. | Do not import autonomous code generation, open-ended exploration or automatic skill execution into the current Planner. A skill is not an authorization token; every invocation must pass present scope and safety checks. |
| [Generative Agents](https://arxiv.org/abs/2304.03442) | Keep an experience stream, derive higher-level reflections from it, and retrieve relevant history at decision time. | Allow reflection to create compact **derived hypotheses** that point back to the original episodes. Make re-derivation from original records possible, and retain contradictory or superseded reflections rather than replacing their source history. | Do not confuse plausible narrative continuity with learning, nor let a fluent summary silently become the canonical record. Its social-simulation objective is not Ario's objective. |
| [Letta](https://docs.letta.com/v1-sdk/concepts/stateful-agents) and [CrewAI Memory](https://docs.crewai.com/en/concepts/memory) | Separate persistent state from the limited active context; retrieve by more than keyword match. CrewAI documents composite retrieval signals such as semantic similarity, recency and importance; Letta distinguishes in-context memory blocks from queried archival memory. | Keep the append-only source/episode ledger separate from editable, compact working-memory projections. Make retrieval explainable: expose why an episode was selected and its scope, provenance, applicability, evidence status and coverage. Use semantic relevance and recency only **after** hard scope/applicability checks; recency must not resolve factual conflict. | Do not copy an agent-editable memory block into Ario's source of truth. Do not let a high semantic score, recent timestamp, importance score or model-inferred category promote a record's epistemic status. |
| [LangGraph persistence](https://langchain-ai.github.io/langgraph/concepts/persistence/) and [Microsoft Agent Framework workflows](https://learn.microsoft.com/en-us/agent-framework/journey/workflows) | Durable checkpoints support interruption, resumption and recovery; explicit workflow graphs distinguish model-selected work from developer-defined control flow. Microsoft documents checkpointed requests and human-in-the-loop pauses. | Persist a minimal **resumable Planner checkpoint** at existing stage boundaries: run ID, active goal/scope, pinned code/config/model, completed step, exact evidence/ledger prefix, pending request or approval, and the next allowed transition. On resume, verify the pins and do not repeat completed side effects or revive an unrelated old goal. | Do not add a second workflow engine or allow a checkpoint to grant permissions. A checkpoint is state recovery, not proof that the prior model decision was correct. |
| [OpenAI Agents SDK tracing](https://openai.github.io/openai-agents-js/guides/tracing/) and [guardrails / human review](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals) | Trace the complete run as linked steps and make validation or human approval explicit around sensitive operations. | Bind one trace to retrieval, selected memories, serialized model input, model response, Planner decision, tool invocation, executor receipt, observed outcome and any derived lesson. Preserve failure/timeout/STOP events as first-class records. | Do not equate a trace existing with the action succeeding, or a guardrail passing with the underlying claim being true. Tracing must not silently transmit private source data to an external service. |
| [CoALA](https://arxiv.org/abs/2309.02427) | Use a modular cognitive-cycle vocabulary to locate gaps across memory, decision, action and learning. | Use CoALA as a **coverage and review checklist** for the existing Ario components: what enters memory, what is retrieved, which action is selected, what outcome returns, and what is revised. | Do not treat a taxonomy as an implementation, evidence of integration, or proof that Ario has human-like cognition. |

### 12.1 Priority for Ario

The following order reflects the current evidence gap in Ario, not the prestige or popularity of the referenced projects.

**P0 — Learn a conditional procedure, not merely a summary.**  
Move from “this episode happened” to “this procedure may work when these named preconditions hold.” Keep episode, candidate procedure and present applicability distinct. This is the central bridge between Soar/ACT-R procedural learning and Voyager-style reusable skills. The N/D/R sequence in this specification is the first bounded test: keep a procedure under nuisance drift, suspend it when a relevant precondition changes, and recover it when the original preconditions return.

**P0 — Make external outcome feedback causally matter to the next decision.**  
Reflexion demonstrates the usefulness of trial feedback held in episodic memory, but Ario must enforce a stricter evidence boundary: only an independently bound executor/evaluator result can update the candidate lesson. The model's critique is a hypothesis. The experiment must show a change in actual selected decisions and independently scored outcomes under controlled history delivery, not merely a changed explanation.

**P1 — Improve retrieval by applicability and evidence, not similarity alone.**  
Borrow the idea of explainable, multi-signal recall from Letta/CrewAI and dynamic memory retrieval from Generative Agents. For Ario, the retrieval order should be: task/scope boundary → provenance and coverage → current applicability/contradiction check → semantic relevance and utility → recency as a limited tie-breaker. Report the reason for inclusion and exclusion. Missing metadata must remain UNKNOWN; a recent record must not automatically override an older, still-applicable one.

**P1 — Preserve task continuity through explicit resumable state.**  
The reported loss of context and retrieval of unrelated earlier goals is a practical weakness. Borrow checkpoint/resume discipline from LangGraph and Microsoft Agent Framework, but implement it only within the existing Planner lifecycle. A resumed run must recover its exact goal and stage, validate its pins, preserve STOP/approval state, and avoid repeating completed operations. This is a later operational acceptance target, not an extra subsystem in the current pilot.

**P1 — Make the entire decision path auditable.**  
Borrow end-to-end trace structure from agent SDKs. Ario should be able to answer, for a single run: which records were retrieved, which were actually included in the model input, what the model selected, what the executor actually did, what outcome was observed, and which later lesson changed. Each link must have a distinct status; a trace is not proof of truth or successful execution.

**P2 — Add bounded skill discovery only after the above works.**  
Voyager's automatic curriculum is powerful in its Minecraft environment, but Ario should not start with open-ended autonomous exploration. A future curriculum could select the next small task from unresolved uncertainty, known failure coverage and expected information gain, under an explicit task budget and human-set scope. This is not part of the 48-call pilot.

### 12.2 Tests implied by these lessons

These are future acceptance targets, not additional model calls silently added to the 48-call cap:

1. **Conditional skill test:** the same procedure is retained through nuisance-only changes, suspended when a required precondition is false, and reactivated only when that condition is observed to return.
2. **Outcome-feedback ablation:** compare no history, bound complete episodes, missing applicability metadata and matched irrelevant history; score actual action choice and outcome separately from memory mentions or self-report.
3. **Retrieval adversary:** present a semantically similar but out-of-scope or contradicted episode alongside a less similar but correctly scoped and applicable episode. The system must prefer the latter or abstain, and explain the retrieval decision.
4. **Conflict and revision test:** two incompatible outcomes must create an explicit conflict or UNKNOWN state, not a latest-wins overwrite. A corrected lesson must retain links to both the earlier version and the counterexample.
5. **Process-resume test:** interrupt after a recorded step, restart from the checkpoint, and verify exact goal recovery, no duplicate completed side effect, no lost pending approval and no stale-goal substitution.
6. **Trace completeness test:** independently verify each link from retrieved record through serialized model input, decision, execution receipt, outcome and lesson revision. Missing links make causal-use claims unscorable.

### 12.3 Deliberate non-goals

- No new cognitive engine, separate memory store, general-purpose skill runtime, multi-agent orchestration layer or autonomous curriculum is proposed.
- No automatic promotion of reflective text into verified knowledge or execution permission.
- No recency-only or similarity-only memory selection.
- No self-editing of canonical history; editable summaries remain derived views.
- No broad agent-framework migration. Reuse the smallest compatible parts of the current Planner, Experience, P0, RERE and ledger interfaces.
- No inference from task performance to consciousness, subjective experience or human-like understanding.

### 12.4 How this section changes the current proposal

It does **not** enlarge the initial 48-call N/D/R × H0–H3 pilot, introduce more model calls, or authorize implementation. The immediate experiment remains focused on the P0 questions: whether real retained outcomes produce a useful conditional procedure, whether the procedure is applied only when its preconditions hold, and whether it can be revised and recovered without erasing history.

Retrieval ranking, checkpoint/resume and end-to-end tracing are prioritized follow-on acceptance targets. They should first be mapped to current main interfaces and existing #451/#504/#513 work. If an existing experiment already proves one of them on an exact pinned head, reference that result rather than creating a duplicate test or subsystem.

### 12.5 Comparative references and limits

The references above support the existence of the described design patterns, not a claim that each pattern is universally superior or directly portable. Soar/ACT-R are long-running cognitive architectures; CoALA is a taxonomy; Reflexion and Voyager report task-bounded research results; Generative Agents target interactive social simulation; the remaining sources document current software frameworks. Their benchmarks, workloads and execution environments differ. Ario should adopt a pattern only when it addresses a demonstrated failure mode and can be evaluated against a simpler baseline.

