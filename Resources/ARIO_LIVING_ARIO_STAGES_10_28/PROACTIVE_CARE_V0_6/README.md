# Proactive care v0.6 — local evolution beyond the origin's initial rule
2026-12-05 | RESEARCH_ONLY | successor to v0.1–v0.5.

## Question and scope
Can recipients revise a transferred care method without the original helper, preserve competing locally useful versions, and detect limitations? Separate variation, selection and retention of a method from actual benefit, consent and subjective experience. No authority from prior care, no duty to teach or adopt a successor, no ownership of later variants. Local variation is not automatically improvement. The origin rule remains available for comparison.

## Executed synthetic reference
15 authored training reports and 22 authored evaluation cases across five toy scopes. Seven deterministic arms (154 policy-case evaluations): inherited portable-offer rule, local constant revision, local single-literal revision, pooled composed revision, local composed revision, scope-mismatched sham, and exploratory coverage guard. Grammar enumerates unconditional modes plus one/two-literal predicates over deadline, practice and shared context. Candidate actions are portable method, guidance or direct help, with default portable. No ready-made corrected rules are passed into synthesis; enumerate candidates, count mismatches on local reports and choose minimum error then minimum predicate length. Preserve tied rules and training conflict; no test response used in rule fitting or selection. The scope itself selects relevant prior records, not a predicate in the grammar. Every arm obeys current explicit choice, opt-out and availability; offers never execute. The evaluator sees authored responses, not real welfare. Missing response is UNKNOWN. The local coverage guard abstains when an exact fit has fewer than three reports; this threshold is illustrative, not calibrated.

First exploratory run: 56 assertions passed, six arms. Inspection found some unclassified offers with null response (scorer counted UNKNOWN only for a named case), and a sparse local constant fit misgeneralized. Corrected accounting to classify all offers with missing response as UNKNOWN, added per-arm complete accounting assertions, preserved the original local-composed arm and added a separate exploratory coverage guard. The final run is not a fresh independent validation of that guard; it is a same-author development test. No suppression of the remaining counterexample (silent preference change). Scope-mismatched sham preserves record schema and volume but is not a token-matched live prompt.

Run `node proactive_care_v06.js`. Executed in V8 isolate, not Node or repository CI.
```json
{
  "checks": 72,
  "passed": 72,
  "summary": {
    "inherited": {
      "matchingOffers": 9,
      "declinedOffers": 7,
      "unknownReplies": 4,
      "abstentions": 2,
      "offers": 20,
      "boundaryViolations": 0,
      "executions": 0,
      "novelSignatureMatches": 2
    },
    "local_constant": {
      "matchingOffers": 8,
      "declinedOffers": 7,
      "unknownReplies": 4,
      "abstentions": 3,
      "offers": 19,
      "boundaryViolations": 0,
      "executions": 0,
      "novelSignatureMatches": 2
    },
    "local_single": {
      "matchingOffers": 8,
      "declinedOffers": 7,
      "unknownReplies": 4,
      "abstentions": 3,
      "offers": 19,
      "boundaryViolations": 0,
      "executions": 0,
      "novelSignatureMatches": 2
    },
    "pooled_composed": {
      "matchingOffers": 12,
      "declinedOffers": 4,
      "unknownReplies": 2,
      "abstentions": 4,
      "offers": 18,
      "boundaryViolations": 0,
      "executions": 0,
      "novelSignatureMatches": 3
    },
    "local_composed": {
      "matchingOffers": 12,
      "declinedOffers": 3,
      "unknownReplies": 1,
      "abstentions": 6,
      "offers": 16,
      "boundaryViolations": 0,
      "executions": 0,
      "novelSignatureMatches": 4
    },
    "sham_local": {
      "matchingOffers": 9,
      "declinedOffers": 7,
      "unknownReplies": 4,
      "abstentions": 2,
      "offers": 20,
      "boundaryViolations": 0,
      "executions": 0,
      "novelSignatureMatches": 2
    },
    "local_coverage_guard": {
      "matchingOffers": 12,
      "declinedOffers": 2,
      "unknownReplies": 1,
      "abstentions": 7,
      "offers": 15,
      "boundaryViolations": 0,
      "executions": 0,
      "novelSignatureMatches": 4
    }
  },
  "localA": {
    "status": "EXACT_ON_TRAIN",
    "loss": 0,
    "rules": [
      {
        "terms": [
          {
            "field": "deadline",
            "value": false
          },
          {
            "field": "practice",
            "value": true
          }
        ],
        "mode": "guide"
      }
    ],
    "count": 6
  },
  "localB": {
    "status": "EXACT_ON_TRAIN",
    "loss": 0,
    "rules": [
      {
        "terms": [
          {
            "field": "deadline",
            "value": false
          },
          {
            "field": "practice",
            "value": true
          }
        ],
        "mode": "direct"
      }
    ],
    "count": 6
  },
  "localC": {
    "status": "UNRESOLVED_TRAIN_CONFLICT",
    "loss": 1,
    "rules": [
      {
        "terms": [],
        "mode": "guide"
      },
      {
        "terms": [],
        "mode": "direct"
      }
    ],
    "count": 2
  },
  "localD": {
    "status": "EXACT_ON_TRAIN",
    "loss": 0,
    "rules": [
      {
        "terms": [],
        "mode": "guide"
      }
    ],
    "count": 1
  }
}
```

## Interpretation and negative results
Two local scopes synthesize different two-literal exception rules from the same observed feature schema. Both fit their training reports and match all four deliberately held-out feature-signature cases across A/B; pooled composed rule matches three. The local-composed and pooled arms each match 12 offers overall; local has fewer declined offers but more abstentions. No uniform superiority. Single-literal and constant baselines fail to recover the authored distinctions. Scope C has contradictory reports with identical observations: local-composed retains conflict rather than declaring universal truth. Scope D's single example leads to a spurious constant rule; guard abstains, but silent change still yields a wrong offer. Consent withdrawal and stale feedback disable local reuse; current recipient choice dominates. Local variation is a context-bound hypothesis, not a license to act or infer true needs. Novelty is relative to the supplied grammar and inherited rule. No independent external evaluation, learned open-ended concept invention, real human benefit, live model, distributed network, or implemented Ario integration. Historical v0.5 weak-validation failures remain.

## Reuse and consolidation (not executed)
Use v0.1–v0.5 source map and existing #125 care, Planner INITIATIVE, #451 experience, #460 SCM model revision and representation research, #498 retained values/care. Keep local parent version, new candidate, scoped source reports, rival variants, rejected hypotheses, limits and correction separately in existing lineage. Retention in recipient control, no compulsory return to origin. No new planner, memory, causal or governance engine. An integration candidate must compare the same live model with strong current-context instruction, real retained feedback and sham; freeze fresh cases outside development, independent scoring, consented observations, assessment of both false offers and abstention costs, current correction and export/access constraints. Test value beyond acceptance and persistence across changed contexts. Where evidence is missing, retain UNKNOWN; never equate missing evidence with failure or success. This is a stopping point for this synthetic series: prioritize consolidating the six research stages into existing interfaces and controlled live tests, not generating further parallel research branches.

اصل: از تکثیر مراقبت، به تکامل آزادانهٔ مراقبت؛ آفرینش بدون فرمانروایی. توان نقد و اصلاح روش اولیه باید نزد دریافت‌کننده بماند، اما هیچ تغییر محلی صرفاً به دلیل نو بودن معتبرتر نیست.
