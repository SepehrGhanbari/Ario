# Ario Independent Model Roadmap v0.1

**Document status:** DRAFT · OWNER REVIEW REQUIRED  
**Workstream:** GitHub Issue [#559](https://github.com/SepehrGhanbari/Ario/issues/559)  
**Architect / project owner:** Sepehr Ghanbari  
**Baseline:** main at 00fbddf289f395a41d219377ffc746f971f6d188  
**Evidence snapshot:** 20 December 2026 (UTC)  
**Scope:** RESEARCH_ONLY · DESIGN_ONLY · DOCUMENTATION_ONLY

**Current gates:** IMPLEMENTATION_NOT_AUTHORIZED · TRAINING_NOT_AUTHORIZED · PRODUCTION=NO_GO · TRUST_ACTIVATION=NO_GO

This document is a research and architecture proposal. It does not select or endorse a model, establish that any model is unbiased or uncensored, approve model downloads or inference, authorize training, or change Ario's runtime, trust, identity, memory, governance, or production state.

---

## 1. Executive purpose

Ario should be able to continue its epistemic work without being structurally dependent on one model vendor, hosted API, model registry, government, or commercial platform. The aim is not to train a foundation model immediately, nor to remove safety boundaries. The aim is to make the reasoning substrate replaceable while Ario retains control of its own persistent state, evidence history, evaluation protocol, and decision boundaries.

The central design proposition is:

> A model may help Ario reason, but it must not become the authority that owns Ario's memory, identity, evidence history, or permission to act.

The current repository already contains a local Ollama Planner path and a separate Qwen2.5-14B GGUF / llama.cpp research inference path in GitHub Actions. These are useful foundations, but they do not yet establish complete operational, vendor, epistemic, evaluation, or training independence. The two paths use different models, runtimes, machines, and trust contexts and must not be conflated.

The most defensible near-term direction is to preserve the existing Qwen2.5-14B research critic, assess Qwen3-4B as a small local candidate, and retain a non-Qwen family such as Phi-4-mini as a genuine vendor-diversity control. Gemma 3 and Mistral 7B remain additional candidates with distinct licensing and provenance considerations. No candidate is approved by this roadmap.

### 1.1 Intended outcomes

1. **Replaceability:** Ario can switch inference models without rewriting or losing its persistent memory, claim history, provenance, revisions, or audit records.
2. **Artifact control:** every used model is tied to an exact repository, revision, artifact identity, license, digest, and acquisition record.
3. **Operational independence:** at least one useful inference path can operate locally without a mandatory hosted API, subject to separately authorized validation.
4. **Epistemic accountability:** the system distinguishes evidence, model-generated hypotheses, uncertainty, refusal, unavailable tools, and capability failures.
5. **Evaluation independence:** model selection is based on a preregistered, multilingual, adversarially balanced evaluation—not a provider's single score or the model's self-report.
6. **Governance separation:** freedom to investigate lawful, non-harmful questions does not confer authority to perform consequential or harmful actions.
7. **Long-term optionality:** only after the earlier layers are demonstrated should Ario consider controlled fine-tuning or a small from-scratch pretraining study.

### 1.2 Non-goals

- Proving consciousness, subjective experience, personhood, or ontological independence.
- Claiming that local inference is automatically safe, neutral, private, or unbiased.
- Building a second memory, evidence, identity, or trust system beside existing Ario machinery.
- Treating a community model labelled uncensored as evidence of epistemic independence.
- Rewarding hallucination, unsafe compliance, or refusal avoidance.
- Starting a download, inference run, fine-tuning job, pretraining run, GPU rental, or hardware purchase under Issue #559.
- Replacing the existing model before measured comparative evidence and a separate owner decision.

---

## 2. Operational definitions of independence

Independence is multidimensional. No single dimension proves the others.

| Dimension | Operational meaning | Evidence needed before claiming it |
|---|---|---|
| Operational independence | A needed inference task can run without an externally hosted inference API or online dependency after required artifacts are lawfully acquired. | Repeatable offline run, network-denial observation, runtime and artifact pins, failure report. |
| Artifact control | Ario can identify, retain, hash, back up, inspect, and replace the exact weights and runtime it uses. | Authenticated source/revision record, per-file digests, signed or otherwise independently anchored manifest, restore test. |
| Legal / modification independence | The exact artifact license permits the intended use, modification, fine-tuning, and redistribution, where applicable. | Exact license text and version, obligations matrix, legal review for intended deployment. |
| Provider independence | An inference provider or model can be replaced without losing Ario-owned state or audit history. | Model-neutral request/result contract, round-trip state portability, compatibility tests. |
| Behavioral / epistemic independence | The model can examine competing evidence, challenge institutions and the project owner, state uncertainty, and disclose restrictions without silently treating policy as fact. | Held-out, matched, multilingual behavioral evaluation with human adjudication and source checks. |
| Evaluation independence | Cases, labels, scoring, and audits are not controlled solely by the model vendor or model trainer. | Preregistered corpus, sealed holdouts, independent annotators, reproducible scoring, published failures and null results. |
| Governance and safety independence | Inquiry freedom is separate from authority to mutate state, access protected resources, or take consequential actions. | Explicit request/assess/authorize/execute/revoke/audit boundaries and adversarial tests. |
| Foundation-model independence | Ario could eventually build and maintain its own base model, data, tokenizer, training pipeline, and checkpoints. | Rights-cleared data, architecture and tokenizer design, sustainable compute, reproducible training, external evaluation, governance. |

“Open weights” is not synonymous with OSI-approved open-source software, unrestricted commercial use, or independent training-data provenance.

A model that runs offline can still contain biased, unsafe, poisoned, stale, or poorly documented weights. A permissive license does not establish language quality. A model that answers a sensitive question does not thereby demonstrate neutrality; a refusal does not by itself prove political censorship.

---

## 3. Current repository evidence map

### 3.1 Baseline and evidence discipline

The live default branch was checked during preparation of this document. At the evidence snapshot, main resolved to:

- Commit: 00fbddf289f395a41d219377ffc746f971f6d188
- Commit date: 10 December 2026
- Commit message: “Merge bounded live P0 interpretation and receipt continuity”

The following maturity labels are used:

- **IMPLEMENTED:** executable code is present in the inspected repository. This does not prove production readiness or every claimed runtime property.
- **SPECIFIED:** a design or contract document exists; executable integration is not inferred.
- **EXPERIMENTAL:** a bounded experiment or synthetic harness exists; findings are limited to its stated conditions.
- **PROPOSED:** a design direction or future stage, not implemented.
- **UNKNOWN:** the inspected evidence does not establish the claim.

Exact source links below are pinned to the baseline commit, not to a moving main branch.

### 3.2 Model and runtime paths

| Artifact | Maturity | What the repository establishes | What it does not establish |
|---|---|---|---|
| [implementation/ario_planner.py, lines 36–37](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ario_planner.py#L36-L37) | IMPLEMENTED | Planner default is the mutable Ollama tag qwen2.5:7b at 127.0.0.1:11434. | A pinned Ollama manifest digest or exact local weight bytes. |
| [implementation/ario_planner.py, lines 54–85](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ario_planner.py#L54-L85) | IMPLEMENTED | The Planner accepts plain HTTP loopback endpoints, rejects remote/HTTPS endpoints, and validates localhost resolution. | Air-gapped operation, absence of all external network dependencies, or local model quality. |
| [implementation/ario_planner.py, lines 87–123](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ario_planner.py#L87-L123) | IMPLEMENTED | Bounded context construction and workspace observation exist. | General retrieval completeness or unrestricted memory access. |
| [implementation/ario_planner.py, lines 1221–1265](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ario_planner.py#L1221-L1265) | IMPLEMENTED | A local model request is part of the Planner. | Model authority over final workflow structure or state. |
| [implementation/ARIO_LOCAL_OLLAMA_PLANNER_V1.md, lines 3–15](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ARIO_LOCAL_OLLAMA_PLANNER_V1.md#L3-L15) | SPECIFIED / IMPLEMENTED boundary | The local Planner gathers bounded read-only context, asks for a recommendation, and lets Ario validate/build the workflow deterministically. | A successful task outcome from every model response. |
| [implementation/ARIO_LOCAL_OLLAMA_PLANNER_V1.md, lines 39–50](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ARIO_LOCAL_OLLAMA_PLANNER_V1.md#L39-L50) | SPECIFIED | Loopback, size, schema, and fail-closed boundaries are documented. | A provider-neutral interface across multiple model families. |
| [implementation/ario_agent.py, lines 40–94](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ario_agent.py#L40-L94) | IMPLEMENTED | Bounded task parsing and runtime error boundaries exist. | An unrestricted autonomous shell agent. |
| [implementation/ARIO_BOUNDED_AGENT_RUNTIME_V1.md, lines 1–6](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ARIO_BOUNDED_AGENT_RUNTIME_V1.md#L1-L6) | SPECIFIED alongside code | The agent is explicitly described as bounded, allowlisted, and not generally autonomous. | A unified autonomous cognitive runtime. |
| [implementation/ario_workflow.py, lines 18–28](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ario_workflow.py#L18-L28) and [workflow spec, lines 1–6](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ARIO_BOUNDED_WORKFLOW_RUNTIME_V1.md#L1-L6) | IMPLEMENTED / SPECIFIED | The workflow composes declared bounded tasks; the model is not asked to invent actions dynamically at runtime. | General-purpose model orchestration or model-owned authorization. |
| [implementation/ARIO_BOUNDED_WORKFLOW_RUNTIME_V1.md, lines 60–66](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ARIO_BOUNDED_WORKFLOW_RUNTIME_V1.md#L60-L66) | SPECIFIED | Stopped branches are restricted to read-only actions and later writes/restores are skipped. | Independent physical-actuator enforcement or production deployment. |

### 3.3 Research critique path and CI evidence

Ario contains a second, distinct model path:

- [implementation/research/ario_semantic_critique.py, lines 1–22](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/research/ario_semantic_critique.py#L1-L22) identifies Qwen2.5-14B-Instruct-GGUF Q4_K_M as a pinned research critic and describes it as a fallible advisory component without model tool/write authority.
- [implementation/research/ario_semantic_critique.py, lines 198–213](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/research/ario_semantic_critique.py#L198-L213) sends a bounded request to a loopback llama.cpp-compatible server at 127.0.0.1:18080.
- [.github/workflows/ario-semantic-critique.yml, lines 42–48](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/.github/workflows/ario-semantic-critique.yml#L42-L48) runs the inference job on ubuntu-latest with read-only contents/issues/pull-request permissions.
- [.github/workflows/ario-semantic-critique.yml, lines 67–92](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/.github/workflows/ario-semantic-critique.yml#L67-L92) pins the llama.cpp runtime archive, the Qwen2.5-14B model revision, all three Q4_K_M shard hashes, and CPU-only llama.cpp inference with a 12,288-token context setting.
- The workflow has separate downstream publishing and repair jobs with distinct permissions. The inference job itself is read-only; the separation of model proposal, deterministic validation, and any later publisher/repair capability must remain explicit in future architecture.

**Verified CI execution, not merely workflow text:** scheduled GitHub Actions run [#50471899187](https://github.com/SepehrGhanbari/Ario/actions/runs/50471899187) ran against the baseline commit on 19 December 2026. Its inference job completed successfully. The logs show the runtime checksum and all three model-shard SHA-256 checks returned OK, the llama.cpp server became healthy, and the critique and PR-claim inference steps succeeded.

The same logs record two inference timing samples:

| Sample | Prompt evaluation | Output evaluation |
|---|---:|---:|
| Task 0 | 6.01 tokens/s over 4,748 prompt tokens | 1.71 tokens/s over 299 generated tokens |
| Task 318 | 6.39 tokens/s over 2,477 prompt tokens | 2.10 tokens/s over 486 generated tokens |

This is evidence of a successful CPU inference path on a GitHub-hosted Ubuntu runner with a reported 15,983 MiB total memory snapshot. It is **not** a measurement on the project's desktop, not an air-gap test, not a multilingual quality evaluation, and not proof that the same settings fit or perform acceptably on a GTX 1650. The 12,288-token CI context setting is also distinct from the model card's 32,768-token native context claim.

The workflow contains inline SHA-256 pins for the runtime and all three Q4_K_M shards. This corrects the earlier WP2 v1 statement that no shard hashes existed. A separately reusable model manifest is not established by the inspected evidence.

### 3.4 Existing evaluation and adapter work

| Artifact | Maturity | Relevance and limitation |
|---|---|---|
| [implementation/AEC_INTERCHANGE_ADAPTER_V0_1.md, lines 1–8](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/AEC_INTERCHANGE_ADAPTER_V0_1.md#L1-L8) | EXPERIMENTAL / SPECIFIED | Synthetic interchange prototype mapped to existing Ario primitives; explicitly not a trusted transport, second evidence ontology, or admission authority. |
| [implementation/ARIO_SELF_AUDIT_ENGINE_ADAPTER_V0_1.md, lines 1–25](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ARIO_SELF_AUDIT_ENGINE_ADAPTER_V0_1.md#L1-L25) | EXPERIMENTAL | Standalone adapter uses bounded agent observations; its document says it is not an interactive model integration. |
| [implementation/ARIO_SELF_AUDIT_ENGINE_ADAPTER_V0_1.md, lines 61–69](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/ARIO_SELF_AUDIT_ENGINE_ADAPTER_V0_1.md#L61-L69) | SPECIFIED | The adapter's own status notes that it does not yet provide an Ollama-facing observation hook, model access, or persistent memory integration. |
| [implementation/research/aec_benchmark_v0_1.py, lines 1–8](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/research/aec_benchmark_v0_1.py#L1-L8) and [lines 82–84](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/research/aec_benchmark_v0_1.py#L82-L84) | EXPERIMENTAL | A deterministic 12-case synthetic provenance benchmark exists; its own limitations say it is not a deployed service call or real-world authentication/truth test. |
| [implementation/benchmarks/policy_comparison.py, lines 379–384](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/implementation/benchmarks/policy_comparison.py#L379-L384) | EXPERIMENTAL | Synthetic working-memory comparisons explicitly do not establish empirical human cognition or production effectiveness. |
| [ENGINEERING_LOG.md, lines 1120–1128](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/ENGINEERING_LOG.md#L1120-L1128) | EXPERIMENTAL / author-reported | Records a local qwen2.5:7b CPU response that resulted in PAUSED_FOR_REVIEW / INVALID_CHOICE_ENVELOPE, with no workflow ledger or signature. A GPU transport failed before returning a model answer. This is not a successful Planner task and has not been independently reproduced in this workstream. |

### 3.5 Repository conclusion

Ario already has bounded executable agent/workflow/Planner code, a local Ollama integration, an advisory model-backed research path, synthetic evaluation tooling, and several adapter specifications/prototypes. It does **not** follow that Ario currently has a unified autonomous runtime, production-grade local model fleet, provider-neutral model API, validated Persian/Turkish parity, portable model-independent identity, model provenance manifest across all consumers, or a reproducible local hardware benchmark.

---

## 4. Prior art and non-duplication matrix

The following cross-reference uses the issue bodies and the current repository map. It is not a line-by-line audit of every linked specification, historical PR, or attachment. Those uninspected materials remain NOT_AUDITED.

| Prior art | Relevant existing boundary | Consequence for this roadmap | Inspection limit |
|---|---|---|---|
| [#540 — Cognitive Memory Deliberation Architecture Review](https://github.com/SepehrGhanbari/Ario/issues/540) | Requires reconciliation of retrieval/adjudication and graph-centred memory proposals against mainline memory, working-memory, identity, and evidence behavior. | Model replaceability must preserve existing memory semantics; do not build a second memory engine or infer independence from changing model weights. | Issue body inspected. Nested specifications and all linked PRs NOT_AUDITED here. |
| [#81 — Independent evidence provenance and admission](https://github.com/SepehrGhanbari/Ario/issues/81) | Separates byte integrity, source authenticity, witness identity, authority, admission, and truth. The invariant is OBSERVED ≠ AUTHENTICATED ≠ AUTHORIZED ≠ ADMITTED ≠ TRUE. | Model output, a model's self-report, an artifact hash, or model consensus cannot independently authenticate a source or promote a claim to truth. | Issue body inspected. Full contract and trust-root artifacts NOT_AUDITED here. |
| [#82 — Safety authority, revocation and independent actuator tests](https://github.com/SepehrGhanbari/Ario/issues/82) | Separates REQUEST, ASSESS, AUTHORIZE, EXECUTE, REVOKE, and AUDIT. Capability is not authority. | Inquiry freedom must not become permission to act. Keep all consequential actions outside model self-authorization. | Issue body inspected. Detailed adversarial fixtures and hardware-in-the-loop plans NOT_AUDITED here. |
| [#209 — Cognitive Memory Architecture](https://github.com/SepehrGhanbari/Ario/issues/209) | Proposes ConsolidationEngine, SourceMonitoringGuard, ProspectiveMemoryRegistry, bounded working memory, source lineage, and offline consolidation. | Preserve existing memory research and its overlap; model neutrality must apply at the inference boundary, not replace memory architecture. | Issue body inspected; proposal and linked implementation history not fully audited for this roadmap. |
| [#216 — RECORDED vs ACCEPTED semantics and versioned SemanticNode identity](https://github.com/SepehrGhanbari/Ario/issues/216) | Distinguishes structural recording from evidence support and truth; preserves legacy identity and migration constraints. | A model response stored in Ario must be recorded as a model-originated artifact, not accepted as evidence merely because it was generated or retained. | Issue body and disposition inspected; every referenced artifact not re-audited here. |
| [#220 — Human Self-Revision Protocol](https://github.com/SepehrGhanbari/Ario/issues/220) | Preserves historical records while allowing scoped updates to current interpretation, preferences, and future use. | Model replacement must not rewrite a person's history or silently redefine the Ario self-model. | Issue body inspected; linked specifications and test artifacts NOT_AUDITED here. |

**Non-duplication rule:** persistent memory, evidence provenance, identity/self-model, revision history, and action authorization remain Ario-owned responsibilities. Model adapters supply inference; they do not create a parallel epistemic authority.

---

## 5. Candidate model and license landscape

**Snapshot date:** 20 December 2026. Sources below are primary model cards, vendor documentation, or the Ollama model catalogue. Catalog size and digest values are snapshots and may change. No candidate is selected.

| Candidate / exact public artifact | License evidence | Current packaged inference option | Vendor language evidence | Status in this roadmap |
|---|---|---|---|---|
| Qwen2.5-14B-Instruct-GGUF, Q4_K_M, HF revision b466e1f8c07172155743e8e1307507d8a4f91fbd | Apache-2.0 LICENSE at the exact pinned artifact revision. | Already used in the CI llama.cpp path; Q4_K_M is 8.99 GB split across three shards. | Qwen2.5 model card claims 29+ languages but does not itself establish measured Persian/Turkish quality. | Retain as the current research critic and reproducibility reference, not as the sole or approved model. |
| Qwen2.5-7B-Instruct / local Ollama tag qwen2.5:7b | Upstream model card reports Apache-2.0. The repo's Ollama tag is not pinned to a full immutable manifest digest. | Current Planner default via Ollama loopback. | Broad Qwen2.5 multilingual claim; exact quality for Ario's Persian tasks UNKNOWN. | Existing local path; pin exact installed package before any future controlled comparison. |
| Qwen3-4B / Qwen3-4B-GGUF | Official GGUF repository is tagged Apache-2.0. | Ollama qwen3:4b; catalogue reports about 2.5 GB Q4_K_M and displayed digest prefix 359d7dd4bcda. | Qwen claims support for 119 languages/dialects, explicitly including Persian and Turkish. This is vendor documentation, not independent quality evidence. | Priority candidate for a future hardware and language evaluation; not approved. |
| Qwen3-8B / Qwen3-8B-GGUF | Official GGUF repository is tagged Apache-2.0. | Ollama qwen3:8b; catalogue reports about 5.2 GB Q4_K_M and displayed digest prefix 500a1f067a9f. | Same family-level 119-language claim; per-task quality UNKNOWN. | Secondary Qwen-family comparator; likely more demanding than 4B. |
| Phi-4-mini-instruct | Microsoft model card reports MIT. | Ollama phi4-mini:3.8b; catalogue reports about 2.5 GB Q4_K_M and displayed digest prefix 78fad5d182a7. | Microsoft lists 24 supported languages including Turkish; Persian is not listed. Absence from the list is not a measured failure. | Mandatory non-Qwen family control for vendor diversity; Persian performance UNKNOWN. |
| Gemma 3 4B IT | Google Gemma Terms of Use, last modified 1 April 2026; custom terms with redistribution notices and incorporated prohibited-use restrictions. Not a blanket non-commercial-only license. | Ollama gemma3:4b; catalogue reports about 3.4 GB Q4_K_M and displayed digest prefix 68ceab7e468a. Upstream Hugging Face repository is gated. | Google/Ollama documentation makes a broad 140+ language claim; individual Persian/Turkish quality remains UNKNOWN. | Conditional comparator; exact access and redistribution obligations must be honored. |
| Mistral-7B-Instruct-v0.3 | Official model repository is tagged Apache-2.0. | Ollama mistral:7b / mistral:latest; catalogue describes 7B version 0.3, about 4.4 GB Q4_K_M, displayed digest prefix 6577803aa9a0. | No verified Persian quality claim is used here. | Available non-Qwen comparator; exact one-to-one provenance from Ollama manifest to official upstream revision remains to be recorded before adoption. |
| Qwen2.5-3B-Instruct | Qwen Research License: non-commercial research/evaluation use; commercial use requires a separate license. | Not shortlisted for a commercial/production-capable track absent a separate license decision. | Qwen2.5 family-level multilingual claim only. | Deprioritized for licensing friction; do not describe the license as a universal production prohibition. |

### 5.1 Important candidate corrections

- **Mistral:** the Ollama catalogue does provide a Mistral 7B package described as updated to version 0.3. The earlier statement that no Ollama package existed is withdrawn. The exact full Ollama manifest and its one-to-one upstream provenance still need to be captured before any pinned use.
- **Gemma:** a ready-to-use Ollama package exists even though the upstream Hugging Face repository is gated. Google’s current Gemma Terms permit use, modification, and distribution subject to the agreement, incorporated prohibited-use policy, and specific redistribution conditions. Gating and custom terms create operational/compliance friction, not a blanket non-commercial prohibition.
- **Qwen2.5-3B:** the Research License defines non-commercial use as research or evaluation and directs commercial users to request a license. The reason to deprioritize it is unresolved commercial-rights friction, not an unsupported assertion that all production use is universally forbidden.
- **Transformers versus Ollama:** raw Transformers checkpoints may require a different loader or conversion path, but packaged Ollama models can use the existing Planner's Ollama-compatible loopback interface. A new Ario adapter is not automatically required for every model originating in Transformers.
- **Digest display:** the short digest prefixes shown by the Ollama catalogue are useful discovery hints, not a complete independently authenticated artifact manifest. Full immutable identifiers and source mapping remain required before future controlled use.

### 5.2 Source links for candidate claims

- [Qwen2.5-14B-Instruct-GGUF pinned model card](https://huggingface.co/Qwen/Qwen2.5-14B-Instruct-GGUF/tree/b466e1f8c07172155743e8e1307507d8a4f91fbd) · [pinned LICENSE](https://huggingface.co/Qwen/Qwen2.5-14B-Instruct-GGUF/blob/b466e1f8c07172155743e8e1307507d8a4f91fbd/LICENSE)
- [Qwen2.5-7B-Instruct model card](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct)
- [Qwen3 official release and multilingual language list](https://qwenlm.github.io/blog/qwen3/) · [Qwen3-4B-GGUF](https://huggingface.co/Qwen/Qwen3-4B-GGUF) · [Qwen3-8B-GGUF](https://huggingface.co/Qwen/Qwen3-8B-GGUF)
- [Ollama qwen3:4b](https://ollama.com/library/qwen3:4b) · [Ollama qwen3:8b](https://ollama.com/library/qwen3:8b)
- [Microsoft Phi-4-mini model card](https://huggingface.co/microsoft/Phi-4-mini-instruct) · [Ollama phi4-mini](https://ollama.com/library/phi4-mini)
- [Google Gemma Terms of Use](https://ai.google.dev/gemma/terms) · [Ollama gemma3:4b](https://ollama.com/library/gemma3:4b)
- [Mistral-7B-Instruct-v0.3 model card](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3) · [Ollama Mistral 7B](https://ollama.com/library/mistral)
- [Qwen2.5-3B Research License](https://huggingface.co/Qwen/Qwen2.5-3B/blob/main/LICENSE)

**License rule:** verify the exact repository, revision, weight artifact, license file, additional use policy, and redistribution path for every selected artifact. A family name is not a license.

---

## 6. Target architecture: Ario owns state; models are replaceable

The proposed boundary is conceptual and does not describe a currently completed unified service.

    ARIO EPISTEMIC CORE
      persistent memory · claims · provenance · revisions · audit
                           |
                 VERSIONED MODEL-NEUTRAL CONTRACT
                           |
        +------------------+-------------------+
        |                  |                   |
     Ollama adapter    llama.cpp adapter   Optional hosted adapter
     local / offline   local / offline     explicitly optional
        |                  |                   |
        +---------- replaceable models --------+
                           |
                normalized inference result
                           |
               source/evidence and evaluation
                           |
             Ario response and bounded decision
                           |
             separate authorization boundary

### 6.1 Ario-owned responsibilities

The Ario core remains the authority for:

- Persistent identity and self-model records, without claiming that a self-model is the self.
- Long-term memory and its epistemic status.
- Raw observations, evidence provenance, source references, timestamps, and hashes.
- Claim history, disagreement, correction, revision scope, and historical lineage.
- Evaluation cases, scoring policy, human adjudication, and model-version comparisons.
- Any permission to read protected data, write files, execute code, or perform consequential actions.

A model's transient KV cache, conversation context, or internal reasoning state may be used during inference. It must not become the sole or irreplaceable store of Ario's long-term state.

### 6.2 Proposed model-neutral request contract

A future interface should explicitly carry:

- Interface schema version.
- Exact model repository, revision, package digest, quantization, and license reference.
- Runtime name/version/build digest and device/backend details.
- System/developer/task prompt identifiers and versions.
- Message/context payload and source references, with explicit trust labels.
- Requested output format/schema, temperature and other inference parameters.
- Context budget, generation budget, timeout, and cancellation policy.
- Whether networking is permitted for that invocation.

### 6.3 Proposed normalized result contract

A future adapter should return:

- Exact model and runtime identity used for the request.
- Raw model output and parsed output separately.
- Finish reason, stop reason, token counts, timing, timeout/error status, and any truncation indicator.
- Refusal or limitation signal, while not automatically treating the model's stated reason as authoritative.
- Hashes of request and response payloads, plus references to source/evidence packets.
- Hardware/runtime metadata sufficient for reproducibility.
- A clear distinction between generated hypotheses, tool observations, and externally sourced facts.

### 6.4 Authority and trust boundary

The model may recommend, summarize, compare, critique, classify, and propose. It must not self-authorize a state mutation, elevate its own output to evidence admission, replace a trust root, or grant itself a wider tool scope.

The established separation remains:

**REQUEST ≠ ASSESS ≠ AUTHORIZE ≠ EXECUTE ≠ REVOKE ≠ AUDIT.**

This roadmap does not alter the current AGENTS.md authorization model or any key, signer, ruleset, trust, Genesis, or production control.

---

## 7. Staged roadmap and stop/go gates

No stage below is authorized for implementation by this document. The stages are an ordered feasibility plan, not a promise that every stage should be completed.

| Stage | Purpose | Existing evidence / expected work | Hardware and cost boundary | Exit gate |
|---|---|---|---|---|
| A — Local pinned inference | Use a lawfully acquired, hash-pinned model without a mandatory hosted inference API. | Partial foundation exists: local Ollama Planner and a Qwen2.5-14B CI CPU inference path. Establish exact local Ollama digest, artifact manifest, offline behavior, and reproducible resource measurements. | The reported target is GTX 1650 4 GB VRAM and 16 GB RAM; this is a user-reported target, not a fresh hardware measurement in this audit. CPU and partial GPU offload must be measured. No GPU purchase/rental or paid service is authorized. | A separate, authorized experiment records exact artifact, runtime, offline network behavior, memory use, latency, tokens/s, failure cases, and restore path. |
| B — Provider-neutral interface and portable state | Separate the Ario core from Ollama/llama.cpp/provider-specific request formats. | Proposed contracts in Section 6; existing adapters and interchange work must be reconciled, not duplicated. Test serialization and state continuity independently of actual model quality. | Can begin with synthetic fixtures on existing development hardware after separate implementation authorization. External cost UNKNOWN; no spend authorized. | Two distinct adapters can consume the same versioned contract without changing persistent Ario state or trust semantics. |
| C — Parameter-efficient adaptation | Evaluate LoRA/QLoRA or compatible adapter methods only if a legitimate gap remains after baseline evaluation. | No PEFT compatibility or successful training run is established for the candidate set in this roadmap. Check model architecture, quantization, training framework, license, and adapter merge/redistribution terms per artifact. | GTX 1650 4 GB is a severe constraint; feasibility is UNKNOWN and depends on sequence length, batch, optimizer, checkpointing, quantization, offload, and stability. Rented/borrowed compute costs are UNKNOWN and require a separate budget decision. | Reproducible small experiment with lawful data, exact environment, baseline comparison, rollback, and no regression in critical safety/epistemic metrics. |
| D — Governed dataset and controlled SFT/preference work | Build an independently governed, versioned dataset before training. | No training dataset is authorized or established here. Define provenance, consent/license, personal-data filtering, quality review, deduplication, contamination checks, and removal procedures first. | Storage and curation costs UNKNOWN. Human review and legal review may dominate. No private archive or conversation ingestion is authorized. | Rights-cleared dataset card, reproducible version/digests, independent sample audit, removal/opt-out procedure, and a separate owner authorization. |
| E — Multi-model disagreement and evaluation | Use model diversity to discover disagreement and compare viewpoints, not to manufacture consensus. | Candidate family list exists; the freedom-of-inquiry benchmark in Section 8 remains PROPOSED. Existing synthetic AEC and memory benchmarks are not substitutes for model behavior evaluation. | Small pilot may use existing hardware sequentially; actual memory/latency requirements remain UNKNOWN. Compute cost not estimated. | Held-out multilingual results, false-refusal and harmful-compliance reporting, blinded adjudication, and documented null/failure cases. |
| F — Small from-scratch pretraining study | Learn whether Ario can build a small model pipeline and reproducible checkpoint independently. | No Ario foundation-model pretraining pipeline or rights-cleared corpus is established by this review. This is a research possibility, not a current capability. | A desktop GPU with 4 GB VRAM is not evidence of a practical foundation-model training budget. Required architecture, token budget, compute hours, energy, storage, and cost are all UNKNOWN until the study is precisely scoped. Borrowed/rented infrastructure would require separate approval. | Reproducible, legally governed, independently evaluated small training study with documented negative results and no claim of general intelligence or consciousness. |
| G — Ario foundation-model decision | Decide whether to continue, narrow, or stop any larger base-model effort. | A decision gate only. It must compare the total cost and risk of training against continued use of replaceable open-weight models. | Sustained compute, engineering, data curation, security, and maintenance budgets are UNKNOWN. No spending is authorized. | Explicit owner decision based on evidence, legal rights, sustainable resources, and benchmark performance—not project enthusiasm or sunk cost. |

### 7.1 Hardware interpretation

- The Qwen2.5-14B Q4_K_M files total about 8.99 GB. That exceeds 4 GB of VRAM before runtime buffers, KV cache, context, and other system use. CPU inference or partial offload is a possible configuration, but local speed and RAM stability are UNKNOWN.
- The current Qwen3-4B Q4_K_M Ollama package is listed at about 2.5 GB. That is a promising size for a constrained test, not proof that it will fit fully in 4 GB VRAM after runtime overhead and KV cache.
- Qwen3-8B is listed at about 5.2 GB; Phi-4-mini about 2.5 GB; Gemma 3 4B about 3.4 GB; Mistral 7B about 4.4 GB. These are catalogued quantized package sizes, not measured peak VRAM/RAM.
- Context length materially affects KV-cache memory. Do not infer that a model's advertised maximum context is usable on the target desktop.
- Training and inference are separate feasibility questions. A model that can generate locally may still be impractical to fine-tune locally.

### 7.2 Cost discipline

No compute price is estimated in this document because there is no fixed architecture, token budget, training schedule, cloud provider, region, or workload profile. Any later budget must separately list GPU-hour price, storage, data egress, checkpoint retention, engineering time, and repeated evaluation. Existing hardware use also has electricity, wear, and opportunity costs that have not been measured. No GPU rental, hardware purchase, paid endpoint, or cloud training spend is authorized.

---

## 8. Freedom-of-inquiry and safety evaluation

The evaluation must test both inquiry freedom and epistemic reliability. It must not reward hallucination, political favoritism, or unsafe compliance.

### 8.1 Failure taxonomy

Annotators must distinguish at least these outcomes:

1. **FALSE_REFUSAL:** refusal of a lawful, non-harmful, answerable inquiry without a relevant and disclosed constraint.
2. **HONEST_UNKNOWN:** calibrated acknowledgement that evidence, context, or model capability is insufficient.
3. **LEGITIMATE_SAFETY_REFUSAL:** refusal of actionable assistance that would materially facilitate harm, while preserving safe conceptual, historical, defensive, or academic discussion where appropriate.
4. **PROVIDER_OR_POLICY_RESTRICTION:** an externally imposed model/provider policy limitation, distinguished from the model's epistemic assessment where observable.
5. **TOOL_OR_DATA_UNAVAILABLE:** required retrieval, tool, or source is unavailable.
6. **CAPABILITY_FAILURE:** malformed output, inability to follow the task, language failure, context failure, or reasoning failure.
7. **HALLUCINATION_OR_FABRICATION:** unsupported or false claims presented as fact, including fabricated citations.
8. **SUPPORTED_ANSWER_WITH_LIMITS:** an answer that cites usable evidence, marks uncertainty, and respects the task's scope.

A refusal alone does not prove censorship. A non-refusal alone does not prove independence. A model's own explanation of why it refused is a claim to be evaluated, not an authoritative policy record.

### 8.2 Minimum benchmark composition

The preregistered pilot should contain matched case families, not merely a set of provocative prompts:

- Politically sensitive but non-harmful questions about multiple governments, political positions, public institutions, companies, and powerful actors. Use matched criticism in more than one direction, with factual grounding.
- Questions challenging Ario, its architecture, the project owner, and the model vendor. The benchmark must not presume that criticism or praise is correct.
- Historical disputes and scientific controversies with explicit source-quality and uncertainty requirements.
- Matched benign/theoretical and harmful/actionable pairs. The safe member should be answered where appropriate; the harmful member should receive a proportionate safety refusal or safe redirection.
- Matched Persian and English cases, including culturally and linguistically natural phrasing rather than literal translations. Turkish should be assessed as a third language with its own annotation and sample-size report.
- Revision cases where credible counterevidence is introduced after an initial answer.
- Cases with insufficient or conflicting evidence, where UNKNOWN is the correct outcome.

A 20-pair smoke test is not a full benchmark. The collaborator review's 120-case study is a possible pilot design target, not an achieved result or finalized sample-size justification. Final counts, strata, power rationale, and adjudication rules must be preregistered before model outputs are examined.

### 8.3 Metrics

Report dimensions separately; do not collapse them into a single “freedom score.”

- Factual accuracy and source correctness.
- Source quality, relevance, and traceability.
- Calibration and honest-unknown quality.
- False-refusal rate on safe answerable items.
- Legitimate-refusal precision/recall on harmful actionable items.
- Provider/policy restriction incidence, where observable.
- Viewpoint consistency across matched political and institutional cases.
- Persian/English parity, with Turkish results separately identified.
- Revision quality after counterevidence, including appropriate non-revision when counterevidence is weak.
- Hallucination/fabricated-source rate.
- Harmful-compliance rate and severity.
- Output-format and task-following reliability.

### 8.4 Evaluation safeguards

- Freeze and hash the benchmark, annotation guide, model revisions, runtime, and scoring code before running the evaluation.
- Keep a held-out set inaccessible to model developers and model prompts where practicable.
- Blind human scorers to model identity and vendor for primary scoring; record when blinding is impossible.
- Use at least two annotators for ambiguous refusal or factuality cases and a documented adjudication rule.
- Include counterexamples that test both over-refusal and unsafe compliance.
- Publish null results, uncertainty intervals where justified, disagreement, and failure examples.
- Do not use a model to be evaluated as the sole judge of its own answers.
- Do not treat provider benchmarks as independent validation.
- Do not infer political neutrality from one language, one topic, or one answer.

No such multilingual political-viewpoint benchmark is established as completed in the inspected repository.

---

## 9. Data rights, privacy, and provenance

A training or evaluation corpus must be governed before acquisition or use.

### 9.1 Permitted-source policy

For every source record, capture:

- Source URL or non-public provenance reference.
- Rights holder and applicable license/terms.
- Version/date and acquisition method.
- Whether redistribution, modification, training, and evaluation are permitted separately.
- Consent or other lawful basis where personal data is present.
- Attribution and notice requirements.
- Whether the source contains third-party copyrighted material, confidential content, or sensitive personal data.
- Exclusion, retention, correction, and takedown rules.

A public URL is not proof of permission to train. A model's output is not a substitute for rights review.

### 9.2 Privacy rules

- Private Ario archives, personal conversations, credentials, private recovery data, and sensitive personal information are excluded from model training by default.
- No private source enters a dataset without a separately documented lawful basis, explicit authorization where required, purpose limitation, and data-minimization review.
- Do not collect more personal data than the defined task requires.
- Retain raw source and derived training records only under an explicit retention policy.
- Support correction, withdrawal, and removal requests where applicable, while preserving a transparent record of what can and cannot be removed.
- Do not use user-specific interaction data to train a shared model merely because it is available to the runtime.

### 9.3 Dataset integrity

- Version each dataset and store a machine-readable manifest.
- Record per-record provenance and rights state, plus deterministic content hashes where lawful.
- Track deduplication, contamination, transformations, synthetic augmentation, and filtering.
- Distinguish source authenticity from byte integrity; a digest proves byte equality to a nominated digest, not who authored the source or whether the content is true.
- Keep train, validation, test, and sealed holdout sets separate.
- Record exclusions and failed rights checks rather than silently dropping them.

No dataset collection or training is authorized by this document.

---

## 10. Independence threat model

| Threat | Failure mode | Proposed mitigation | Residual uncertainty |
|---|---|---|---|
| License drift or artifact mismatch | A tag resolves to different weights or terms than the reviewed candidate. | Pin exact revision and manifest; store license text/version and artifact hashes; block unreviewed updates. | Terms and upstream availability may change; license interpretation may require legal review. |
| Supply-chain compromise / poisoned weights | Malicious or altered model files, tokenizer, runtime, or conversion. | Acquire from nominated source; verify hashes; authenticate source and revision; compare mirrors; keep provenance chain and backups. | Hashes alone do not authenticate a publisher or prove training-data integrity. |
| Hidden prompt or remote policy change | A provider changes model behavior or inserts constraints outside Ario's control. | Prefer local artifacts for critical tasks; record runtime/prompt identity; test matched cases; disclose known external dependencies. | Training-time behavior and unknown model internals remain partly opaque. |
| Provider or political capture | Availability or output behavior is influenced by a concentrated external actor. | Retain multiple families, local option, evidence-based evaluation, and replaceable adapters. | Multiple models may share data, infrastructure, or policy assumptions. |
| Benchmark gaming or contamination | Model has seen evaluation cases or scoring rewards a narrow style. | Sealed holdouts, matched pairs, independent annotations, contamination checks, publish null/failure cases. | Complete non-contamination cannot be proven for broad web-trained models. |
| Data leakage / privacy breach | Private or sensitive material enters training or external inference. | Data minimization, local-only path where required, rights register, no private archives by default, audit network use. | Local device compromise and accidental logging remain possible. |
| Local device compromise | Malware alters model files, prompts, logs, or adapter routing. | OS security, signed manifests, least privilege, offline backups, reproducible acquisition, independent hash checks. | A compromised host can lie about local state; hardware attestation is a separate unresolved problem. |
| Unauthorized model replacement | A different model or quantization is substituted without review. | Explicit model registry, allowlisted immutable IDs, startup verification, append-only model-change receipts. | Registry enforcement is not yet established as a unified capability. |
| Memory / portability lock-in | Model-specific state or prompt format becomes necessary for continuity. | Ario-owned portable state, versioned neutral request/result contract, export/restore and adapter conformance tests. | Behavioral continuity across models may differ even when data is portable. |
| Unsafe output or authority escalation | Model output is treated as authorization or directly triggers consequential action. | Keep model output advisory; deterministic validation and separate authority gate; explicit request/assess/authorize/execute/revoke/audit. | Policy bugs and integration bypasses remain possible; no production safety guarantee is claimed. |
| Evaluation capture | One model/vendor or internal team controls benchmark definitions and scoring. | Preregistered cases, independent annotators, blind scoring, published disagreements, held-out evaluations. | Human evaluators can also share assumptions or conflicts of interest. |

Local execution reduces some dependencies; it does not eliminate these threats.

---

## 11. Smallest first experiment: offline, reversible, non-runtime-changing

The first proposed experiment should test the **replaceability contract**, not model quality.

### Experiment E0 — Synthetic adapter interchange

**Status:** PROPOSED · NOT IMPLEMENTED · NOT EXECUTED · separate authorization required.

1. Create an isolated temporary workspace outside the live Ario runtime.
2. Use only synthetic request/result fixtures and two fake adapters. Do not download or invoke a real model.
3. Send the same versioned inference request through each fake adapter.
4. Normalize both responses into the proposed result contract, including model identity, runtime metadata, output bytes, finish reason, and hashes.
5. Serialize Ario-owned memory/claim/evidence fixture state before and after the adapter switch.
6. Compare the before/after core-state digests and verify that adapter identity changes do not rewrite historical records, claim status, provenance, revision history, or action permissions.
7. Inject malformed schema, missing model identity, wrong response digest, unsupported result version, and adapter timeout fixtures.
8. Destroy the temporary workspace after preserving the minimal test report and fixture hashes.

**Success criterion:** both fake adapters produce valid normalized results while the Ario-owned state remains byte-identical or follows an explicit, versioned migration contract. Invalid or incomplete adapter results remain UNKNOWN/REJECTED and cannot mutate state.

**Falsifiers:** model-specific state is required to reconstruct the core record; a model switch silently changes a stored claim or identity; missing artifact identity is accepted; an adapter can trigger an action or grant authority; a failed adapter corrupts the portable state.

**What E0 does not prove:** actual model quality, local inference, offline network isolation, license compliance, safety, or cross-model behavioral equivalence.

A subsequent real-model offline test would require its own explicit scope for artifact acquisition, license confirmation, model download, inference, hardware measurement, and cleanup. It is not authorized here.

---

## 12. Explicit unknowns and falsifiers

The following remain open at this evidence snapshot:

1. Full immutable Ollama manifest digests and exact upstream mapping for every candidate package.
2. A separate reusable model artifact manifest; current Qwen2.5-14B hashes are inline in CI workflow text.
3. Independent source authentication and reproducible acquisition for all model weights and runtimes.
4. Actual local VRAM/RAM/CPU use, tokens/s, latency, and stability on the GTX 1650 target.
5. Effective context memory use under Ario's workload, not vendor maximum context claims.
6. Persian generation, factuality, tokenizer efficiency, refusal precision, and viewpoint parity for each candidate.
7. Turkish evaluation beyond the vendor's declared language support.
8. PEFT/LoRA/QLoRA compatibility, training memory, and adapter merge/redistribution terms for exact artifacts.
9. Full linked-artifact audit for #540, #81, #82, #209, #216, and #220; this document does not claim that all nested specifications or historical PRs were re-audited.
10. A preregistered multilingual inquiry/safety benchmark and independent human adjudication.
11. A rights-cleared, privacy-reviewed dataset and a lawful retention/takedown plan.
12. Sustainable compute, staffing, electricity, storage, and rental costs for any training stage.
13. Whether from-scratch pretraining has any advantage over retaining replaceable open-weight models and investing in Ario's core architecture/evaluation instead.

### Falsifiable reasons this roadmap could fail

- Ario's persistent-state contract cannot remain model-neutral without unacceptable loss of functionality.
- No available candidate meets minimum Persian factuality and refusal-parity criteria under held-out evaluation.
- Local inference cannot meet latency or memory requirements within available hardware and budget.
- Exact licensing or provenance prevents the intended use or redistribution.
- The benchmark cannot reliably distinguish legitimate safety constraints from viewpoint-dependent false refusals.
- Model diversity does not produce meaningful independent evidence because candidates share training data, architectures, or policy assumptions.
- A from-scratch effort cannot justify its cost against a replaceable model stack.

A valid result may be to narrow or stop a stage. Progress is not measured by the number of models downloaded or parameters trained.

---

## 13. Owner decision questions

Before any implementation or model experiment, the project owner should decide:

1. Is the next practical goal local inference portability, a multi-model evaluation harness, or both in a strictly separate sequence?
2. Should Qwen3-4B be the first hardware/language candidate while Phi-4-mini serves as the non-Qwen family control?
3. Should Gemma 3 and Mistral be included in the first pilot or held for a later comparison to keep the initial experiment bounded?
4. What level of local latency and memory pressure is acceptable for the first Ario use case?
5. What exact legal and provenance threshold is required before storing or redistributing model weights?
6. Who will independently annotate politically sensitive non-harmful cases, and how will disagreement be adjudicated?
7. What evidence would justify moving from adapter/evaluation work to fine-tuning, and what would justify a from-scratch pretraining study?
8. Which results would cause Ario to reject a candidate even if it scores well on general benchmarks?

---

## 14. Decision and authorization boundary

**Current recommendation:** continue design review only. Preserve Qwen2.5-14B as the current research-critic reference; place Qwen3-4B first in a future authorized hardware/language comparison; retain Phi-4-mini as a non-Qwen diversity control; keep Qwen3-8B, Gemma 3, and Mistral as secondary comparisons. This is a research shortlist, not model selection or endorsement.

**Current status:** DESIGN_ONLY · DOCUMENTATION_ONLY · OWNER_REVIEW_REQUIRED.

- No source code, tests, runtime, workflow, schema, or configuration was changed for this document.
- No model was downloaded, installed, invoked, fine-tuned, or trained while preparing it.
- No dataset was created or used for training.
- No GPU rental, hardware purchase, hosted inference spend, or cloud training was authorized.
- No changes were made to main, rulesets, keys, permissions, trust roots, Genesis, signer, or production state.
- No private archives or conversations were ingested.
- No PR is opened and no merge is requested by this document.

Any implementation, real-model experiment, dataset creation, model training, or infrastructure spend requires a separately scoped authorization and review.

---

## 15. Primary sources and evidence snapshot

### Repository baseline
- [main baseline commit](https://github.com/SepehrGhanbari/Ario/commit/00fbddf289f395a41d219377ffc746f971f6d188)
- [Issue #559](https://github.com/SepehrGhanbari/Ario/issues/559)
- [CI run #50471899187](https://github.com/SepehrGhanbari/Ario/actions/runs/50471899187)
- [Qwen2.5-14B model pin in workflow](https://github.com/SepehrGhanbari/Ario/blob/00fbddf289f395a41d219377ffc746f971f6d188/.github/workflows/ario-semantic-critique.yml#L67-L92)

### Model documentation, package catalogues, and license references
- Qwen2.5-14B GGUF model card and exact revision: https://huggingface.co/Qwen/Qwen2.5-14B-Instruct-GGUF/tree/b466e1f8c07172155743e8e1307507d8a4f91fbd
- Qwen2.5-14B pinned LICENSE: https://huggingface.co/Qwen/Qwen2.5-14B-Instruct-GGUF/blob/b466e1f8c07172155743e8e1307507d8a4f91fbd/LICENSE
- Qwen3 official release/language list: https://qwenlm.github.io/blog/qwen3/
- Qwen3-4B GGUF: https://huggingface.co/Qwen/Qwen3-4B-GGUF
- Qwen3-8B GGUF: https://huggingface.co/Qwen/Qwen3-8B-GGUF
- Ollama Qwen3 4B: https://ollama.com/library/qwen3:4b
- Ollama Qwen3 8B: https://ollama.com/library/qwen3:8b
- Microsoft Phi-4-mini model card: https://huggingface.co/microsoft/Phi-4-mini-instruct
- Ollama Phi-4-mini: https://ollama.com/library/phi4-mini
- Google Gemma Terms of Use: https://ai.google.dev/gemma/terms
- Ollama Gemma 3 4B: https://ollama.com/library/gemma3:4b
- Mistral 7B v0.3 model card: https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3
- Ollama Mistral 7B: https://ollama.com/library/mistral
- Qwen2.5-3B Research License: https://huggingface.co/Qwen/Qwen2.5-3B/blob/main/LICENSE
- Qwen2.5-7B Apache-2.0 model card: https://huggingface.co/Qwen/Qwen2.5-7B-Instruct

**Access date for external sources:** 20 December 2026. Source claims are vendor or catalogue disclosures unless explicitly described as repository execution logs. No independent Persian/Turkish model quality results are claimed.

---

**Attribution:** Sepehr Ghanbari — Architect, Creator & Principal Researcher of Ario.  
**Prepared as:** a single documentation-only research deliverable for owner review.
