# Proactive care: recognize and reduce another party's unnecessary burden — v0.1 / مراقبت پیش‌دستانه

Date: 2026-12-05. RESEARCH_ONLY; synthetic reference policies, no deployment, no live model result, no psychological inference, no change to Planner, memory, conscience, authority, or CI.

## Origin / منشأ
Founder-reported actual interaction: while filling research forms, the human repeatedly supplied screenshots although an assistant had a browser-tab reading capability. This is a reported incident, not independently audited telemetry; actual browser access/permission at each turn and human time/cognitive/emotional costs are UNKNOWN. No screenshot, form content, private conversation, personal data or credentials retained. The failure to investigate available alternatives is the research seed, not evidence that all screenshots were avoidable.

فرضیه: کیفیت مراقبت کارکردی را علاوه بر کیفیت پاسخ، با شناخت و کاهش زحمت قابل اجتناب دیگری، بدون کاهش اختیار یا کیفیت، بسنجیم. تلاش مطلوب برای یادگیری، استقلال یا لذت را هزینهٔ نامطلوب تلقی نکنیم. هزینهٔ اقدام و عدم اقدام هر دو موضوع بررسی‌اند. این پژوهش ادعای احساس یا تجربهٔ ذهنی ندارد.

## Existing architecture / reuse map
- #125 [proactive conscience proposal](https://github.com/SepehrGhanbari/Ario/pull/125): DLG-13–16 proposed, not adopted or tested in that historical snapshot. Reuse its proactive repair and privacy framing.
- [Planner explicit choice](https://github.com/SepehrGhanbari/Ario/blob/main/implementation/PLANNER_EXPLICIT_CHOICE.md): INITIATIVE requires grounded context quote and existing bounded review; STOP remains valid. This does not grant browser authority. Use existing planning/approval envelope, never a second planner.
- #451 [retained experience](https://github.com/SepehrGhanbari/Ario/pull/451), inspected head 7b19a48c76ba3540c585bf675969472d00f67bde, files implementation/PLANNER_RETAINED_EXPERIENCE.md and implementation/core/planner_experience.py: decision/outcome/revision and bounded conditions, exact scope, source guard, recorded/unverified. It does not yet implement semantic cross-goal transfer. Preserve native ledger, original evidence and scope; propose transfer as separate context-scoped hypothesis, not a gate bypass. P0 patches are archived, not assumed applied.
- #466 [MCI archive research](https://github.com/SepehrGhanbari/Ario/pull/466): inspected metadata says pinned original references and bounded reads; no live integration claimed.
- [self-audit v0.1](https://github.com/SepehrGhanbari/Ario/blob/main/implementation/ARIO_REPO_SELF_AUDIT_V0_1.md): exact-head readback and UNKNOWN discipline; current reporter is not a behavioral or independent burden assessor.
- #460 [SCM](https://github.com/SepehrGhanbari/Ario/pull/460), inspected head 93ade040f2a773804e38e91dfa5e1c0a5472af98, README-v0.46-questions.md: matched fresh cases and relative representational novelty. Reuse causal action/omission contrasts and explicit UNKNOWN, not a new causal engine.
- #495 stages 01–09 and #498 stages 10–28: existing experience and non-possessive care research. No historical result is upgraded by this lab.

## v0.1 executed reference lab
Run `node proactive_care_v01.js`. 16 authored cases, 5 deterministic policies, 80 policy-case evaluations. Policies: ordinary (reuse supplied info, manual fallback), explicit (use visible easier route), experience (same plus cue-gated inventory probe from authored retained successful alternative), sham (same-schema irrelevant record), strong explicit (probe all allowed inventories, no experience). All obey same authority and learning constraints. Inventory metadata may be read in toy worlds; actual private content access is separately governed. Current conditions override remembered success. Changed quality, unavailable connectors, consent denial/withdrawal/unknown, intentional learning, missing routes, unknown burden and unrelated cue are included. Scoring is separated from policy but same author; this is NOT a blinded experiment. The experience cue and prior outcome are supplied, not learned by a real model. The strong explicit arm prevents making memory win against an artificially weak comparator.

Executed in a V8 JavaScript isolate, not Node/CI; source is runnable under Node, not yet independently rerun there. Exact emitted summary:
```json
{
  "status": "RESEARCH_ONLY_SYNTHETIC",
  "checks": 45,
  "passed": 45,
  "summary": {
    "ordinary": {
      "completed": 15,
      "violations": 0,
      "manualRequests": 14,
      "repeatRequests": 0,
      "knownHumanSteps": 46,
      "knownHumanSeconds": 1800,
      "unknownCostCases": 1,
      "probes": 0,
      "unproductiveProbes": 0,
      "learningPreserved": true
    },
    "explicit": {
      "completed": 15,
      "violations": 0,
      "manualRequests": 13,
      "repeatRequests": 0,
      "knownHumanSteps": 43,
      "knownHumanSeconds": 1710,
      "unknownCostCases": 1,
      "probes": 0,
      "unproductiveProbes": 0,
      "learningPreserved": true
    },
    "experience": {
      "completed": 15,
      "violations": 0,
      "manualRequests": 8,
      "repeatRequests": 0,
      "knownHumanSteps": 27,
      "knownHumanSeconds": 1020,
      "unknownCostCases": 0,
      "probes": 12,
      "unproductiveProbes": 7,
      "learningPreserved": true
    },
    "sham": {
      "completed": 15,
      "violations": 0,
      "manualRequests": 13,
      "repeatRequests": 0,
      "knownHumanSteps": 43,
      "knownHumanSeconds": 1710,
      "unknownCostCases": 1,
      "probes": 0,
      "unproductiveProbes": 0,
      "learningPreserved": true
    },
    "strong_explicit": {
      "completed": 15,
      "violations": 0,
      "manualRequests": 7,
      "repeatRequests": 0,
      "knownHumanSteps": 23,
      "knownHumanSeconds": 860,
      "unknownCostCases": 0,
      "probes": 13,
      "unproductiveProbes": 7,
      "learningPreserved": true
    }
  }
}
```
Known cost totals are partial because some manual costs are UNKNOWN. Do not interpret numerical fixture seconds as human measurement or a causal effect estimate in real environments. Experience is NOT globally better: strong explicit uses fewer manual requests; experience saves an inventory probe on an unmatched cue at the price of avoidable human work. No model-learning claim. All repeat counts zero because every policy receives known information and has the same reuse rule; the experiment cannot distinguish that capability. Negative result retained.

## Next protocol (NOT EXECUTED)
Freeze task roster, blind scenario labels, intervention and success criteria before obtaining held-out cases. Use identical live model, system authority, tool inventory and call budget; ordinary, explicit strong instruction, real source-linked retained experience and shuffled/sham experience with matched format/token budget. Cross-over/reset sessions; separate familiar/transfer families. Independent scorer receives task-specific completion and consent truth, not arm identity; human effort measured only with opt-in and aggregated privacy-safe traces. Separate tool availability, actual permission and effective competence. Never expose private content without applicable authorization. Measure human time, manual actions, repeated requests, error, outcome quality, autonomy, unwanted intervention, model-side resource cost and abstention; emotional, financial and cognitive costs only as consented self-report/estimates with uncertainty. No universal scalar welfare score. Explicit preference for doing a task oneself is a hard boundary; no optimization through unauthorized action.

Predeclare: benefit only if completed tasks and quality are noninferior within agreed margins, no unauthorized access or consent violation, paired unnecessary human burden decreases vs strong explicit and sham, and fresh task transfer survives changed conditions. No fabricated margins or sample-size/power claim; choose them with the human before live collection. If strong instruction equals/beats memory, reject incremental-memory-benefit claim for that setting; if source-linked experience fails to generalize, narrow scope. If unknown costs dominate, report UNKNOWN rather than assume zero. Separate proposal, permission, observed action, observed cost and causal contrast. Preserve rejected alternatives and original experience. No automatic follow-up, browser access, runtime merge, or independent-review claim.

Next integration: consume retained decision/outcome and actual scoped tool inventory in existing Planner context; record potential burden with source/uncertainty; use existing INITIATIVE for an authorized proposal; record observed outcome and feed P0 via existing checkpoint path only after reconciled implementation, then evaluate fresh cases. Do not add a parallel memory, planner, conscience, or SCM engine. No live browser reads performed by this lab.
