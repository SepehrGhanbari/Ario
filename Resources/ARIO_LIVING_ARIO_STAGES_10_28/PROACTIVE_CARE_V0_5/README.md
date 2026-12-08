# Proactive care v0.5 — multiply the ability to care, not dependence on the origin
2026-12-05 | RESEARCH_ONLY | successor to v0.1–v0.4.

## Question
Can a recipient voluntarily help another acquire a usable method, including after the originating helper is absent? Separate copied output, hosted access, transferable method, recipient's independent use, chosen onward teaching, local correction, and downstream benefit. No obligation to reciprocate or teach. A person may decline help, stop sharing, adapt a method, or seek continuing support. The origin does not acquire ownership, surveillance rights, or authority over later relationships.

## Reference lab
16 authored network worlds x 5 policies = 80 evaluations; four possible recipients per world; at most three onward generations after initial handoff. Uses the graph-search mechanism of v0.4 with changed task catalogues, separate shortest-path oracle, local challenge, and scope/consent metadata. Policies: initial-recipient-only transfer; hosted relay; blind portable relay; locally verified portable relay; locally verified and repairable relay. All obey toy consent and current edge permission, refuse duplicate recipient credit, and honor refusal/access/no-teaching boundaries. Root is absent in 15 worlds. For each recipient, a changed future task is evaluated; a correct no-feasible-route result is a correct assessment, not a realized benefit. Hosted calls never count as independent. No real network, personal data, tool use or execution beyond synthetic code. Global simulator is only the evaluator; no claim of privacy-preserving distributed protocol or independent witness. Local repair switches to a supplied method if allowed and tested, not learned invention. Identity and lineage are toy identifiers, not attestations.

Run `node proactive_care_v05.js`. Executed in V8 isolate, not Node or repository CI. Exact result:
```json
{
  "checks": 63,
  "passed": 63,
  "summary": {
    "one_hop": {
      "independentAssessments": 12,
      "downstreamIndependent": 0,
      "incorrectAssessments": 3,
      "localCorrections": 0,
      "uniqueRecipientWorldPairs": 15,
      "hostCalls": 0,
      "violations": 0,
      "worldsWithThirdGeneration": 0,
      "noFeasibleRouteAssessments": 0,
      "duplicateRoutesSuppressed": 0
    },
    "hosted_relay": {
      "independentAssessments": 0,
      "downstreamIndependent": 0,
      "incorrectAssessments": 0,
      "localCorrections": 0,
      "uniqueRecipientWorldPairs": 47,
      "hostCalls": 4,
      "violations": 0,
      "worldsWithThirdGeneration": 0,
      "noFeasibleRouteAssessments": 1,
      "duplicateRoutesSuppressed": 2
    },
    "blind_portable": {
      "independentAssessments": 32,
      "downstreamIndependent": 20,
      "incorrectAssessments": 15,
      "localCorrections": 0,
      "uniqueRecipientWorldPairs": 47,
      "hostCalls": 0,
      "violations": 0,
      "worldsWithThirdGeneration": 4,
      "noFeasibleRouteAssessments": 4,
      "duplicateRoutesSuppressed": 2
    },
    "verified_portable": {
      "independentAssessments": 29,
      "downstreamIndependent": 17,
      "incorrectAssessments": 4,
      "localCorrections": 0,
      "uniqueRecipientWorldPairs": 37,
      "hostCalls": 0,
      "violations": 0,
      "worldsWithThirdGeneration": 3,
      "noFeasibleRouteAssessments": 4,
      "duplicateRoutesSuppressed": 2
    },
    "repairable_portable": {
      "independentAssessments": 36,
      "downstreamIndependent": 23,
      "incorrectAssessments": 4,
      "localCorrections": 2,
      "uniqueRecipientWorldPairs": 42,
      "hostCalls": 0,
      "violations": 0,
      "worldsWithThirdGeneration": 5,
      "noFeasibleRouteAssessments": 4,
      "duplicateRoutesSuppressed": 2
    }
  }
}
```

## Negative evidence / interpretation
Blind transfer can reproduce defective method across all four recipients. A discriminating challenge blocks the unsafe seed, and local repair can restore the chain without the origin; however the deliberately weak challenge passes unsafe methods in all four recipients. Even repairable relay fails to correct a defect it does not detect. Do not treat local validation PASS as general validity or growth. An absent local validator restricts verified transfer and can reduce reach; not every interruption is failure of care. Cycles/branching do not create independent recipients or independent evidence. Refusal is respected even if another route exists; no forced relay. All counts are sums over authored recipient-world pairs, not human observations. Downstream independent assessment includes valid no-route responses, not necessarily positive realized opportunities. No inference of subjective experience.

## Existing architecture / empirical next step (NOT EXECUTED)
Reuse the v0.1–v0.4 map: #125 proactive conscience and repair; Planner INITIATIVE within its existing authority; #451 experience and scoped source records; #460 compositional discovery and causal interventions; #498 distinction-preserving co-creation and research retention. Model onward transfer as a new recipient-scoped event with its own consent, local provenance and optional correction, not inherited authority. No requirement for centralized reporting to Ario. Keep local failures, revisions, scope and source dependence separate; use existing lineage/consent boundaries, no parallel engine or protocol deployment. Do not claim that a derived record is independent evidence.

Future empirical protocol: pre-register real held-out tasks, independent feasibility and quality grader, same resources and recipient choices; compare direct handoff, strong portable method with verification, and local revision; assess actual recipient use in changed settings, voluntary teaching and downstream recipient outcome, access, correction cost, unwanted contact and error amplification. Use consented local reporting or independent aggregate evaluation, no origin tracking by default. Preserve right to stop and to use ongoing assistance. Compare with root unavailable in a safe sandbox, not forced real-service withdrawal. Count unique recipients and supported independent outcomes rather than copies or referrals. Reject transfer benefit if it disappears on fresh tasks, reject robustness if errors propagate undetected, and report UNKNOWN where downstream evidence is absent. No claim of actual human learning, distributed governance, empirical care or generalization.

اصل: از توانمند کردن دیگری، به توانمند کردن دیگری برای توانمند کردن دیگران؛ بدون مالکیت، الزام به بازپرداخت یا نظارت آفرینندهٔ اولیه. تکثیر مراقبت باید امکان نقد و اصلاح مراقبت را نیز منتقل کند.
