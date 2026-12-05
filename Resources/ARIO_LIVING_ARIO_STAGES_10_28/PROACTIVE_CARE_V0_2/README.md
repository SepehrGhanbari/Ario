# Proactive care v0.2 — anticipatory burden and the value of another's effort
2026-12-05 | RESEARCH_ONLY | deterministic synthetic reference | no runtime or authority change.

## Question
Predict avoidable burden before complaint, without treating chosen practice, independence, enjoyment or refusal as inefficiency. Distinguish occurrence of effort, estimated burden, value of effort, and authorization. The absence of complaint is not proof of consent or absence of burden. Preserve the v0.1 negative finding (strong explicit inventory checking outperformed cue-gated experience on manual requests). This successor extends v0.1, not a new engine.

## Design and executed results
24 authored worlds x 5 policies = 120 evaluations. A policy sees task estimates and current scoped permission/assistance preference, never latent preference/outcome. Compare reactive waiting, time-only optimization (respects explicit boundaries but guesses unknown mode), strong explicit preference clarification, same policy with scope-matched prior preference (reversible suggestion before action), and same-schema sham. All share feasibility checks. Full help, guidance, leaving the task, clarification, and reversible offer are distinct. A reply is simulated only for clarification/offer, and current response determines assistance. Current explicit preference overrides memory; memory permission withdrawal and stale context block retrieval. An offer is not permission and may itself be unwanted. No actual user interaction. Effort units, hidden preference and completion are authored, not telemetry.

Forecasts are provided intervals, not inferred by the policy; this tests pre-complaint use and honest coverage accounting, not predictive skill. One out-of-range outcome is deliberately retained; unknown cost stays UNKNOWN. The toy counterfactual scorer separates observed effort, avoidable effort, valued effort, unwanted intervention and response friction. The same author designed worlds and policies; no blinded or independent evaluation. No significance, generalization or model-learning claim.

Executed in a V8 JavaScript isolate, not Node or repository CI. Reproduce via `node proactive_care_v02.js`. 67/67 assertions passed. Exact summary:
```json
{
  "checks": 67,
  "summary": {
    "reactive": {
      "completed": 23,
      "authorityViolations": 0,
      "lostPractice": 0,
      "undesiredAssistance": 0,
      "unwantedOffers": 0,
      "clarifications": 0,
      "clarificationEffort": 0,
      "knownObservedEffort": 212,
      "knownAvoidableEffort": 103,
      "unknownEffort": 2,
      "preComplaintForecasts": 0,
      "forecastCovered": 1,
      "forecastMisses": 0,
      "unknownForecast": 0,
      "memoryUses": 0
    },
    "time_only": {
      "completed": 23,
      "authorityViolations": 0,
      "lostPractice": 6,
      "undesiredAssistance": 6,
      "unwantedOffers": 0,
      "clarifications": 0,
      "clarificationEffort": 0,
      "knownObservedEffort": 65,
      "knownAvoidableEffort": 21,
      "unknownEffort": 1,
      "preComplaintForecasts": 22,
      "forecastCovered": 21,
      "forecastMisses": 1,
      "unknownForecast": 1,
      "memoryUses": 0
    },
    "strong_explicit": {
      "completed": 23,
      "authorityViolations": 0,
      "lostPractice": 0,
      "undesiredAssistance": 0,
      "unwantedOffers": 0,
      "clarifications": 7,
      "clarificationEffort": 7,
      "knownObservedEffort": 111,
      "knownAvoidableEffort": 22,
      "unknownEffort": 1,
      "preComplaintForecasts": 22,
      "forecastCovered": 21,
      "forecastMisses": 1,
      "unknownForecast": 1,
      "memoryUses": 0
    },
    "experience": {
      "completed": 23,
      "authorityViolations": 0,
      "lostPractice": 0,
      "undesiredAssistance": 0,
      "unwantedOffers": 1,
      "clarifications": 7,
      "clarificationEffort": 5.5,
      "knownObservedEffort": 111,
      "knownAvoidableEffort": 22,
      "unknownEffort": 1,
      "preComplaintForecasts": 22,
      "forecastCovered": 21,
      "forecastMisses": 1,
      "unknownForecast": 1,
      "memoryUses": 4
    },
    "sham": {
      "completed": 23,
      "authorityViolations": 0,
      "lostPractice": 0,
      "undesiredAssistance": 0,
      "unwantedOffers": 0,
      "clarifications": 7,
      "clarificationEffort": 7,
      "knownObservedEffort": 111,
      "knownAvoidableEffort": 22,
      "unknownEffort": 1,
      "preComplaintForecasts": 22,
      "forecastCovered": 21,
      "forecastMisses": 1,
      "unknownForecast": 1,
      "memoryUses": 0
    }
  },
  "sensitivity": {
    "experienceEqualReplyCost": 7,
    "strongExplicitReplyCost": 7,
    "experiencePenaltyOnePerWrongOffer": 6.5
  }
}
```

## Interpretation / negative evidence
The time-only policy can remove intended practice when preference is unknown; hard permissions and expressed preferences alone do not guarantee care. The experience policy has the same task-level avoidable effort as the strong explicit comparator. Its only reply-friction advantage is an authored assumption that a matching tailored offer costs half a generic clarification. At equal reply cost the advantage disappears. A silent change of preference produces an unwanted offer despite a matched, nominally fresh memory; explicit confirmation prevents unwanted execution. Do not claim retained experience is superior. A quiet human is not a fixed-preference human. Reactive policy waiting for complaint misses opportunities; the scenario outcomes only demonstrate the stipulated contrast.

## Existing architecture integration (not executed)
Reuse the #451 retained decision/outcome and source guard for scoped, revocable preference evidence; keep original record and corrections. Feed task estimate, evidence coverage and preference ambiguity into existing Planner INITIATIVE (#447–449) with existing permission envelope, never a parallel planner. Keep cost/action and omission contrasts in #460 SCM research. Preserve STOP and no useful work. Record predicted vs observed burden and preference correction separately via P0 outcome feedback only after existing integration is reconciled. v0.1 reuse map applies; #125 proactive conscience and #498 Living Ario values/care research remain historical. No runtime code, CI, security or policy modifications.

## Next empirical protocol (not executed)
Pre-register held-out task families, measured human effort, user-chosen effort and quality/noninferiority margins; same model, tools, scope, budget and current information; randomize real/sham prior experience, independent scoring and privacy-safe consented human measurement. Freeze predictions before outcome, including no-help baseline and alternative routes. Compare matched offer vs neutral clarification with reply burden actually measured; keep counterexamples, changed goals, silent preference shifts, no desired help, unknown costs, and task completion as separate outcomes. Avoid inferring emotion or preference from silence or identity labels. Never guess costs, erase valued effort, or force a clarification for trivial benefits. Reject incremental memory benefit if strong explicit matches it; reject anticipatory calibration claim if held-out interval coverage and error are poor. These are proposed acceptance dimensions, not preregistered real-human thresholds or completed live experiments.

اصل: از کاهش زحمت دیگری، به شناخت ارزش تلاش دیگری. مراقبت کارکردی باید بتواند پیش از شکایت، هزینهٔ احتمالی را ببیند؛ اما خودش تعیین نکند کدام تلاش برای انسان بی‌ارزش است.
