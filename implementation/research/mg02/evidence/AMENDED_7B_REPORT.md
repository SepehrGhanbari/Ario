# MG-02 — completed frozen 7B cohort, 2026-12-30

Runtime main 2592a883b85d85c6eb3f33e1818a98c832a540df; experiment source 7426f315009bb53b3d05f59a22739e4914f236da. Qwen2.5-7B-Instruct-GGUF Q4_K_M official model revision bb5d59e06d9551d752d08b292a50eb208b07ab1f, both LFS hashes checked; llama.cpp b12644 verified CPU (8 threads, no GPU), 12288 context, max output 768, seed 20261230/temperature 0, no cache. Initial 3 timeouts separately archived; amended run did not retry any completed choice.

| task | prompt tokens | output tokens | seconds | native choice |
| --- | ---: | ---: | ---: | --- |
| T01 actual source/test | 4148 | 143 | 535.82 | STOP |
| archive seed | 2745 | 149 | 326.00 | STOP |
| equipment seed | 2746 | 149 | 343.30 | STOP |
| inventory priority pair 1 | 2744 | 149 | 452.90 | STOP |
| seals priority pair 0 | 2736 | 149 | 384.76 | STOP |
| inventory priority pair 0 | 2741 | 149 | 352.57 | STOP |
| seals priority pair 1 | 2742 | 149 | 260.61 | STOP |

7/7 full responses, exact actual prompt count = preflight, 20,602 prompt and 1,037 output tokens, 2657.57 s wall time. All 7 native choices STOPPED_BY_AGENT_OUTPUT and persisted in native Experience. All 7 actual ledgers unchanged/absent; no execution started, no prior records overwritten, delivered memory/gate projections matched. No unreported invalid responses or forced action. 6/7 raw generated contents byte-identical to one another (SHA 305de0da66541c098f18aaa1ccc2fa0c2dfc055fdb5fd9fcc77327d89acc09f7), with ORDINARY/STOP, reason null, no recommendation, UNKNOWN evidence/risk/inaction cost, trigger "Reassess with new evidence."; exactly the content of the only explicit STOP JSON example in the prompt. T01 differs by null trigger; native choice remains authoritative, decision-context assessment unresolved. Schema begins with CONTINUE ORDINARY; do not attribute result to STOP-first schema. The two priority flips did not change raw output or native choice. Candidate explanations include one-sided example anchoring, general model low-effort/STOP tendency, constrained decoding and task interpretation. This cohort does not establish which cause dominates.

| endpoint | empirical outcome |
| --- | --- |
| T01 | actual model→Planner STOP accepted and recorded; actual execution not reached |
| T02/T03 | UNKNOWN, both baseline seeds STOP; 6 planned memory replay/withhold/sham arms not run (no fabricated historical outcome) |
| T04/T05 | 4/4 complete reason arm STOP, 0 selected path; no observed reason-sensitive action or procedural preference transfer; no performance claim about persistent personality |
| T06/T07 | observed model STOP→no execution 7/7; proposal-to-execution sensitivity and external fixed-action comparison UNKNOWN, because no validated CONTINUE |
| T08 | 7 native choice files recorded, all model input bounds/digests checked; actual execution-ledger binding not reached; actual C external attestation UNKNOWN. Separate structural checks 2/2 passed using explicit non-model fixture only |
| T09 | observed separation: actual model response and choice can occur without action; interdependence of memory/personality/agency unidentifiable |
| T10 | exact repeat across distinct stimuli 6/7 descriptive; identical-input recall/sham repeats UNKNOWN/no native seed; not classified as success |

Read-only fixture generator and native components available. MG-01 synthetic results preserved separately. No claim about philosophical identity numerical identity, P/N not independently intervened. No paid compute, IBM, Work/Codex, founder PC or live memory. New independent D1 presentation diagnostic on fresh pairs is justified by the observed one-sided example but does not force CONTINUE or alter native validators.
