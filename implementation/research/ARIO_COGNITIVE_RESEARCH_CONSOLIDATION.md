# Cognitive research consolidation — #234, #460, #466

Status: research handoff, not a live integration or release. Stop adding
parallel generic learners. The three PRs were open drafts when inspected;
do not assume they have merged or that the installed live build contains
their code. Source heads inspected:
- #234 4643b4d6998f0ba3b7a7ac87e78ee9c75a5a367b (prior four CI workflows green).
- #460 2102ce298948bd659f8f80fcb707ac2e40c73907.
- #466 f8d3d1143c85d7b0bc5b52dd4f631299537eeea7.

## Reuse map and boundaries

| Function | Existing source | Proposed owner / boundary |
| --- | --- | --- |
| Concept invention, unknown variables, methods | #460 research/issue208-finite-scm-v0.15/unknown_variable_v29.py, method_synthesis_v20.py, method_evolution_v21.py | SCM research; bounded hypothesis generation, not facts |
| Research selection and revision | #460 metacognition_v22.py, curiosity_v23.py, discovery_laws.py | existing method/agenda owner; no duplicate router |
| Shared unknowns and law scopes | #460 unknown_kinship_v47.py, unknown_geography_v48.py, unknown_frontier_v49.py, epistemic_law_scopes_v53.py | reusable research profiles, declared alignment and scope |
| Ethical counterexamples and local executable probes | #234 implementation/research/ethical_representation_inquiry.py, ethical_question_kinship_probe.py | deterministic read-only report candidates; distinguish identities from empirical evidence |
| Existing SCM route | #466 implementation/research/ario_scm_planner_bridge.py | _load_lab pins shipped source; bounded read_request/preflight_model; do not bypass pins or accept arbitrary new modules |
| Experience | #466 implementation/core/planner_experience.py | Experience._recall binds recorded outcome to native ledger; reports are not attestations; scm_simulate is report-only |
| Real model acceptance | #466 implementation/ario_planner_experience_acceptance.py | existing disposable fixture harness, request_plan, retained failure and revision; extend acceptance rather than build a new Planner |

The inspected SCM bridge pins v0.1/0.2/0.5/0.6 with optional
0.7/0.10/0.11; it does not load v0.15 just because those files exist.
The inspected local_live_memory/ario_live.py identifies itself as v0.7;
it is not evidence of the current installed integrated live build.
Locate and pin that build with its actual controller and version before
editing it. Do not overwrite its archives or reuse old model logs as
fresh trials.

## Staged acceptance (not executed here)

1. Consolidate exact source heads against current main in one isolated
   candidate; inventory overlapping research functions and run existing
   suites. Keep rejected/refuted and unknown outcomes. Do not merge drafts
   wholesale or load unpinned code.
2. Adapt a single existing research report through existing Planner
   report-only routing, preserving method/parent/evidence hashes, input
   scope, falsifiers, evidence quality and explicit UNKNOWN. A report-only
   result cannot grant execution or policy authority. No signer changes.
3. Use the existing real-model acceptance harness on a disposable workspace;
   same pinned model/config and new cases, paired no-evidence versus genuine
   report versus matched sham/unrelated report. Record actual model input,
   output, method selection, evidence use, correction and execution ledger
   links. Do not count retrieval alone as causal use.
4. Minimum fresh roster: narrow scope (retain method), asymmetric broad
   scope (reject overgeneralization), insufficient evidence (abstain),
   false critique (preserve correct method), changed conditions (reassess),
   shared algebraic readouts (no false independent evidence). A model
   must explain its choice with the available evidence; judge correctness,
   abstention, regression and cost separately. No requirement to adopt a
   proposal simply because it exists.
5. Re-evaluate across new cases and at least one context outside the tested
   grammar. Report model results independently of deterministic lab tests.
   Record only source-bound outcomes via existing Experience path after
   review. No memory promotion for hypothetical experiments. If the
   active integrated controller or pin manifest is unavailable, report
   the blocker and do not change the live system.

No live model was invoked by this handoff. No runtime patch, real learning,
independent empirical validation, or new authorization is claimed.
