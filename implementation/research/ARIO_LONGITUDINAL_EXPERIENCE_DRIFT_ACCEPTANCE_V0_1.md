# Longitudinal Retained-Experience Adaptation Under Context Drift

**Research specification v0.1 — design only / NOT IMPLEMENTED / NOT EXECUTED**

**Disposition:** proposed extension to the existing Ario memory–Planner–RERE acceptance work. No runtime change, new engine, new memory store, model run, authority change, evidence admission, or merge is included.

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

**Current result:** NOT_EXECUTED. This file is a proposed acceptance specification only.