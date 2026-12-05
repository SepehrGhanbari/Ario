# v0.32 — semantic interpretation and party confirmation

Research-only continuation of v0.30. Reuses its finite negotiation solver,
question agenda and response validation; no new solver or live Planner route.

A model receives the answer, relevant question, respondent's declared
needs/evidence, and shared constraints (not other parties' private statements).
It generates up to three competing structured interpretations with verbatim
supporting spans. A separate critique call receives all drafts and searches
for negation, conditional wording, prior conflicting statements and possible
counterexamples; asks clarification questions. The engine verifies literal
quote membership and exact critique coverage. It dry-runs each draft against
the v0.30 solver to detect invalid schemas, cross-party need edits, and
consequences for existing configurations. Changed feasibility/satisfaction
examples are model-level counterfactuals, not evidence about mental states.

Freeze the complete review packet and candidate digests. No ranking or
automatic selection. An independently supplied, party-attributed decision
must name the exact packet and candidate, with a statement and source
reference. Reject/unsure/pending/correction retain original text without
structured edits. A correction requires a new packet. Confirmed drafts
re-enter v0.30 together; all constraints and budget are replayed. A confirmation
is a declared attribution, not authenticated identity or consent to act.

## Local CLI

From this directory, using the existing repository Python paths:
- python -B semantic_cli_v32.py agenda input.json (input keys: problem, optional question_budget)
- python -B semantic_cli_v32.py prepare input.json --model qwen2.5:3b --ollama-url http://127.0.0.1:11600
  (input keys: agenda, agenda_sha256, answer; answer has party, question_id,
  answer, evidence_refs). Save stdout and show the complete candidate patch,
  quotes, critique and counterfactual examples to the respondent.
- python -B semantic_cli_v32.py revise input.json (input keys: agenda,
  agenda_sha256, items; each item has packet, packet_sha256, decision;
  decision is null or has packet_sha256, party, decision, candidate_id,
  statement, source_ref). CONFIRM_EXACT requires candidate ID; REJECT_ALL,
  UNSURE and CORRECTION_REQUIRED require null. Never manufacture a decision
  from model output.

The optional Ollama adapter reuses the existing Planner loopback endpoint,
strict transport/framing and bounded JSON decoder; no Planner run, remote
endpoint, or tools. CLI prints to stdout only. Scripted model doubles in tests
are not evidence of actual LLM interpretation accuracy. Exact quote matching
does not establish entailment; critique may miss ambiguity or be biased.
The model can abstain or fail schema validation. No independent model critique,
real participant study, authenticated consent, production activation, memory,
signer or main changes claimed. Earlier negative results remain preserved.

## Small-model clarification mode and observed falsifier

The actual local qwen2.5:3b Persian synthetic probe returned paraphrases
of the uncertainty but copied the full answer into the source-ID field,
invented a numeric need weight, and omitted a required patch field. The
full structured mode rejected that output before critique/adoption. This
negative result is not a semantic accuracy pass.

For ambiguous or underspecified answers, use prepare --clarification-only.
It separates semantic exploration from operational modeling: simpler
JSON-schema constrained readings with exact answer quotes, then ordered
critique and counterquotes. Each patch is empty by construction; even a
confirmed clarification cannot add a solver constraint. To adopt actual
needs, collect explicit operational details and prepare a fresh full
structured packet. No automatic retry or rewriting of the failed draft.
