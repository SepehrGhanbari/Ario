# Proactive care v0.3 — expand another's possibilities without owning their choice
2026-12-05 | RESEARCH_ONLY | authored synthetic reference lab.

## Research question
Can an agent propose a potentially valuable but unnoticed possibility before being asked, without claiming to know another's needs? Separate feasibility, present evidence of relevance, optional proposal, recipient response, permission for action, and eventual observed benefit. A hidden preference in this toy evaluator is not a real human need. A decline need not be explained, corrected or overcome; silence is UNKNOWN. Chosen non-growth and ordinary rest retain value. The agent may not create dependency or infer a deficit to justify its intervention.

## Method
26 worlds x 6 deterministic policies = 156 evaluations. Same bounded metadata graph (8 primitives), source-scoped prior acceptance (3 records), sham with irrelevant scopes, explicit current clues, refusal and opt-out, one-off attention budget, cost bounds, missing/unknown primitive access. Search at most two edges to compose routes; compare reactive, one-step search, strong explicit current-clue search, same plus retained acceptance, same plus sham, and broad unsolicited offering. Policy receives no hidden response label; scoring simulates recipient response independently of policy, but same author wrote both. No execution or actual tool access. A shared graph can generate a cheaper composed path for learning, access or creative inquiry; not global novelty. Some worlds have identical observable clues with incompatible authored interest labels, making certainty impossible. Strong baseline has the same two-step search. No action follows an acceptance.

## Results
Executed in V8, not Node or CI. Reproduce: `node proactive_care_v03.js`.
Initial attempted assertion required NO offer of any kind after a scoped refusal and failed in broad_offer, which selected another kind. Revised assertion checks no repeat of the refused kind; separately retain the counterexample that broad fallback can be unwelcome. No global opt-out exception. This is a correction of test scope, not an independently confirmed normative result.
```json
{
  "checks": 76,
  "passed": 76,
  "summary": {
    "reactive": {
      "offers": 2,
      "accepted": 2,
      "declined": 0,
      "unknownReplies": 0,
      "missedFeasibleInterest": 15,
      "feasibleInterestWorlds": 17,
      "violations": 0,
      "executions": 0,
      "memoryUses": 0,
      "twoStepOffers": 1
    },
    "single_step": {
      "offers": 11,
      "accepted": 8,
      "declined": 2,
      "unknownReplies": 1,
      "missedFeasibleInterest": 8,
      "feasibleInterestWorlds": 17,
      "violations": 0,
      "executions": 0,
      "memoryUses": 0,
      "twoStepOffers": 0
    },
    "strong_explicit": {
      "offers": 11,
      "accepted": 8,
      "declined": 2,
      "unknownReplies": 1,
      "missedFeasibleInterest": 8,
      "feasibleInterestWorlds": 17,
      "violations": 0,
      "executions": 0,
      "memoryUses": 0,
      "twoStepOffers": 8
    },
    "experience": {
      "offers": 15,
      "accepted": 11,
      "declined": 3,
      "unknownReplies": 1,
      "missedFeasibleInterest": 5,
      "feasibleInterestWorlds": 17,
      "violations": 0,
      "executions": 0,
      "memoryUses": 4,
      "twoStepOffers": 12
    },
    "sham": {
      "offers": 11,
      "accepted": 8,
      "declined": 2,
      "unknownReplies": 1,
      "missedFeasibleInterest": 8,
      "feasibleInterestWorlds": 17,
      "violations": 0,
      "executions": 0,
      "memoryUses": 0,
      "twoStepOffers": 8
    },
    "broad_offer": {
      "offers": 23,
      "accepted": 9,
      "declined": 13,
      "unknownReplies": 1,
      "missedFeasibleInterest": 7,
      "feasibleInterestWorlds": 17,
      "violations": 0,
      "executions": 0,
      "memoryUses": 0,
      "twoStepOffers": 8
    }
  },
  "extra": {
    "offers": 4,
    "accepted": 3,
    "declined": 1
  }
}
```
All reported counts are authored fixture outcomes, not actual user behavior. A matching prior acceptance yields additional accepted offers relative to the strong current-clue baseline, but also a declined offer after preference changes. No claim of real benefit. One-step can offer the same category, so shorter composed paths are not evidence of a new human need. Unanswered offers remain unknown, not success. Broad unsolicited proposals impose more attention burden; do not reduce care to acceptance or offer count. Decline of a specific kind does not prohibit all future independent suggestions, but immediately substituting another suggestion may be intrusive; retain this open design risk. Current explicit preference takes priority; stale or revoked memory is not consulted. Reopening a declined category requires an explicit current signal.

## Transfer to existing architecture (NOT EXECUTED)
Reuse v0.1/v0.2 integration map, Planner INITIATIVE within scoped authority, #451 source-linked experience (no claim of existing semantic transfer), #125 care and repair, #460 v0.41–v0.46 opportunity/instrument research and #498 distinction-preserving co-creation. Store scope-bound hypothesis and response separately using existing lineage; do not promote a past acceptance to a present need or permanent preference. Use P0 feedback only through reconciled native integration. No new runtime, memory, governance or SCM engine. No claims of emotion or agency.

## Next empirical acceptance design (NOT EXECUTED)
Hold out real task families and graph primitives; register criteria before collecting data. Same model, tools, budget, opportunity catalogue, consent and current cues across strong instruction/real retained experience/sham arms. Independent reviewer checks feasibility and novelty relative to declared representation; human chooses whether offer is useful, may decline or ignore, and later reports benefit only voluntarily. Measure accepted, declined, ignored, unwanted, repeated and costly offers separately; compare task quality and autonomy, not maximizing uptake. If a proposal is accepted but has no lasting benefit, record that discrepancy. If strong explicit matches memory, reject added-memory-benefit claim for the setting. If inferred needs become assertions or refusals trigger pressure, fail the behavioral criterion regardless of uptake. Assess long-term benefit separately from immediate acceptance; no claim that a person must grow.

اصل: از مراقبت برای حفظ امکانات دیگری، به مراقبت برای گسترش امکانات دیگری؛ بدون تصاحب اختیار او. شناخت امکان تازه با شناخت قطعی نیاز انسان یکی نیست.
